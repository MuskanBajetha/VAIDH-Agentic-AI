"""Resolve recorded run paths inside an extracted evidence bundle without rewriting them."""
from pathlib import Path

def resolve_run(root, recorded):
    root=Path(root).resolve();raw=Path(str(recorded))
    if raw.exists() and raw.resolve().is_relative_to(root):return raw.resolve()
    parts=str(recorded).replace('\\','/').split('/')
    indexes=[i for i,part in enumerate(parts) if part=='results']
    if not indexes:raise ValueError('Recorded run path has no results directory.')
    suffix=parts[indexes[-1]:]
    if any(part in ('..','') for part in suffix):raise ValueError('Invalid recorded run path.')
    target=root.joinpath(*suffix).resolve()
    if not target.is_relative_to(root) or not target.exists():raise FileNotFoundError('Run is not present inside this evidence bundle.')
    return target
