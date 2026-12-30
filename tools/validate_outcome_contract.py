"""Full separately pinned comparison after a generic wire-contract instruction repair."""
import argparse,json,subprocess,sys
from pathlib import Path
from datetime import datetime,timezone
ROOT=Path(__file__).resolve().parents[1];C='candidate-outcome-contract-v27'
JOBS=[('common',['tools/google_study.py','--candidate',C,'--group','common','--execute']),('adaptive_story',['tools/validate_action_contract.py','--candidate',C,'--mode','story','--execute'])]
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--execute',action='store_true');a=p.parse_args();print(json.dumps({'candidate':C,'jobs':[n for n,_ in JOBS],'executes':a.execute}),flush=True)
 if not a.execute:return 0
 path=ROOT/'.runtime/outcome-contract-validation-state.json';state=json.loads(path.read_text(encoding='utf-8')) if path.exists() else {'candidate':C,'jobs':{}}
 for name,args in JOBS:
  if name in state['jobs']:print('Preserved completed job '+name,flush=True);continue
  state.update(status='running',current=name,observed_at=datetime.now(timezone.utc).isoformat());path.write_text(json.dumps(state,indent=2),encoding='utf-8');print('START '+name,flush=True)
  rc=subprocess.run([sys.executable,'-X','utf8',*args],cwd=ROOT).returncode;state['jobs'][name]={'exit_code':rc};path.write_text(json.dumps(state,indent=2),encoding='utf-8');print('END '+name+' exit='+str(rc),flush=True)
  if rc:state.update(status='checkpoint_requires_inspection');path.write_text(json.dumps(state,indent=2),encoding='utf-8');return rc
 state.update(status='checks_finished',current=None,observed_at=datetime.now(timezone.utc).isoformat());path.write_text(json.dumps(state,indent=2),encoding='utf-8');return 0
if __name__=='__main__':raise SystemExit(main())
