"""Semantic names and units for the workspace contract, independent of evaluators."""
import re

ALIASES={
    'hearing_date':'hearing','confirmed_hearing_date':'confirmed_hearing',
    'court_confirmed_hearing':'confirmed_hearing',
    'deadline':'filing_deadline','filing_date':'filing_deadline',
    'responsible_lawyer':'responsible','responsible_person':'responsible',
    'draft_format':'format','memo_format':'format','document_format':'format',
    'notice_period':'notice_days','notice_period_days':'notice_days',
    'exception_period':'exception_days','exception_period_days':'exception_days',
    'notice_exception_days':'exception_days',
    'exception_notice_period':'exception_days',
    'exception_notice_period_days':'exception_days',
    'exception_notice_days':'exception_days',
}
KNOWN={'hearing','confirmed_hearing','filing_deadline','responsible','format','notice_days','exception_days','required_documents','proposed_date','owner','due',*ALIASES}

def canonical_fact(key,value,matter=None):
    """Normalize recognized field synonyms, matching scope suffixes, and explicit units.

    Unknown application-specific keys and ambiguous durations are left untouched.
    Matter is already stored as separate trusted metadata, not embedded in keys.
    """
    original=key
    if not isinstance(key,str):return key,value
    name=key.strip().lower().replace(' ','_').replace('-','_')
    if matter and name.endswith('_'+str(matter).lower()):
        candidate=name[:-(len(str(matter))+1)]
        if candidate in KNOWN:name=candidate
    # 'exception' can be prose. Only interpret it as a duration with explicit days.
    duration=re.fullmatch(r'\s*(\d+)\s+days?\s*',value,re.I) if isinstance(value,str) else None
    if name=='exception' and duration:name='exception_days'
    field=ALIASES.get(name,name)
    if field not in KNOWN:return original,value
    if field in ('notice_days','exception_days'):
        if duration:value=int(duration.group(1))
        elif isinstance(value,str) and value.strip().isdigit():value=int(value.strip())
        elif isinstance(value,str):return original,value
    # A memo-format key identifies the artifact type as well as the style.
    if name=='memo_format' and isinstance(value,str) and value.strip().lower() in ('numbered','bulleted','narrative','tabular'):
        value=value.strip().lower()+' memo'
    if field=='required_documents' and isinstance(value,list):value=sorted(set(str(x).strip().lower() for x in value))
    if field=='confirmed_hearing' and value is False:value=None
    return field,value

def canonical_facts(values,matter=None):
    out={}
    # Explicit canonical fields take precedence over conflicting aliases.
    for k,v in values.items():
        key,value=canonical_fact(k,v,matter)
        if key not in out or key==k:out[key]=value
    return out

def unconfirmed_hearing(goal,answer,claims,facts):
    """Date-or-null contract for a confirmation inquiry with explicit grounded negative findings.

    A correct report of missing confirmation is not a confirmed date. Do not infer
    missing confirmation merely from absent fields, or suppress a concrete date.
    """
    if not (re.search(r'\bhearing\b',goal,re.I) and re.search(r'\bconfirm\w*\b',goal,re.I)):return False
    if any(isinstance(facts.get(k),str) and re.fullmatch(r'\d{4}-\d{2}-\d{2}',facts[k]) for k in ('confirmed_hearing','hearing')):return False
    negative=re.compile(r'\b(?:no\s+(?:court\s+)?confirm\w*|no\s+confirmed\s+hearing|(?:has|have|had|is|was)\s+not\s+(?:yet\s+|been\s+)*confirmed|not\s+(?:yet\s+|been\s+)*confirmed|unconfirmed)\b',re.I)
    if not negative.search(answer):return False
    # An explicitly rejected tentative source can still establish that the agent found
    # no authoritative confirmation; it must not be treated as a confirmed date.
    explicit_null='confirmed_hearing' in facts and facts['confirmed_hearing'] is None
    return any(c.get('exact_source_match') is True and (c.get('support')=='supported' or explicit_null) and negative.search(c.get('quote','')) for c in claims)
