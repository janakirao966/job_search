import logging
from .utils import requests_get_resilient
from datetime import datetime, timezone

logger = logging.getLogger(__name__)

def scrape_lever_company(company, keywords, timeout=8):
    jobs = []
    try:
        url = f"https://api.lever.co/v0/postings/{company}?mode=json"
        res = requests_get_resilient(url, timeout=timeout)
        if res.status_code == 200:
            data = res.json()
            for job in data:
                title = job.get('text', '')
                if any(kw.lower() in title.lower() for kw in keywords.split()):
                    loc = job.get('categories', {}).get('location', 'N/A')
                    apply_url = job.get('hostedUrl', '')
                    created_at = job.get('createdAt')
                    date_posted = ""
                    if created_at:
                        date_posted = datetime.fromtimestamp(created_at / 1000.0, timezone.utc).isoformat()
                    jobs.append({
                        'title': title,
                        'company': company.capitalize(),
                        'location': loc,
                        'date_posted': date_posted,
                        'source': f"Lever — {company.capitalize()}",
                        'source_type': 'lever',
                        'apply_url': apply_url,
                        'date_unknown': False if date_posted else True
                    })
    except Exception as e:
        logger.error(f"Error scraping Lever for {company}: {e}")
    return jobs
