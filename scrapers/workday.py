import logging
import requests
from urllib.parse import urlparse
from .utils import parse_relative_date, requests_post_resilient

logger = logging.getLogger(__name__)

def scrape_workday_company(company_name, base_url, keywords, location_filter="", timeout=8):
    jobs = []
    try:
        parsed = urlparse(base_url)
        domain = f"{parsed.scheme}://{parsed.netloc}"
        parts = [p for p in parsed.path.split('/') if p]
        portal = parts[-1] if parts else ""
        company = parsed.netloc.split('.')[0]
        
        api_url = f"{domain}/wday/cxs/{company}/{portal}/jobs"
        payload = {
            "appliedFacets": {},
            "limit": 30,
            "offset": 0,
            "searchText": keywords
        }
        headers = {
            "Content-Type": "application/json",
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        }
        res = requests_post_resilient(api_url, json=payload, headers=headers, timeout=timeout)
        if res.status_code == 200:
            data = res.json()
            for posting in data.get('jobPostings', []):
                title = posting.get('title', '')
                loc = posting.get('locationsText', 'N/A')
                
                if location_filter and location_filter.lower() not in loc.lower():
                    continue
                    
                external_path = posting.get('externalPath', '')
                apply_url = f"{domain}{parsed.path}{external_path}"
                posted_on = posting.get('postedOn', '')
                
                date_posted = ""
                date_unknown = True
                parsed_rel = parse_relative_date(posted_on)
                if parsed_rel:
                    date_posted = parsed_rel.isoformat()
                    date_unknown = False
                    
                jobs.append({
                    'title': title,
                    'company': company_name,
                    'location': loc,
                    'date_posted': date_posted,
                    'source': f"Workday — {company_name}",
                    'source_type': 'workday',
                    'apply_url': apply_url,
                    'date_unknown': date_unknown
                })
    except Exception as e:
        logger.error(f"Error scraping Workday for {company_name}: {e}")
    return jobs
