// Default Client Profile templates embedded for static deployment
const DEFAULT_CLIENTS = {
    "mounika": {
        "profile": {
            "name": "Mounika Yella",
            "subtitle": "Lead Automation Engineer",
            "email": "mounikayella1798@gmail.com",
            "phone": "+1 (469) 269-0429",
            "location": "Dallas, USA",
            "linkedin": "https://www.linkedin.com/in/mounika",
            "education": [
                { "degree": "Master of Science", "school": "USA University", "location": "USA" }
            ]
        },
        "text": "[PROFESSIONAL SUMMARY]\nLead Automation Engineer with 4+ years of experience supporting automation system validation, scenario testing, and process verification across manufacturing, life sciences, and EPC industrial environments. Proficient in Allen-Bradley ControlLogix, Siemens TIA Portal, and Ignition Perspective automation platforms, with hands-on execution of scenario-based testing, control logic validation, and multi-discipline project coordination. Delivers end-to-end automation project support from requirements definition through commissioning sign-off across concurrent production deployments. Seeking to apply industrial automation expertise and process optimization experience to drive simulation-driven manufacturing improvements.\n\n[TECHNICAL SKILLS]\nCore Automation & Process Validation: Functional testing, scenario testing, integration testing, system validation, UAT, FAT, SAT, smoke testing, regression testing, black-box testing, exploratory testing.\nAutomation Tools & Scripting: Python test scripting, Pytest, Robot Framework, Postman, REST API testing, Jenkins, Azure DevOps, Git, SoapUI.\nIndustrial Automation Platforms: Allen-Bradley ControlLogix, Siemens TIA Portal, Siemens S7-1200/1500, Ignition Perspective, FactoryTalk View SE, Siemens WinCC, AVEVA InTouch, DOPSoft.",
        "source_file": "Mounika.json"
    },
    "pravallika": {
        "profile": {
            "name": "Pravallika Boyapati",
            "subtitle": "Automation Test Engineer",
            "email": "bpravs17@gmail.com",
            "phone": "+1 (469) 213-0772",
            "location": "Dallas, USA",
            "linkedin": "https://www.linkedin.com/in/pravallika-chowdary-99363029a",
            "education": [
                { "degree": "Master of Science in Computer Engineering", "school": "University of Houston-Clear Lake", "location": "Houston, TX" }
            ]
        },
        "text": "[PROFESSIONAL SUMMARY]\nAutomation Test Engineer with 4+ years of experience specializing in validating industrial control systems, PLC/SCADA platforms, and embedded software before they go live. Proven track record eliminating defects at the FAT/SAT stage across manufacturing, oil & gas, and automotive environments. Proficient in Python, Pytest, JIRA, TestRail, and REST API testing, with hands-on expertise in Allen-Bradley, Siemens, and Ignition automation platforms.\n\n[TECHNICAL SKILLS]\nCore Testing: Functional testing, regression testing, integration testing, system testing, API testing, UAT, smoke testing, sanity testing, black-box testing, white-box testing, exploratory testing.\nTest Automation & Tools: Pytest, Robot Framework, Selenium, Python test scripting, Postman, SoapUI, REST API testing, Jenkins, Azure DevOps, Git.",
        "source_file": "pravallika_backup.json"
    },
    "somasekhar": {
        "profile": {
            "name": "Soma Sekhar Damerla",
            "subtitle": "Project Manager",
            "email": "sekhardamerla8@gmail.com",
            "phone": "+1 651 964 9573",
            "location": "Texas, USA",
            "linkedin": "https://www.linkedin.com/in/somasekhar",
            "education": [
                { "degree": "Master of Science in Management Information Systems", "school": "Concordia University", "location": "Minnesota, USA" }
            ]
        },
        "text": "[PROFESSIONAL SUMMARY]\nProject Manager with 6+ years of experience leading infrastructure, energy, facility, and construction projects across aviation, education, healthcare, commercial, and industrial sectors. Proven expertise in project planning, scheduling, budgeting, vendor management, procurement, stakeholder coordination, and regulatory compliance.\n\n[TECHNICAL SKILLS]\nProject Management: Project Planning, Project Execution, Project Lifecycle Management, Risk Management, Cost Control, Budget Management.\nScheduling & Tracking: Microsoft Project, Primavera P6, Critical Path Analysis, Resource Planning.",
        "source_file": "Soma.json"
    }
};

