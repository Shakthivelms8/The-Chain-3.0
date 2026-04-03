/* ============================= */
/* CSRF HELPER (GLOBAL) */
/* ============================= */

let dailyReportsCache = []; // 🔥 global (top of file)
let weeklyReportsCache = [];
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

        // ✅ DAILY / WEEKLY
        const match = r.title.match(/\d{4}-\d{2}-\d{2}/);
        if (match) return new Date(match[0]);

        // ✅ MONTHLY (extract year manually)
        const yearMatch = r.title.match(/\d{4}/);
        if (yearMatch) {
            return new Date(`${yearMatch[0]}-01-01`);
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

    const month = parseInt(document.getElementById("monthFilter-dailyCalendarBar").value);
    const year = parseInt(document.getElementById("yearFilter-dailyCalendarBar").value);

    const container = document.getElementById("dailyTiles");
    if (!container) return;

    container.innerHTML = "";

    const filtered = dailyReportsCache.filter(r => {
        const d = new Date(r.title);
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


function filterWeeklyReports() {

    const month = parseInt(document.getElementById("monthFilter-weeklyCalendarBar").value);
    const year = parseInt(document.getElementById("yearFilter-weeklyCalendarBar").value);

    const container = document.getElementById("weeklyTiles");
    if (!container) return;

    container.innerHTML = "";

    const filtered = weeklyReportsCache.filter(r => {
        const match = r.title.match(/\d{4}-\d{2}-\d{2}/);
        if (!match) return false;

        const d = new Date(match[0]);
        return d.getMonth() === month && d.getFullYear() === year;
    });

    if (filtered.length === 0) {
        container.innerHTML = "<p>No weekly reports for this period.</p>";
        return;
    }

    filtered.forEach(report => {
        container.appendChild(createReportTile(report));
    });
}


function filterMonthlyReports() {

    const year = parseInt(document.getElementById("yearFilter-monthlyCalendarBar").value);

    const container = document.getElementById("monthlyTiles");
    if (!container) return;

    container.innerHTML = "";

    const filtered = monthlyReportsCache.filter(r => {
        return r.title.includes(year.toString());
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

                slider.style.transform = `translateX(-${index * 100 / 3}%)`;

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

    async function loadDailyReports(){


        const container = document.getElementById("dailyTiles");
        if (!container) return;

        container.innerHTML = "";

        try{
            const response = await fetch("/api/reports/daily/");
            const data = await response.json();
            dailyReportsCache = data; // ✅ store for filtering

            if(!data || data.length === 0){
                container.innerHTML = "<p>No daily reports available.</p>";
                return;
            }

            data.forEach((report) => {
                container.appendChild(createReportTile(report));
            });

        } catch(err){
            console.error("Daily reports error:", err);
            container.innerHTML = "<p>Error loading daily reports.</p>";
        }
    }

    /* ============================= */
    /* WEEKLY REPORTS */
    /* ============================= */

    async function loadWeeklyReports(){

        const container = document.getElementById("weeklyTiles");
        if (!container) return;

        container.innerHTML = "";

        try{
            const response = await fetch("/api/reports/weekly/");
            const data = await response.json();

            weeklyReportsCache = data; // ✅ FIXED POSITION
            populateFilters("weeklyCalendarBar", weeklyReportsCache);

            if(!data || data.length === 0){
                container.innerHTML = "<p>No weekly reports available.</p>";
                return;
            }

            data.forEach((report) => {
               container.appendChild(createReportTile(report));
            });

        } catch(err){
            console.error("Weekly reports error:", err);
            container.innerHTML = "<p>Error loading weekly reports.</p>";
        }
    }

    /* ============================= */
    /* MONTHLY REPORTS */
    /* ============================= */

    async function loadMonthlyReports(){

        const container = document.getElementById("monthlyTiles");
        if (!container) return;

        container.innerHTML = "";

        try{
            const response = await fetch("/api/reports/monthly/");
            const data = await response.json();

            monthlyReportsCache = data;

            // 🔥 ADD THIS LINE HERE

            if(!data || data.length === 0){
                container.innerHTML = "<p>No monthly reports available.</p>";
                return;
            }

            data.forEach((report) => {
                container.appendChild(createReportTile(report));
            });

        } catch(err){
            console.error("Monthly reports error:", err);
            container.innerHTML = "<p>Error loading monthly reports.</p>";
        }
    }

    setTimeout(() => {
        console.log("🔥 Initial report load triggered");

        loadDailyReports();
        loadWeeklyReports();
        loadMonthlyReports();

        setTimeout(() => {
            console.log("📅 Initializing calendar filter");

            // 🔥 CREATE FIRST
            createCalendarFilter("dailyCalendarBar", "full");
            createCalendarFilter("weeklyCalendarBar", "full");
            createCalendarFilter("monthlyCalendarBar", "year-only");

            // 🔥 THEN populate (after filters exist)
            populateFilters("dailyCalendarBar", dailyReportsCache);
            populateFilters("weeklyCalendarBar", weeklyReportsCache);
            populateFilters("monthlyCalendarBar", monthlyReportsCache); // ✅ ADD THIS

            // listeners...
            document.getElementById("monthFilter-dailyCalendarBar")
                ?.addEventListener("change", filterDailyReports);

            document.getElementById("yearFilter-dailyCalendarBar")
                ?.addEventListener("change", filterDailyReports);

            document.getElementById("monthFilter-weeklyCalendarBar")
                ?.addEventListener("change", filterWeeklyReports);

            document.getElementById("yearFilter-weeklyCalendarBar")
                ?.addEventListener("change", filterWeeklyReports);

            document.getElementById("yearFilter-monthlyCalendarBar")
                ?.addEventListener("change", filterMonthlyReports);

            // apply filters
            filterDailyReports();
            filterWeeklyReports();
            filterMonthlyReports();

        }, 600);

    }, 300);
});