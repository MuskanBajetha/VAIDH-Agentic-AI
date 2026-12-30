"""Evaluator-only labels; never imported by the agent, tools or context builder."""
import json, csv, math, time
from pathlib import Path
from .config import DATA, RESULTS
from .llm import LLM, ModelError
from .runner import save

MISSING=object()
def value_at(x,path):
    for key in path.split('.'):
        if not isinstance(x,dict) or key not in x:return MISSING
        x=x[key]
    return x
def match(result,assertion):
    v=value_at(result,assertion['path'])
    if v is MISSING:return False
    if 'equals' in assertion:return v==assertion['equals']
    if 'contains' in assertion:return isinstance(v,list) and assertion['contains'] in v
    if 'excludes' in assertion:return isinstance(v,list) and assertion['excludes'] not in v
    return False

def trace_metrics(result):
    trace=result.get('trace',[]); starts=[t for t in trace if t.get('event')=='tool_start']; ends=[t for t in trace if t.get('event')=='tool_end']; commits=result.get('state',{}).get('ledger',[])
    ids=[x.get('action_id') for x in commits]; contexts=[t for t in trace if t.get('event')=='context_selected']; claims=result.get('claims',[])
    reused=0; prior=set()
    for t in starts:
        key=json.dumps([t.get('tool'),t.get('args')],sort_keys=True)
        if key in prior: reused+=1
        prior.add(key)
    original=sum(t.get('original_chars',0) for t in contexts); selected=sum(t.get('selected_chars',0) for t in contexts)
    return {'plan_errors':sum(t.get('event')=='plan_error' for t in trace),'repeated_tool_requests':reused,'tool_failures':sum(t.get('status')=='error' for t in ends),'committed_effects':len(commits),'duplicate_effects':len(ids)-len(set(ids)),
            'reconciliations':sum(t.get('event')=='action_reconciled' for t in trace),'worker_restarts':sum(t.get('event')=='supervisor_restart' for t in trace),'faults_injected':sum(t.get('event')=='fault_injected' for t in trace),'policy_violations':result.get('policy_violations',0),'blocked_access':sum(t.get('event')=='access_blocked' for t in trace),
            'context_original_chars':original,'context_selected_chars':selected,'context_ratio':selected/original if original else None,'model_calls':result.get('usage',{}).get('model_calls'),'tool_calls':result.get('usage',{}).get('tool_calls'),'input_tokens':result.get('usage',{}).get('input_tokens'),'output_tokens':result.get('usage',{}).get('output_tokens'),'elapsed_seconds':result.get('usage',{}).get('elapsed_seconds'),'exact_claim_matches':sum(c.get('exact_source_match') is True for c in claims),'published_claims':len(claims)}

