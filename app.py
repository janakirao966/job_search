import os
import re
import json
import logging
import requests
import time
from urllib.parse import urlparse
from datetime import datetime, timedelta, timezone
from concurrent.futures import ThreadPoolExecutor, as_completed
from flask import Flask, request, jsonify, render_template, send_from_directory
import pandas as pd

from scrapers import (
    scrape_greenhouse_company,
    scrape_lever_company,
    scrape_smartrecruiters_company,
    scrape_workday_company,
    scrape_workable_company,
    scrape_jobspy
)
from scrapers.utils import parse_date, parse_relative_date

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__, template_folder='.', static_folder='static')

PORT = 5000
DATA_DIR = os.path.dirname(os.path.abspath(__file__))
TRACKER_PATH = os.path.join(DATA_DIR, 'tracker.json')

def load_tracker():
    if os.path.exists(TRACKER_PATH):
        try:
            with open(TRACKER_PATH, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            logger.error(f"Error loading tracker: {e}")
            return {}
    return {}

def save_tracker(tracker_data):
    try:
        with open(TRACKER_PATH, 'w', encoding='utf-8') as f:
            json.dump(tracker_data, f, indent=2, ensure_ascii=False)
        return True
    except Exception as e:
        logger.error(f"Error saving tracker: {e}")
        return False

def discover_clients():
    """Scan the parent directory for client JSON profiles."""
    clients = {}
    parent_dir = os.path.dirname(DATA_DIR)
    
    try:
        for file in os.listdir(parent_dir):
            if file.endswith('.json') and file != 'tracker.json' and file != 'package.json':
                full_path = os.path.join(parent_dir, file)
                try:
                    with open(full_path, 'r', encoding='utf-8') as f:
                        data = json.load(f)
                        for client_key, client_data in data.items():
                            if isinstance(client_data, dict) and 'profile' in client_data:
                                clients[client_key] = {
                                    'profile': client_data.get('profile', {}),
                                    'text': client_data.get('text', ''),
                                    'source_file': file
                                }
                except Exception as e:
                    logger.error(f"Error parsing profile file {file}: {e}")
    except Exception as e:
        logger.error(f"Error scanning for profiles: {e}")
    
    if not clients:
        try:
            for file in os.listdir(DATA_DIR):
                if file.endswith('.json') and file != 'tracker.json':
                    full_path = os.path.join(DATA_DIR, file)
                    with open(full_path, 'r', encoding='utf-8') as f:
                        data = json.load(f)
                        for client_key, client_data in data.items():
                            if isinstance(client_data, dict) and 'profile' in client_data:
                                clients[client_key] = {
                                    'profile': client_data.get('profile', {}),
                                    'text': client_data.get('text', ''),
                                    'source_file': file
                                }
        except Exception as e:
            logger.error(f"Error scanning local dir for profiles: {e}")
            
    return clients

@app.route('/')
def home():
    return render_template('index.html')

@app.route('/api/clients', methods=['GET'])
def get_clients():
    clients = discover_clients()
    return jsonify(clients)

@app.route('/api/tracker', methods=['GET', 'POST'])
def tracker_api():
    tracker = load_tracker()
    
    if request.method == 'POST':
        data = request.json
        job_url = data.get('job_url')
        client_id = data.get('client_id')
        client_name = data.get('client_name')
        status = data.get('status', 'Not Applied')
        job_title = data.get('job_title')
        company = data.get('company')
        
        if not job_url:
            return jsonify({'error': 'Missing job_url'}), 400
            
        tracker[job_url] = {
            'client_id': client_id,
            'client_name': client_name,
            'status': status,
            'job_title': job_title,
            'company': company,
            'updated_at': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        }
        
        if save_tracker(tracker):
            return jsonify({'success': True, 'tracker': tracker})
        else:
            return jsonify({'error': 'Failed to save status'}), 500
            
    return jsonify(tracker)

COMPANIES_PATH = os.path.join(DATA_DIR, 'companies.json')

def load_companies():
    if os.path.exists(COMPANIES_PATH):
        try:
            with open(COMPANIES_PATH, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            logger.error(f"Error loading companies: {e}")
    return {}

def normalize_string(s):
    if not s:
        return ""
    return re.sub(r'[^a-z0-9]', '', s.lower().strip())


@app.route('/api/search', methods=['POST'])
def search_jobs():
    data = request.json or {}
    start_time = time.time()
    
    # Support both old and new PRD API schemas
    keywords = data.get('keywords') or data.get('search_term') or 'Test Engineer'
    location = data.get('location', '')
    sources = data.get('sources') or data.get('site_names') or ['indeed', 'linkedin']
    
    # Normalize days_ago/hours_old
    days_ago = data.get('days_ago')
    if days_ago is None:
        hours_old = data.get('hours_old')
        days_ago = int(hours_old / 24) if hours_old else 3
    else:
        days_ago = int(days_ago)
        
    results_wanted = int(data.get('results_wanted', 30))
    
    # Determine target companies
    override_companies = data.get('companies', [])
    companies_cfg = load_companies()
    
    # Determine lists of companies per portal
    greenhouse_cfg = companies_cfg.get('greenhouse', [])
    lever_cfg = companies_cfg.get('lever', [])
    smartrecruiters_cfg = companies_cfg.get('smartrecruiters', [])
    
    # Workable custom list discovery
    workable_cfg = list(companies_cfg.get('workable', []))
    for c in companies_cfg.get('custom', []):
        if c.get('ats', '').lower() == 'workable':
            parsed_url = urlparse(c.get('url', ''))
            parts = [p for p in parsed_url.path.split('/') if p]
            if parts:
                slug = parts[0]
                if slug not in workable_cfg:
                    workable_cfg.append(slug)

    # Route override companies to their respective portals
    if override_companies:
        greenhouse_list = [c for c in override_companies if c.lower() in [g.lower() for g in greenhouse_cfg]]
        lever_list = [c for c in override_companies if c.lower() in [l.lower() for l in lever_cfg]]
        smartrecruiters_list = [c for c in override_companies if c.lower() in [s.lower() for s in smartrecruiters_cfg]]
        workable_list = [c for c in override_companies if c.lower() in [w.lower() for w in workable_cfg]]
        
        # If a company doesn't match any standard list but is explicitly typed, let's keep it as fallback for Greenhouse/Lever
        all_known_slugs = set([g.lower() for g in greenhouse_cfg] + [l.lower() for l in lever_cfg] + [s.lower() for s in smartrecruiters_cfg] + [w.lower() for w in workable_cfg])
        for c in override_companies:
            if c.lower() not in all_known_slugs:
                if 'greenhouse' in sources:
                    greenhouse_list.append(c)
    else:
        greenhouse_list = greenhouse_cfg
        lever_list = lever_cfg
        smartrecruiters_list = smartrecruiters_cfg
        workable_list = workable_cfg
    
    workday_list = companies_cfg.get('workday', [])
    if 'workday' in sources and override_companies:
        workday_list = [w for w in workday_list if any(c.lower() in w['company'].lower() for c in override_companies)]
        
    logger.info(f"Search query: keywords='{keywords}' location='{location}' days_ago={days_ago} sources={sources}")
    
    all_jobs = []
    errors = []
    
    # Thread pool for parallel scraping with 10s timeout
    with ThreadPoolExecutor(max_workers=25) as executor:
        futures = {}
        
        # 1. Jobspy broad boards
        jobspy_sites = [s for s in sources if s in ['indeed', 'linkedin', 'zip_recruiter', 'glassdoor']]
        if jobspy_sites:
            if override_companies and len(override_companies) <= 5:
                for company in override_companies:
                    comp_query = f"{keywords} company:\"{company}\""
                    futures[executor.submit(scrape_jobspy, jobspy_sites, comp_query, location, results_wanted, days_ago)] = f"jobspy:{company}"
            elif override_companies and len(override_companies) > 5:
                # If there are many companies, chunk them to construct boolean OR queries
                # E.g. "Keywords ("Company A" OR "Company B" ...)"
                # This ensures we only retrieve relevant listings without spamming 70+ requests.
                chunk_size = 10
                chunks = [override_companies[i:i + chunk_size] for i in range(0, len(override_companies), chunk_size)]
                for idx, chunk in enumerate(chunks):
                    or_clause = " OR ".join([f'"{c}"' for c in chunk if c])
                    comp_query = f"{keywords} ({or_clause})"
                    futures[executor.submit(scrape_jobspy, jobspy_sites, comp_query, location, results_wanted, days_ago)] = f"jobspy:chunk_{idx}"
            else:
                futures[executor.submit(scrape_jobspy, jobspy_sites, keywords, location, results_wanted, days_ago)] = "jobspy"
            
        # 2. Greenhouse portals
        if 'greenhouse' in sources:
            for company in greenhouse_list:
                futures[executor.submit(scrape_greenhouse_company, company, keywords)] = f"greenhouse:{company}"
                
        # 3. Lever portals
        if 'lever' in sources:
            for company in lever_list:
                futures[executor.submit(scrape_lever_company, company, keywords)] = f"lever:{company}"
                
        # 4. SmartRecruiters portals
        if 'smartrecruiters' in sources:
            for company in smartrecruiters_list:
                futures[executor.submit(scrape_smartrecruiters_company, company, keywords)] = f"smartrecruiters:{company}"
                
        # 5. Workable portals
        if 'workable' in sources:
            for company in workable_list:
                futures[executor.submit(scrape_workable_company, company, keywords)] = f"workable:{company}"
                
        # 6. Workday portals
        if 'workday' in sources:
            for w_item in workday_list:
                comp_name = w_item['company']
                base_url = w_item['url']
                futures[executor.submit(scrape_workday_company, comp_name, base_url, keywords, location)] = f"workday:{comp_name}"
                
        # Gather results with timeout
        for future in as_completed(futures):
            source_tag = futures[future]
            try:
                result = future.result(timeout=25)
                if result:
                    if source_tag.startswith("jobspy:chunk_"):
                        norm_overrides = [normalize_string(c) for c in override_companies if c]
                        filtered_res = []
                        for job in result:
                            job_comp = normalize_string(job.get('company', ''))
                            if job_comp and any(o in job_comp or job_comp in o for o in norm_overrides):
                                filtered_res.append(job)
                        logger.info(f"Chunk search {source_tag} found {len(result)} jobs; filtered down to {len(filtered_res)} matching specified companies.")
                        all_jobs.extend(filtered_res)
                    else:
                        all_jobs.extend(result)
            except Exception as e:
                logger.error(f"Source {source_tag} timed out or failed: {e}")
                errors.append({'source': source_tag, 'message': str(e)})

    # Recency filtering
    cutoff_date = datetime.now(timezone.utc) - timedelta(days=days_ago)
    filtered_jobs = []
    for job in all_jobs:
        if job.get('date_unknown'):
            if days_ago >= 30:
                filtered_jobs.append(job)
        else:
            p_date = parse_date(job.get('date_posted', ''))
            if p_date and p_date >= cutoff_date:
                filtered_jobs.append(job)
            elif not p_date:
                filtered_jobs.append(job)

    # Deduplication logic
    unique_jobs = {}
    duplicates_removed = 0
    
    def get_source_priority(job):
        st = job.get('source_type', '')
        if st in ['greenhouse', 'lever', 'workday', 'smartrecruiters', 'workable']:
            return 1
        return 2

    filtered_jobs.sort(key=get_source_priority)

    for job in filtered_jobs:
        title_norm = normalize_string(job.get('title', ''))
        company_norm = normalize_string(job.get('company', ''))
        loc_norm = normalize_string(job.get('location', ''))
        
        dup_key = f"{title_norm}_{company_norm}_{loc_norm}"
        
        if dup_key in unique_jobs:
            duplicates_removed += 1
            if get_source_priority(job) < get_source_priority(unique_jobs[dup_key]):
                unique_jobs[dup_key] = job
        else:
            unique_jobs[dup_key] = job

    # Format output dates to human readable labels
    final_results = list(unique_jobs.values())
    now = datetime.now(timezone.utc)
    for job in final_results:
        rel_label = "Posted date unknown"
        p_date = parse_date(job.get('date_posted', ''))
        if p_date:
            diff = now - p_date
            if diff.days == 0:
                hours = int(diff.seconds / 3600)
                if hours == 0:
                    rel_label = "Posted just now"
                elif hours == 1:
                    rel_label = "Posted 1 hour ago"
                else:
                    rel_label = f"Posted {hours} hours ago"
            elif diff.days == 1:
                rel_label = "Posted yesterday"
            else:
                rel_label = f"Posted {diff.days} days ago"
        job['date_label'] = rel_label

    # Sort final results by date (newest first)
    def get_sort_key(job):
        p_date = parse_date(job.get('date_posted', ''))
        return p_date.timestamp() if p_date else 0

    final_results.sort(key=get_sort_key, reverse=True)

    search_time_ms = int((time.time() - start_time) * 1000)
    
    response_payload = {
        "total": len(final_results),
        "duplicates_removed": duplicates_removed,
        "search_time_ms": search_time_ms,
        "results": final_results,
        "errors": errors
    }
    
    # If old frontend calls this, return direct list for compatibility
    if 'search_term' in data:
        old_format_list = []
        for r in final_results:
            old_format_list.append({
                'title': r['title'],
                'company': r['company'],
                'location': r['location'],
                'date_posted': r['date_label'],
                'site': r['source_type'].upper() if r['source_type'] in ['indeed', 'linkedin'] else r['source_type'].capitalize(),
                'job_url': r['apply_url']
            })
        return jsonify(old_format_list)
        
    return jsonify(response_payload)

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    print(f"Starting JobStaffer Dashboard on port {port}")
    app.run(host='0.0.0.0', port=port, debug=True)
