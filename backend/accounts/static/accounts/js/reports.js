/* ============================= */
/* CSRF HELPER (GLOBAL) */
/* ============================= */

function getCSRFToken() {
    return document.cookie
        .split("; ")
        .find(row => row.startsWith("csrftoken="))
        ?.split("=")[1];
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

const modal = document.getElementById("reportModal");
const modalText = document.getElementById("modalText");
const modalTitle = document.getElementById("modalTitle");
const modalClose = document.getElementById("modalClose");

function openModal(title, text){
    if (!modal || !modalText || !modalTitle) return;

    modalTitle.innerText = title;
    modalText.innerText = text;
    modal.style.display = "flex";
}

if (modalClose) {
    modalClose.onclick = () => {
        modal.style.display = "none";
    };
}

window.onclick = (event) => {
    if(event.target === modal){
        modal.style.display = "none";
    }
};

/* ============================= */
/* GENERATE BUTTON */
/* ============================= */

const generateBtn = document.getElementById("generateBtn");

if (generateBtn) {
    generateBtn.addEventListener("click", async () => {

        try {
            const response = await fetch("/api/reports/generate/", {
                method: "POST",
                credentials: "same-origin",   // 🔥 REQUIRED
                headers: {
                    "X-CSRFToken": getCSRFToken()
                }
            });

            if (!response.ok) {
                const err = await response.json();
                alert(err.error || "No journal for today");
                return;
            }

        } catch (err) {
            console.error("Generate error:", err);
        }

        await loadDailyReports();
        await loadWeeklyReports();
        await loadMonthlyReports();
    });
}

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

        if(!data || data.length === 0){
            container.innerHTML = "<p>No daily reports available.</p>";
            return;
        }

        data.forEach((report) => {

            const tile = document.createElement("div");
            tile.className = "report-tile";

            tile.innerHTML = `
                <h3>${report.title}</h3>
                <p>${report.preview}</p>
                ${report.status === "draft" ? "<small style='color:#e6b800;'>⚠ Incomplete</small>" : ""}
            `;

            tile.onclick = () => openModal(report.title, report.full_text);

            container.appendChild(tile);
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

        if(!data || data.length === 0){
            container.innerHTML = "<p>No weekly reports available.</p>";
            return;
        }

        data.forEach((report) => {

            const tile = document.createElement("div");
            tile.className = "report-tile";

            tile.innerHTML = `
                <h3>${report.title}</h3>
                <p>${report.preview}</p>
                ${report.status === "draft" ? "<small style='color:#e6b800;'>⚠ Incomplete</small>" : ""}
            `;

            tile.onclick = () => openModal(report.title, report.full_text);

            container.appendChild(tile);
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

        if(!data || data.length === 0){
            container.innerHTML = "<p>No monthly reports available.</p>";
            return;
        }

        data.forEach((report) => {

            const tile = document.createElement("div");
            tile.className = "report-tile";

            tile.innerHTML = `
                <h3>${report.title}</h3>
                <p>${report.preview}</p>
                ${report.status === "draft" ? "<small style='color:#e6b800;'>⚠ Incomplete</small>" : ""}
            `;

            tile.onclick = () => openModal(report.title, report.full_text);

            container.appendChild(tile);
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
}, 300);

});