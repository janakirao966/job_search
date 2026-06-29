import logging
from .utils import requests_get_resilient

logger = logging.getLogger(__name__)

def scrape_smartrecruiters_company(company, keywords, timeout=8):
    jobs = []
    try:
        url = f"https://api.smartrecruiters.com/v1/companies/{company}/postings"
        res = requests_get_resilient(url, timeout=timeout)
        if res.status_code == 200:
            data = res.json()
            for job in data.get('content', []):
                title = job.get('name', '')
                if any(kw.lower() in title.lower() for kw in keywords.split()):
                    loc_info = job.get('location', {})
                    loc = f"{loc_info.get('city', '')}, {loc_info.get('country', '')}".strip(', ')
                    job_id = job.get('id', '')
                    apply_url = f"https://jobs.smartrecruiters.com/{company}/{job_id}"
                    released_date = job.get('releasedDate', '')
                    jobs.append({
                        'title': title,
                        'company': company.capitalize(),
                        'location': loc or 'N/A',
                        'date_posted': released_date,
                        'source': f"SmartRecruiters — {company.capitalize()}",
                        'source_type': 'smartrecruiters',
                        'apply_url': apply_url,
                        'date_unknown': False if released_date else True
                    })
    except Exception as e:
        logger.error(f"Error scraping SmartRecruiters for {company}: {e}")
    return jobs
