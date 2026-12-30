"""A separate process for LLM execution. Supervisor retains event cursor and effects."""
import argparse, json, sys
from pathlib import Path
from .store import Store
from .agent import Agent
from .tools import CommittedTimeout, EventPause

def main():
    p=argparse.ArgumentParser(); p.add_argument('--db',required=True); p.add_argument('--job',required=True); a=p.parse_args()
    job=json.loads(Path(a.job).read_text(encoding='utf-8')); s=Store(a.db)
    s.log('worker_started',job=job.get('id'),pid=__import__('os').getpid())
    try:
        result=Agent(s,**job.get('config',{})).run(job['goal'],job.get('request_meta'),job.get('session_kind','request'))
        s.log('worker_stopped',job=job.get('id'),status='complete'); print(json.dumps(result,ensure_ascii=True)); return 0
    except (CommittedTimeout,EventPause) as exc:
        s.log('worker_stopped',job=job.get('id'),status='interrupted',reason=str(exc)); return 75 if isinstance(exc,CommittedTimeout) else 76
    finally: s.close()

if __name__=='__main__': sys.exit(main())
