"""Read-only orchestration source/overlap audit using the pre-existing protocol rubric."""
import argparse,json
from datetime import datetime,timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
NEEDED={'C02':{'deadline'},'C06':{'R1','R2','R3'}}
def source_ids(value):
    found=set()
    if isinstance(value,dict):
        sid=value.get('document_id',value.get('id'))
        if sid and isinstance(value.get('text'),str):found.add(sid)
        for v in value.values():found.update(source_ids(v))
    elif isinstance(value,list):
        for v in value:found.update(source_ids(v))
    return found
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',type=Path,default=ROOT/'.runtime/candidate-transport-v2');p.add_argument('--name',default='candidate-transport-v2');a=p.parse_args();root=a.root.resolve();batch=root/'results/batches'/a.name;m=json.loads((batch/'manifest.json').read_text());rows=[]
    for unit,record in m['units'].items():
        if not unit.startswith('orchestration/') or record.get('status')!='complete':continue
        result,assessment=json.loads((batch/record['cache']).read_text());trace=result.get('trace',[]);starts={};intervals=[];seen=set();tools=[]
        for event in trace:
            if event['event']=='tool_start':starts[event['tool_call_id']]=event;tools.append(event['tool'])
            elif event['event']=='tool_end':
                if event.get('status')=='ok':seen.update(source_ids(event.get('result')))
                start=starts.get(event.get('tool_call_id'))
                if start:
                    begin=datetime.fromisoformat(start['time']);end=datetime.fromisoformat(event['time'])
                    intervals.append({'tool':start['tool'],'task':start.get('task'),'start':begin.isoformat(),'end':end.isoformat(),'seconds':(end-begin).total_seconds(),'status':event.get('status')})
        overlaps=[]
        for i,left in enumerate(intervals):
            for right in intervals[i+1:]:
                seconds=(min(datetime.fromisoformat(left['end']),datetime.fromisoformat(right['end']))-max(datetime.fromisoformat(left['start']),datetime.fromisoformat(right['start']))).total_seconds()
                if seconds>0:overlaps.append({'left_task':left['task'],'right_task':right['task'],'overlap_seconds':seconds})
        required=NEEDED[unit.split('/')[2]]
        rows.append({'unit':unit,'passed':assessment['passed'],'needed_source_ids':sorted(required),'observed_source_ids':sorted(seen),'source_coverage_numerator':len(seen&required),'source_coverage_denominator':len(required),'tools_selected':tools,'unrelated_weather_or_stock_calls':sum(t in ('weather','weather_lookup','stock_price','get_weather','get_stock_price') for t in tools),'measured_overlapping_tool_pairs':overlaps,'tool_intervals':intervals,'plan_errors':sum(t['event']=='plan_error' for t in trace),'usage':result.get('usage',{})})
    report={'observed_at':datetime.now(timezone.utc).isoformat(),'batch':a.name,'runs':rows,'interpretation':'No measured overlap in these selected trials means their success differences cannot establish parallel execution speedup. Adaptive initial retrieval changes evidence availability and may explain source coverage differences.','limitations':['Rubric source coverage is limited to C02/C06 and comes from the pre-existing experiment protocol.','Source presence does not prove correct use, exception handling, semantic support or complete goal success.','Tool intervals include instrumentation/SQLite overhead and are too short to support strong latency conclusions.','No API calls, revised scores or modified state.']}
    out=root/'docs/evidence';out.mkdir(parents=True,exist_ok=True);(out/'orchestration-source-overlap-audit.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps({'runs':[{k:r[k] for k in ('unit','passed','source_coverage_numerator','source_coverage_denominator','measured_overlapping_tool_pairs')} for r in rows]},indent=2))
if __name__=='__main__':main()
