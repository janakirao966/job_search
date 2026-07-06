import logging
import time
import requests
from urllib.parse import urlparse
from .utils import parse_relative_date

logger = logging.getLogger(__name__)

USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"

def scrape_workday_company(company_name, base_url, keywords, location_filter="", timeout=10):
    """
    Scrape jobs from a Workday career portal using the CXS API.
    
    Workday requires a session cookie from the careers page before
    the CXS POST endpoint will accept requests. This function:
    1. GETs the careers page to establish a session with PLAY_SESSION cookie
    2. POSTs to /wday/cxs/{tenant}/{site}/jobs with search parameters
    3. Follows redirects to handle URL corrections automatically
    """
    jobs = []
    try:
        parsed = urlparse(base_url)
        domain = f"{parsed.scheme}://{parsed.netloc}"
        parts = [p for p in parsed.path.split('/') if p]
        # Filter out locale segments like 'en-US', 'fr-FR', etc.
        non_locale = [p for p in parts if not (len(p) == 5 and '-' in p)]
        portal = non_locale[-1] if non_locale else (parts[-1] if parts else "")
        company_slug = parsed.netloc.split('.')[0]
        
        # Step 1: Establish session with cookies
        session = requests.Session()
        session.headers.update({"User-Agent": USER_AGENT})
        
        try:
            page_res = session.get(base_url, timeout=timeout, allow_redirects=True)
        except requests.exceptions.RequestException as e:
            logger.warning(f"Workday session GET failed for {company_name}: {e}")
            return jobs
        
        # Handle redirects — some companies redirect to a different subdomain
        if page_res.url != base_url:
            final_parsed = urlparse(page_res.url)
            if final_parsed.netloc != parsed.netloc:
                domain = f"{final_parsed.scheme}://{final_parsed.netloc}"
                company_slug = final_parsed.netloc.split('.')[0]
            # Update portal from final URL path
            fparts = [p for p in final_parsed.path.split('/') if p]
            fnl = [p for p in fparts if not (len(p) == 5 and '-' in p)]
            if fnl:
                portal = fnl[-1]
        
        if page_res.status_code != 200:
            logger.warning(f"Workday page GET returned {page_res.status_code} for {company_name}")
            return jobs
        
        # Small delay to mimic browser behavior (Cloudflare bot protection)
        time.sleep(0.3)
        
        # Step 2: POST to CXS API with session cookies
        api_url = f"{domain}/wday/cxs/{company_slug}/{portal}/jobs"
        logger.info(f"Workday API URL for {company_name}: {api_url}")
        logger.info(f"Workday GET status for {company_name}: {page_res.status_code}, cookies: {list(session.cookies.keys())}")
        payload = {
            "appliedFacets": {},
            "limit": 20,
            "offset": 0,
            "searchText": keywords
        }
        headers = {
            "Content-Type": "application/json",
            "Accept": "application/json",
            "Referer": page_res.url,
        }
        
        try:
            res = session.post(api_url, json=payload, headers=headers, timeout=timeout)
        except requests.exceptions.RequestException as e:
            logger.warning(f"Workday API POST failed for {company_name}: {e}")
            return jobs
        
        if res.status_code == 200:
            data = res.json()
            for posting in data.get('jobPostings', []):
                title = posting.get('title', '')
                loc = posting.get('locationsText', 'N/A')
                
                if location_filter and location_filter.lower() not in loc.lower():
                    continue
                    
                external_path = posting.get('externalPath', '')
                apply_url = f"{domain}{parsed.path.rstrip('/')}/{external_path.lstrip('/')}" if external_path else base_url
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
                    'source': f"Workday \u2014 {company_name}",
                    'source_type': 'workday',
                    'apply_url': apply_url,
                    'date_unknown': date_unknown
                })
            logger.info(f"Workday scraped {len(jobs)} jobs from {company_name} (total available: {data.get('total', '?')})")
        else:
            logger.warning(f"Workday API returned {res.status_code} for {company_name}: {res.text[:200]}")
    except Exception as e:
        logger.error(f"Error scraping Workday for {company_name}: {e}")
    return jobs
