document.addEventListener('DOMContentLoaded', () => {
    const promptInput = document.getElementById('prompt-input');
    const generateBtn = document.getElementById('generate-btn');
    const loadingSpinner = document.getElementById('loading-spinner');
    const btnText = document.querySelector('.btn-text');
    const statusMessage = document.getElementById('status-message');
    const resultsSection = document.getElementById('results-section');
    const leadsGrid = document.getElementById('leads-grid');
    const leadCount = document.getElementById('lead-count');

    const downloadPdfBtn = document.getElementById('download-pdf-btn');

    // Focus input on load
    promptInput.focus();

    if (downloadPdfBtn) {
        downloadPdfBtn.addEventListener('click', () => {
            window.open('http://127.0.0.1:8000/api/download/pdf', '_blank');
        });
    }

    generateBtn.addEventListener('click', async () => {
        const query = promptInput.value.trim();
        
        // Collect explicit filters
        const indVal = document.getElementById('filter-industry').value.trim();
        const locVal = document.getElementById('filter-location').value.trim();
        const jobVal = document.getElementById('filter-job-title').value.trim();
        const sizeVal = document.getElementById('filter-company-size').value.trim();
        const keywordVal = document.getElementById('filter-keywords').value.trim();
        const limitVal = parseInt(document.getElementById('filter-limit').value.trim());

        const industry_targets = indVal ? indVal.split(',').map(s => s.trim()) : [];
        const locations = locVal ? locVal.split(',').map(s => s.trim()) : [];
        const job_titles = jobVal ? jobVal.split(',').map(s => s.trim()) : [];
        const company_sizes = sizeVal ? sizeVal.split(',').map(s => s.trim()) : [];
        const keywords = keywordVal ? keywordVal.split(',').map(s => s.trim()) : [];
        
        // If neither query nor explicit filters are provided, show error
        if (!query && !indVal && !locVal && !jobVal && !sizeVal && !keywordVal) {
            promptInput.style.borderColor = '#ef4444';
            setTimeout(() => promptInput.style.borderColor = '', 1500);
            return;
        }

        const payload = {
            prompt: query,
            industry_targets,
            locations,
            job_titles,
            company_sizes,
            keywords
        };
        
        if (!isNaN(limitVal) && limitVal > 0) {
            payload.limit = limitVal;
        }

        // UI Loading State
        generateBtn.disabled = true;
        btnText.textContent = 'Processing Request...';
        loadingSpinner.classList.remove('hidden');
        statusMessage.textContent = 'Analyzing prompt & probing Apollo network (might take a few seconds due to API limits)...';
        statusMessage.classList.remove('hidden');
        resultsSection.classList.add('hidden');
        leadsGrid.innerHTML = '';

        try {
            // Call our FastAPI backend
            const response = await fetch('http://127.0.0.1:8000/api/leads', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify(payload)
            });

            if (!response.ok) {
                const errData = await response.json();
                throw new Error(errData.detail || 'Failed to fetch from the server');
            }

            const data = await response.json();
            const leads = data.leads || [];
            
            // UI Success State
            displayLeads(leads);
            
            statusMessage.classList.add('hidden');
            resultsSection.classList.remove('hidden');
            
        } catch (error) {
            console.error(error);
            statusMessage.textContent = `Error: ${error.message}. Make sure your python backend is running.`;
            statusMessage.style.color = '#ef4444';
        } finally {
            generateBtn.disabled = false;
            btnText.textContent = 'Generate Leads';
            loadingSpinner.classList.add('hidden');
        }
    });

    function displayLeads(leads) {
        leadCount.textContent = leads.length;
        
        if (leads.length === 0) {
            leadsGrid.innerHTML = `
                <div style="grid-column: 1 / -1; text-align: center; padding: 3rem; color: #94a3b8;">
                    <h3>No leads found for that target.</h3>
                    <p>Try adjusting your prompt filters.</p>
                </div>
            `;
            return;
        }

        leads.forEach((lead, index) => {
            const card = document.createElement('div');
            card.className = 'lead-card';
            card.style.animationDelay = `${index * 0.1}s`;

            // Helper to format URLs
            let website = lead.website;
            if (website && website !== 'Unknown' && !website.startsWith('http')) website = 'https://' + website;
            
            let linkedinUrl = lead.linkedin;
            if (linkedinUrl && linkedinUrl !== 'Not provided' && !linkedinUrl.startsWith('http')) linkedinUrl = 'https://' + linkedinUrl;

            // Generate SVG Icons inline to avoid external dep
            const buildIcon = (path, viewBox="0 0 24 24") => `<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="${viewBox}" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">${path}</svg>`;
            
            const locIcon = buildIcon('<path d="M21 10c0 7-9 13-9 13s-9-6-9-13a9 9 0 0 1 18 0z"></path><circle cx="12" cy="10" r="3"></circle>');
            const empIcon = buildIcon('<path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"></path><circle cx="9" cy="7" r="4"></circle><path d="M23 21v-2a4 4 0 0 0-3-3.87"></path><path d="M16 3.13a4 4 0 0 1 0 7.75"></path>');
            const phoneIcon = buildIcon('<path d="M22 16.92v3a2 2 0 0 1-2.18 2 19.79 19.79 0 0 1-8.63-3.07 19.5 19.5 0 0 1-6-6 19.79 19.79 0 0 1-3.07-8.67A2 2 0 0 1 4.11 2h3a2 2 0 0 1 2 1.72 12.84 12.84 0 0 0 .7 2.81 2 2 0 0 1-.45 2.11L8.09 9.91a16 16 0 0 0 6 6l1.27-1.27a2 2 0 0 1 2.11-.45 12.84 12.84 0 0 0 2.81.7A2 2 0 0 1 22 16.92z"></path>');
            const userIcon = buildIcon('<path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"></path><circle cx="12" cy="7" r="4"></circle>');

            card.innerHTML = `
                <div class="card-header">
                    <div>
                        <h3 class="company-name">${lead.company_name || 'Unknown Company'}</h3>
                        <span class="industry">${lead.industry || 'Unknown Industry'}</span>
                    </div>
                </div>
                <div class="card-body">
                    <div class="info-row">
                        <span class="icon">${locIcon}</span>
                        <span>${lead.location || 'Unknown Location'}</span>
                    </div>
                    <div class="info-row">
                        <span class="icon">${empIcon}</span>
                        <span>${lead.company_size || 'N/A'} Employees</span>
                    </div>
                    <div class="info-row">
                        <span class="icon">${userIcon}</span>
                        <span class="${lead.contact_name.includes('N/A') ? 'free-plan' : ''}">${lead.contact_name}</span>
                    </div>
                    <div class="info-row">
                        <span class="icon">${phoneIcon}</span>
                        <span>${lead.phone || 'N/A'}</span>
                    </div>
                </div>
                <div class="card-footer">
                    ${website && website !== 'Unknown' && website !== 'N/A' ? 
                        `<a href="${website}" target="_blank" class="action-link site-link">Website</a>` : ''}
                    ${linkedinUrl && linkedinUrl !== 'Not provided' && linkedinUrl !== 'N/A' ? 
                        `<a href="${linkedinUrl}" target="_blank" class="action-link linkedin-link">LinkedIn</a>` : ''}
                </div>
            `;
            leadsGrid.appendChild(card);
        });
    }
});
