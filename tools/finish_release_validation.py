"""Run remaining release checks sequentially; completed agent results are preserved."""
import json,subprocess,sys
from pathlib import Path
from datetime import datetime,timezone
ROOT=Path(__file__).resolve().parents[1]
JOBS=[('research_R02',['tools/validate_research_stages.py','--candidate','candidate-resource-contract-v22','--question','R02','--attempt','2','--execute']),('adaptive_story',['tools/validate_action_contract.py','--candidate','candidate-resource-contract-v22','--mode','story','--execute']),('lesson_transfer',['tools/google_transfer.py','--candidate','candidate-resource-contract-v22','--execute']),('reference_stances',['tools/review_frozen_references.py','--execute'])]
def main():
 state={'candidate':'candidate-resource-contract-v22','status':'running','jobs':{'research_R02':{'exit_code':2,'preserved_attempts':2,'reason':'provider_timeout'}}}
 target=ROOT/'.runtime/release-validation-state.json'
 for name,args in JOBS[1:]:
  state['current']=name;state['observed_at']=datetime.now(timezone.utc).isoformat();target.write_text(json.dumps(state,indent=2),encoding='utf-8');print('START '+name,flush=True)
  rc=subprocess.run([sys.executable,'-X','utf8',*args],cwd=ROOT).returncode
  state['jobs'][name]={'exit_code':rc};print('END '+name+' exit='+str(rc),flush=True)
  if rc:
   state['status']='stopped_for_inspection';target.write_text(json.dumps(state,indent=2),encoding='utf-8');return rc
 state['status']='complete';state['current']=None;target.write_text(json.dumps(state,indent=2),encoding='utf-8');return 0
if __name__=='__main__':raise SystemExit(main())
