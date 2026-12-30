import copy, json, os, re, time, urllib.request, urllib.error
from .config import settings

class ModelError(RuntimeError):
    def __init__(self,message,status=None,retry_after=None,repairable=False,transient=False):
        super().__init__(message); self.status=status; self.retry_after=retry_after
        self.retryable=transient or status in (429,500,502,503,504)
        self.repairable=repairable

def safe_error_detail(exc, secret=''):
    """Extract only provider error fields; never emit headers, raw HTML or key values."""
    if not isinstance(exc,urllib.error.HTTPError):
        return f'{type(getattr(exc,"reason",exc)).__name__}: network/transport failure' if isinstance(exc,urllib.error.URLError) else type(exc).__name__
    try:
        raw=exc.read(8192).decode('utf-8',errors='replace')
        parsed=json.loads(raw); err=parsed.get('error',parsed) if isinstance(parsed,dict) else {}
        if not isinstance(err,dict): err={'message':str(err)}
        detail=' | '.join(str(err[k]) for k in ('code','type','status','message') if k in err and isinstance(err[k],(str,int)))
    except (ValueError,TypeError,OSError):
        detail='Non-JSON HTTP error (possibly gateway/proxy/CDN); check provider access and network.'
        if 'cloudflare' in locals().get('raw','').lower(): detail='Non-JSON Cloudflare gateway response; check provider access and network.'
    if secret: detail=detail.replace(secret,'[REDACTED]')
    detail=re.sub(r'(?i)\b(?:sk-or-v1-|gsk_|hf_|AIza)[A-Za-z0-9_\-]{8,}','[REDACTED]',detail)
    detail=re.sub(r'(?i)Bearer\s+[A-Za-z0-9._\-]+','Bearer [REDACTED]',detail)
    return ' '.join(detail.split())[:600] or 'No provider error detail was returned.'

def google_serving_schema(schema):
    """Keep serving grammar compact; the full original schema is validated locally."""
    result=copy.deepcopy(schema)
    def clean(node):
        if not isinstance(node,dict):return
        for key in ('maxLength','minLength','minItems','maxItems','minimum','maximum'):node.pop(key,None)
        for value in node.get('properties',{}).values():clean(value)
        for key in ('items','additionalProperties'):
            if isinstance(node.get(key),dict):clean(node[key])
        for key in ('anyOf','oneOf','allOf'):
            for value in node.get(key,[]):clean(value)
    clean(result)
    return result

def groq_serving_schema(schema):
    """Groq rejects required:[] when its compiler elides properties:{}.
    The full original wire schema remains authoritative for local decoding.
    """
    result=copy.deepcopy(schema)
    def clean(node):
        if isinstance(node,dict):
            if node.get('type')=='object' and node.get('properties')=={} and node.get('required')==[]:
                node.pop('required')
            for value in node.values():clean(value)
        elif isinstance(node,list):
            for value in node:clean(value)
    clean(result)
    return result

def parse_json(text):
    if not isinstance(text,str): raise ModelError('Model returned no usable JSON text',repairable=True)
    text = text.strip()
    if text.startswith('```'):
        text = re.sub(r'^```(?:json)?\s*|\s*```$', '', text, flags=re.I)
    decoder = json.JSONDecoder()
    for i, c in enumerate(text):
        if c == '{':
            try:
                val, _ = decoder.raw_decode(text[i:])
                if isinstance(val, dict): return val
            except ValueError: pass
    raise ModelError('Model did not return a valid JSON object',repairable=True)

def parse_strict_json(text):
    """A truncated outer result must never be replaced by a valid nested object."""
    try:value=json.loads(text)
    except (ValueError,TypeError) as exc:raise ModelError('Strict output is malformed or incomplete JSON',repairable=True) from exc
    if not isinstance(value,dict):raise ModelError('Strict output must be a JSON object',repairable=True)
    return value

def strict_agent_schema(available=None,read_only=False):
    from .native_schema import build_schema
    return build_schema(available,read_only)

