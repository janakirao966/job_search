import logging
from .utils import requests_get_resilient

logger = logging.getLogger(__name__)

def scrape_greenhouse_company(company, keywords, timeout=8):
    jobs = []
    try:
        url = f"https://boards-api.greenhouse.io/v1/boards/{company}/jobs"
        res = requests_get_resilient(url, timeout=timeout)
        if res.status_code == 200:
            data = res.json()
            for job in data.get('jobs', []):
                title = job.get('title', '')
                if any(kw.lower() in title.lower() for kw in keywords.split()):
                    loc = job.get('location', {}).get('name', 'N/A')
                    apply_url = job.get('absolute_url', '')
                    updated_at = job.get('updated_at', '')
                    jobs.append({
                        'title': title,
                        'company': company.capitalize(),
                        'location': loc,
                        'date_posted': updated_at,
                        'source': f"Greenhouse — {company.capitalize()}",
                        'source_type': 'greenhouse',
                        'apply_url': apply_url,
                        'date_unknown': False if updated_at else True
                    })
    except Exception as e:
        logger.error(f"Error scraping Greenhouse for {company}: {e}")
    return jobs