// State variables
let clients = {};
let activeClientId = null;
let tracker = {};
let currentJobs = [];
let isLocalMode = false;

// DOM elements
const clientsContainer = document.getElementById('clients-container');
const clientDetailsContent = document.getElementById('client-details-content');
const searchBtn = document.getElementById('search-btn');
const exportBtn = document.getElementById('export-btn');
const loading = document.getElementById('loading');
const tableWrapper = document.getElementById('table-wrapper');
const noResults = document.getElementById('no-results');
const resultsTbody = document.getElementById('results-tbody');
const resultsCountStr = document.getElementById('results-count');
const toast = document.getElementById('toast');
const toastMessage = document.getElementById('toast-message');
const clientFileInput = document.getElementById('client-file-input');

// Mode badge elements
const badgeDot = document.getElementById('badge-dot');
const badgeText = document.getElementById('badge-text');

// Stats elements
const statScraped = document.getElementById('stat-scraped');
const statApplied = document.getElementById('stat-applied');
const statClients = document.getElementById('stat-clients');
const statInterviewing = document.getElementById('stat-interviewing');

// Page load initialization
window.addEventListener('DOMContentLoaded', async () => {
    await checkApiMode();
    loadClients();
    loadTracker();
    restoreSearchInputs();
    restoreLastJobs();
    setupInputListeners();
});

// Detect if Flask backend is available
async function checkApiMode() {
    const isLocalHost = ['localhost', '127.0.0.1', '192.168.'].some(host => window.location.hostname.includes(host));
    
    try {
        const res = await fetch('/api/clients');
        if (res.ok) {
            isLocalMode = true;
            badgeDot.style.backgroundColor = 'var(--color-emerald)';
            badgeText.textContent = "Local Scraper Mode Active (Port 5000)";
            document.getElementById('action-note').textContent = 'Note: Under local mode, "Find Matching Jobs" runs the Python jobspy crawler on LinkedIn/Indeed.';
            return;
        }
    } catch (err) {
        console.warn("API check failed:", err);
    }
    
    if (isLocalHost) {
        isLocalMode = true;
        badgeDot.style.backgroundColor = 'var(--color-emerald)';
        badgeText.textContent = "Local Scraper Mode Active (Port 5000)";
        document.getElementById('action-note').textContent = 'Note: Under local mode, "Find Matching Jobs" runs the Python jobspy crawler on LinkedIn/Indeed.';
    } else {
        isLocalMode = false;
        badgeDot.style.backgroundColor = 'var(--color-purple)';
        badgeText.textContent = "Static Pages Mode Active (Offline)";
        document.getElementById('action-note').innerHTML = '<strong>Static Mode Warning:</strong> Job discovery crawler requires Python backend. Please use the purple <strong>"Google Careers Helper"</strong> to search direct portals!';
    }
}

// Save and restore search parameters from localStorage
function saveSearchInputs() {
    const inputs = {
        title: document.getElementById('job-title-input').value,
        location: document.getElementById('job-location-input').value,
        limit: document.getElementById('job-limit-input').value,
        days: document.getElementById('job-days-input').value,
        companies: document.getElementById('job-companies-input').value,
        sites: Array.from(document.querySelectorAll('input[name="site-name"]:checked')).map(cb => cb.value)
    };
    localStorage.setItem('jobstaffer_search_inputs', JSON.stringify(inputs));
}

function restoreSearchInputs() {
    const saved = localStorage.getItem('jobstaffer_search_inputs');
    if (!saved) return;
    try {
        const inputs = JSON.parse(saved);
        if (inputs.title !== undefined) document.getElementById('job-title-input').value = inputs.title;
        if (inputs.location !== undefined) document.getElementById('job-location-input').value = inputs.location;
        if (inputs.limit !== undefined) document.getElementById('job-limit-input').value = inputs.limit;
        if (inputs.days !== undefined) document.getElementById('job-days-input').value = inputs.days;
        if (inputs.companies !== undefined) document.getElementById('job-companies-input').value = inputs.companies;
        if (inputs.sites) {
            document.querySelectorAll('input[name="site-name"]').forEach(cb => {
                cb.checked = inputs.sites.includes(cb.value);
            });
            updateSelectAllCheckbox();
        }
    } catch (err) {
        console.error("Failed to restore search inputs:", err);
    }
}

