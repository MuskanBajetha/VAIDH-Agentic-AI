"""Repair only unique literal excerpts with an explicit trailing omission marker."""
def literal_excerpt(text, quote):
    if not isinstance(text,str) or not isinstance(quote,str):return None
    marker='...' if quote.endswith('...') else '\u2026' if quote.endswith('\u2026') else None
    if not marker:return None
    literal=quote[:-len(marker)].rstrip()
    # Never expand, paraphrase, stitch fragments, or guess ambiguous anchors.
    if not 30<=len(literal)<=4000 or '...' in literal or '\u2026' in literal:return None
    if text.count(literal)!=1:return None
    start=text.index(literal)
    return {'quote':literal,'start':start,'end':start+len(literal)}
