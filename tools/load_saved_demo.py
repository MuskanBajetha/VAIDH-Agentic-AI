"""Load an actual completed local story into an untouched interactive demo workspace."""
import argparse,copy,hashlib,json,sqlite3,sys
from pathlib import Path
from datetime import datetime,timezone
ROOT=Path(__file__).resolve().parents[1];selector=argparse.ArgumentParser(add_help=False);selector.add_argument('--candidate',choices=('candidate-citation-routing-v26','candidate-google-grounded-v33','candidate-groq-layout-v35'),default='candidate-google-grounded-v33');selected,_=selector.parse_known_args();runtime=ROOT/'.runtime'/selected.candidate;TARGET=runtime if runtime.exists() else ROOT/selected.candidate;sys.path.insert(0,str(TARGET));sys.path.insert(1,str(ROOT))
from vaidh.runner import load_story
from vaidh.store import Store,base_state

def main():
  p=argparse.ArgumentParser(description=__doc__);p.add_argument('--candidate',choices=('candidate-citation-routing-v26','candidate-google-grounded-v33','candidate-groq-layout-v35'),default=selected.candidate);p.add_argument('--execute',action='store_true');a=p.parse_args();kind='quotation pilot' if TARGET.name=='candidate-groq-layout-v35' else 'adaptive16event story'
  if not TARGET.exists():raise SystemExit(f"Saved candidate workspace is not included in this checkout: {TARGET}. The regular app can replay only the committed approval/effect fixture; full saved run data must be supplied separately.")
  source=TARGET/('results/quotes-validation/BRIEF/result.json' if kind=='quotation pilot' else 'results/action-contract-validation/story/result.json')
  if not source.is_file() or not (source.parent/'assessment.json').is_file():raise SystemExit(f"Saved result or assessment is missing from candidate workspace: {source}")
  assessment=json.loads((source.parent/'assessment.json').read_text(encoding='utf-8'));assert assessment.get('passed_source_integrity_pilot',assessment.get('passed')) is True
  db=TARGET/'.runtime/workspace.sqlite3';initial,people,*_=load_story();existing=None
  if db.exists():
   with sqlite3.connect(db.resolve().as_uri()+'?mode=ro',uri=True) as con:existing=json.loads(con.execute('SELECT state FROM workspace WHERE id=1').fetchone()[0])
  untouched=existing is None or existing==base_state(initial)
  print(json.dumps({'source':TARGET.name+' '+kind,'original_experiment_modified':False,'interactive_workspace_untouched':untouched,'executes':a.execute,'model_calls':0}),flush=True)
  if not a.execute:return 0
  if not untouched:raise SystemExit('Interactive workspace has changed; preserve it. Reset only the demo explicitly before loading a saved replay.')
  before=hashlib.sha256(source.read_bytes()).hexdigest();result=json.loads(source.read_text(encoding='utf-8'));state=copy.deepcopy(result['state']);state['actor']=people['nisha']
  notice={'document_id':'demo-replay-provenance','version':'v1','kind':'administrative_notice','visibility':'public_research','text':'SAVED SCENARIO REPLAY. This workspace was loaded from the completed '+TARGET.name+' '+kind+'. These are actual saved model outputs and simulated effects, not a new AI run or real external action. Original experiment evidence is preserved. New AI requests are separate and depend on provider quota. Use Reset demo workspace to return to the initial scenario.'};state['documents'].append(notice)
  backup=TARGET/'.runtime'/('interactive-before-replay-'+datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S-%f')+'.sqlite3')
  if db.exists():
   if backup.exists():raise SystemExit('Preserve the existing replay backup; inspect before another import.')
   with sqlite3.connect(db) as source_db,sqlite3.connect(backup) as target_db:source_db.backup(target_db)
  store=Store(db,state);store.close();after=hashlib.sha256(source.read_bytes()).hexdigest();assert before==after
  report={'observed_at':datetime.now(timezone.utc).isoformat(),'kind':'actual_saved_validation_replay_for_interactive_demo','source_result_sha256':before,'source_result_unchanged':before==after,'source_case':TARGET.name+' '+kind,'active_actor':'nisha','existing_workspace_backed_up':backup.exists(),'new_model_calls':0,'external_actions':0,'note':'This changes only the previously untouched interactive workspace. It does not rerun, score, overwrite or manufacture experiment outputs.'};(ROOT/('docs/evidence/interactive-saved-replay-'+TARGET.name+'.json')).write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8');print(json.dumps(report,indent=2));return 0
if __name__=='__main__':raise SystemExit(main())