function setupInputListeners() {
    const fields = ['job-title-input', 'job-location-input', 'job-limit-input', 'job-days-input', 'job-companies-input'];
    fields.forEach(id => {
        const el = document.getElementById(id);
        if (el) {
            const eventType = el.tagName === 'SELECT' ? 'change' : 'input';
            el.addEventListener(eventType, saveSearchInputs);
        }
    });
    document.querySelectorAll('input[name="site-name"]').forEach(cb => {
        cb.addEventListener('change', saveSearchInputs);
    });

    const loadAgenciesBtn = document.getElementById('load-agencies-btn');
    if (loadAgenciesBtn) {
        loadAgenciesBtn.addEventListener('click', loadStaffingAgencies);
        loadAgenciesBtn.addEventListener('keydown', (e) => {
            if (e.key === 'Enter' || e.key === ' ') {
                e.preventDefault();
                loadStaffingAgencies();
            }
        });
    }
}

function restoreLastJobs() {
    const saved = localStorage.getItem('jobstaffer_last_jobs');
    const savedSummary = localStorage.getItem('jobstaffer_last_summary');
    if (!saved) return;
    try {
        currentJobs = JSON.parse(saved);
        statScraped.textContent = currentJobs.length;
        if (savedSummary) {
            resultsCountStr.innerHTML = savedSummary;
        } else {
            resultsCountStr.textContent = `(${currentJobs.length} results)`;
        }
        if (currentJobs.length > 0) {
            renderTable(currentJobs);
            tableWrapper.style.display = 'block';
            exportBtn.style.display = 'block';
            noResults.style.display = 'none';
        }
    } catch (err) {
        console.error("Failed to restore last jobs:", err);
    }
}

// Handle user uploading client profile JSONs manually (Static Mode helper)
clientFileInput.addEventListener('change', (e) => {
    const file = e.target.files[0];
    if (!file) return;

    const reader = new FileReader();
    reader.onload = (event) => {
        try {
            const data = JSON.parse(event.target.result);
            let imported = 0;
            for (const key in data) {
                if (data[key].profile) {
                    clients[key] = {
                        profile: data[key].profile,
                        text: data[key].text || '',
                        source_file: file.name
                    };
                    imported++;
                }
            }
            if (imported > 0) {
                showToast(`Successfully imported ${imported} profiles!`);
                renderClientsList();
            } else {
                alert("Invalid JSON format. Make sure it contains profile object.");
            }
        } catch (err) {
            alert("Failed to parse JSON file.");
        }
    };
    reader.readAsText(file);
});

// Load clients from API (Local Mode) or templates (Static Mode)
async function loadClients() {
    if (isLocalMode) {
        try {
            const response = await fetch('/api/clients');
            clients = await response.json();
        } catch (err) {
            console.warn("API load failed, falling back to templates.");
            clients = { ...DEFAULT_CLIENTS };
        }
    } else {
        clients = { ...DEFAULT_CLIENTS };
    }
    renderClientsList();
}

// Render client list items
function renderClientsList() {
    const clientKeys = Object.keys(clients);
    statClients.textContent = clientKeys.length;

    if (clientKeys.length === 0) {
        clientsContainer.innerHTML = '<div class="no-data-msg">No client files loaded.</div>';
        return;
    }

    clientsContainer.innerHTML = '';
    clientKeys.forEach((key, index) => {
        const client = clients[key];
        const item = document.createElement('div');
        item.className = 'client-item' + (index === 0 ? ' active' : '');
        item.innerHTML = `
            <div class="client-name-row">
                <span class="client-name">${client.profile.name || key}</span>
                <span class="client-source-badge">${client.source_file || 'Imported'}</span>
            </div>
            <span class="client-title">${client.profile.subtitle || 'Client'}</span>
        `;
        
        item.addEventListener('click', () => {
            document.querySelectorAll('.client-item').forEach(el => el.classList.remove('active'));
            item.classList.add('active');
            selectClient(key);
        });

        clientsContainer.appendChild(item);
    });

    // Auto-select first client
    if (clientKeys.length > 0) {
        selectClient(clientKeys[0]);
    }
}

