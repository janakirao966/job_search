import logging
from .utils import requests_get_resilient
from .utils import parse_date

logger = logging.getLogger(__name__)

def scrape_workable_company(company, keywords, timeout=8):
    jobs = []
    try:
        url = f"https://apply.workable.com/api/v1/widget/accounts/{company}"
        res = requests_get_resilient(url, timeout=timeout)
        if res.status_code == 200:
            data = res.json()
            for job in data.get('jobs', []):
                title = job.get('title', '')
                if any(kw.lower() in title.lower() for kw in keywords.split()):
                    loc = job.get('location', {}).get('city', 'N/A')
                    shortcode = job.get('shortcode', '')
                    apply_url = f"https://apply.workable.com/{company}/j/{shortcode}/"
                    published = job.get('published', '')
                    date_posted = ""
                    date_unknown = True
                    if published:
                        parsed_d = parse_date(published)
                        if parsed_d:
                            date_posted = parsed_d.isoformat()
                            date_unknown = False
                        else:
                            date_posted = published
                    jobs.append({
                        'title': title,
                        'company': company.capitalize(),
                        'location': loc,
                        'date_posted': date_posted,
                        'source': f"Workable — {company.capitalize()}",
                        'source_type': 'workable',
                        'apply_url': apply_url,
                        'date_unknown': date_unknown
                    })
    except Exception as e:
        logger.error(f"Error scraping Workable for {company}: {e}")
    return jobs
