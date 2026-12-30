"""Build a secret-checked submission snapshot; default only prints the plan.

An interim ZIP is not a complete submission. Raw failed trials remain included.
"""
import argparse,json,os,re,zipfile,sys
from datetime import datetime,timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
CANDIDATES=('candidate-transport-v2','candidate-continuous-quotes-v21','candidate-google35-release-v25','candidate-citation-routing-v26','candidate-groq-semantic-v31','candidate-google-grounded-v33','candidate-groq-layout-v35','candidate-groq-person-v37')
HISTORY_CANDIDATES=('candidate-openrouter-nvidia-v8','candidate-openrouter-native-v9','candidate-openrouter-final-v10','candidate-openrouter-research-v11','candidate-openrouter-anchors-v12','candidate-openrouter-synthesis-v13','candidate-openrouter-extractive-v14','candidate-openrouter-bounded-v15','candidate-google-native-v16','candidate-groq-native-v16','candidate-google31-native-v17','candidate-action-contracts-v18','candidate-research-stages-v19','candidate-google-schema-v20','candidate-resource-contract-v22','candidate-transport-resilience-v23','candidate-discovery-previews-v24','candidate-integrated-groq-v7','candidate-outcome-contract-v27','candidate-groq-literal-v28','candidate-groq-schema-v29','candidate-groq-routing-v30','candidate-groq-grounded-v32','candidate-groq-quotes-v33','candidate-groq-flat-v34','candidate-groq-session-v36')
FOLDERS=('vaidh','web','tests','tools','revisions','docs','VAIDH_Agentic_AI_Data_230','results')
ROOT_FILES=('agent.py','baseline.py','doctor.py','experiments.py','run_all.py','run.ps1','run_current.ps1','run_groq.ps1','README.md','IMPLEMENTATION_PLAN.md','START_HERE.md','requirements.txt','requirements-optional.txt','requirements-report.txt','.env.example','Agentic_AI_Assignment.pdf','.gitignore')

def files(root=ROOT):
    selected=[root/name for name in ROOT_FILES if (root/name).is_file()]
    for name in FOLDERS:
        if (root/name).exists():
            selected.extend(p for p in (root/name).rglob('*') if p.is_file())
    for name in ('evidence-review.html','final-evidence-review.html'):
        review=root/'output'/name
        if review.is_file():selected.append(review)
    for folder in (root/'output/pdf',root/'docs/evidence/figures'):
        if folder.exists():selected.extend(p for p in folder.glob('*') if p.is_file() and p.suffix.lower() in ('.pdf','.html','.png','.svg','.json'))
    output=[]
    for path in selected:
        relative=path.relative_to(root)
        if any(part in ('__pycache__','.runtime','.git','.venv','venv','node_modules') for part in relative.parts):continue
        if path.name=='.env' or path.suffix in ('.pyc','.pyo','.tmp','.lock') or path.name.endswith(('-wal','-shm')):continue
        if path.is_symlink() or not path.resolve().is_relative_to(root.resolve()):
            raise ValueError('Unexpected linked/outside file; inspect packaging inputs.')
        output.append(path)
    return sorted(set(output))

def archive_name(path,root=ROOT):
    relative=Path(path).relative_to(root)
    if len(relative.parts)>1 and relative.parts[0]=='.runtime' and relative.parts[1] in HISTORY_CANDIDATES:
        return Path('development-history',relative.parts[1],*relative.parts[2:]).as_posix()
    if len(relative.parts)>1 and relative.parts[0]=='.runtime' and relative.parts[1] in CANDIDATES:
        return Path(relative.parts[1],*relative.parts[2:]).as_posix()
    return relative.as_posix()

def local_credentials(root):
    values=[];path=root/'.env'
    if path.exists():
        for line in path.read_text(encoding='utf-8-sig').splitlines():
            if '=' not in line or line.lstrip().startswith('#'):continue
            key,value=line.split('=',1);value=value.strip().strip('\"\'')
            if (key.strip().endswith('_KEY') or key.strip().endswith('_TOKEN')) and len(value)>=8:values.append(value.encode())
    return values

