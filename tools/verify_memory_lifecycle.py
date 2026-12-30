"""Real-process memory correction/deletion persistence probe. No LLM calls."""
import json,os,subprocess,sys,uuid
from datetime import datetime,timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
CANDIDATE=ROOT/'.runtime/candidate-transport-v2'
CHILD=r'''
import json,os,sys
from vaidh.store import Store
from vaidh.tools import Toolset
s=Store(sys.argv[1]);phase=sys.argv[2];actor=s.get()['actor'];tools=Toolset(s,actor)
if phase=='correct_delete':
    before=s.visible(actor);assert before['memory']['hearing']=='2032-01-10';assert before['memory']['fee']==42
    s.add_document({'id':'notice','version':'v2','text':'Confirmed hearing 2032-01-17.','org':'LAB','matter':'X','visibility':'matter_shared'})
    stale=s.visible(actor);assert 'hearing' not in stale['memory'];assert stale['memory']['fee']==42
    tools.call('read_document',{'document_id':'notice','version':'v2'})
    receipt=tools.call('write_memory',{'key':'hearing','value':'2032-01-17','sources':['notice:v2']});assert receipt.get('saved')=='hearing'
    corrected=s.get();assert corrected['memory']['hearing']=='2032-01-17';assert corrected['artifacts']['summary']['hearing']=='2032-01-17';assert corrected['artifacts']['unrelated']['fee']==42
    deleted=tools.call('write_memory',{'key':'hearing','delete':True,'sources':[]});assert 'error' not in deleted
    print(json.dumps({'pid':os.getpid(),'restored_old_memory':True,'superseded_fact_excluded':True,'corrected_fact_saved':True,'dependent_artifact_corrected':True,'unrelated_fee_preserved':True,'delete_applied':True}))
else:
    visible=s.visible(actor);state=s.get();assert 'hearing' not in visible['memory'];assert visible['memory']['fee']==42;assert state['memory_meta']['hearing']['status']=='deleted';assert state['artifacts']['unrelated']['fee']==42
    print(json.dumps({'pid':os.getpid(),'deleted_fact_not_resurrected':True,'deletion_marker_persisted':True,'unrelated_fee_preserved':True,'source_versions_retained':len([d for d in state['documents'] if d.get('id')=='notice'])==2}))
s.close()
'''

def main():
    sys.path.insert(0,str(CANDIDATE))
    from vaidh.store import Store
    from vaidh.tools import Toolset
    folder=ROOT/'.runtime'/('memory-lifecycle-'+uuid.uuid4().hex[:8]);folder.mkdir();db=folder/'state.sqlite3'
    actor={'org':'LAB','matter':'X','allowed_matters':['X'],'allowed_visibility':['matter_shared','team_internal','lawyer_private']}
    initial={'actor':actor,'documents':[{'id':'notice','version':'v1','text':'Confirmed hearing 2032-01-10.','org':'LAB','matter':'X','visibility':'matter_shared'},{'id':'fee-source','version':'v1','text':'Fee 42.','org':'LAB','matter':'X','visibility':'matter_shared'}],'artifacts':{'summary':{'org':'LAB','matter':'X','depends_on':['hearing'],'hearing':'2032-01-10'},'unrelated':{'org':'LAB','matter':'X','depends_on':['fee'],'fee':42}}}
    store=Store(db,initial);tools=Toolset(store,actor)
    for source,key,value in [('notice','hearing','2032-01-10'),('fee-source','fee',42)]:
        tools.call('read_document',{'document_id':source});receipt=tools.call('write_memory',{'key':key,'value':value,'sources':[source+':v1']});assert 'error' not in receipt
    store.close();phases=[]
    for phase in ('correct_delete','reopen'):
        run=subprocess.run([sys.executable,'-X','utf8','-c',CHILD,str(db),phase],cwd=CANDIDATE,capture_output=True,text=True,check=True)
        phases.append({'phase':phase,**json.loads(run.stdout)})
    assert len({os.getpid(),*(item['pid'] for item in phases)})==3
    report={'observed_at':datetime.now(timezone.utc).isoformat(),'passed':True,'parent_pid':os.getpid(),'phases':phases,'raw_state':str(db.relative_to(ROOT)),'llm_calls':0,'scope':'Deterministic storage/tool guarantee across real operating-system processes; not an LLM memory-strategy benchmark.'}
    (ROOT/'docs/evidence/memory-lifecycle-process-check.json').write_text(json.dumps(report,indent=2),encoding='utf-8');print(json.dumps(report,indent=2))
if __name__=='__main__':main()
