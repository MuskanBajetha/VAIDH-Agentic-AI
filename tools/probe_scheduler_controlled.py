"""Controlled scheduler demonstration, not a live-model performance experiment."""
import json,sys,time,tempfile
from pathlib import Path
from datetime import datetime,timezone
ROOT=Path(__file__).resolve().parents[1];TARGET=ROOT/'.runtime/candidate-google35-release-v25';sys.path.insert(0,str(TARGET))
from vaidh.agent import Agent
from vaidh.store import Store
from vaidh.batch import fingerprint

def run(mode):
 actor={'org':'SchedulerOrg','matter':'SchedulerMatter','allowed_matters':['SchedulerMatter'],'allowed_visibility':['matter_shared']}
 docs=[{'id':name,'version':'v1','org':actor['org'],'matter':actor['matter'],'visibility':'matter_shared','text':text} for name,text in [('alpha-source','A fictional source for the first independent read.'),('beta-source','A fictional source for the second independent read.'),('verification-source','A fictional source for the dependent verification read.')]]
 actions=[{'task_id':name,'tool':'read_document','args':{'document_id':sid,'version':'v1'}} for name,sid in [('alpha','alpha-source'),('beta','beta-source'),('verify','verification-source')]]
 plan=[{'task_id':a['task_id'],'objective':'Read the permitted source.','depends_on':['alpha','beta'] if a['task_id']=='verify' else []} for a in actions]
 with tempfile.TemporaryDirectory(dir=ROOT/'tmp',prefix='scheduler-') as folder:
  store=Store(Path(folder)/'state.sqlite3',{'actor':actor,'documents':docs});agent=Agent(store,actor,orchestration=mode,available=['read_document'],max_calls=6,max_tools=4);original=agent.tools._execute
  def delayed(name,args):
   if name=='read_document':time.sleep(.08)
   return original(name,args)
  agent.tools._execute=delayed
  def scripted(system,payload,purpose):
   store.log('scripted_planner_step',purpose=purpose)
   pending=[a for a in actions if a['task_id'] not in payload['completed_tasks']]
   return {'plan':plan,'decision':'Controlled explicit dependency plan.','actions':pending} if pending else {'plan':plan,'actions':[],'final':{'outcome':'success','answer':'Controlled scheduler demonstration finished.','facts':{},'evidence_ids':[],'rejected_evidence_ids':[],'claims':[]}}
  agent.llm.complete=scripted;started=time.monotonic()
  try:result=agent.run('Read two independent sources, then the dependent verification source.');trace=store.get()['trace']
  finally:store.close()
  intervals={}
  for t in trace:
   if t.get('event') in ('tool_start','tool_end'):
    intervals.setdefault(t.get('task'),{})[t['event']]=datetime.fromisoformat(t['time']).timestamp()
  overlap=max(0,min(intervals['alpha']['tool_end'],intervals['beta']['tool_end'])-max(intervals['alpha']['tool_start'],intervals['beta']['tool_start']))
  dependency=intervals['verify']['tool_start']>=max(intervals['alpha']['tool_end'],intervals['beta']['tool_end'])
  return {'mode':mode,'outcome':result['outcome'],'wall_seconds':round(time.monotonic()-started,4),'independent_read_overlap_seconds':round(overlap,4),'dependent_read_after_prerequisites':dependency,'actual_model_calls':sum(t.get('event')=='model_call' for t in trace),'intervals':intervals,'trace':trace}

def main():
 (ROOT/'tmp').mkdir(exist_ok=True);rows=[run(m) for m in ('sequential','adaptive')]
 assert rows[0]['independent_read_overlap_seconds']==0 and rows[1]['independent_read_overlap_seconds']>0 and all(r['dependent_read_after_prerequisites'] and r['outcome']=='success' and r['actual_model_calls']==0 for r in rows)
 report={'observed_at':datetime.now(timezone.utc).isoformat(),'engine_fingerprint':fingerprint(),'kind':'controlled_deterministic_scheduler_demonstration','artificial_delay_seconds_per_read':.08,'rows':rows,'limitations':['Plan is scripted; no model planning, answer quality or live-model speedup is measured.','The only injected latency is an80millisecond delay inside each permitted read; actual local source reads and dependency scheduling execute.','Earlier real-model orchestration comparisons showed no observed overlap and remain unchanged.'],'model_calls_made':0}
 (ROOT/'docs/evidence/scheduler-controlled-probe.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8');print(json.dumps({'passed':True,'model_calls':0,'rows':[{k:v for k,v in r.items() if k not in ('trace','intervals')} for r in rows]},indent=2))
if __name__=='__main__':main()
