"""One separately labelled writer validation over the user-approved source preview.

Never reruns retrieval, edits an earlier result, or claims to be an unseen trial.
"""
import argparse
import hashlib
import json
import os
import sqlite3
import sys
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
_selector = argparse.ArgumentParser(add_help=False)
_selector.add_argument('--candidate', choices=('candidate-openrouter-synthesis-v13', 'candidate-openrouter-extractive-v14', 'candidate-openrouter-bounded-v15'), default='candidate-openrouter-synthesis-v13')
_selected, _ = _selector.parse_known_args()
TARGET = ROOT / '.runtime' / _selected.candidate
REVIEW = ROOT / 'docs/evidence/synthesis-recovery-reviewed'
if _selected.candidate.endswith(('v14', 'v15')):
    REVIEW = REVIEW / 'extractive-v14'
OUT = TARGET / 'results/synthesis-recovery/R01-from-v12'
sys.path.insert(0, str(ROOT))
from tools.openrouter_run import local_values
sys.path.insert(0, str(TARGET))
from vaidh.agent import Agent, usage
from vaidh.batch import atomic_json, batch_lock, BatchPaused, fingerprint
from vaidh.llm import LLM, ModelError
from vaidh.research_synthesis import PROMPT
from vaidh.store import Store


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--execute', action='store_true')
    parser.add_argument('--candidate', choices=('candidate-openrouter-synthesis-v13', 'candidate-openrouter-extractive-v14', 'candidate-openrouter-bounded-v15'), default=_selected.candidate)
    args = parser.parse_args()
    preview = REVIEW / 'writer-payload.json'
    audit = json.loads((REVIEW / 'source-provenance-audit.json').read_text(encoding='utf-8'))
    payload = json.loads(preview.read_text(encoding='utf-8'))
    source = Path(audit['source_result'])
    assert hashlib.sha256(preview.read_bytes()).hexdigest() == audit['payload_sha256']
    assert hashlib.sha256(source.read_bytes()).hexdigest() == audit['source_result_sha256']
    assert audit['all_source_text_verified'] and audit['all_case_documents_explicitly_synthetic']
    assert audit['actor_metadata_excluded'] and audit['credentials_excluded']
    print(json.dumps({'executes': args.execute, 'source_blocks': len(payload['observed_evidence']['sources']),
                      'new_retrieval_calls': 0, 'new_writer_calls': 1, 'free_only': True}), flush=True)
    if not args.execute:
        return 0
    OUT.mkdir(parents=True, exist_ok=True)
    if (OUT / 'attempt.json').exists():
        raise SystemExit('An attempt already exists; preserve its outcome rather than rerunning it.')
    key = local_values().get('OPENROUTER_API_KEY', '')
    if not key:
        raise SystemExit('Missing locally saved OpenRouter key.')
    os.environ.update(OPENROUTER_API_KEY=key, OPENROUTER_PROVIDER='nvidia')
    # Account metadata GET sends no assignment passages and incurs no inference.
    request = urllib.request.Request('https://openrouter.ai/api/v1/auth/key',
                                     headers={'Authorization': 'Bearer ' + key})
    account = json.load(urllib.request.urlopen(request, timeout=30))['data']
    capacity = {k: account.get(k) for k in ('is_free_tier', 'usage_daily', 'free_model_daily_requests')}
    atomic_json(OUT / 'capacity-before.json', capacity)
    print(json.dumps({'capacity': capacity}), flush=True)
    free = capacity.get('free_model_daily_requests') or {}
    if free.get('remaining') == 0:
        raise SystemExit('Actual free daily quota exhausted; no inference attempted.')
    identity = {'stage': 'separate_source_only_writer_validation',
                'source_result_sha256': audit['source_result_sha256'],
                'payload_sha256': audit['payload_sha256'], 'writer_fingerprint': fingerprint(),
                'model': 'nvidia/nemotron-3.5-super-vl:free', 'endpoint': 'nvidia',
                'max_output_tokens': 6144 if _selected.candidate.endswith('v15') else 4096,
                'approved_scope': 'User explicitly requested research validation and approved the requested source transfer.',
                'privacy_disclosure': 'Nvidia listed as retaining prompts and permitting training; only public/synthetic text sent.',
                'original_result_modified': False, 'new_agent_trial': False,
                'started_at': datetime.now(timezone.utc).isoformat()}
    atomic_json(OUT / 'identity.json', identity)
    started = time.monotonic()
    logs = []
    writer = LLM(lambda event, **kw: logs.append({'event': event, **kw}),
                 temperature=0.1, max_output=identity['max_output_tokens'], provider='openrouter',
                 model=identity['model'])
    try:
        raw = writer.complete(PROMPT, payload, 'research_synthesis')
    except ModelError as exc:
        atomic_json(OUT / 'attempt.json', {'status': 'unscored_provider_or_format_error',
                                         'error': str(exc), 'trace': logs})
        print(str(exc), flush=True)
        return 2
    atomic_json(OUT / 'raw-writer-result.json', raw)
    atomic_json(OUT / 'attempt.json', {'status': 'writer_completed', 'trace': logs})
    # Verify on a local backup; the earlier trace proves which sources were observed.
    original_db = source.parent / 'state.sqlite3'
    with sqlite3.connect(original_db.resolve().as_uri() + '?mode=ro', uri=True) as original:
        with sqlite3.connect(OUT / 'state.sqlite3') as backup:
            original.backup(backup)
    store = Store(OUT / 'state.sqlite3')
    try:
        for entry in logs:
            store.log(**entry)
        agent = Agent(store, available=set(), max_calls=1, max_tools=0)
        agent.offset = 0  # Include source observations from the preserved read-only retrieval.
        result = agent._finish(payload['question'], raw, [])
        result.update(usage=usage(logs, round(time.monotonic()-started, 3)),
                      validation_kind='writer-only recovery of an observed development failure',
                      new_retrieval_calls=0, new_agent_trial=False,
                      original_result_sha256=audit['source_result_sha256'])
        atomic_json(OUT / 'result.json', result)
        claims = result.get('claims', [])
        summary = {'outcome': result['outcome'], 'claims': len(claims),
                   'exact_source_matches': sum(c.get('exact_source_match') is True for c in claims),
                   'semantic_support': 'requires independent source review; exact matching is not entailment',
                   'usage': result['usage'], 'original_result_preserved':
                   hashlib.sha256(source.read_bytes()).hexdigest() == audit['source_result_sha256']}
        atomic_json(OUT / 'validation-summary.json', summary)
        print(json.dumps(summary, indent=2), flush=True)
    finally:
        store.close()
    return 0


if __name__ == '__main__':
    try:
        with batch_lock(ROOT / '.runtime/current-candidate-execution.lock'):
            raise SystemExit(main())
    except BatchPaused:
        raise SystemExit('Another current-candidate API job is active.')