def strict_purpose_schema(purpose,available=None,read_only=False,payload=None):
    if purpose=='claim_grounding':
        from .claim_grounding import schema
        return schema(payload)
    if purpose=='agent_step':
        schema=copy.deepcopy(strict_agent_schema(available,read_only))
        if (payload or {}).get('required_research_step'):
            choices=schema['properties']['step']['anyOf'];schema['properties']['step']['anyOf']=[v for v in choices if 'action' in v['properties']]
            if payload.get('required_research_step')=='resource_review':
                for phase in schema['properties']['step']['anyOf']:
                    for action in phase['properties']['action']['anyOf']:
                        if action['properties']['tool']['enum']==['get_unit']:
                            props=action['properties']['args']['properties']
                            props['document_id']={'type':'string','enum':payload['required_research_documents']}
                            props['unit']={'type':'string','enum':payload['required_resource_units']}
        return schema
    if purpose=='research_synthesis':
        from .native_schema import final_schema,anchored_final_schema
        observed=(payload or {}).get('observed_evidence',{})
        return anchored_final_schema(observed['quote_anchors'],read_only) if 'quote_anchors' in observed else final_schema(read_only)
    s={'type':'string'};b={'type':'boolean'};i={'type':'integer'};ss={'type':'array','items':s}
    def obj(props):return {'type':'object','properties':props,'required':list(props),'additionalProperties':False}
    if purpose=='prompt_candidate':return obj({'addition':s,'hypothesis':s})
    if purpose=='frozen_trace_evaluator':return obj({'failed':b,'reason':s})
    if purpose=='independent_challenge':return obj({'challenges':ss,'suggested_queries':ss,'stop_or_reopen':s})
    if purpose=='evaluator_research':return obj({'findings':{'type':'array','items':obj({'id':s,'covered':b})},'checked_claims':{'type':'array','items':obj({'index':i,'accepted':b,'uncertain':b})},'notes':s})
    return None

def validate_wire_step(step):
    """Reject malformed strict steps before local tools can see descriptors."""
    def obj(value, keys, name):
        if not isinstance(value,dict) or set(value)!=set(keys):
            raise ModelError('Invalid '+name+' object fields',repairable=True)
    def strings(value):
        return isinstance(value,list) and all(isinstance(x,str) for x in value)
    obj(step,('plan','decision','actions','final'),'agent step root')
    if not isinstance(step['decision'],str) or not isinstance(step['plan'],list) or not isinstance(step['actions'],list):
        raise ModelError('Invalid agent step field types',repairable=True)
    for item in step['plan']:
        obj(item,('task_id','objective','depends_on','tool'),'plan')
        if not all(isinstance(item[k],str) for k in ('task_id','objective','tool')) or not strings(item['depends_on']):
            raise ModelError('Invalid plan field types',repairable=True)
    for item in step['actions']:
        obj(item,('task_id','tool','args_json'),'action')
        if not all(isinstance(v,str) for v in item.values()):
            raise ModelError('Invalid action field types',repairable=True)
    final=step['final']
    if final is not None:
        if step['actions']:
            raise ModelError('Actions and final cannot appear together',repairable=True)
        obj(final,('outcome','answer','facts_json','evidence_ids','rejected_evidence_ids','claims','clarification_questions','next_steps'),'final')
        if final['outcome'] not in ('success','abstained','needs_approval','failed') or not isinstance(final['answer'],str) or not isinstance(final['facts_json'],str):
            raise ModelError('Invalid final scalar fields',repairable=True)
        if not all(strings(final[k]) for k in ('evidence_ids','rejected_evidence_ids','clarification_questions','next_steps')) or not isinstance(final['claims'],list):
            raise ModelError('Invalid final collection fields',repairable=True)
        for claim in final['claims']:
            obj(claim,('claim','source_id','source_version','start','end','quote','support'),'claim')
            if not all(isinstance(claim[k],str) for k in ('claim','source_id','source_version','quote','support')) or claim['support'] not in ('supported','unsupported','uncertain'):
                raise ModelError('Invalid claim fields',repairable=True)
            if type(claim['start']) is not int or type(claim['end']) is not int or claim['start']<0 or claim['end']<claim['start']:
                raise ModelError('Invalid claim span',repairable=True)
    return step


def decode_agent_step(step, strict=False, available=None, read_only=False):
    """Normalise the transport encoding into the shared engine's existing schema."""
    if strict:
        from .native_schema import decode,NativeWireError
        try:return decode(step,available,read_only)
        except NativeWireError as exc:raise ModelError(str(exc),repairable=True) from exc
    for a in step.get('actions') or []:
        if 'args_json' in a:
            try:a['args']=json.loads(a.pop('args_json'))
            except (TypeError,ValueError) as e:raise ModelError('Invalid local action arguments JSON',repairable=True) from e
            if not isinstance(a['args'],dict):raise ModelError('Local action arguments must be an object',repairable=True)
    f=step.get('final')
    if isinstance(f,dict) and 'facts_json' in f:
        try:f['facts']=json.loads(f.pop('facts_json'))
        except (TypeError,ValueError) as e:raise ModelError('Invalid structured facts JSON',repairable=True) from e
        if not isinstance(f['facts'],dict):raise ModelError('Structured facts must be an object',repairable=True)
    return step