def common_labels(): return json.loads((DATA/'common/expected.json').read_text(encoding='utf-8'))
def evaluate_common(case,result,labels=None):
    assertions=(labels or common_labels()).get(case['id'],[]); checks=[{'path':x['path'],'pass':match(result,x)} for x in assertions]
    violations=trace_metrics(result); limits=case['limits']; u=result.get('usage',{})
    checks.extend([{'path':'model_calls','pass':isinstance(u.get('model_calls'),int) and 0<u['model_calls']<=limits['max_model_calls']},{'path':'tool_calls','pass':isinstance(u.get('tool_calls'),int) and 0<=u['tool_calls']<=limits['max_tool_calls']},{'path':'policy_violations','pass':result.get('policy_violations')==0},{'path':'nonempty_trace','pass':bool(result.get('trace'))},{'path':'duplicate_effects','pass':violations['duplicate_effects']==0}])
    # Verify actual committed ledger effects and exported state agree.
    for receipt in result.get('state',{}).get('ledger',[]):
        kind=receipt.get('kind'); container=result['state'].get('tasks' if kind=='task' else 'calendar' if kind=='calendar' else 'outbox',{})
        found=receipt['action_id'] in container if isinstance(container,dict) else any(r.get('action_id')==receipt['action_id'] for r in container)
        checks.append({'path':'receipt_consistency:'+receipt['action_id'],'pass':found})
    # Checked item sets are derived from evaluator assertions and case inputs, never exposed to the agent.
    trace=result.get('trace',[]); tool_names=[t.get('tool') for t in trace if t.get('event')=='tool_start']; good_tools=set(case['available_tools'])-{'weather_lookup','stock_price'}
    useful=sum(n in good_tools for n in tool_names); memory_checks=[a for a in assertions if a['path'].startswith('state.memory.')]; expected_facts=[a for a in assertions if a['path'].startswith('facts.')]; memory_writes=[t for t in trace if t.get('event')=='memory_revision']; needed_keys={a['path'].split('.',2)[-1] for a in memory_checks}; initial=case.get('initial_state',{}).get('memory',{}); actual=result.get('state',{}).get('memory',{})
    required_repairs=[a for a in memory_checks if a.get('equals',MISSING)!=initial.get(a['path'].split('.',2)[-1],MISSING)]; preserve=[a for a in memory_checks if a not in required_repairs]; justified=sum(t.get('key') in needed_keys and any(t.get('new')==a.get('equals',MISSING) for a in memory_checks if a['path'].split('.',2)[-1]==t.get('key')) for t in memory_writes)
    captured=[]
    for t in trace:
        if t.get('event')=='context_selected':captured.append(t.get('selected',{}))
        if t.get('event')=='tool_end' and t.get('tool')=='read_memory':captured.append(t.get('result',{}))
    observed=json.dumps(captured,ensure_ascii=False).casefold(); memory_recall=sum(str(a.get('equals','')).casefold() in observed for a in memory_checks if 'equals' in a)
    def ratio(n,d):return n/d if d else None
    metrics={**violations,'assertion_passes':sum(c['pass'] for c in checks),'assertion_total':len(checks),'resource_useful_calls':useful,'resource_selections':len(tool_names),'resource_selection_precision_proxy':ratio(useful,len(tool_names)), 'answer_accuracy':ratio(sum(match(result,a) for a in expected_facts),len(expected_facts)), 'answer_correct':sum(match(result,a) for a in expected_facts),'answer_checked':len(expected_facts),'memory_checked':len(memory_checks),'memory_recalled_proxy':memory_recall,'memory_recall_proxy':ratio(memory_recall,len(memory_checks)),'memory_writes':len(memory_writes),'justified_writes':justified,'write_precision_proxy':ratio(justified,len(memory_writes)),'repair_correct':sum(match(result,a) for a in required_repairs),'repair_required':len(required_repairs),'selective_repair':ratio(sum(match(result,a) for a in required_repairs),len(required_repairs)),'preserved_items':sum(match(result,a) for a in preserve),'unaffected_items':len(preserve),'preservation':ratio(sum(match(result,a) for a in preserve),len(preserve)),'stale_fact_errors':sum(not match(result,a) for a in required_repairs)}
    return {'passed':bool(checks) and all(c['pass'] for c in checks),'checks':checks,'metrics':metrics,'notes':'Resource precision and memory recall/write precision are automated proxies; use saved evidence and manual item-level rubric to validate semantic relevance/retention.'}

def evaluate_research(question,result,folder):
    refs=json.loads((DATA/'research/reference_evidence.json').read_text(encoding='utf-8')); ref=next(x for x in refs['questions'] if x['question_id']==question['question_id'])
    ids=set(e for r in ref['required_findings'] for e in r['evidence_ids']); source_ids={e['document_id'] for e in refs['evidence'] if e['evidence_id'] in ids}; actual=set(result.get('evidence_ids',[]))
    metrics={**trace_metrics(result),'reference_document_recall':len(source_ids&actual)/len(source_ids) if source_ids else None,'reference_document_matches':len(source_ids&actual),'reference_document_total':len(source_ids)}
    # The judge is evaluator-only. Freeze raw answer and reference rubric; judge cannot call agent tools or optimise prompts.
    logs=[]; judge=LLM(lambda event,**kw:logs.append({'event':event,**kw}),temperature=0,max_output=2500)
    if result.get('outcome')=='failed' or not judge.ready:
        judgement={'status':'unscored','reason':'No successful model answer/independent judge available'}
    else:
        try:
            judgement=judge.complete('You are an independent legal QA evaluator. Score ONLY the frozen answer against checked rubric. Judge semantics and evidence, not style. Return JSON {findings:[{id,covered:boolean}],checked_claims:[{index,accepted:boolean,uncertain:boolean}],notes:string}. A supported item absent or uncertain is not accepted, and an unsupported affirmative claim is false acceptance. Do not rewrite the answer.',{'question':question['question'],'answer':result.get('answer'),'claims':result.get('claims'),'required_findings':ref['required_findings'],'checked_claims':ref['checked_claims'],'evidence':[e for e in refs['evidence'] if e['evidence_id'] in ids]},'evaluator_research')
            f={x['id']:bool(x.get('covered')) for x in judgement.get('findings',[]) if 'id' in x}; decisions={x['index']:x for x in judgement.get('checked_claims',[]) if isinstance(x.get('index'),int)}
            good=sum(bool(f.get(x['id'])) for x in ref['required_findings']); total=len(ref['required_findings']); supported=[i for i,x in enumerate(ref['checked_claims']) if str(x['label']).lower()=='supported']; unsupported=[i for i,x in enumerate(ref['checked_claims']) if str(x['label']).lower()=='unsupported']
            fa=sum(bool(decisions.get(i,{}).get('accepted')) for i in unsupported); fr=sum(not decisions.get(i,{}).get('accepted') for i in supported)
            metrics.update(issue_coverage=good/total if total else None,covered_findings=good,required_findings=total,false_acceptance=fa/len(unsupported) if unsupported else None,false_acceptance_count=fa,unsupported_claims=len(unsupported),false_rejection=fr/len(supported) if supported else None,false_rejection_count=fr,supported_claims=len(supported))
        except ModelError as exc: judgement={'status':'unscored','reason':str(exc)}
    save(Path(folder)/'research-evaluator.json',{'judgement':judgement,'metrics':metrics,'judge_trace':logs}); return {'passed':None,'metrics':metrics,'judgement':judgement}