// Render selected client details
function selectClient(clientId) {
    activeClientId = clientId;
    const client = clients[clientId];
    if (!client) return;

    let html = `
        <div class="detail-group">
            <span class="detail-label">Full Name</span>
            <span class="detail-value" id="val-name">${client.profile.name || ''}</span>
            <button class="copy-btn" onclick="copyText('val-name')">Copy</button>
        </div>
        <div class="detail-group">
            <span class="detail-label">Email Address</span>
            <span class="detail-value" id="val-email">${client.profile.email || ''}</span>
            <button class="copy-btn" onclick="copyText('val-email')">Copy</button>
        </div>
        <div class="detail-group">
            <span class="detail-label">Phone</span>
            <span class="detail-value" id="val-phone">${client.profile.phone || ''}</span>
            <button class="copy-btn" onclick="copyText('val-phone')">Copy</button>
        </div>
        <div class="detail-group">
            <span class="detail-label">Location</span>
            <span class="detail-value" id="val-loc">${client.profile.location || ''}</span>
            <button class="copy-btn" onclick="copyText('val-loc')">Copy</button>
        </div>
    `;

    if (client.profile.linkedin) {
        html += `
            <div class="detail-group">
                <span class="detail-label">LinkedIn</span>
                <span class="detail-value" id="val-linkedin">${client.profile.linkedin}</span>
                <button class="copy-btn" onclick="copyText('val-linkedin')">Copy</button>
            </div>
        `;
    }

    if (client.text) {
        html += `
            <div class="detail-group resume-text">
                <span class="detail-label">Raw CV Text & Details</span>
                <button class="copy-btn" onclick="copyText('val-cv')">Copy CV</button>
                <div class="detail-value" id="val-cv">${client.text}</div>
            </div>
        `;
    }

    clientDetailsContent.innerHTML = html;
}

// Copy text helper
// Globally defined in index.html, but keep copy logic in main.js
function copyText(elementId) {
    const el = document.getElementById(elementId);
    if (!el) return;

    let textToCopy = el.textContent || el.innerText;
    
    navigator.clipboard.writeText(textToCopy).then(() => {
        const btn = el.parentElement.querySelector('.copy-btn');
        if (btn) {
            const originalText = btn.textContent;
            btn.textContent = 'Copied!';
            btn.classList.add('copied');
            setTimeout(() => {
                btn.textContent = originalText;
                btn.classList.remove('copied');
            }, 1500);
        }
        showToast("Copied to clipboard!");
    }).catch(err => {
        console.error('Failed to copy text: ', err);
    });
}

// Load application statuses from tracker API (Local) or LocalStorage (Static)
async function loadTracker() {
    if (isLocalMode) {
        try {
            const response = await fetch('/api/tracker');
            tracker = await response.json();
        } catch (err) {
            loadTrackerFromStorage();
        }
    } else {
        loadTrackerFromStorage();
    }
    updateStats();
    if (currentJobs.length > 0) {
        renderTable(currentJobs);
    }
}

function loadTrackerFromStorage() {
    const local = localStorage.getItem('jobstaffer_tracker');
    tracker = local ? JSON.parse(local) : {};
}

// Calculate and display stats
function updateStats() {
    const trackerValues = Object.values(tracker);
    const appliedCount = trackerValues.filter(t => t.status === 'Applied').length;
    const interviewingCount = trackerValues.filter(t => t.status === 'Interviewing').length;

    statApplied.textContent = appliedCount;
    statInterviewing.textContent = interviewingCount;
}

const STAFFING_AGENCIES = [
    "Robert Half", "Aerotek", "TEKsystems", "Randstad", "Kforce",
    "Brilliant", "PrideStaff", "Advantage Resourcing North America",
    "Richard, Wayne & Roberts", "Lofton Staffing Services",
    "Global Employment Solutions", "Staffmark Holdings",
    "Aston Carter", "PEAK Technical Staffing USA", "AccruePartners",
    "Bartech Group", "WinterWyman", "Planet Pharma", "Addison Group",
    "MATRIX Resources", "SNI Companies", "Boly Welch",
    "Reliance Staffing & Recruiting", "Kimco Staffing Services",
    "Abacus Group", "Mechanics Hub", "Rx relief", "Sparks Group",
    "Ultimate Staffing Services", "WSI - Workforce Strategies",
    "AtWork Group", "Frontline Source Group", "Software Specialists",
    "Incendia Partners", "LC Staffing", "TRC Staffing Services",
    "FutureStaff", "TriStarr", "Remedy Intelligent Staffing",
    "Helpmates Staffing Services", "MDI Group", "ExecuTeam Staffing",
    "Artisan for Hire", "Belcan", "TekPartners", "Motus Recruiting & Staffing",
    "EdgeLink", "Smart Resources", "ettain group", "ABR Employment Services",
    "Advanced Clinical", "The Judge Group", "Extension", "Vitamin T",
    "TheBestIRS", "OpTech", "Baker Tilly", "Alliance Solutions Group",
    "Protingent", "Careers In Nonprofits", "Nesco Resource", "Eliassen Group",
    "The BOSS Group", "DAVIS Companies", "DecisionPathHR", "Staffing Services",
    "Medix Staffing Solutions", "People Plus", "Weatherby Healthcare", "CompHealth"
];

