"""Typed native JSON wire format; no dynamic JSON encoded inside string fields."""
import math
class NativeWireError(ValueError):pass
def obj(properties):return {'type':'object','properties':properties,'required':list(properties),'additionalProperties':False}
S={'type':'string'};B={'type':'boolean'};I={'type':'integer'};N={'type':'null'};SS={'type':'array','items':S}
def optional(schema):return {'anyOf':[schema,N]}
VALUE={'anyOf':[S,{'type':'number'},B,N,SS]}
ENTRIES={'type':'array','items':obj({'key':S,'value':VALUE})}
ARGUMENTS={
 'search_documents':obj({'query':S}),
 'list_documents':obj({'include_history':optional(B)}),
 'read_document':obj({'document_id':S,'version':optional(S)}),
 'read_memory':obj({'query':optional(S)}),
 'write_memory':obj({'key':S,'value':VALUE,'sources':SS,'delete':optional(B)}),
 'list_tasks':obj({}),
 'prepare_action':obj({'intent_id':S,'payload_entries':ENTRIES,'sources':SS,'action_id':optional(S),'approval_id':optional(S)}),
 'apply_action':obj({'approval_id':S}),
 'search_court':obj({'query':S,'profile':{'type':'string','enum':['plain','metadata']},'top_k':I,'mode':{'type':'string','enum':['auto','lexical','vector']}}),
 'read_court':obj({'document_id':S,'version':{'type':'string','enum':['clean_v1','rag_plain','rag_metadata']},'start':I,'end':I}),
 'get_unit':obj({'unit':S,'document_id':S}),
 'verify_passage':obj({'document_id':S,'version':{'type':'string','enum':['clean_v1','rag_plain','rag_metadata']},'start':I,'end':I,'quote':S}),
 'record_lesson':obj({'lesson':S,'reason':S,'source_execution':S}),
 'save_artifact':obj({'title':S,'content':S,'sources':SS,'artifact_id':optional(S)}),
 'weather_lookup':obj({'query':optional(S)}),
 'stock_price':obj({'query':optional(S)})}
def action_schema(available=None):
    names=sorted(ARGUMENTS if available is None else set(available)&set(ARGUMENTS))
    variants=[obj({'task_id':S,'tool':{'type':'string','enum':[name]},'args':ARGUMENTS[name]}) for name in names]
    return {'anyOf':variants} if variants else None
def final_schema(read_only=False):
    claim=obj({'claim':S,'source_id':S,'source_version':S,'start':I,'end':I,'quote':S,'support':{'type':'string','enum':['supported','unsupported','uncertain']}})
    final=obj({'outcome':{'type':'string','enum':(['success','abstained','failed'] if read_only else ['success','abstained','needs_approval','failed'])},'answer':S,'facts_entries':ENTRIES,'evidence_ids':SS,'rejected_evidence_ids':SS,'claims':{'type':'array','items':claim},'clarification_questions':SS,'next_steps':SS})
    return final

def build_schema(available=None,read_only=False):
    plan=obj({'task_id':S,'objective':S,'depends_on':SS,'tool':S})
    final=final_schema(read_only)
    actions=action_schema(available);final_phase=obj({'final':final})
    phase={'anyOf':[obj({'action':actions,'additional_actions':{'type':'array','items':actions}}),final_phase]} if actions else final_phase
    return obj({'plan':{'type':'array','items':plan},'decision':S,'step':phase})
def finite_number(value):
    if type(value) not in (int,float):return False
    try:return math.isfinite(value)
    except OverflowError:return False
def validate(value,schema,path='root'):
    if 'anyOf' in schema:
        for variant in schema['anyOf']:
            try:validate(value,variant,path);return
            except NativeWireError:pass
        raise NativeWireError('Invalid '+path+' union value')
    kind=schema.get('type')
    valid={'object':isinstance(value,dict),'array':isinstance(value,list),'string':isinstance(value,str),'integer':type(value) is int,'number':finite_number(value),'boolean':type(value) is bool,'null':value is None}.get(kind,False)
    if not valid:raise NativeWireError('Invalid '+path+' type')
    if 'enum' in schema and value not in schema['enum']:raise NativeWireError('Invalid '+path+' enum')
    if kind=='string' and 'maxLength' in schema and len(value)>schema['maxLength']:raise NativeWireError('Oversized '+path+' string')
    if kind=='object':
        if set(value)!=set(schema['properties']):raise NativeWireError('Invalid '+path+' fields')
        for key,field in schema['properties'].items():validate(value[key],field,path+'.'+key)
    elif kind=='array':
        if 'maxItems' in schema and len(value)>schema['maxItems']:raise NativeWireError('Oversized '+path+' array')
        for index,item in enumerate(value):validate(item,schema['items'],path+'['+str(index)+']')
