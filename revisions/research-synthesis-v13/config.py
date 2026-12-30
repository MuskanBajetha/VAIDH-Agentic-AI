from pathlib import Path
import os

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'VAIDH_Agentic_AI_Data_230'
RUNTIME = ROOT / '.runtime'
RESULTS = ROOT / 'results'
def load_env():
    """The project's .env overrides stale inherited terminal configuration.

    A blank value may fall back to a deliberately exported environment secret.
    Explicit provider/model arguments still take precedence in settings().
    """
    path = ROOT / '.env'
    if path.exists():
        for line in path.read_text(encoding='utf-8-sig').splitlines():
            line = line.strip()
            if line and not line.startswith('#') and '=' in line:
                key, val = line.split('=', 1)
                key=key.strip(); val=val.strip().strip('"\'')
                if val or key not in os.environ:
                    os.environ[key]=val

def settings(provider_override=None, model_override=None):
    load_env()
    provider = (provider_override or os.getenv('LLM_PROVIDER', 'google')).lower()
    config = {'groq': ('GROQ_API_KEY','GROQ_MODEL','openai/gpt-oss-120b'),
              'google': ('GOOGLE_API_KEY','GOOGLE_MODEL','gemini-3.5-flash-lite'),
              'huggingface': ('HF_TOKEN','HF_MODEL','Qwen/Qwen2.5-72B-Instruct'),
              'openrouter': ('OPENROUTER_API_KEY','OPENROUTER_MODEL','nvidia/nemotron-3.5-super-vl:free')}
    if provider not in config: raise ValueError('LLM_PROVIDER must be groq, google, huggingface or openrouter')
    key, model, default = config[provider]
    return {'provider':provider, 'key':os.getenv(key,''), 'key_name':key,
            'model':model_override or os.getenv(model, default), 'timeout':float(os.getenv('LLM_TIMEOUT_SECONDS','60'))}
