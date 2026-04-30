/* ============================= */
/* CSRF HELPER (GLOBAL) */
/* ============================= */

let dailyReportsCache = []; // 🔥 global (top of file)
let monthlyReportsCache = [];
let modal;
let modalText;
let modalTitle;
let modalClose;


function getCSRFToken() {
    return document.cookie
        .split("; ")
        .find(row => row.startsWith("csrftoken="))
        ?.split("=")[1];
}






function openModal(title, text){
    if (!modal || !modalText || !modalTitle) return;

    modalTitle.innerText = title;
    modalText.innerHTML = formatReportText(text);
    modal.style.display = "flex";
    document.body.classList.add("modal-open");   // 🔥 lock scroll
}


function formatReportText(text) {

    let formatted = text;

    // =============================
    // REMOVE MARKDOWN SYMBOLS
    // =============================

    // headings (#, ##, ###)
    formatted = formatted.replace(/^#{1,6}\s*/gm, "");

    // bold / italic
    formatted = formatted.replace(/\*\*/g, "");
    formatted = formatted.replace(/\*/g, "");

    // blockquotes >
    formatted = formatted.replace(/^>\s?/gm, "");

    // horizontal lines ---
    formatted = formatted.replace(/^-{3,}$/gm, "");

    // =============================
    // REMOVE TABLE STRUCTURE
    // =============================

    // remove table headers like |---|
    formatted = formatted.replace(/\|[-\s|]+\|/g, "");

    // replace table rows with clean lines
    formatted = formatted.replace(/\|/g, " ");

    // =============================
    // LIST HANDLING
    // =============================

    // numbered → bullet
    formatted = formatted.replace(/\n\d+\.\s+/g, "\n• ");

    // dash → bullet
    formatted = formatted.replace(/\n-\s+/g, "\n• ");

    // ensure bullet inline
    formatted = formatted.replace(/\n•\s*/g, "<br><span class='bullet'>•</span> ");
    // =============================
    // PARAGRAPH CLEANUP
    // =============================

    formatted = formatted.replace(/\n{2,}/g, "<br><br>");
    formatted = formatted.replace(/\n/g, "<br>");

    // =============================
    // SECTION HEADINGS (generic)
    // =============================

    formatted = formatted.replace(
        /(Goal:|Missing days notice|Motivational note)/g,
        "<span class='highlight'>$1</span>"
    );

    formatted = formatted.replace(
        /(Emotional tone|Key insights|Behavioral observations|Reflection summary|Emerging themes|Growth focus|Motivational note|Day-by-Day snapshot)/g,
        "<h3>$1</h3>"
    );

    return formatted;
}

function createCalendarFilter(containerId, type = "full") {
    const container = document.getElementById(containerId);
    if (!container) return;

    const filter = document.createElement("div");
    filter.className = "calendar-filter";

    if (type === "year-only") {
        filter.innerHTML = `
            <span style="font-size:0.85rem;color:#8BAE8D;">Year:</span>
            <select id="yearFilter-${containerId}"></select>
        `;
    } else {
        filter.innerHTML = `
            <span style="font-size:0.85rem;color:#8BAE8D;">Calendar:</span>
            <select id="monthFilter-${containerId}"></select>
            <select id="yearFilter-${containerId}"></select>
        `;
    }

    container.appendChild(filter);
}


function populateFilters(containerId, data) {

    const monthSelect = document.getElementById(`monthFilter-${containerId}`);
    const yearSelect = document.getElementById(`yearFilter-${containerId}`);

    if (!yearSelect || data.length === 0) return;
    const dates = data.map(r => {
        // 🔥 Prefer real date if backend provides it
        if (r.reference_date) {
            return new Date(r.reference_date);
        }

        // fallback (old format)
        if (r.title) {
            const match = r.title.match(/\d{4}-\d{2}-\d{2}/);
            if (match) return new Date(match[0]);

            const yearMatch = r.title.match(/\d{4}/);
            if (yearMatch) return new Date(`${yearMatch[0]}-01-01`);
        }

        return null;
    }).filter(Boolean);

    const minDate = new Date(Math.min(...dates));
    const maxDate = new Date(Math.max(...dates));

    const minYear = minDate.getFullYear();
    const maxYear = maxDate.getFullYear();

    // YEAR
    yearSelect.innerHTML = "";
    for (let y = minYear; y <= maxYear; y++) {
        const opt = document.createElement("option");
        opt.value = y;
        opt.textContent = y;
        yearSelect.appendChild(opt);
    }

    yearSelect.value = maxYear;

    function updateMonths() {
        const selectedYear = parseInt(yearSelect.value);

        if (monthSelect) {
            monthSelect.innerHTML = "";
        }

        let startMonth = 0;
        let endMonth = 11;

        if (selectedYear === minYear) startMonth = minDate.getMonth();
        if (selectedYear === maxYear) endMonth = maxDate.getMonth();

        for (let m = startMonth; m <= endMonth; m++) {
            const opt = document.createElement("option");
            opt.value = m;
            opt.textContent = new Date(0, m).toLocaleString("default", { month: "long" });
            if (monthSelect) {
                monthSelect.appendChild(opt);
            }
        }

        if (monthSelect) {
            monthSelect.value = endMonth;
        }
    }

    updateMonths();
    yearSelect.addEventListener("change", updateMonths);
}

function filterDailyReports() {

    const container = document.getElementById("dailyTiles");
    if (!container) return;

    // ✅ DO NOTHING if data not ready
    if (!dailyReportsCache || dailyReportsCache.length === 0) return;

    const monthEl = document.getElementById("monthFilter-dailyCalendarBar");
    const yearEl = document.getElementById("yearFilter-dailyCalendarBar");

    if (!monthEl || !yearEl) return;

    const month = parseInt(monthEl.value);
    const year = parseInt(yearEl.value);

    container.innerHTML = "";

    const filtered = dailyReportsCache.filter(r => {
        const d = new Date(r.reference_date || r.title);
        if (isNaN(d)) return false;

        return d.getMonth() === month && d.getFullYear() === year;
    });

    if (filtered.length === 0) {
        container.innerHTML = "<p>No reports for this period.</p>";
        return;
    }

    filtered.forEach(report => {
        container.appendChild(createReportTile(report));
    });
}




function filterMonthlyReports() {

    const yearEl = document.getElementById("yearFilter-monthlyCalendarBar");

    const container = document.getElementById("monthlyTiles");
    if (!container) return;

    container.innerHTML = "";

    // ✅ Handle empty state (before filters ready)
    if (!yearEl) {
        monthlyReportsCache.forEach(r => {
            container.appendChild(createReportTile(r));
        });
        return;
    }

    const year = parseInt(yearEl.value);

    const filtered = monthlyReportsCache.filter(r => {
        const d = new Date(r.reference_date || r.title);

        if (isNaN(d)) return false;

        return d.getFullYear() === year;
    });

    if (filtered.length === 0) {
        container.innerHTML = "<p>No monthly reports for this year.</p>";
        return;
    }

    filtered.forEach(report => {
        container.appendChild(createReportTile(report));
    });
}



function createReportTile(report) {

    const tile = document.createElement("div");
    tile.className = "report-tile";

    tile.innerHTML = `
        <h3>${report.title}</h3>
        <p>${formatReportText(report.preview)}</p>
        ${report.status === "draft" ? "<small style='color:#e6b800;'>⚠ Incomplete</small>" : ""}
    `;

    // 🔥 ALWAYS attach click
    tile.addEventListener("click", () => {
        openModal(report.title, report.full_text);
    });

    return tile;
}


document.addEventListener("DOMContentLoaded", () => {

    checkProfileCompletionPopup();

    /* ============================= */
    /* TABS */
    /* ============================= */

    const tabs = document.querySelectorAll(".tab");
    const slider = document.querySelector(".report-slider");
    const tabSlider = document.querySelector(".tab-slider");

    if (tabs.length && slider && tabSlider) {

        function moveSlider(index){
            if (!tabs[index]) return;

            const tabWidth = tabs[index].offsetWidth || 0;
            const tabLeft = tabs[index].offsetLeft || 0;

            tabSlider.style.width = tabWidth + "px";
            tabSlider.style.left = tabLeft + "px";
        }

        tabs.forEach((tab, index) => {
            tab.addEventListener("click", () => {

                tabs.forEach(t => t.classList.remove("active"));
                tab.classList.add("active");

                slider.style.transform = `translateX(-${index * 100}%)`;

                moveSlider(index);
            });
        });

        setTimeout(() => moveSlider(0), 50);
    }

    /* ============================= */
    /* MODAL */
    /* ============================= */

    /* ============================= */
    /* MODAL INIT */
    /* ============================= */

    modal = document.getElementById("reportModal");
    modalText = document.getElementById("modalText");
    modalTitle = document.getElementById("modalTitle");
    modalClose = document.getElementById("modalClose");

    if (modalClose) {
        modalClose.onclick = () => {
            modal.style.display = "none";
            document.body.classList.remove("modal-open");  // 🔥 unlock scroll
        };
    }

    window.onclick = (event) => {
        if (event.target === modal) {
            modal.style.display = "none";
            document.body.classList.remove("modal-open");  // 🔥 unlock scroll
        }
    };

    /* ============================= */
    /* GENERATE BUTTON */
    /* ============================= */



    /* ============================= */
    /* DAILY REPORTS */
    /* ============================= */

    async function loadDailyReports() {

        const container = document.getElementById("dailyTiles");
        if (!container) return;

        container.innerHTML = "<p>Loading reports...</p>";

        const monthEl = document.getElementById("monthFilter-dailyCalendarBar");
        const yearEl = document.getElementById("yearFilter-dailyCalendarBar");

        let url = "/api/reports/daily/";

        if (monthEl && yearEl) {
            const month = parseInt(monthEl.value);
            const year = parseInt(yearEl.value);

            if (!isNaN(month) && !isNaN(year)) {
                url += `?month=${month + 1}&year=${year}`; // 🔥 FIX (same as blogs)
            }
        }

        try {
            const response = await fetch(url);
            const data = await response.json();

            dailyReportsCache = data;

            if (!data || data.length === 0) {
                container.innerHTML = "<p>No daily reports available.</p>";
                return;
            }

            container.innerHTML = "";
            data.forEach(report => {
                container.appendChild(createReportTile(report));
            });

        } catch (err) {
            console.error("Daily reports error:", err);
            container.innerHTML = "<p>Error loading daily reports.</p>";
        }
    }


    /* ============================= */
    /* MONTHLY REPORTS */
    /* ============================= */

    async function loadMonthlyReports() {

        const container = document.getElementById("monthlyTiles");
        if (!container) return;

        container.innerHTML = "<p>Loading reports...</p>";

        const yearEl = document.getElementById("yearFilter-monthlyCalendarBar");

        let url = "/api/reports/monthly/";

        if (yearEl) {
            const year = parseInt(yearEl.value);
            if (!isNaN(year)) {
                url += `?year=${year}`;
            }
        }

        try {
            const response = await fetch(url);
            const data = await response.json();

            monthlyReportsCache = data;

            if (!data || data.length === 0) {
                container.innerHTML = "<p>No monthly reports available.</p>";
                return;
            }

            container.innerHTML = "";
            data.forEach(report => {
                container.appendChild(createReportTile(report));
            });

        } catch (err) {
            console.error("Monthly reports error:", err);
            container.innerHTML = "<p>Error loading monthly reports.</p>";
        }
    }

    // 🔥 CLEAN INIT (NO setTimeout)

    (async function initReports() {

        // STEP 1: CREATE FILTERS FIRST
        createCalendarFilter("dailyCalendarBar", "full");
        createCalendarFilter("monthlyCalendarBar", "year-only");

        // STEP 2: SET DEFAULT VALUES
        const today = new Date();

        const monthEl = document.getElementById("monthFilter-dailyCalendarBar");
        const yearEl = document.getElementById("yearFilter-dailyCalendarBar");

        if (monthEl && yearEl) {
            monthEl.value = today.getMonth();   // 0–11
            yearEl.value = today.getFullYear();
        }

        // STEP 3: LOAD DATA (filters exist now)
        await Promise.all([
            loadDailyReports(),
            loadMonthlyReports()
        ]);

        // STEP 4: POPULATE FILTERS
        populateFilters("dailyCalendarBar", dailyReportsCache);
        populateFilters("monthlyCalendarBar", monthlyReportsCache);

        // 🔥 FIX: re-apply selected month/year AFTER populate overrides
        if (monthEl && yearEl) {
            const today = new Date();
            monthEl.value = today.getMonth();
            yearEl.value = today.getFullYear();
        }

        // 🔥 FINAL LOAD (now filters are correct)
        await loadDailyReports();
        await loadMonthlyReports();

        // STEP 5: ATTACH LISTENERS
        monthEl?.addEventListener("change", loadDailyReports);
        yearEl?.addEventListener("change", loadDailyReports);

        document.getElementById("yearFilter-monthlyCalendarBar")
            ?.addEventListener("change", loadMonthlyReports);

    })();



    async function checkProfileCompletionPopup() {
        try {
            const res = await fetch("/api/profile-completion/");
            const data = await res.json();

            if (!data.is_complete) {
                showCompletionPopup(data);
            }

        } catch (err) {
            console.error("Popup check failed:", err);
        }
    }

    function showCompletionPopup(data) {
        const popup = document.createElement("div");
        popup.className = "completion-popup";

        let message = "Complete your profile information";

        // 🔥 Button controls
        let showSettings = true;
        let showGoalsheet = false;

        if (data.missing.goalsheet) {
            message += " and update your goalsheet";
            showGoalsheet = true;
        }

        popup.innerHTML = `
            <div class="completion-box">
                <h2>Complete Your Profile</h2>

                <p>
                    For better insights, please ${message}.
                </p>

                <div class="completion-progress">
                    ${data.percent}% complete
                </div>

                <div class="completion-actions">
                    ${showSettings ? `<button id="goSettings">Go to Settings</button>` : ""}
                    ${showGoalsheet ? `<button id="goGoalsheet">Go to Goalsheet</button>` : ""}
                    <button id="closeCompletion">Close</button>
                </div>
            </div>
        `;

        document.body.appendChild(popup);

        // 🔥 Navigation handlers
        document.getElementById("goSettings")?.addEventListener("click", () => {
            window.location.href = "/settings/";
        });

        document.getElementById("goGoalsheet")?.addEventListener("click", () => {
            window.location.href = "/goalsheet/";
        });

        document.getElementById("closeCompletion").onclick = () => {
            popup.remove();
        };
    }
});