def scan(paths,secrets):
    # Scan binary SQLite and text alike; overlap catches secrets crossing chunk boundaries.
    overlap=max(256,max((len(s) for s in secrets),default=1)-1)
    token_pattern=re.compile(rb'\b(?:sk-or-v1-[A-Za-z0-9_-]{40,}|gsk_[A-Za-z0-9_-]{40,}|hf_[A-Za-z0-9]{20,}|AIza[A-Za-z0-9_-]{30,})\b')
    for path in paths:
        tail=b''
        with path.open('rb') as source:
            for chunk in iter(lambda:source.read(1024*1024),b''):
                data=tail+chunk
                if any(secret in data for secret in secrets) or token_pattern.search(data):
                    raise ValueError('A local credential was detected in packaging inputs. No ZIP was published; inspect locally.')
                tail=data[-overlap:] if overlap else b''

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--build',action='store_true');args=parser.parse_args()
    candidates=[ROOT/'.runtime'/name for name in CANDIDATES]
    candidate=candidates[0]
    initial_paths=[ROOT/'results/batches/final-evaluation-v1/manifest.json',*[p for workspace in candidates for p in (workspace/'results/batches').glob('*/manifest.json')]]
    initial_manifests={p:p.read_bytes() for p in initial_paths if p.exists()}
    if args.build and any(json.loads(value).get('status')=='running' for value in initial_manifests.values()):raise SystemExit('Wait for a checkpoint pause before packaging experiment state.')
    paths=files()
    for workspace in candidates:
        if workspace.exists():
            paths.extend(files(workspace))
            for name in ('CANDIDATE_PROVENANCE.json','POSTFIX_IDENTITY.json','CURRENT_IDENTITY.json','OFFLINE_VALIDATION.json','ENGINE_CONFIGURATION.json'):
                if (workspace/name).exists():paths.append(workspace/name)
    for name in HISTORY_CANDIDATES:
        workspace=ROOT/'.runtime'/name
        if workspace.exists():
            paths.extend(p for p in files(workspace) if p.relative_to(workspace).parts[0]=='results')
            for marker in ('CANDIDATE_PROVENANCE.json','POSTFIX_IDENTITY.json','CURRENT_IDENTITY.json','OFFLINE_VALIDATION.json','ENGINE_CONFIGURATION.json'):
                if (workspace/marker).exists():paths.append(workspace/marker)
    paths=sorted(set(paths));scan(paths,local_credentials(ROOT))
    manifest_path=ROOT/'results/batches/final-evaluation-v1/manifest.json'
    state=json.loads(manifest_path.read_text()) if manifest_path.exists() else {}
    candidate_manifests=[p for workspace in candidates for p in (workspace/'results/batches').glob('*/manifest.json')]
    observed_manifests={p:p.read_bytes() for p in [manifest_path,*candidate_manifests] if p.exists()}
    candidate_states=[json.loads(p.read_text()) for p in candidate_manifests]
    report={'observed_at':datetime.now(timezone.utc).isoformat(),'file_count':len(paths),'uncompressed_bytes':sum(p.stat().st_size for p in paths),'credential_scan':'No configured local credential value or recognised provider-token pattern detected. This scan does not detect every possible secret.','batch_status':state.get('status','not_started'),'completed_units':sum(u.get('status')=='complete' for u in state.get('units',{}).values()),'candidate_included':candidate.exists(),'included_candidate_workspaces':[p.name for p in candidates if p.exists()],'candidate_batch_statuses':[item.get('status') for item in candidate_states],'submission_complete':False,'note':'Interim source/evidence snapshot. Personal handwritten report, own face/voice video, human source review and accessible submission links remain required. Refer to current measured findings for completed and blocked validations.'}
    out=ROOT/'output';out.mkdir(exist_ok=True)
    (out/'package-plan.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    if args.build:
        if state.get('status')=='running' or any(item.get('status')=='running' for item in candidate_states):raise SystemExit('Do not package live mutable experiment state. Wait for a checkpoint pause.')
        target=out/'VAIDH-interim-source-and-evidence.zip';temp=target.with_suffix('.zip.tmp')
        try:
            with zipfile.ZipFile(temp,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as archive:
                for path in paths:archive.write(path,archive_name(path))
                archive.writestr('SNAPSHOT_STATUS.json',json.dumps(report,indent=2))
            with zipfile.ZipFile(temp) as archive:
                if archive.testzip() is not None:raise ValueError('Archive integrity check failed')
            final_paths={p for p in [manifest_path,*[p for workspace in candidates for p in (workspace/'results/batches').glob('*/manifest.json')]] if p.exists()}
            if final_paths!=set(initial_manifests) or any(p.read_bytes()!=before for p,before in initial_manifests.items()):raise ValueError('Batch changed during packaging. Retry after a stable checkpoint pause.')
            os.replace(temp,target);report['archive']=str(target);report['archive_bytes']=target.stat().st_size
        finally:
            if temp.exists():temp.unlink()
    print(json.dumps(report,indent=2))
if __name__=='__main__':
    if '--build' in __import__('sys').argv:
        from vaidh.batch import batch_lock,BatchPaused
        try:
            with batch_lock(ROOT/'.runtime/postfix-execution.lock'),batch_lock(ROOT/'.runtime/current-candidate-execution.lock'):main()
        except BatchPaused:raise SystemExit('A post-fix probe is active; wait for it before packaging.')
    else:main()
