"""Run the remaining fixed Google studies with bounded transient retries and checkpoints."""
import argparse,json,subprocess,sys,time
from datetime import datetime,timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
CANDIDATE='candidate-continuous-quotes-v21'
GROUPS=('smoke','common')
MANIFEST=ROOT/'.runtime'/CANDIDATE/'results/batches/development-continuation-v21/manifest.json'
STATUS=ROOT/'.runtime/final-regression-controller-state.json'

def save(state):
 state['observed_at']=datetime.now(timezone.utc).isoformat();temp=STATUS.with_suffix('.tmp');temp.write_text(json.dumps(state,indent=2),encoding='utf-8');temp.replace(STATUS)
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--execute',action='store_true');a=p.parse_args()
 state={'candidate':CANDIDATE,'groups':list(GROUPS),'executes':a.execute,'status':'plan','completed_groups':[],'new_results_are_development':True,'credentials_written':False};print(json.dumps(state),flush=True)
 if not a.execute:return 0
 from tools.openrouter_run import local_values
 if not local_values().get('GOOGLE_API_KEY'):raise SystemExit('Missing locally configured Google key.')
 state['status']='running';save(state)
 for group in GROUPS:
  state.update(current_group=group,group_attempt=0);save(state)
  for attempt in range(3):
   state['group_attempt']=attempt+1;save(state);print('Controller '+group+' attempt '+str(attempt+1),flush=True)
   code=subprocess.run([sys.executable,'-X','utf8',str(ROOT/'tools/google_study.py'),'--candidate',CANDIDATE,'--group',group,'--execute'],cwd=ROOT).returncode
   manifest=json.loads(MANIFEST.read_text(encoding='utf-8')) if MANIFEST.exists() else {};units=manifest.get('units',{})
   if code==0:
    if group=='smoke' and not any(u.get('passed') is True for k,u in units.items() if k.startswith('connectivity-smoke/')):
     state.update(status='stopped_failed_smoke',return_code=code);save(state);return 2
    state['completed_groups'].append(group);state['return_code']=0;save(state);break
   blocked=[(x.get('finished_at',0),x) for u in units.values() for x in u.get('attempts',[]) if x.get('status')=='infrastructure_blocked']
   latest=max(blocked,key=lambda x:x[0])[1] if blocked else {};kind=latest.get('kind')
   state.update(last_block_kind=kind,last_detail=latest.get('detail'),return_code=code);save(state)
   if kind in ('daily_quota','configuration','permission','authentication') or not kind:
    state['status']='paused_provider_or_setup';save(state);return 2
   if kind!='transient':
    print('Preserved '+group+' blocker; moving to other independent groups.',flush=True);break
   if attempt==2:print('Bounded transient retries exhausted for '+group+'; moving to other independent groups.',flush=True);break
   retry=max((u.get('retry_at',0) for u in units.values() if u.get('status')=='pending'),default=0)
   remaining=max(30,retry-time.time());print('Waiting '+str(round(remaining))+' seconds for provider retry.',flush=True)
   while remaining>0:delay=min(30,remaining);time.sleep(delay);remaining-=delay
 state['status']='all_groups_complete' if len(state['completed_groups'])==len(GROUPS) else 'attempted_with_pending_groups';save(state);print(json.dumps(state,indent=2),flush=True);return 0
if __name__=='__main__':
 sys.path.insert(0,str(ROOT));raise SystemExit(main())