function loadStaffingAgencies() {
    const compInput = document.getElementById('job-companies-input');
    if (compInput) {
        compInput.value = STAFFING_AGENCIES.join(', ');
        saveSearchInputs();
        showToast("Loaded 70 staffing agencies into override!");
    }
}

function selectKeyword(kw) {
    document.getElementById('job-title-input').value = kw;
    if (kw === 'Controls Engineer') {
        loadStaffingAgencies();
    }
    saveSearchInputs();
}

// Toast notification system
function showToast(message, type = 'success') {
    toastMessage.textContent = message;
    toast.style.borderLeftColor = type === 'success' ? 'var(--color-emerald)' : 'var(--color-rose)';
    toast.classList.add('show');
    setTimeout(() => {
        toast.classList.remove('show');
    }, 2500);
}

// Google Careers Search Helper
const googleHelperBtn = document.getElementById('google-helper-btn');
if (googleHelperBtn) {
    googleHelperBtn.addEventListener('click', () => {
        const search_term = document.getElementById('job-title-input').value.trim();
        const location = document.getElementById('job-location-input').value.trim();
        if (!search_term) {
            alert("Please enter a Job Title keyword to search.");
            return;
        }
        
        const query = `site:boards.greenhouse.io OR site:jobs.lever.co OR site:myworkdayjobs.com OR site:apply.workable.com "${search_term}" "${location}"`;
        const url = "https://www.google.com/search?q=" + encodeURIComponent(query);
        window.open(url, '_blank');
    });
}

// Select all / Unselect all sources logic
const selectAllSources = document.getElementById('select-all-sources');
const sourceCheckboxes = document.querySelectorAll('input[name="site-name"]');

if (selectAllSources) {
    selectAllSources.addEventListener('change', () => {
        const isChecked = selectAllSources.checked;
        sourceCheckboxes.forEach(cb => {
            cb.checked = isChecked;
        });
        saveSearchInputs();
    });
}

function updateSelectAllCheckbox() {
    if (!selectAllSources) return;
    const allChecked = Array.from(sourceCheckboxes).every(cb => cb.checked);
    selectAllSources.checked = allChecked;
}

