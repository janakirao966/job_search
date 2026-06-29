import re
from datetime import datetime, timezone, timedelta

def parse_date(date_str):
    if not date_str:
        return None
    # Strip milliseconds and timezone Z
    date_str = str(date_str).strip()
    date_str = re.sub(r'\.\d+Z$', 'Z', date_str)
    date_str = re.sub(r'\.\d+\+\d+:\d+$', '', date_str)
    for fmt in ('%Y-%m-%dT%H:%M:%SZ', '%Y-%m-%dT%H:%M:%S', '%Y-%m-%d %H:%M:%S', '%Y-%m-%d'):
        try:
            return datetime.strptime(date_str, fmt).replace(tzinfo=timezone.utc)
        except ValueError:
            continue
    return None

def parse_relative_date(rel_str):
    if not rel_str:
        return None
    rel_lower = rel_str.lower().strip()
    now = datetime.now(timezone.utc)
    
    if 'today' in rel_lower or 'just posted' in rel_lower or 'now' in rel_lower or 'hour' in rel_lower:
        return now
    if 'yesterday' in rel_lower:
        return now - timedelta(days=1)
    
    m = re.search(r'(\d+)\s+day', rel_lower)
    if m:
        return now - timedelta(days=int(m.group(1)))
    
    m = re.search(r'(\d+)\s+week', rel_lower)
    if m:
        return now - timedelta(days=int(m.group(1)) * 7)
        
    m = re.search(r'(\d+)\s+month', rel_lower)
    if m:
        return now - timedelta(days=int(m.group(1)) * 30)

    if '30+' in rel_lower or 'older' in rel_lower:
        return now - timedelta(days=35)
        
    return None