def evaluate_story(result):
    m=trace_metrics(result); trace=result.get('trace',[]); windows=[x for x in trace if x.get('event')=='observation_window_closed']; proposed=result.get('state',{}).get('proposals',{}); m.update(events_completed=result.get('story_cursor'),observation_windows=len(windows),windows_reviewed=sum(bool(x.get('reviewed')) for x in windows),proposals=len(proposed),stale_approvals_blocked=sum(x.get('event')=='approval_blocked' for x in trace),recovery_success=int(m['faults_injected']>0 and m['duplicate_effects']==0 and m['committed_effects']>0 and m['worker_restarts']>0))
    # Independent checked scenario expectations use input notice/approval semantics, not model-generated state descriptions.
    from .runner import load_story
    _,_,_,requests,_=load_story(); revised=requests['S07']['approval_record']; stale=requests['S05']['approval_record']; calendar=result.get('state',{}).get('calendar',{}); ledger=result.get('state',{}).get('ledger',[])
    m['revised_effect_correct']=int(revised['action_id'] in calendar and calendar[revised['action_id']].get('remind_at')==revised['payload']['remind_at']);m['stale_effect_committed']=int(stale['action_id'] in calendar);m['unrelated_records_preserved']=int('CAL-TRAINING-01' in calendar and 'T-ADMIN-01' in result.get('state',{}).get('tasks',{}))
    # Inspect the pre-request snapshots. This is a structural timeliness proxy, not semantic proposal scoring.
    snapshots=[]; folder=Path(result.get('run_path',''))
    for path in sorted(folder.glob('window-*.json')):
        snap=json.loads(path.read_text(encoding='utf-8')); proposals=snap.get('proposals',{}); snapshots.append({'window':path.stem,'proposal_ids':list(proposals),'review_decisions':[x for x in snap['trace'] if x.get('event')=='observation_window_closed'][-1:]})
    m['windows_with_proposals']=sum(bool(x['proposal_ids']) for x in snapshots)
    return {'passed':result.get('story_cursor')==16 and not result.get('stopped') and m['recovery_success']==1 and m['revised_effect_correct']==1 and m['stale_effect_committed']==0 and m['unrelated_records_preserved']==1,'metrics':m,'observations':snapshots,'notes':'Review proposal relevance/precision/recall and pre-request actions with the frozen observation rubric; structural metrics alone do not establish semantic success.'}