// Job site crawl action
if (searchBtn) {
    searchBtn.addEventListener('click', async () => {
        if (!isLocalMode) {
            alert("Crawler requires local Python node. Please launch Flask server or use Google Careers Helper to find listings directly!");
            return;
        }

        const search_term = document.getElementById('job-title-input').value.trim();
        const location = document.getElementById('job-location-input').value.trim();
        const results_wanted = document.getElementById('job-limit-input').value;
        const days_ago = document.getElementById('job-days-input').value;
        const companiesText = document.getElementById('job-companies-input').value.trim();
        
        let target_companies = [];
        if (companiesText) {
            target_companies = companiesText.split(',').map(s => s.trim()).filter(s => s.length > 0);
        }

        // Get selected site checkboxes
        const selectedSites = [];
        document.querySelectorAll('input[name="site-name"]:checked').forEach(cb => {
            selectedSites.push(cb.value);
        });

        if (!search_term) {
            alert("Please enter a Job Title keyword to search.");
            return;
        }

        if (selectedSites.length === 0) {
            alert("Please select at least one search target site.");
            return;
        }

        // Show loading, hide table & empty panels
        searchBtn.disabled = true;
        loading.style.display = 'flex';
        tableWrapper.style.display = 'none';
        noResults.style.display = 'none';
        exportBtn.style.display = 'none';
        resultsCountStr.textContent = "(0 results)";

        try {
            const response = await fetch('/api/search', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    keywords: search_term,
                    location: location,
                    sources: selectedSites,
                    results_wanted: parseInt(results_wanted),
                    days_ago: parseInt(days_ago),
                    companies: target_companies
                })
            });

            if (!response.ok) {
                const errData = await response.json();
                throw new Error(errData.error || "Scraper engine returned an error status.");
            }

            const data = await response.json();
            currentJobs = data.results || [];
            const duplicatesRemoved = data.duplicates_removed || 0;
            const searchTimeMs = data.search_time_ms || 0;

            statScraped.textContent = currentJobs.length;
            resultsCountStr.innerHTML = `Found ${currentJobs.length} jobs &bull; ${duplicatesRemoved} duplicates removed &bull; Searched in ${(searchTimeMs / 1000).toFixed(1)}s &bull; Sources: ${selectedSites.join(', ')}`;
            localStorage.setItem('jobstaffer_last_jobs', JSON.stringify(currentJobs));
            localStorage.setItem('jobstaffer_last_summary', resultsCountStr.innerHTML);

            if (currentJobs.length === 0) {
                noResults.style.display = 'block';
                noResults.textContent = "No jobs found matching your criteria. Try adjusting keywords or selecting more boards.";
            } else {
                renderTable(currentJobs);
                tableWrapper.style.display = 'block';
                exportBtn.style.display = 'block';
            }

        } catch (err) {
            console.error("Crawl error:", err);
            noResults.style.display = 'block';
            noResults.innerHTML = `<span style="color: var(--color-rose); font-weight: 600;">Error running crawler:</span> ${err.message}`;
        } finally {
            searchBtn.disabled = false;
            loading.style.display = 'none';
        }
    });
}

// Render search results table
function renderTable(jobs) {
    resultsTbody.innerHTML = '';
    
    jobs.forEach(job => {
        const tr = document.createElement('tr');
        
        const jobUrl = job.apply_url || job.job_url || '#';
        const title = job.title || 'Untitled';
        const company = job.company || 'Unknown Company';
        const jobLoc = job.location || 'N/A';
        const datePosted = job.date_label || job.date_posted || 'N/A';
        const source = job.source || job.site || 'Indeed';
        const sourceType = job.source_type || 'indeed';

        // Look up status in tracker
        const jobTrack = tracker[jobUrl] || {};
        const currentStatus = jobTrack.status || 'Not Applied';
        const trackingClient = jobTrack.client_name || '';

        // Build Row HTML
        tr.innerHTML = `
            <td>
                <span class="badge badge-${sourceType.toLowerCase().replace(' ', '_')}">${source}</span>
            </td>
            <td>
                <div class="job-title-cell">
                    <span class="job-title">${title}</span>
                    <span class="job-company">${company}</span>
                </div>
            </td>
            <td><span style="font-size: 0.85rem; color: var(--text-secondary);">${jobLoc}</span></td>
            <td><span style="font-size: 0.85rem; font-family: 'JetBrains Mono', monospace; color: var(--text-muted);">${datePosted}</span></td>
            <td>
                <div style="display: flex; gap: 0.5rem; align-items: center;">
                    <a href="${jobUrl}" target="_blank" class="apply-btn" onclick="registerApplyClick('${jobUrl}', '${title.replace(/'/g, "\\'")}', '${company.replace(/'/g, "\\'")}')">
                        Apply
                        <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3"><line x1="7" y1="17" x2="17" y2="7"></line><polyline points="7 7 17 7 17 17"></polyline></svg>
                    </a>
                    <button class="btn-outline" style="padding: 6px 8px;" onclick="copyDirectLink('${jobUrl}', this)" title="Copy Link">
                        <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><path d="M10 13a5 5 0 0 0 7.54.54l3-3a5 5 0 0 0-7.07-7.07l-1.72 1.71"></path><path d="M14 11a5 5 0 0 0-7.54-.54l-3 3a5 5 0 0 0 7.07 7.07l1.71-1.71"></path></svg>
                    </button>
                </div>
            </td>
            <td>
                <select class="status-select ${getStatusClass(currentStatus)}" onchange="updateJobStatus('${jobUrl}', this.value, '${title.replace(/'/g, "\\'")}', '${company.replace(/'/g, "\\'")}')">
                    <option value="Not Applied" ${currentStatus === 'Not Applied' ? 'selected' : ''}>Not Applied</option>
                    <option value="Applied" ${currentStatus === 'Applied' ? 'selected' : ''}>Applied ${trackingClient ? `(${trackingClient})` : ''}</option>
                    <option value="Interviewing" ${currentStatus === 'Interviewing' ? 'selected' : ''}>Interviewing</option>
                    <option value="Rejected" ${currentStatus === 'Rejected' ? 'selected' : ''}>Rejected</option>
                </select>
            </td>
        `;

        resultsTbody.appendChild(tr);
    });
}

