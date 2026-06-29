import logging
from .utils import parse_date, parse_relative_date

logger = logging.getLogger(__name__)

def scrape_jobspy(site_names, keywords, location, results_wanted, days_ago, timeout=10):
    jobs_list = []
    try:
        from jobspy import scrape_jobs
        jobs = scrape_jobs(
            site_name=site_names,
            search_term=keywords,
            location=location,
            results_wanted=results_wanted,
            hours_old=days_ago * 24,
            country_indeed="USA"
        )
        if jobs is not None and not jobs.empty:
            jobs = jobs.fillna("")
            for _, row in jobs.iterrows():
                site = row.get('site', 'Indeed')
                title = row.get('title', '')
                company = row.get('company', '')
                loc = row.get('location', '')
                date_val = row.get('date_posted', '')
                apply_url = row.get('job_url', '')
                
                date_posted = ""
                date_unknown = True
                if date_val:
                    if hasattr(date_val, 'strftime'):
                        date_posted = date_val.strftime('%Y-%m-%dT%H:%M:%SZ')
                        date_unknown = False
                    else:
                        parsed_d = parse_date(str(date_val)) or parse_relative_date(str(date_val))
                        if parsed_d:
                            date_posted = parsed_d.isoformat()
                            date_unknown = False
                        else:
                            date_posted = str(date_val)
                            
                jobs_list.append({
                    'title': title,
                    'company': company,
                    'location': loc,
                    'date_posted': date_posted,
                    'source': site,
                    'source_type': site.lower().replace(' ', '_'),
                    'apply_url': apply_url,
                    'date_unknown': date_unknown
                })
    except Exception as e:
        logger.error(f"Error scraping jobspy: {e}")
    return jobs_list
