"""One command for the complete, resumable, real-provider experiment suite."""
import argparse, csv, json, os, re, sys, time
from pathlib import Path
from vaidh.config import RESULTS,settings
from vaidh.batch import Batch,BatchPaused,batch_lock,fingerprint,read_json,atomic_json
import experiments

ORDER=('common','orchestration','memory','investigation','workflow','prompt','evaluators','ablation','budget')

def export_summary(batch):
    units=batch.state['units'];done=[(k,v) for k,v in units.items() if v.get('status')=='complete']
    selected={str(Path(v['run_path'])/'result.json') for k,v in done if v.get('run_path') and 'passed' in v}
    summary={'status':batch.state['status'],'groups':batch.state['groups'],'completed_units':len(done),'tracked_units':len(units),'completed_evaluated_runs':sum('passed' in v for _,v in done),'passed':sum(v.get('passed') is True for _,v in done),'failed':sum(v.get('passed') is False for _,v in done),'identity':batch.state['identity'],'run_paths':sorted(selected)}
    atomic_json(batch.root/'summary.json',summary)
    source=RESULTS/'results.csv'
    if source.exists():
        target=batch.root/'batch-results.csv';tmp=target.with_suffix('.tmp');seen=set()
        with source.open(encoding='utf-8',newline='') as src,tmp.open('w',encoding='utf-8',newline='') as out:
            reader=csv.DictReader(src);writer=csv.DictWriter(out,fieldnames=reader.fieldnames);writer.writeheader()
            for row in reader:
                ident=(row.get('raw_trace_path'),row.get('metric'))
                if row.get('raw_trace_path') in selected and ident not in seen:writer.writerow(row);seen.add(ident)
        os.replace(tmp,target)
    return summary

def status(root):
    path=root/'manifest.json'
    if not path.exists():print('No checkpoint exists for this batch yet.');return
    state=read_json(path);complete=sum(v['status']=='complete' for v in state['units'].values());print(f'Batch: {root.name} | {state["status"]} | {complete}/{len(state["units"])} discovered units completed')
    for group in ORDER:print(f'  {group}: {state["groups"].get(group,"pending")}')
    for key,record in state['units'].items():
        if record.get('retry_at',0)>time.time():print(f'  Waiting: {key} until {time.strftime("%Y-%m-%d %H:%M:%S",time.localtime(record["retry_at"]))}')

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--name',default='final-evaluation-v1',help='Batch identity; the same name resumes its checkpoints.');p.add_argument('--no-wait',action='store_true',help='Save and exit instead of waiting for quota/backoff.');p.add_argument('--status',action='store_true',help='Show progress without making API calls.');p.add_argument('--plan',action='store_true',help='Show groups without making API calls.');a=p.parse_args()
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]{0,60}',a.name):p.error('Invalid batch name; use letters, numbers, hyphens or underscores.')
    root=RESULTS/'batches'/a.name
    if a.plan:
        print('Full matched evaluation (real LLM; no reuse of earlier development trials):');print(' -> '.join(ORDER));print('36 common runs, all task-specific comparisons, prompt selection/frozen cases, independent evaluator comparisons, ablations and budgets.');print('Checkpoint: '+str(root/'manifest.json'));return 0
    if a.status:status(root);return 0
    cfg=settings()
    if not cfg['key']:print('No selected provider API key configured in .env.');return 2
    identity={'provider':cfg['provider'],'model':cfg['model'],'fingerprint':fingerprint(),'groq_tpm_limit':os.getenv('GROQ_TPM_LIMIT','8000'),'local_embeddings':os.getenv('ENABLE_LOCAL_EMBEDDINGS','0'),'llm_timeout':cfg['timeout']}
    if cfg['provider']=='openrouter':identity['routing_provider']=os.getenv('OPENROUTER_PROVIDER','')
    try:
        with batch_lock(RESULTS/'batches'/'active.lock'):
            batch=Batch(root,identity,wait=not a.no_wait);experiments.BATCH=batch;batch.state['status']='running';batch.save()
            print(f'Batch {a.name}: {cfg["provider"]}/{cfg["model"]}',flush=True);print('Checkpoint: '+str(batch.path),flush=True)
            try:
                for group in ORDER:batch.group(group,experiments.GROUPS[group])
                batch.state['status']='complete';batch.save();summary=export_summary(batch);print('\nBATCH COMPLETE. Evaluation results (not all necessarily passes): '+str(batch.root/'summary.json'));print(f'{summary["completed_evaluated_runs"]} completed evaluated runs; {summary["passed"]} pass, {summary["failed"]} fail. Research may use separate semantic metrics.');return 0
            except (KeyboardInterrupt,BatchPaused,SystemExit) as e:
                batch.state['status']='paused';batch.save();export_summary(batch);print('\nBatch paused. Checkpoint saved. Run the same command to resume.',flush=True);print(str(e) if not isinstance(e,KeyboardInterrupt) else 'Interrupted by user.',flush=True);return 130 if isinstance(e,KeyboardInterrupt) else 2
            except Exception:
                batch.state['status']='paused';batch.save();export_summary(batch);raise
    except BatchPaused as e:print(str(e),flush=True);return 2

if __name__=='__main__':sys.exit(main())
