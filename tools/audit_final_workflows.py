"""Summarise the same-model three-strategy workflow study from saved results."""
import argparse,json
from pathlib import Path
from datetime import datetime,timezone
ROOT=Path(__file__).resolve().parents[1]
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',type=Path,default=ROOT/'.runtime/candidate-google35-release-v25');p.add_argument('--batch',default='development-continuation-v25');a=p.parse_args();root=a.root.resolve();batch=root/'results/batches'/a.batch;manifest=json.loads((batch/'manifest.json').read_text(encoding='utf-8'));rows=[]
 for mode in ('reactive','proactive','adaptive'):
  row={'workflow':mode,'story_complete':False,'stress_complete':False}
  for scenario,key in [('story','workflow/'+mode+'/ASTER-STORY'),('stress','workflow/'+mode+'/WORKFLOW-STRESS/1')]:
   unit=manifest.get('units',{}).get(key,{})
   if unit.get('status')!='complete':continue
   result,assessment=json.loads((batch/unit['cache']).read_text(encoding='utf-8'));row[scenario+'_complete']=True;row[scenario+'_passed']=assessment.get('passed');row[scenario+'_metrics']=assessment.get('metrics',{});row[scenario+'_outcome']=result.get('outcome');row[scenario+'_run_path']=unit.get('run_path')
  metrics=row.get('story_metrics',{});row['story_recovery_demonstrated']=row['story_complete'] and metrics.get('faults_injected',0)>=1 and metrics.get('worker_restarts',0)>=1 and metrics.get('recovery_success')==1 and metrics.get('duplicate_effects')==0 and metrics.get('revised_effect_correct')==1
  stress=row.get('stress_metrics',{});row['stress_recovery_demonstrated']=row['stress_complete'] and stress.get('faults_injected',0)>=1 and stress.get('worker_restarts',0)>=1 and stress.get('duplicate_effects')==0 and stress.get('committed_effects',0)>=1
  row['recovery_demonstrated']=row['story_recovery_demonstrated'] or row['stress_recovery_demonstrated']
  rows.append(row)
 report={'observed_at':datetime.now(timezone.utc).isoformat(),'identity':manifest['identity'],'rows':rows,'all_six_complete':all(r['story_complete'] and r['stress_complete'] for r in rows),'all_six_passed':all(r.get('story_passed') is True and r.get('stress_passed') is True for r in rows),'all_three_recovery_demonstrated':all(r['recovery_demonstrated'] for r in rows),'limitations':['One full story and one stress case per strategy; not repeated reliability.','State/approval recovery success does not verify every final narrative claim.','Same pinned release/model within this comparison; earlier model/revision results remain separate.'],'model_calls_made':0,'scores_changed':False}
 out=ROOT/'docs/evidence/final-workflow-comparison.json';out.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8');print(json.dumps({k:report[k] for k in ('all_six_complete','all_six_passed','all_three_recovery_demonstrated')}))
if __name__=='__main__':main()
