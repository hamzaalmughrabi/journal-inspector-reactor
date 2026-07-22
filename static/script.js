    // Drawer elements
    // Drawer elements
    let journalChart = null;
    let currentChartMode = 'articles'; // 'articles' or 'citations'
    let currentJournalData = null;
    
    let favoriteIssns = new Set();

    function normalizeISSN(issn) {
        if (!issn) return "";
        // Aggressive normalization: remove anything that isn't alphanumeric and uppercase
        return issn.toString().replace(/[^a-zA-Z0-9]/g, "").toUpperCase();
    }

    function showNotification(message, type = 'success') {
        const container = document.getElementById('toast-container');
        const toast = document.createElement('div');
        toast.className = `toast ${type}`;
        const icon = type === 'success' ? 'fa-check-circle' : 'fa-exclamation-circle';
        toast.innerHTML = `<i class="fas ${icon}"></i><span>${message}</span>`;
        container.appendChild(toast);
        setTimeout(() => {
            toast.style.opacity = '0';
            setTimeout(() => toast.remove(), 300);
        }, 3000);
    }

    // --- Batch processing and table logic removed ---

    const searchInput = document.getElementById('quick-issn-input');
    if (searchInput) {
        searchInput.addEventListener('keypress', (e) => {
            if (e.key === 'Enter') {
                window.performLookup();
            }
        });
    }

    const searchBtn = document.getElementById('search-icon-btn');
    if (searchBtn) {
        searchBtn.addEventListener('click', () => window.performLookup());
    }

    window.performLookup = function() {
        const inputEl = document.getElementById('quick-issn-input');
        if (!inputEl) return;
        const issn = inputEl.value.trim();
        if (!issn) return;

        const searchIcon = document.getElementById('search-icon-btn');
        if (searchIcon) {
            searchIcon.innerText = 'Scanning...';
            searchIcon.disabled = true;
            searchIcon.style.opacity = '0.7';
            searchIcon.style.cursor = 'not-allowed';
        }

        // If it looks like an ISSN, force an API lookup immediately
        if (/^\d{4}-[\dX]{4}$/.test(issn) || /^\d{7}[\dX]$/.test(issn)) {
            showJournalDetails(issn);
        } else if (issn.length >= 3) {
            // If it's a text search, hit the external API
            fetch(`/api/search/title?query=${encodeURIComponent(issn)}`)
                .then(res => res.json())
                .then(results => {
                    if (searchIcon) {
                        searchIcon.innerText = 'Scan';
                        searchIcon.disabled = false;
                        searchIcon.style.opacity = '1';
                        searchIcon.style.cursor = 'pointer';
                    }
                    if (results && results.length > 0) {
                        showSearchResultsDropdown(results, searchInput);
                    } else {
                        showNotification('No journals found for that search.', 'error');
                    }
                })
                .catch(err => {
                    if (searchIcon) {
                        searchIcon.innerText = 'Scan';
                        searchIcon.disabled = false;
                        searchIcon.style.opacity = '1';
                        searchIcon.style.cursor = 'pointer';
                    }
                    console.error("External search failed:", err);
                });
        } else {
            if (searchIcon) {
                searchIcon.innerText = 'Scan';
                searchIcon.disabled = false;
                searchIcon.style.opacity = '1';
                searchIcon.style.cursor = 'pointer';
            }
        }
    }

    function showSearchResultsDropdown(results, inputElement) {
        // Remove existing dropdown if it exists
        let oldDropdown = document.getElementById('external-search-dropdown');
        if (oldDropdown) oldDropdown.remove();

        const dropdown = document.createElement('div');
        dropdown.id = 'external-search-dropdown';
        dropdown.className = 'filter-dropdown-menu'; // Reuse existing styles
        dropdown.style.position = 'absolute';
        dropdown.style.top = `${inputElement.getBoundingClientRect().bottom + window.scrollY + 5}px`;
        dropdown.style.left = `${inputElement.getBoundingClientRect().left + window.scrollX}px`;
        dropdown.style.width = `${inputElement.offsetWidth}px`;
        dropdown.style.maxHeight = '300px';
        dropdown.style.overflowY = 'auto';
        dropdown.style.zIndex = '1000';
        dropdown.style.display = 'block';

        results.forEach(res => {
            const item = document.createElement('div');
            item.className = 'filter-option';
            item.style.padding = '10px';
            item.style.cursor = 'pointer';
            item.style.borderBottom = '1px solid var(--border-color)';

            item.innerHTML = `
                <div style="display:flex; flex-direction:column;">
                    <strong style="color:var(--text-color); font-size:0.9rem;">${res.title}</strong>
                    <span style="color:var(--text-secondary); font-size:0.8rem;">ISSN: ${res.issn}</span>
                </div>
            `;

            item.addEventListener('hover', () => {
                item.style.background = 'var(--bg-secondary)';
            });

            item.addEventListener('click', () => {
                inputElement.value = res.issn;
                dropdown.remove();
                showJournalDetails(res.issn);
            });

            dropdown.appendChild(item);
        });

        document.body.appendChild(dropdown);

        // Close dropdown when clicking outside
        setTimeout(() => {
            document.addEventListener('click', function closeDropdown(e) {
                if (!dropdown.contains(e.target) && e.target !== inputElement) {
                    dropdown.remove();
                    document.removeEventListener('click', closeDropdown);
                }
            });
        }, 100);
    }

    function pollStatus() {
        if (statusInterval) clearInterval(statusInterval);
        statusInterval = setInterval(checkSearchStatus, 1000);
    }

    // AI Alerts Logic
    const alertsTrigger = document.getElementById('alerts-trigger');
    const alertsPanel = document.getElementById('alerts-panel');
    const closeAlerts = document.getElementById('close-alerts');
    const alertsList = document.getElementById('alerts-list');

    if (alertsTrigger) {
        alertsTrigger.addEventListener('click', () => {
            alertsPanel.classList.toggle('hidden');
            if (!alertsPanel.classList.contains('hidden')) {
                refreshAlerts();
            }
        });
    }

    if (closeAlerts) {
        closeAlerts.addEventListener('click', () => {
            alertsPanel.classList.add('hidden');
        });
    }

    function refreshAlerts() {
        if (!alertsList) return;
        fetch('/api/alerts')
            .then(res => res.json())
            .then(alerts => {
                if (alerts.length === 0) {
                    alertsList.innerHTML = '<div class="empty-alerts">No active critical alerts found.</div>';
                    return;
                }
                alertsList.innerHTML = alerts.map(a => `
                    <div class="alert-item">
                        <div class="alert-item-header">
                            <span class="alert-journal">${a.display_name}</span>
                            <span class="alert-type">CRITICAL</span>
                        </div>
                        <div class="alert-body">
                            Status shifted from <strong>${a.old_status}</strong> to <strong>${a.new_status}</strong>.
                        </div>
                        <div class="alert-footer">
                            <span class="alert-date">${new Date(a.alert_date).toLocaleDateString()}</span>
                            <button class="btn-resolve" onclick="resolveAlert(${a.id})">Mark Resolved</button>
                        </div>
                    </div>
                `).join('');
            });
    }

    window.resolveAlert = (id) => {
        fetch(`/api/alerts/${id}/resolve`, { method: 'POST' })
            .then(() => refreshAlerts())
            .then(() => checkSearchStatus());
    };

    function checkSearchStatus() {
        fetch('/api/search/status')
            .then(res => res.json())
            .then(status => {
                if (activeAlertsCountEl) activeAlertsCountEl.textContent = status.active_alerts || 0;

                if (status.is_running) {
                    aiStatusSummaryEl.textContent = "Engine: Active Scan";
                    aiStatusSummaryEl.classList.add('pulse');
                    aiStatusSummaryEl.style.color = '#ffffff'; 
                } else if (status.total_quota === 0) {
                    aiStatusSummaryEl.textContent = "QUOTA EXCEEDED";
                    aiStatusSummaryEl.style.color = '#ff4d4d';
                    aiStatusSummaryEl.classList.remove('pulse');
                } else {
                    aiStatusSummaryEl.textContent = "System Optimized";
                    aiStatusSummaryEl.style.color = '#ffffff';
                    aiStatusSummaryEl.classList.remove('pulse');
                }

                if (status.is_running) {
                    progressSection.classList.remove('hidden');
                    startSearchBtn.classList.add('hidden');
                    stopSearchBtn.classList.remove('hidden');

                    const pct = (status.total_count > 0 ? (status.current_index / status.total_count) * 100 : 0);
                    progressBar.style.width = pct + '%';
                    progressText.textContent = `Processing: ${status.current_index} / ${status.total_count} (ETA: ${status.eta || 'calc...'})`;

                    searchLog.innerHTML = status.log.map(l => `<div>${l}</div>`).join('');

                    if (!statusInterval) {
                        statusInterval = setInterval(checkSearchStatus, 2000);
                    }
                } else {
                    if (statusInterval) {
                        clearInterval(statusInterval);
                        statusInterval = null;
                        startSearchBtn.classList.remove('hidden');
                        stopSearchBtn.classList.add('hidden');
                        refreshReports();
                        if (status.report_file) {
                            setTimeout(() => {
                                if (confirm(`Research Complete! Load new report?`)) {
                                    loadReport(status.report_file);
                                }
                            }, 500);
                        }
                    }
                }
            });
    }

    function loadReport(report_name) {
        if (!report_name) return;
        fetch(`/api/report/${report_name}`)
            .then(res => res.json())
            .then(data => {
                allData = data || [];
                applyFilters(undefined, true);
            });
    }

    // Table and Stats renderers removed
    window.showJournalDetails = (issn) => {
        const sideDrawer = document.getElementById('side-drawer');
        const drawerOverlay = document.getElementById('drawer-overlay');
        const modalJournalName = document.getElementById('modal-journal-name');
        const modalJournalIssn = document.getElementById('modal-journal-issn');

        if (!sideDrawer) return;
        
        // Open Drawer
        sideDrawer.classList.remove('translate-x-full');
        if (drawerOverlay) drawerOverlay.classList.remove('hidden');
        
        if (modalJournalName) modalJournalName.innerText = 'Initializing...';

        fetch(`/api/journal/${issn}`)
            .then(res => {
                if (!res.ok) throw new Error(`HTTP ${res.status}`);
                return res.json();
            })
            .then(data => {
                const searchIcon = document.getElementById('search-icon-btn');
                if (searchIcon) {
                    searchIcon.innerText = 'Scan';
                    searchIcon.disabled = false;
                    searchIcon.style.opacity = '1';
                    searchIcon.style.cursor = 'pointer';
                }
                const health = data.health || {};
                const prob = health.ai_probability || 0;
                const score = Math.round(prob * 100);
                const status = health.ai_status || 'Unknown';

                let riskClass = 'green';
                let riskLabel = 'STABLE';
                const s_upper = status.toUpperCase();
                
                if (s_upper.includes('DEAD') || s_upper.includes('HIGH RISK') || s_upper.includes('SUSPICIOUS') || s_upper.includes('DISCONTINUED')) {
                    riskClass = 'red';
                    riskLabel = s_upper.includes('DISCONTINUED') ? 'DISCONTINUED' : 'HIGH RISK';
                } else if (s_upper.includes('DECLINING') || s_upper.includes('WARNING')) {
                    riskClass = 'orange';
                    riskLabel = 'WARNING';
                } else if (s_upper.includes('STABLE') || s_upper.includes('NORMAL')) {
                    riskClass = 'green';
                    riskLabel = 'STABLE';
                } else {
                    riskLabel = status.toUpperCase();
                }

                if (modalJournalName) modalJournalName.innerHTML = `${data.display_name || 'Unknown Journal'} <span class="risk-tag ${riskClass}">${riskLabel}</span>`;
                if (modalJournalIssn) modalJournalIssn.innerText = `ISSN: ${data.issn || issn}`;

                const analysisEl = document.getElementById('modal-journal-analysis');
                if (analysisEl) analysisEl.innerText = health.ai_explanation || 'No AI insights available for this period.';

                // Phase 32: Insight Banner for Citation Lag
                const adviceEl = document.getElementById('modal-author-advice');
                let adviceHTML = health.author_advice || health.ai_explanation || 'Verify through institutional channels.';
                
                if (health.ai_explanation && health.ai_explanation.includes('CITATION LAG')) {
                    adviceHTML = `
                        <div class="alert-banner lag">
                            <i class="fas fa-exclamation-triangle"></i>
                            <strong>⚠ CITATION LAG DETECTED</strong><br>
                            Publication output increased rapidly while citation growth stagnated. 
                            This pattern is common in journals that later lose indexing coverage.
                        </div>
                        <div style="margin-top:10px">${adviceHTML}</div>
                    `;
                }
                
                if (adviceEl) {
                    adviceEl.innerHTML = adviceHTML;
                    adviceEl.className = 'advice-panel ' + riskClass;
                }

                const confidenceEl = document.getElementById('modal-confidence');
                if (confidenceEl) {
                    const conf = health.confidence_score || 0;
                    confidenceEl.innerHTML = `<i class="fas fa-database"></i> Data Confidence: ${conf}%`;
                }

                // Update Health Score Text
                const scoreText = document.getElementById('health-score-text');
                if (scoreText) {
                    const healthPct = 100 - score; // Health is 100 minus risk probability
                    scoreText.textContent = `${healthPct}%`;
                    
                    // Update text color based on risk
                    scoreText.className = 'text-5xl font-black';
                    if (riskClass === 'red') {
                        scoreText.classList.add('text-red-600');
                    } else if (riskClass === 'orange') {
                        scoreText.classList.add('text-orange-500');
                    } else {
                        scoreText.classList.add('text-green-600');
                    }
                }

                // Update Favorite Button
                updateFavoriteButton(data.issn, data.is_favorite);

                currentJournalData = data;
                renderChart(data);
            })
            .catch(err => {
                const searchIcon = document.getElementById('search-icon-btn');
                if (searchIcon) {
                    searchIcon.innerText = 'Scan';
                    searchIcon.disabled = false;
                    searchIcon.style.opacity = '1';
                    searchIcon.style.cursor = 'pointer';
                }
                if (modalJournalName) modalJournalName.innerText = 'Error Loading Details';
                console.error('Journal Details Error:', err);
                if (modalJournalIssn) modalJournalIssn.innerText = `System Error: ${err.message}`;
            });
    };

    function renderChart(journal) {
        const ctx = document.getElementById('journalChart').getContext('2d');
        if (journalChart) journalChart.destroy();

        const yearlyData = journal.yearly_data || [];
        const sortedCounts = yearlyData.sort((a, b) => a.year - b.year);
        const labels = sortedCounts.map(c => c.year);
        
        let datasetLabel = 'Publications';
        let data = sortedCounts.map(c => c.count);
        let themeColor = '#003366'; // ZU Blue
        let secondaryColor = 'rgba(0, 51, 102, 0.4)';
        
        if (currentChartMode === 'citations') {
            datasetLabel = 'Citations';
            data = sortedCounts.map(c => (c.citations !== undefined && c.citations !== -1) ? c.citations : 0);
            themeColor = '#10b981'; // Emerald
            secondaryColor = 'rgba(16, 185, 129, 0.4)';
        }

        const gradient = ctx.createLinearGradient(0, 0, 0, 300);
        gradient.addColorStop(0, secondaryColor);
        gradient.addColorStop(1, 'rgba(0, 51, 102, 0)');

        journalChart = new Chart(ctx, {
            type: 'line',
            data: {
                labels: labels,
                datasets: [{
                    label: datasetLabel,
                    data: data,
                    borderColor: themeColor,
                    backgroundColor: gradient,
                    borderWidth: 3,
                    fill: true,
                    tension: 0.4,
                    pointBackgroundColor: themeColor,
                    pointBorderColor: '#fff',
                    pointBorderWidth: 2,
                    pointRadius: 4,
                    pointHoverRadius: 6
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                resizeDelay: 200,
                plugins: { 
                    legend: { display: false },
                    tooltip: {
                        callbacks: {
                            label: function(context) {
                                return ` ${datasetLabel}: ${context.parsed.y}`;
                            }
                        }
                    }
                },
                scales: {
                    y: {
                        beginAtZero: true,
                        grid: { color: 'rgba(0, 0, 0, 0.05)', drawBorder: false },
                        ticks: { color: '#71717a', font: { size: 11 } }
                    },
                    x: {
                        grid: { display: false },
                        ticks: { color: '#71717a', font: { size: 11 } }
                    }
                }
            }
        });
    }

    // Chart toggle logic
    const tabArticles = document.getElementById('tab-articles');
    const tabCitations = document.getElementById('tab-citations');

    if (tabArticles && tabCitations) {
        tabArticles.addEventListener('click', () => {
            currentChartMode = 'articles';
            tabArticles.classList.add('active');
            tabCitations.classList.remove('active');
            if (currentJournalData) renderChart(currentJournalData);
        });

        tabCitations.addEventListener('click', () => {
            currentChartMode = 'citations';
            tabCitations.classList.add('active');
            tabArticles.classList.remove('active');
            if (currentJournalData) renderChart(currentJournalData);
        });
    }



    // Stat card quick filters
    const statsCards = document.querySelectorAll('.stat-card');
    statsCards.forEach(card => {
        card.addEventListener('click', () => {
            const filter = card.getAttribute('data-filter');
            if (filter) {
                // Remove active from any other manual selection
                document.querySelectorAll('.stat-card').forEach(c => c.classList.remove('active-filter'));
                card.classList.add('active-filter');

                currentFilter = filter;

                // Sync the radio buttons
                const radio = document.querySelector(`input[name="status-filter"][value="${filter}"]`);
                if (radio) radio.checked = true;

                applyFilters(undefined, true);
            }
        });
    });

    function updateFavoriteButton(issn, isFavorite) {
        const btn = document.getElementById('btn-toggle-favorite');
        if (!btn) return;

        btn.dataset.issn = issn;
        if (isFavorite) {
            btn.classList.add('is-favorite');
            btn.innerHTML = '<i class="fas fa-star" style="margin-right:8px"></i>Remove from Favorites';
        } else {
            btn.classList.remove('is-favorite');
            btn.innerHTML = 'Add to Favorites';
        }

        // Clean up old listener
        const newBtn = btn.cloneNode(true);
        btn.parentNode.replaceChild(newBtn, btn);

        newBtn.addEventListener('click', () => {
            const currentIsFavorite = newBtn.classList.contains('is-favorite');
            const method = currentIsFavorite ? 'DELETE' : 'POST';
            const norm = normalizeISSN(issn);
            
            console.log(`Toggling favorite for ${issn} (norm: ${norm}). Method: ${method}`);
            newBtn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Processing...';
            
            fetch(`/api/favorites/${issn}`, { method: method })
                .then(res => {
                    if (!res.ok) throw new Error(`HTTP error! status: ${res.status}`);
                    return res.json();
                })
                .then(result => {
                    console.log("Favorite toggle result:", result);
                    if (currentIsFavorite) {
                        favoriteIssns.delete(norm);
                        showNotification('Removed from favorites');
                    } else {
                        favoriteIssns.add(norm);
                        showNotification('Added to favorites');
                    }
                    updateFavoriteButton(issn, !currentIsFavorite);
                    applyFilters(); // Refresh table stars
                })
                .catch(err => {
                    console.error("Favorite toggle failed:", err);
                    showNotification(`Error: ${err.message}`, 'error');
                    updateFavoriteButton(issn, currentIsFavorite);
                });
        });
    }
