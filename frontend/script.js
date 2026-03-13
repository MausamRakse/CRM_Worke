document.addEventListener('DOMContentLoaded', () => {

    // DOM refs
    const promptInput    = document.getElementById('prompt-input');
    const generateBtn    = document.getElementById('generate-btn');
    const loadingSpinner = document.getElementById('loading-spinner');
    const btnText        = document.querySelector('.btn-text');
    const statusMessage  = document.getElementById('status-message');
    const resultsSection = document.getElementById('results-section');
    const leadsGrid      = document.getElementById('leads-grid');
    const leadCount      = document.getElementById('lead-count');
    const downloadPdfBtn = document.getElementById('download-pdf-btn');

    if (downloadPdfBtn) {
        downloadPdfBtn.addEventListener('click', () => window.open('/api/download/pdf', '_blank'));
    }

    // ── Generate Leads ──────────────────────────────────────────────────────
    generateBtn.addEventListener('click', async () => {
        // Read all native <select> and <input> values
        const indVal  = document.getElementById('filter-industry').value.trim();
        const locVal  = document.getElementById('filter-location').value.trim();
        const jobVal  = document.getElementById('filter-job-title').value.trim();
        const sizeVal = document.getElementById('filter-company-size').value.trim();
        const kwVal   = document.getElementById('filter-keywords').value.trim();
        const limitVal = parseInt(document.getElementById('filter-limit').value) || 10;
        const query    = promptInput.value.trim();

        // Build typed arrays
        const industry_targets = indVal  ? [indVal]  : [];
        const locations        = locVal  ? [locVal]  : [];
        const job_titles       = jobVal  ? [jobVal]  : [];
        const company_sizes    = sizeVal ? [sizeVal] : [];
        const keywords         = kwVal ? kwVal.split(',').map(s => s.trim()).filter(Boolean) : [];

        if (!indVal && !locVal && !query) {
            showStatus('⚠️ Please choose at least an Industry or enter a prompt.', '#f59e0b');
            return;
        }

        const payload = { prompt: query, industry_targets, locations, job_titles, company_sizes, keywords, limit: limitVal };

        // --- UI loading state ---
        generateBtn.disabled = true;
        btnText.textContent  = 'Searching Apollo...';
        loadingSpinner.classList.remove('hidden');
        showStatus(
            `🔍 Querying Apollo for <strong>${indVal || 'all industries'}</strong>`
            + (locVal ? ` in <strong>${locVal}</strong>` : '')
            + '...',
            '#a78bfa'
        );
        resultsSection.classList.add('hidden');
        leadsGrid.innerHTML = '';

        try {
            const resp = await fetch('/api/leads', {
                method : 'POST',
                headers: { 'Content-Type': 'application/json' },
                body   : JSON.stringify(payload)
            });

            if (!resp.ok) {
                const errData = await resp.json();
                throw new Error(errData.detail || 'Server error');
            }

            const data  = await resp.json();
            const leads = data.leads || [];

            statusMessage.classList.add('hidden');
            displayLeads(leads);
            resultsSection.classList.remove('hidden');

        } catch (err) {
            console.error(err);
            const msg = err.message || '';
            const isCredits = msg.toLowerCase().includes('credit')
                           || msg.toLowerCase().includes('insufficient')
                           || msg.toLowerCase().includes('upgrade');

            if (isCredits) {
                statusMessage.innerHTML = `
                    <strong>⚠️ Apollo Credits Exhausted</strong><br>
                    Free plan credits ran out.<br>
                    <a href="https://app.apollo.io/#/settings/plans/upgrade" target="_blank"
                       style="color:#a78bfa;text-decoration:underline;">
                       👉 Upgrade Apollo plan here
                    </a>`;
            } else {
                statusMessage.innerHTML = `<strong>❌ Error:</strong> ${msg}`;
            }
            statusMessage.style.color = '#ef4444';
            statusMessage.classList.remove('hidden');
        } finally {
            generateBtn.disabled = false;
            btnText.textContent  = '⚡ Generate Leads';
            loadingSpinner.classList.add('hidden');
        }
    });

    function showStatus(html, color) {
        statusMessage.innerHTML = html;
        statusMessage.style.color = color;
        statusMessage.classList.remove('hidden');
    }

    // ── Render lead cards ───────────────────────────────────────────────────
    function displayLeads(leads) {
        leadCount.textContent = leads.length;

        if (leads.length === 0) {
            leadsGrid.innerHTML = `
                <div style="grid-column:1/-1;text-align:center;padding:3rem;color:#94a3b8;">
                    <div style="font-size:3rem;">🔍</div>
                    <h3 style="margin-top:1rem;">No leads found</h3>
                    <p style="margin-top:.5rem;">Try broader filters, a different industry, or remove the size limit.</p>
                </div>`;
            return;
        }

        leads.forEach((lead, i) => {
            const card = document.createElement('div');
            card.className = 'lead-card';
            card.style.animationDelay = `${i * 0.07}s`;

            let site = lead.website || '';
            if (site && site !== 'Unknown' && !site.startsWith('http')) site = 'https://' + site;
            const hasWebsite = site && site !== 'Unknown';

            let li = lead.linkedin || '';
            if (li && li !== 'Not provided' && !li.startsWith('http')) li = 'https://' + li;
            const hasLinkedin = li && li !== 'Not provided';

            const industry = (lead.industry || 'Unknown').replace(/&/g, '&amp;');
            const size     = lead.company_size && lead.company_size !== 'Unknown'
                              ? `${Number(lead.company_size).toLocaleString()} employees`
                              : 'Size unknown';

            card.innerHTML = `
                <div class="card-header">
                    <h3 class="company-name">${escHtml(lead.company_name || 'Unknown')}</h3>
                    <span class="industry-badge">${industry}</span>
                </div>
                <div class="card-body">
                    <div class="info-row">📍 <span>${escHtml(lead.location || 'Unknown')}</span></div>
                    <div class="info-row">👥 <span>${size}</span></div>
                    ${lead.email && lead.email !== 'Not provided'
                        ? `<div class="info-row">✉️ <span>${escHtml(lead.email)}</span></div>` : ''}
                    ${lead.phone && lead.phone !== 'Not provided'
                        ? `<div class="info-row">📞 <span>${escHtml(lead.phone)}</span></div>` : ''}
                </div>
                <div class="card-footer">
                    ${hasWebsite  ? `<a href="${site}" target="_blank" class="action-link site-link">🌐 Website</a>` : ''}
                    ${hasLinkedin ? `<a href="${li}"   target="_blank" class="action-link linkedin-link">🔗 LinkedIn</a>` : ''}
                </div>`;
            leadsGrid.appendChild(card);
        });
    }

    function escHtml(str) {
        return String(str)
            .replace(/&/g, '&amp;')
            .replace(/</g, '&lt;')
            .replace(/>/g, '&gt;')
            .replace(/"/g, '&quot;');
    }
});