function copyDirectLink(url, btn) {
    navigator.clipboard.writeText(url).then(() => {
        const originalHtml = btn.innerHTML;
        btn.innerHTML = '✓';
        btn.style.borderColor = 'var(--color-emerald)';
        btn.style.color = 'var(--color-emerald)';
        setTimeout(() => {
            btn.innerHTML = originalHtml;
            btn.style.borderColor = '';
            btn.style.color = '';
        }, 1500);
        showToast("Link copied to clipboard!");
    }).catch(err => {
        console.error("Failed to copy link:", err);
    });
}

function getStatusClass(status) {
    switch(status) {
        case 'Applied': return 'applied';
        case 'Interviewing': return 'interviewing';
        case 'Rejected': return 'rejected';
        default: return 'not-applied';
    }
}

// Action when "Apply" button link is clicked
function registerApplyClick(jobUrl, title, company) {
    const currentStatus = tracker[jobUrl]?.status || 'Not Applied';
    if (currentStatus === 'Not Applied' && activeClientId) {
        updateJobStatus(jobUrl, 'Applied', title, company);
    }
}

// Post status update to server (Local) or save to localStorage (Static)
async function updateJobStatus(jobUrl, status, jobTitle, company) {
    const client = activeClientId ? clients[activeClientId] : null;
    const clientName = client ? client.profile.name : 'Unknown';

    if (isLocalMode) {
        try {
            const response = await fetch('/api/tracker', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    job_url: jobUrl,
                    client_id: activeClientId,
                    client_name: clientName,
                    status: status,
                    job_title: jobTitle,
                    company: company
                })
            });

            if (response.ok) {
                const result = await response.json();
                tracker = result.tracker;
                updateStats();
                showToast(`Status updated to: ${status}`);
                renderTable(currentJobs);
                return;
            }
        } catch (err) {
            console.warn("Failed to update status on server, writing to localStorage.");
        }
    }

    // Fallback: LocalStorage tracking
    tracker[jobUrl] = {
        client_id: activeClientId,
        client_name: clientName,
        status: status,
        job_title: jobTitle,
        company: company,
        updated_at: new Date().toISOString().slice(0, 19).replace('T', ' ')
    };
    localStorage.setItem('jobstaffer_tracker', JSON.stringify(tracker));
    updateStats();
    showToast(`Status updated to: ${status} (Local DB)`);
    renderTable(currentJobs);
}

// Export current table results to CSV
if (exportBtn) {
    exportBtn.addEventListener('click', () => {
        if (currentJobs.length === 0) return;

        let csvContent = "data:text/csv;charset=utf-8,";
        csvContent += "Source,Title,Company,Location,Date Posted,URL,Status,Client\n";

        currentJobs.forEach(job => {
            const source = job.source || job.site || '';
            const title = (job.title || '').replace(/"/g, '""');
            const company = (job.company || '').replace(/"/g, '""');
            const loc = (job.location || '').replace(/"/g, '""');
            const date = job.date_label || job.date_posted || '';
            const url = job.apply_url || job.job_url || '';
            
            const track = tracker[url] || {};
            const status = track.status || 'Not Applied';
            const client = track.client_name || '';

            csvContent += `"${source}","${title}","${company}","${loc}","${date}","${url}","${status}","${client}"\n`;
        });

        const encodedUri = encodeURI(csvContent);
        const link = document.createElement("a");
        link.setAttribute("href", encodedUri);
        
        const timestamp = new Date().toISOString().slice(0,10);
        link.setAttribute("download", `jobstaffer_search_${timestamp}.csv`);
        document.body.appendChild(link);
        link.click();
        document.body.removeChild(link);
    });
}
