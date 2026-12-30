"""Conservative external resume guard; original evaluation code stays frozen.

Default: show an offline plan. --watch waits and resumes run_all.py --no-wait.
No diagnostic API calls, provider switching, credential rotation or result edits.
"""
import argparse
import hashlib
import json
import math
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))

def retry_seconds(detail):
    import re
    match = re.search(r'(?:try again in|retry after)\s*((?:[\d.]+\s*(?:ms|seconds?|minutes?|hours?|days?|[smhd])\s*)+)', detail, re.I)
    if not match:
        return 0
    units = {'ms':.001,'s':1,'second':1,'seconds':1,'m':60,'minute':60,'minutes':60,'h':3600,'hour':3600,'hours':3600,'d':86400,'day':86400,'days':86400}
    return sum(float(n)*units[u.lower()] for n,u in re.findall(r'([\d.]+)\s*(ms|seconds?|minutes?|hours?|days?|[smhd])',match.group(1),re.I))

def resume_plan(root, manifest, now=None):
    now = time.time() if now is None else now
    if manifest.get('status') == 'complete':
        return {'action':'complete','reason':'Batch is complete.'}
    if manifest.get('status') != 'paused':
        return {'action':'stop','reason':'Batch is not paused; do not start another runner.'}
    blocked = []
    for key, unit in manifest.get('units',{}).items():
        if unit.get('status') == 'complete':
            continue
        for attempt in unit.get('attempts',[]):
            if attempt.get('status') == 'infrastructure_blocked':
                blocked.append((attempt.get('finished_at',attempt.get('started_at',0)),key,attempt))
    if not blocked:
        return {'action':'stop','reason':'No classified provider blocker; inspect the pause before resuming.'}
    stamp, key, attempt = max(blocked,key=lambda item:item[0])
    # A more recent interrupted/running attempt means the old blocker is no longer authoritative.
    for unit in manifest.get('units',{}).values():
        if unit.get('status') == 'complete':
            continue
        for item in unit.get('attempts',[]):
            if item.get('started_at',0)>stamp and item.get('status') in ('running','interrupted'):
                return {'action':'stop','reason':'A newer interrupted attempt requires inspection.'}
    if attempt.get('kind') != 'daily_quota':
        return {'action':'stop','reason':'Non-quota blocker requires inspection.'}
    detail = attempt.get('detail','')
    low = detail.lower()
    artifact = Path(attempt.get('artifact',''))
    reserve = 20
    config = artifact/'config.json'
    if config.is_file():
        reserve = max(reserve,int(read(config).get('max_calls',20)))
    # A failed unit restarts cleanly. Reserve the whole configured model budget,
    # not just one request. 100 RPD -> 864 seconds per slot under uniform refill.
    # This is conservative scheduling based on observed behavior, not a provider guarantee.
    import re
    limit = re.search(r'limit\s+([\d,]+)',low)
    requests = 'requests per day' in low or '(rpd)' in low
    if requests and limit:
        daily_limit = int(limit.group(1).replace(',',''))
        if daily_limit <= 0 or reserve > daily_limit:
            return {'action':'stop','reason':'Configured unit budget exceeds observed daily request capacity.'}
        slot = max(86400/daily_limit,retry_seconds(detail))
        wait = slot*reserve+120
        assumption = 'Uniform request refill inferred from saved errors; no other account usage.'
    else:
        wait = max(86400,retry_seconds(detail))+120
        assumption = 'Unknown refill or daily-token blocker: conservative full-day wait.'
    ready_at = stamp+wait
    return {'action':'resume' if now>=ready_at else 'wait','unit':key,'reserve_requests':reserve,'ready_at_utc':datetime.fromtimestamp(ready_at,timezone.utc).isoformat(),'ready_at_local':datetime.fromtimestamp(ready_at,timezone.utc).astimezone().isoformat(),'wait_seconds':max(0,math.ceil(ready_at-now)),'assumption':assumption}

def fingerprint(root):
    digest = hashlib.sha256()
    paths = [root/'experiments.py',root/'run_all.py',*root.glob('vaidh/*.py'),*(root/'VAIDH_Agentic_AI_Data_230').rglob('*')]
    for path in sorted(p for p in paths if p.is_file()):
        digest.update(str(path.relative_to(root)).replace('\\','/').encode()+b'\0')
        with path.open('rb') as handle:
            for chunk in iter(lambda:handle.read(1024*1024),b''):
                digest.update(chunk)
    return digest.hexdigest()

def env_stamp(root):
    path = root/'.env'
    if not path.exists():
        return None
    stat = path.stat()
    return stat.st_mtime_ns,stat.st_size

def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--name',default='final-evaluation-v1')
    parser.add_argument('--watch',action='store_true')
    args=parser.parse_args(argv)
    import re
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]{0,60}',args.name):
        parser.error('Invalid batch name')
    path=ROOT/'results/batches'/args.name/'manifest.json'
    stamp=env_stamp(ROOT)
    while True:
        manifest=read(path)
        plan=resume_plan(ROOT,manifest)
        print(json.dumps(plan),flush=True)
        if not args.watch or plan['action'] in ('stop','complete'):
            return 0 if plan['action']=='complete' or not args.watch else 2
        if env_stamp(ROOT)!=stamp:
            print('Stopped: .env changed while guard was active. Inspect provider/account/settings before restart.',flush=True)
            return 2
        if plan['action']=='wait':
            time.sleep(min(60,plan['wait_seconds']))
            continue
        if fingerprint(ROOT)!=manifest['identity']['fingerprint']:
            print('Stopped: frozen code/data fingerprint changed.',flush=True)
            return 2
        # Original runner owns locking, identity checks and all checkpoint writes.
        # --no-wait exits at the first quota blocker, avoiding one-slot restart loops.
        before_attempts=sum(len(u.get('attempts',[])) for u in manifest.get('units',{}).values())
        rc=subprocess.run([sys.executable,'-X','utf8',str(ROOT/'run_all.py'),'--name',args.name,'--no-wait'],cwd=ROOT).returncode
        if rc not in (0,2):
            print('Stopped: runner exited unexpectedly; inspect logs.',flush=True)
            return rc
        if rc==2:
            state=read(path)
            pending=[u for u in state.get('units',{}).values() if u.get('status')!='complete']
            recent=[a for u in pending for a in u.get('attempts',[]) if a.get('status')=='infrastructure_blocked']
            # If the runner did not create a new blocker (e.g. identity/lock rejection), stop.
            if not recent or sum(len(u.get('attempts',[])) for u in state.get('units',{}).values())<=before_attempts:
                print('Stopped: runner did not record a fresh quota checkpoint.',flush=True)
                return 2

if __name__=='__main__':
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        print('Resume guard stopped. Existing checkpoints are preserved.',flush=True)
        raise SystemExit(130)