def entries_to_dict(entries):
    result={}
    for entry in entries:
        if entry['key'] in result:raise NativeWireError('Duplicate structured fact or payload key')
        result[entry['key']]=entry['value']
    return result
def decode(value,available=None,read_only=False):
    validate(value,build_schema(available,read_only));phase=value['step'];actions=[]
    if 'action' in phase:
        for action in [phase['action'],*phase['additional_actions']]:
            args=dict(action['args'])
            if action['tool']=='prepare_action':args['payload']=entries_to_dict(args.pop('payload_entries'))
            # Nullable optional fields are omitted so existing tool defaults remain intact.
            for key in list(args):
                if args[key] is None and key!='value':args.pop(key)
            actions.append({'task_id':action['task_id'],'tool':action['tool'],'args':args})
        final=None
    else:
        final=dict(phase['final']);final['facts']=entries_to_dict(final.pop('facts_entries'))
        for claim in final['claims']:
            if claim['start']<0 or claim['end']<claim['start']:raise NativeWireError('Invalid claim span')
    return {'plan':value['plan'],'decision':value['decision'],'actions':actions,'final':final}


def decode_final(value,read_only=True):
    validate(value,final_schema(read_only));result=dict(value);result["facts"]=entries_to_dict(result.pop("facts_entries"))
    for claim in result["claims"]:
        if claim["start"]<0 or claim["end"]<claim["start"]:raise NativeWireError("Invalid claim span")
    return result

def anchored_final_schema(anchors,read_only=True):
    schema=final_schema(read_only)
    choices=[a['quote_anchor'] for a in anchors]
    claim=obj({'claim':{'type':'string','maxLength':450},'quote_anchor':{'type':'string','enum':choices or ['no_evidence']},
               'support':{'type':'string','enum':['supported','unsupported','uncertain']}})
    schema['properties']['claims']={'type':'array','items':claim,'maxItems':8}
    schema['properties']['answer']={'type':'string','maxLength':2400}
    schema['properties']['facts_entries']={'type':'array','items':obj({'key':{'type':'string','maxLength':80},'value':{'anyOf':[{'type':'string','maxLength':300},{'type':'number'},B,N,{'type':'array','items':{'type':'string','maxLength':120},'maxItems':6}]}}),'maxItems':6}
    for name in ('evidence_ids','rejected_evidence_ids'):
        schema['properties'][name]={'type':'array','items':{'type':'string','maxLength':100},'maxItems':12}
    for name in ('clarification_questions','next_steps'):
        schema['properties'][name]={'type':'array','items':{'type':'string','maxLength':300},'maxItems':8 if name=='next_steps' else 4}
    if not choices:schema['properties']['claims']['maxItems']=0
    return schema

def decode_anchored_final(value,anchors,read_only=True):
    validate(value,anchored_final_schema(anchors,read_only))
    index={a['quote_anchor']:a for a in anchors}
    if len(index)!=len(anchors):raise NativeWireError('Duplicate quote anchor identity')
    expanded=dict(value);claims=[]
    for claim in value['claims']:
        anchor=index.get(claim['quote_anchor'])
        if anchor is None:raise NativeWireError('Unobserved quote anchor')
        if type(anchor['start']) is not int or type(anchor['end']) is not int or anchor['start']<0 or anchor['end']<=anchor['start'] or anchor['end']-anchor['start']!=len(anchor['quote']):
            raise NativeWireError('Invalid observed quote anchor span')
        claims.append({'claim':claim['claim'],'support':claim['support'],
                       **{k:anchor[k] for k in ('source_id','source_version','start','end','quote')}})
    expanded['claims']=claims
    return decode_final(expanded,read_only)