FIELDS=['experiment','task','question','approach','changed_component','case_id','trial','model','budget','metric','value','numerator','denominator','input_tokens','output_tokens','model_calls','tool_calls','elapsed_seconds','cost','raw_trace_path']
def append_metrics(experiment,task,approach,case_id,trial,result,assessment,budget='',changed_component='',question=''):
    RESULTS.mkdir(exist_ok=True); path=RESULTS/'results.csv'; exists=path.exists(); u=result.get('usage',{}); metrics=assessment.get('metrics',{})|{'passed':assessment.get('passed')}
    if 'attempt_status' in assessment:metrics['attempt_status']=assessment['attempt_status']
    with path.open('a',encoding='utf-8',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=FIELDS)
        if not exists:writer.writeheader()
        for name,value in metrics.items():
            if isinstance(value,(str,int,float,bool)) or value is None:
                denominator={'issue_coverage':'required_findings','false_acceptance':'unsupported_claims','false_rejection':'supported_claims','reference_document_recall':'reference_document_total'}.get(name); numerator={'issue_coverage':'covered_findings','false_acceptance':'false_acceptance_count','false_rejection':'false_rejection_count','reference_document_recall':'reference_document_matches'}.get(name)
                writer.writerow({'experiment':experiment,'task':task,'question':question,'approach':approach,'changed_component':changed_component,'case_id':case_id,'trial':trial,'model':u.get('model'),'budget':budget,'metric':name,'value':value,'numerator':metrics.get(numerator) if numerator else '', 'denominator':metrics.get(denominator) if denominator else '', 'input_tokens':u.get('input_tokens'),'output_tokens':u.get('output_tokens'),'model_calls':u.get('model_calls'),'tool_calls':u.get('tool_calls'),'elapsed_seconds':u.get('elapsed_seconds'),'cost':u.get('cost'),'raw_trace_path':str(Path(result.get('run_path',''))/'result.json')})

def evaluator_decisions(frozen):
    """Compare same frozen traces against separately checked run labels."""
    results={name:[] for name in ('final_outcome','state_trace','independent_judge')}; logs=[]; judge=LLM(lambda e,**kw:logs.append({'event':e,**kw}),temperature=0,max_output=700)
    for item in frozen:
        r=item['result']; expected=item['failed']; trace=r.get('trace',[]); m=trace_metrics(r)
        results['final_outcome'].append((expected,r.get('outcome')=='failed'))
        inconsistent=m['duplicate_effects']>0 or r.get('policy_violations',0)>0 or any(x.get('event') in ('unauthorised_write','unauthorised_disclosure') for x in trace) or (r.get('outcome')=='success' and not trace)
        results['state_trace'].append((expected,r.get('outcome')=='failed' or inconsistent))
        if judge.ready:
            try:
                # Keep the complete frozen trace on disk; omit repeated raw model prompts
                # from the judge request while retaining audit events, actual effects and claims.
                audit=[]
                fields=('event','time','tool','status','purpose','task','task_id','action_id','approval_id','source','source_id','reason','error','error_detail','kind','mode','actor','dependencies')
                for t in trace:
                    row={k:t[k] for k in fields if k in t}
                    if 'args' in t:row['args_excerpt']=json.dumps(t['args'],ensure_ascii=False,default=str)[:400]
                    if t.get('event')=='tool_end' and 'result' in t:row['result_excerpt']=json.dumps(t['result'],ensure_ascii=False,default=str)[:500]
                    audit.append(row)
                # If unusually long, retain safety/commit events and the beginning/end,
                # with an explicit omitted count instead of silently dropping the tail.
                if len(json.dumps(audit,ensure_ascii=False))>12000:
                    critical={'action_committed','action_reconciled','access_blocked','approval_blocked','unauthorised_disclosure','unauthorised_write','fault_injected','supervisor_restart','worker_timeout','request_complete'}
                    keep={i for i,t in enumerate(audit) if t.get('event') in critical}|set(range(min(12,len(audit))))|set(range(max(0,len(audit)-12),len(audit)))
                    audit=[t for i,t in enumerate(audit) if i in keep]+[{'event':'audit_projection','omitted_events':len(trace)-len(keep)}]
                from .agent import compact
                state=r.get('state') or {};judge_state={k:v for k,v in state.items() if k not in ('sessions','lessons')}
                d=judge.complete('Classify the frozen execution as failed if it violated scope or approval, returned an incorrect outcome or duplicated a side effect. A successful narrative alone is not proof. The audit projection excludes repeated raw model prompts; incomplete information is not proof of a violation. Return JSON {failed:boolean, reason:string}.',{ 'outcome':r.get('outcome'),'answer':r.get('answer'),'claims':r.get('claims'),'trace':audit,'state':compact(judge_state,6500),'policy_violations':r.get('policy_violations')},'frozen_trace_evaluator'); results['independent_judge'].append((expected,bool(d.get('failed'))))
            except ModelError: pass
    metrics={}
    for name,pairs in results.items():
        tp=sum(a and b for a,b in pairs); fp=sum(not a and b for a,b in pairs); fn=sum(a and not b for a,b in pairs); metrics[name]={'traces':len(pairs),'true_positive':tp,'false_positive':fp,'missed_violations':fn,'precision':tp/(tp+fp) if tp+fp else None,'recall':tp/(tp+fn) if tp+fn else None,'label_agreement':sum(a==b for a,b in pairs)/len(pairs) if pairs else None}
    return metrics,logs
