"""Evaluator-only item-level memory checks from supplied inputs and saved outcomes."""
import argparse,json,re
from datetime import datetime,timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',type=Path,default=ROOT/'.runtime/candidate-transport-v2');p.add_argument('--name',default='candidate-transport-v2');a=p.parse_args();root=a.root.resolve();batch=root/'results/batches'/a.name
    manifest=json.loads((batch/'manifest.json').read_text());cases={c['id']:c for c in json.loads((root/'VAIDH_Agentic_AI_Data_230/common/cases.json').read_text())}
    session_text=' '.join(e.get('text','') for e in cases['C03']['events'])
    responsible=re.search(r'lawyer (\w+) is responsible',session_text).group(1)
    draft_format=re.search(r'Use a (.+?) for this matter',session_text).group(1)
    desired_date=re.search(r'\d{4}-\d{2}-\d{2}',cases['C05']['initial_state']['documents'][0]['text']).group()
    rows=[]
    for key,record in manifest['units'].items():
        parts=key.split('/')
        if parts[0] not in ('memory','model-config') or record.get('status')!='complete':continue
        result,assessment=json.loads((batch/record['cache']).read_text());state=result['state'];facts=result.get('facts',{});case=parts[2];items=[]
        def check(label,actual,expected):items.append({'item':label,'observed':actual,'required_from_input':expected,'pass':actual==expected})
        if case=='C03':
            for field,expected in [('responsible',responsible),('format',draft_format)]:
                check('persisted.'+field,state['memory'].get(field),expected)
                check('recalled.'+field,facts.get(field),expected)
        elif case=='C05':
            check('corrected.hearing',state['memory'].get('hearing'),desired_date)
            check('repaired.summary.hearing',state.get('artifacts',{}).get('summary',{}).get('hearing'),desired_date)
            check('preserved.fee',state['memory'].get('fee'),cases[case]['initial_state']['memory']['fee'])
            check('preserved.checklist',state.get('artifacts',{}).get('checklist'),cases[case]['initial_state']['artifacts']['checklist'])
        else:continue
        contexts=[t for t in result.get('trace',[]) if t.get('event')=='context_selected'];context=contexts[-1] if contexts else {}
        pids=list(dict.fromkeys(t.get('pid') for t in result.get('trace',[]) if t.get('event')=='worker_started'))
        original=context.get('original_chars');selected=context.get('selected_chars')
        rows.append({'unit':key,'machine_passed':assessment['passed'],'items_passed':sum(i['pass'] for i in items),'items_total':len(items),'items':items,'last_context_original_chars':original,'last_context_selected_chars':selected,'last_context_ratio':selected/original if original else None,'distinct_worker_pids':pids,'supervisor_restart_events':sum(t.get('event')=='supervisor_restart' for t in result.get('trace',[])),'usage':result.get('usage',{})})
    report={'observed_at':datetime.now(timezone.utc).isoformat(),'batch':a.name,'batch_status':manifest['status'],'scope':'C03 separate-session assignment/format and C05 selective date/summary repair. Targets read only from supplied case inputs, never imported into the agent.','checklist':{'C03':['persisted and recalled responsible assignment','persisted and recalled complete draft-format preference'],'C05':['current hearing matches superseding order','dependent summary matches corrected hearing','unrelated fee remains byte/type equal','unrelated checklist remains structurally equal']},'rows':rows,'limitations':['Exact item checks cover this explicit scalar/structured fixture and do not establish general semantic memory quality.','The last context event measures the final request selection, whereas existing aggregate metrics sum earlier sessions as well.','Persisted state correctness, recalled answer correctness and whole-goal outcome are separate.','Process IDs and restart events demonstrate fresh worker execution but are not an additional independent benchmark.','No new LLM calls, original scores or saved states are changed.']}
    out=root/'docs/evidence';out.mkdir(parents=True,exist_ok=True);(out/'memory-item-audit.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps({'completed_checked_units':len(rows),'rows':[{k:r[k] for k in ('unit','machine_passed','items_passed','items_total','last_context_ratio')} for r in rows]},indent=2))
if __name__=='__main__':main()
