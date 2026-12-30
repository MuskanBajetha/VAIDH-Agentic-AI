"""Read-only checkpoint audit; writes only docs/evidence, never calls an LLM."""
import collections, csv, hashlib, json, sqlite3
from datetime import datetime, timezone
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
BATCH = ROOT / 'results/batches/final-evaluation-v1'
OUT = ROOT / 'docs/evidence'
def main():
    manifest = json.loads((BATCH / 'manifest.json').read_text(encoding='utf-8'))
    digest = hashlib.sha256()
    paths = [ROOT/'experiments.py', ROOT/'run_all.py', *ROOT.glob('vaidh/*.py'), *(ROOT/'VAIDH_Agentic_AI_Data_230').rglob('*')]
    for p in sorted(p for p in paths if p.is_file()):
        digest.update(str(p.relative_to(ROOT)).replace('\\','/').encode()+b'\0')
        digest.update(p.read_bytes())
    rows = []
    errors = collections.Counter()
    for key, unit in manifest['units'].items():
        if unit['status'] != 'complete': continue
        result, assessment = json.loads((BATCH/unit['cache']).read_text(encoding='utf-8'))
        failed = [c['path'] for c in assessment['checks'] if not c['pass']]
        model_errors = [t for t in result.get('trace',[]) if t.get('event')=='model_call' and t.get('status')=='error']
        errors.update(t.get('error','unknown') for t in model_errors)
        run = Path(unit['run_path'])
        db = run/'state.sqlite3'
        state_ok = False
        if db.exists():
            with sqlite3.connect(db.resolve().as_uri()+'?mode=ro', uri=True) as con:
                state_ok = con.execute('PRAGMA quick_check').fetchone()[0] == 'ok'
        usage = result.get('usage',{})
        rows.append(dict(unit=key, passed=assessment['passed'], outcome=result.get('outcome'), failed_checks='; '.join(failed), model_errors=len(model_errors), model_calls=usage.get('model_calls'), tool_calls=usage.get('tool_calls'), input_tokens=usage.get('input_tokens'), output_tokens=usage.get('output_tokens'), elapsed_seconds=usage.get('elapsed_seconds'), sqlite_readable=state_ok, run_path=str(run.relative_to(ROOT))))
    OUT.mkdir(exist_ok=True)
    with (OUT/'checkpoint-audit.csv').open('w',encoding='utf-8',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]) if rows else ['unit']); writer.writeheader(); writer.writerows(rows)
    saved = json.loads((BATCH/'summary.json').read_text(encoding='utf-8')) if (BATCH/'summary.json').exists() else {}
    snapshot = dict(observed_at=datetime.now(timezone.utc).isoformat(), batch_status=manifest['status'], groups=manifest['groups'], fingerprint_matches=digest.hexdigest()==manifest['identity']['fingerprint'], completed=len(rows), passed=sum(r['passed'] for r in rows), failed=sum(not r['passed'] for r in rows), model_errors=dict(errors), units_with_model_errors=sum(r['model_errors']>0 for r in rows), saved_summary_completed=saved.get('completed_units'), saved_summary_is_stale=saved.get('completed_units')!=len(rows), pending=[k for k,v in manifest['units'].items() if v['status']!='complete'], identity=manifest['identity'], all_sqlite_readable=all(r['sqlite_readable'] for r in rows), caveat='Partial baseline evidence only; not a completed comparison. Read-only SQLite integrity is not semantic effect verification. Unknown token usage remains blank; original failures are retained.')
    (OUT/'checkpoint-audit.json').write_text(json.dumps(snapshot,indent=2),encoding='utf-8')
    print(json.dumps(snapshot,indent=2))
if __name__=='__main__': main()
