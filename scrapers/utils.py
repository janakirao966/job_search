import re
import time
import logging
import requests
from datetime import datetime, timezone, timedelta

logger = logging.getLogger(__name__)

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

def requests_get_resilient(url, headers=None, timeout=8, max_retries=3, backoff_factor=2):
    """
    Wrapper for requests.get that retries on transient errors (429, 5xx) and connection errors.
    """
    delay = 1
    for attempt in range(max_retries):
        try:
            res = requests.get(url, headers=headers, timeout=timeout)
            if res.status_code in (429, 500, 502, 503, 504):
                if attempt == max_retries - 1:
                    return res
                logger.warning(f"GET Request failed with status {res.status_code} for {url}. Retrying in {delay}s...")
                time.sleep(delay)
                delay *= backoff_factor
                continue
            return res
        except (requests.exceptions.RequestException, requests.exceptions.Timeout) as e:
            if attempt == max_retries - 1:
                raise e
            logger.warning(f"GET Request failed with error: {e} for {url}. Retrying in {delay}s...")
            time.sleep(delay)
            delay *= backoff_factor

def requests_post_resilient(url, json=None, headers=None, timeout=8, max_retries=3, backoff_factor=2):
    """
    Wrapper for requests.post that retries on transient errors (429, 5xx) and connection errors.
    """
    delay = 1
    for attempt in range(max_retries):
        try:
            res = requests.post(url, json=json, headers=headers, timeout=timeout)
            if res.status_code in (429, 500, 502, 503, 504):
                if attempt == max_retries - 1:
                    return res
                logger.warning(f"POST Request failed with status {res.status_code} for {url}. Retrying in {delay}s...")
                time.sleep(delay)
                delay *= backoff_factor
                continue
            return res
        except (requests.exceptions.RequestException, requests.exceptions.Timeout) as e:
            if attempt == max_retries - 1:
                raise e
            logger.warning(f"POST Request failed with error: {e} for {url}. Retrying in {delay}s...")
            time.sleep(delay)
            delay *= backoff_factor
