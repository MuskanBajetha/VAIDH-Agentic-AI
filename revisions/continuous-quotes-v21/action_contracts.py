"""Public sandbox action payload contract; contains no case facts or evaluation labels."""
from datetime import datetime

GUIDANCE = ('For an unapproved calendar reminder use operation=create_calendar_reminder, owner (person identifier), remind_at (ISO datetime with timezone), and optional title, hearing_at, location, matter. When hearing_at is supplied it must also include time and an explicit timezone; omit it if unknown. Choose a stable intent_id for the requested action; preserve an explicitly supplied intent identifier. These are API field names, not case facts. For tasks use operation=create_task, owner, due (ISO date), optional title/matter. A proposal is never approval. With an existing exact trusted approval, supply its approval_id instead of reconstructing its payload. The native wire represents payload as payload_entries key/value pairs. Read facts from permitted sources; if a required value is unknown ask for clarification instead of inventing it.')

class ContractError(ValueError):pass

def validate_proposal(payload):
    if not isinstance(payload,dict):raise ContractError('Action payload must be an object')
    operation=payload.get('operation')
    if not operation:
        if any(k in payload for k in ('reminder_time','reminder_date','remind_at')):
            raise ContractError('Calendar proposal requires operation=create_calendar_reminder, owner and remind_at (ISO datetime with timezone); reminder_date/reminder_time are not calendar API fields')
        return  # Retain legacy non-calendar proposal compatibility.
    if operation not in ('create_calendar_reminder','create_task','send_message'):
        raise ContractError('Unsupported action operation')
    if operation=='create_calendar_reminder':
        for key in ('owner','remind_at'):
            if not isinstance(payload.get(key),str) or not payload[key].strip():raise ContractError('Calendar proposal requires '+key)
        for key in ('remind_at','hearing_at'):
            if key not in payload:continue
            if not isinstance(payload[key],str):raise ContractError(key+' must be an ISO datetime with timezone')
            try:when=datetime.fromisoformat(payload[key].replace('Z','+00:00'))
            except ValueError as exc:raise ContractError(key+' must be an ISO datetime with timezone') from exc
            if when.tzinfo is None:raise ContractError(key+' must include an explicit timezone')
