"""Matched common-case comparisons from completed selected checkpoints only."""
import argparse,csv,json
from datetime import datetime,timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--root',type=Path,default=ROOT/'.runtime/candidate-transport-v2');parser.add_argument('--name',default='candidate-transport-v2');args=parser.parse_args();root=args.root.resolve();batch=root/'results/batches'/args.name;manifest=json.loads((batch/'manifest.json').read_text());cases=json.loads((root/'VAIDH_Agentic_AI_Data_230/common/cases.json').read_text());rows=[];summaries={mode:{'completed':0,'passed':0,'failed':0} for mode in ('baseline','proposed')}
    plan=[('common',case['id'],1) for case in cases]+[('common-repeat',case,trial) for case in ('C10','C12') for trial in range(1,4)]
    def selected(key):
        record=manifest['units'].get(key,{})
        if record.get('status')!='complete':return {'status':record.get('status','not_started'),'passed':None}
        result,assessment=json.loads((batch/record['cache']).read_text());calls=[t for t in result.get('trace',[]) if t.get('event')=='model_call'];usage=result.get('usage',{})
        return {'status':'complete','passed':assessment.get('passed'),'model_calls':usage.get('model_calls'),'tool_calls':usage.get('tool_calls'),'model_errors':sum(t.get('status')=='error' for t in calls),'local_output_repairs':sum(t.get('event')=='output_format_repair' for t in result.get('trace',[])),'elapsed_seconds':usage.get('elapsed_seconds'),'recorded_pacing_seconds':round(sum(t.get('rate_pacing_seconds',0) for t in calls),3),'worker_timeouts':sum(t.get('event')=='worker_timeout' for t in result.get('trace',[])),'failed_checks':'; '.join(c['path'] for c in assessment.get('checks',[]) if not c.get('pass'))}
    for group,case,trial in plan:
        row={'group':group,'case_id':case,'trial':trial}
        for mode in ('baseline','proposed'):
            value=selected(f'{group}/{mode}/{case}/{trial}');row.update({mode+'_'+k:v for k,v in value.items()})
            if value['status']=='complete':summaries[mode]['completed']+=1;summaries[mode]['passed']+=value['passed'] is True;summaries[mode]['failed']+=value['passed'] is False
        row['paired_complete']=row['baseline_status']=='complete' and row['proposed_status']=='complete';rows.append(row)
    pairs=[row for row in rows if row['paired_complete']];paired={'pairs_completed':len(pairs),'pairs_planned':len(plan),'baseline_passed':sum(row['baseline_passed'] is True for row in pairs),'proposed_passed':sum(row['proposed_passed'] is True for row in pairs),'proposed_gains':sum(row['baseline_passed'] is False and row['proposed_passed'] is True for row in pairs),'proposed_regressions':sum(row['baseline_passed'] is True and row['proposed_passed'] is False for row in pairs)}
    repeats={}
    for mode in ('baseline','proposed'):
        for case in ('C10','C12'):
            selected_rows=[row for row in rows if row['group']=='common-repeat' and row['case_id']==case];complete=[row for row in selected_rows if row[mode+'_status']=='complete'];repeats[mode+'/'+case]={'completed_trials':len(complete),'passed_trials':sum(row[mode+'_passed'] is True for row in complete),'all_three_success':all(row[mode+'_passed'] is True for row in complete) if len(complete)==3 else None}
    report={'observed_at':datetime.now(timezone.utc).isoformat(),'batch':args.name,'batch_status':manifest['status'],'identity':manifest['identity'],'approaches':summaries,'matched_completed_subset':paired,'repeat_consistency':repeats,'rows':rows,'limitations':['Only pairs with both selected trials complete enter the matched subset; unrun trials are not treated as failures.','This end-to-end comparison changes orchestration, memory and prompt together. Component attribution requires the separate controlled groups.','Results are checker/state outcomes, not universal legal-quality guarantees.','Completed genuine failures and all infrastructure attempts remain in their original folders.']}
    out=root/'docs/evidence';out.mkdir(parents=True,exist_ok=True);(out/'matched-common-comparison.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    fields=list(dict.fromkeys(key for row in rows for key in row))
    with (out/'matched-common-comparison.csv').open('w',encoding='utf-8',newline='') as handle:
        writer=csv.DictWriter(handle,fieldnames=fields);writer.writeheader();writer.writerows(rows)
    print(json.dumps({key:report[key] for key in ('observed_at','batch_status','approaches','matched_completed_subset','repeat_consistency')},indent=2))
if __name__=='__main__':main()