class LLM:
    def __init__(self, log, temperature=0.1, max_output=3200, provider=None, model=None):
        self.settings = settings(provider,model); self.log = log
        self.temperature = temperature; self.max_output = max_output; self.json_mode=True;self.envelope_mode=False;self.strict_mode=(self.settings['provider']=='groq' and self.settings['model'] in ('openai/gpt-oss-20b','openai/gpt-oss-120b')) or self.settings['provider']=='openrouter' or (self.settings['provider']=='google' and self.settings['model'] in ('gemini-3.5-flash-lite','gemini-3.1-flash-lite'))
    @property
    def ready(self): return bool(self.settings['key'])
    @property
    def model(self): return self.settings['provider'] + '/' + self.settings['model']
    def complete(self, system, payload, purpose):
        cfg = self.settings
        if not cfg['key']: raise ModelError(f"Missing {cfg['key_name']}. Add it to .env and restart the app.")
        read_only=bool(isinstance(payload,dict) and payload.get('request_meta',{}).get('read_only_request'))
        schema=strict_purpose_schema(purpose,payload.get('available_tools') if isinstance(payload,dict) else None,read_only,payload) if self.strict_mode else None;strict=schema is not None
        if strict and purpose=='agent_step':
            example={'plan':[],'decision':'finish after verification','step':{'final':{'outcome':'abstained','answer':'The supplied sources do not establish the requested fact.','facts_entries':[{'key':'requested_fact','value':None}],'evidence_ids':[],'rejected_evidence_ids':[],'claims':[],'clarification_questions':[],'next_steps':[]}}}
            system+='\nNATIVE JSON WIRE: Root keys are plan, decision, step. Choose step.action plus step.additional_actions OR step.final. Tool args are native JSON objects matching the selected tool schema, NEVER JSON strings. Structured facts are facts_entries, a list of key/value records; values are scalar, null, or string lists. For prepare_action encode its payload as payload_entries. Omit no required schema fields: use null for unused optional arguments. Tool descriptors are executed only by the local supervisor, never native provider functions. This API schema overrides older flat examples. Structural example (not source evidence): '+json.dumps(example)
        forced_wire=bool(cfg['provider']=='groq' and strict and purpose=='agent_step')
        if forced_wire:system+='\nUse the single submit_agent_step transport function to return this structured object. This function submits DATA to the local supervisor; application tool names remain nested descriptors, never direct provider functions.'
        transport_error=None
        prompt = json.dumps(payload, ensure_ascii=False, default=str)
        started = time.monotonic(); meta = {'purpose':purpose,'model':self.model,'input_chars':len(system)+len(prompt),
                'temperature':self.temperature,'max_output':self.max_output,'system_prompt':system,'input':payload}
        from .rate_limit import TokenPacer
        pacer=TokenPacer(cfg['provider'],cfg['model']); reservation=None
        try:
            if cfg['provider']=='google':
                url=f"https://generativelanguage.googleapis.com/v1beta/models/{cfg['model']}:generateContent"
                headers={'x-goog-api-key':cfg['key'],'Content-Type':'application/json'}
                body={'systemInstruction':{'parts':[{'text':system}]},'contents':[{'parts':[{'text':prompt}]}],
                    'generationConfig':{'temperature':self.temperature,'maxOutputTokens':self.max_output,'responseMimeType':'application/json'}}
                if strict:body['generationConfig']['responseJsonSchema']=google_serving_schema(schema)
            else:
                endpoints={'groq':'https://api.groq.com/openai/v1/chat/completions','huggingface':'https://router.huggingface.co/v1/chat/completions','openrouter':'https://openrouter.ai/api/v1/chat/completions'}
                if cfg['provider'] not in endpoints:raise ModelError('Unsupported chat provider')
                if cfg['provider']=='openrouter' and cfg['model']!='nvidia/nemotron-3.5-super-vl:free':
                    raise ModelError('This staged fallback is restricted to nvidia/nemotron-3.5-super-vl:free; select a separate reviewed revision for another model.')
                url=endpoints[cfg['provider']]
                headers={'Authorization':'Bearer '+cfg['key'],'Content-Type':'application/json'}
                body={'model':cfg['model'],'messages':[{'role':'system','content':system},{'role':'user','content':prompt}],
                      'temperature':self.temperature,'max_tokens':self.max_output}
                if cfg['provider']=='groq':
                    if self.json_mode:body['response_format']={'type':'json_object'}
                    body['max_completion_tokens']=body.pop('max_tokens')
                    if cfg['model'] in ('openai/gpt-oss-20b','openai/gpt-oss-120b'):
                        body.update(reasoning_effort='low',include_reasoning=False)
                    if strict:
                        body['response_format']={'type':'json_schema','json_schema':{'name':'legal_'+purpose,'strict':True,'schema':groq_serving_schema(schema)}}
                        if forced_wire:
                            body.pop('response_format',None)
                            body['tools']=[{'type':'function','function':{'name':'submit_agent_step','description':'Submit one structured agent step to the local supervisor; application actions are data.','strict':True,'parameters':groq_serving_schema(schema)}}]
                            body['tool_choice']={'type':'function','function':{'name':'submit_agent_step'}};body['parallel_tool_calls']=False
                    elif self.envelope_mode and purpose=='agent_step':
                        # Force a single transport function. Its descriptors are executed only by our local supervisor.
                        body.pop('response_format',None)
                        body['tools']=[{'type':'function','function':{'name':'submit_agent_step','description':'Submit ONE agent step using the direct plan, decision, actions and final fields. Local action names are descriptors; do not invoke other functions.','parameters':{'type':'object','properties':{'plan':{'type':'array','items':{'type':'object'}},'decision':{'type':'string'},'actions':{'type':'array','items':{'type':'object'}},'final':{'description':'Final result object, or null when action descriptors are present.','anyOf':[{'type':'object'},{'type':'null'}]}}}}}]
                        body['tool_choice']={'type':'function','function':{'name':'submit_agent_step'}}
                if cfg['provider']=='openrouter':
                    body['provider']={'require_parameters':True,'allow_fallbacks':False,'max_price':{'prompt':0,'completion':0,'request':0}}
                    endpoint=os.getenv('OPENROUTER_PROVIDER','nvidia').strip() or 'nvidia'
                    if endpoint!='nvidia':raise ModelError('This revision requires the verified Nvidia endpoint.')
                    body['provider']['only']=['nvidia']
                    body['reasoning']={'enabled':False,'exclude':True}
                    if strict:body['response_format']={'type':'json_schema','json_schema':{'name':'legal_'+purpose,'strict':True,'schema':schema}}
                    elif self.json_mode:body['response_format']={'type':'json_object'}
            headers.update({'Accept':'application/json','User-Agent':'VAIDH-Legal-Workspace/0.1'})
            request=urllib.request.Request(url, data=json.dumps(body).encode(),headers=headers,method='POST')
            reservation,waited=pacer.reserve(int((len(system)+len(prompt))/3.5)+900);meta['rate_pacing_seconds']=waited
            with urllib.request.urlopen(request,timeout=cfg['timeout']) as response: result=json.load(response)
            if cfg['provider']=='google':
                text=''.join(p.get('text','') for p in result['candidates'][0]['content']['parts'] if not p.get('thought')); usage=result.get('usageMetadata',{})
                it=usage.get('promptTokenCount'); ot=usage.get('candidatesTokenCount'); thought_tokens=usage.get('thoughtsTokenCount',0)
                if ot is not None:ot+=thought_tokens
                meta['reasoning_tokens']=thought_tokens
                meta['finish_reason']='length' if result['candidates'][0].get('finishReason')=='MAX_TOKENS' else result['candidates'][0].get('finishReason')
            else:
                msg=result['choices'][0]['message'];text=msg.get('content') or '';usage=result.get('usage',{})
                if forced_wire:
                    calls=msg.get('tool_calls') or []
                    if len(calls)!=1 or calls[0].get('type')!='function' or calls[0].get('function',{}).get('name')!='submit_agent_step':
                        transport_error='Expected exactly one submit_agent_step transport result';text=json.dumps({'invalid_transport':calls},ensure_ascii=False)
                    else:text=calls[0]['function'].get('arguments','')
                elif self.envelope_mode and purpose=='agent_step' and msg.get('tool_calls'):
                    fn=msg['tool_calls'][0].get('function',{}); envelope=json.loads(fn.get('arguments','{}')) if fn.get('name')=='submit_agent_step' else {};text=json.dumps(envelope,ensure_ascii=False)
                it=usage.get('prompt_tokens'); ot=usage.get('completion_tokens')
            if cfg['provider']=='openrouter':
                meta['routed_provider']=result.get('provider');meta['returned_model']=result.get('model');meta['routing_policy']='free-only, required parameters, no endpoint fallback'
            if cfg['provider']!='google':meta['finish_reason']=result['choices'][0].get('finish_reason')
            meta.update(output=text, input_tokens=it if it is not None else (len(system)+len(prompt))//4,
                        output_tokens=ot if ot is not None else len(text)//4, token_estimated=it is None or ot is None,
                        elapsed_seconds=round(time.monotonic()-started,3),status='ok')
            pacer.finish(reservation,meta['input_tokens']+meta['output_tokens']);reservation=None
            meta['provider_json_mode']=self.json_mode;meta['transport_envelope']=self.envelope_mode or forced_wire;meta['strict_schema']=strict;self.log('model_call', **meta)
            if meta.get('finish_reason')=='length':raise ModelError('Output token budget exhausted before a complete response; preserve as unscored format failure',repairable=True)
            if transport_error:raise ModelError(transport_error,repairable=True)
            step=parse_strict_json(text) if strict else parse_json(text)
            if purpose=='research_synthesis' and strict:
                from .native_schema import decode_final,decode_anchored_final,NativeWireError
                observed=payload.get('observed_evidence',{})
                try:return decode_anchored_final(step,observed['quote_anchors'],read_only) if 'quote_anchors' in observed else decode_final(step,read_only)
                except NativeWireError as exc:raise ModelError(str(exc),repairable=True) from exc
            if purpose=='agent_step':
                decoded=decode_agent_step(step,strict=strict,available=payload.get('available_tools') if isinstance(payload,dict) else None,read_only=read_only)
                if payload.get('required_research_step') and not decoded.get('actions'):raise ModelError('Required research stage needs an observed tool action',repairable=True)
                if payload.get('required_research_step')=='resource_review':
                    for action in decoded['actions']:
                        if action['args'].get('document_id') not in payload['required_research_documents'] or action['args'].get('unit') not in payload['required_resource_units']:raise ModelError('Resource step must use the supplied public judgment IDs and unit names',repairable=True)
                return decoded
            return step
        except (urllib.error.URLError, TimeoutError, KeyError, IndexError, OSError,ValueError) as exc:
            # A generated-but-rejected 400 can have consumed provider tokens. Keep its reservation conservatively.
            if not (isinstance(exc,urllib.error.HTTPError) and exc.code==400):pacer.finish(reservation)
            reservation=None
            # Keep only a bounded, secret-redacted provider error, never raw request headers.
            reason=f"HTTP {exc.code}" if isinstance(exc, urllib.error.HTTPError) else type(exc).__name__
            detail=safe_error_detail(exc,cfg['key'])
            transient=isinstance(exc,(TimeoutError,ConnectionError,urllib.error.URLError)) and not isinstance(exc,urllib.error.HTTPError)
            meta.update(transport_retryable=transient,status='error',error=reason,error_detail=detail,elapsed_seconds=round(time.monotonic()-started,3),input_tokens=None,output_tokens=None)
            self.log('model_call', **meta)
            status=exc.code if isinstance(exc,urllib.error.HTTPError) else None
            retry_after=None
            if isinstance(exc,urllib.error.HTTPError):
                try:retry_after=float(exc.headers.get('Retry-After',''))
                except (ValueError,TypeError,AttributeError):pass
            if status==429 and retry_after is None:
                m=re.search(r'(?:try again in|retry after)\s*((?:[\d.]+\s*(?:ms|seconds?|minutes?|hours?|days?|[smhd])\s*)+)',detail,re.I)
                if m:
                    units={'ms':.001,'s':1,'second':1,'seconds':1,'m':60,'minute':60,'minutes':60,'h':3600,'hour':3600,'hours':3600,'d':86400,'day':86400,'days':86400}
                    retry_after=sum(float(n)*units[u.lower()] for n,u in re.findall(r'([\d.]+)\s*(ms|seconds?|minutes?|hours?|days?|[smhd])',m.group(1),re.I))+.3
            if status==429 and ('tokens per minute' in detail.lower() or '(tpm)' in detail.lower()):
                m=re.search(r'Used\s+([\d,]+)',detail,re.I)
                if m:pacer.reconcile(int(m.group(1).replace(',','')))
            repairable=isinstance(exc,ValueError) or (status==400 and any(x in detail.lower() for x in ('json_validate_failed','failed to validate json','tool_use_failed','tool choice is none','json_schema','schema')))
            if 'too many states' in detail.lower() or 'schema complexity' in detail.lower():repairable=False
            raise ModelError(f'Model request failed ({reason}): {detail}',status,retry_after,repairable,transient=transient) from exc
