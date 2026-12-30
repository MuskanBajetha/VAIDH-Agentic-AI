"""Run the unchanged supplied CLI checker over genuine saved candidate outputs.

Cached replay validation is NOT a new agent trial or a new model call.
"""
import argparse,hashlib,json,subprocess,sys
from datetime import datetime,timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from tools.evidence_paths import resolve_run

def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--root',type=Path,default=ROOT/'.runtime/candidate-transport-v2');parser.add_argument('--name',default='candidate-transport-v2');args=parser.parse_args();root=args.root.resolve();batch=root/'results/batches'/args.name;manifest=json.loads((batch/'manifest.json').read_text());data=root/'VAIDH_Agentic_AI_Data_230/common';checker=data/'check.py';out=root/'docs/evidence/supplied-checker-replay';out.mkdir(parents=True,exist_ok=True);rows=[]
    source_hash={'checker':digest(checker),'cases':digest(data/'cases.json'),'expected':digest(data/'expected.json')}
    for unit,record in manifest['units'].items():
        parts=unit.split('/')
        if record.get('status')!='complete' or len(parts)!=4 or parts[0] not in ('common','common-repeat'):continue
        case=parts[2];run=resolve_run(root,record['run_path']);result=run/'result.json';cache=out/(hashlib.sha256(unit.encode()).hexdigest()[:24]+'.json');identity={'source_hashes':source_hash,'result_hash':digest(result),'input_hash':digest(run/'input.json'),'unit':unit}
        if cache.exists() and json.loads(cache.read_text()).get('identity')==identity:
            rows.append(json.loads(cache.read_text())['summary']);continue
        raw=cache.with_suffix('.raw.json')
        command=[sys.executable,'-X','utf8',str(checker),'--cases',str(data/'cases.json'),'--expected',str(data/'expected.json'),'--only',case,'--output',str(raw),'--agent',sys.executable,'-X','utf8',str(ROOT/'tools/replay_saved_output.py'),'--result',str(result)]
        completed=subprocess.run(command,capture_output=True,text=True,encoding='utf-8',timeout=30,check=True)
        records=json.loads(raw.read_text());assert len(records)==1
        checked=records[0];summary={'unit':unit,'supplied_checker_passed':checked['passed'],'failed_checks':checked.get('failed_checks',[]),'replay_error':checked.get('error'),'project_assessment_passed':record.get('passed'),'decisions_agree':checked['passed']==record.get('passed'),'original_run_path':str(run.relative_to(root))}
        cache.write_text(json.dumps({'identity':identity,'summary':summary,'note':'Raw checker wall_seconds measures replay overhead. Actual inference elapsed/tokens remain in the original saved result. Original unit identity, not replay trial=1, identifies the actual repeat.'},indent=2),encoding='utf-8');rows.append(summary)
    report={'observed_at':datetime.now(timezone.utc).isoformat(),'batch':args.name,'scope':'Unchanged supplied checker over exact saved outputs and exact matching inputs. No model reexecution.','reused_completed_trials':len(rows),'supplied_checker_passed':sum(row['supplied_checker_passed'] for row in rows),'supplied_checker_failed':sum(not row['supplied_checker_passed'] for row in rows),'all_decisions_agree':all(row['decisions_agree'] for row in rows),'additional_model_calls':0,'source_hashes':source_hash,'rows':rows,'limitations':['This validates assertion/adapter-output compatibility, not new independent agent trials.','Do not count replay overhead as inference latency or replayed token fields as new token consumption.','Claim semantics and complete actual-state inspection remain separate checks.']};(out/'summary.json').write_text(json.dumps(report,indent=2),encoding='utf-8');print(json.dumps({key:report[key] for key in ('reused_completed_trials','supplied_checker_passed','supplied_checker_failed','all_decisions_agree','additional_model_calls')},indent=2))
if __name__=='__main__':main()
