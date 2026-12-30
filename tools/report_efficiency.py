"""Read-only selected-run efficiency accounting with explicit missing usage.

Price-equivalent estimates are separate from original costs and any actual invoice.
"""
import argparse,csv,json
from datetime import datetime,timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
PRICE={'currency':'USD','input_per_million':0.33,'output_per_million':0.71,'model':'groq/openai/gpt-oss-120b','source':'https://console.groq.com/docs/models','checked_date':'2026-12-26','assumption':'Uncached standard list-price equivalent for reported tokens only; not actual expenditure.'}

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--root',type=Path,default=ROOT);parser.add_argument('--name',default='final-evaluation-v1');args=parser.parse_args();root=args.root.resolve();batch=root/'results/batches'/args.name;manifest=json.loads((batch/'manifest.json').read_text());rows=[]
    for unit,record in manifest['units'].items():
        if record.get('status')!='complete':continue
        value=json.loads((batch/record['cache']).read_text())
        if not isinstance(value,list) or len(value)!=2 or not isinstance(value[0],dict):continue
        result,assessment=value
        if not result.get('run_path'):continue
        calls=[event for event in result.get('trace',[]) if event.get('event')=='model_call'];complete=[event for event in calls if type(event.get('input_tokens')) is int and type(event.get('output_tokens')) is int]
        input_tokens=sum(event['input_tokens'] for event in complete);output_tokens=sum(event['output_tokens'] for event in complete)
        matching=bool(calls) and all(event.get('model')==PRICE['model'] for event in calls)
        equivalent=(input_tokens*PRICE['input_per_million']+output_tokens*PRICE['output_per_million'])/1e6 if matching and complete else None
        rows.append({'unit':unit,'passed':assessment.get('passed'),'model_calls':len(calls),'model_errors':sum(event.get('status')=='error' for event in calls),'local_output_repairs':sum(event.get('event')=='output_format_repair' for event in result.get('trace',[])),'calls_with_complete_reported_usage':len(complete),'calls_with_missing_usage':len(calls)-len(complete),'reported_input_tokens':input_tokens if complete else None,'reported_output_tokens':output_tokens if complete else None,'any_usage_estimated':any(event.get('token_estimated') for event in calls),'elapsed_seconds':result.get('usage',{}).get('elapsed_seconds'),'uncached_list_price_equivalent_for_reported_tokens_usd':equivalent,'complete_cost_known':False})
    totals={key:sum(row[key] or 0 for row in rows) for key in ('model_calls','model_errors','local_output_repairs','calls_with_complete_reported_usage','calls_with_missing_usage','reported_input_tokens','reported_output_tokens','elapsed_seconds','uncached_list_price_equivalent_for_reported_tokens_usd')}
    if not any(row['uncached_list_price_equivalent_for_reported_tokens_usd'] is not None for row in rows):totals['uncached_list_price_equivalent_for_reported_tokens_usd']=None
    report={'observed_at':datetime.now(timezone.utc).isoformat(),'batch':args.name,'batch_status':manifest['status'],'selected_runs':len(rows),'passed':sum(row['passed'] is True for row in rows),'failed':sum(row['passed'] is False for row in rows),'unscored':sum(row['passed'] is None for row in rows),'rates':PRICE,'totals':totals,'actual_api_expenditure_usd':None,'full_inference_cost_usd':None,'rows':rows,'limitations':['Only selected completed checkpoints are included. Historical development, quota-blocked attempts and optimisation costs are separate and excluded here.','Missing provider usage, including generated-but-rejected requests, is unknown; aggregate known tokens must not be labelled complete consumption.','List-price equivalents ignore caching, tier discounts, taxes and billing arrangements; they are not proof of actual spend.','Sum of case elapsed times includes each selected run pacing/retries but excludes time between attempts and manual or quota checkpoint pauses.','Pair resource metrics with task/state success; a fast failed answer is not a successful efficiency improvement.','HTTP/provider errors and local output-format repair events are separate; zero HTTP errors does not establish valid model output. Repair events count attempted recovery, not every invalid output.','Original result usage/cost fields and machine scores are unchanged.']}
    out=root/'docs/evidence';out.mkdir(parents=True,exist_ok=True);(out/'selected-efficiency-audit.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    if rows:
        with (out/'selected-efficiency-audit.csv').open('w',encoding='utf-8',newline='') as handle:
            writer=csv.DictWriter(handle,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)
    print(json.dumps({key:report[key] for key in ('selected_runs','passed','failed','unscored','rates','totals','actual_api_expenditure_usd','full_inference_cost_usd')},indent=2))
if __name__=='__main__':main()
