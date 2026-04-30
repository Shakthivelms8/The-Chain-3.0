// =============================
// DASHBOARD WIDGETS MODULE
// =============================


// =============================
// LOAD WIDGET CSS DYNAMICALLY
// =============================



async function initDashboardWidgets() {
    try {
        // console.log("📊 Initializing dashboard widgets...");

        const { daily, monthly } = await fetchAllReports();

        const counts = computeReportCounts(daily, monthly);
        const consistency = computeStreak(daily);
        const currentStreak = consistency.streak;
        const missedDays = await fetchMissedDays();
        const completion = await fetchProfileCompletion();

        renderRightWidget(counts, missedDays);
        renderLeftWidget(consistency, currentStreak, completion);
        renderConsistencyChart(daily);
    } catch (err) {
        console.error("❌ Widget init failed:", err);
    }




}



async function fetchProfileCompletion() {
    try {
        const res = await fetch("/api/profile-completion/");
        return await res.json();
    } catch (err) {
        console.error("Completion fetch failed:", err);
        return null;
    }
}

function renderCompletionWidget(completion) {
    if (!completion || completion.is_complete) return "";

    return `
        <div class="widget-box clickable-widget" id="profileCompletionWidget">
            <h3>Profile Completion</h3>

            <div class="widget-number">
                ${completion.percent}%
            </div>

            <div class="widget-subtext">
                Click to complete your profile
            </div>
        </div>
    `;
}



function showCompletionActionPopup(completion) {
    const popup = document.createElement("div");
    popup.className = "completion-popup";

    popup.innerHTML = `
        <div class="completion-box">
            <h2>Complete Your Profile</h2>

            <p>
                Improve your insights by completing your profile and goalsheet.
            </p>

            <div class="completion-actions">
                <button id="goSettings">Go to Settings</button>
                <button id="goGoalsheet">Go to Goalsheet</button>
            </div>

            <button id="closeCompletion">Close</button>
        </div>
    `;

    document.body.appendChild(popup);

    // Close
    document.getElementById("closeCompletion").onclick = () => popup.remove();

    // Navigation
    document.getElementById("goSettings").onclick = () => {
        window.location.href = "/settings/";
    };

    document.getElementById("goGoalsheet").onclick = () => {
        window.location.href = "/goalsheet/";
    };
}
// =============================
// FETCH DATA
// =============================

async function fetchAllReports() {
    try {
        const [dailyRes, monthlyRes] = await Promise.all([
            fetch("/api/reports/daily/"),
            fetch("/api/reports/monthly/")
        ]);

        const daily = await dailyRes.json();
        const monthly = await monthlyRes.json();

        return {
            daily: Array.isArray(daily) ? daily : [],
            monthly: Array.isArray(monthly) ? monthly : []
        };

    } catch (err) {
        console.error("❌ Fetch reports failed:", err);
        return { daily: [], monthly: [] };
    }
}

// =============================
// COMPUTE METRICS
// =============================

function computeReportCounts(daily, monthly) {
    return {
        daily: daily.length,
        monthly: monthly.length
    };
}

function computeStreak(dailyReports) {

    if (!dailyReports.length) {
        return {
            streak: 0,
            percent: 0,
            activeDays: 0,
            totalDays: 0
        };
    }

    /* ============================= */
    /* 🔹 Helper: local date key */
    /* ============================= */
    function getLocalDateKey(date) {
        const d = new Date(date);
        const year = d.getFullYear();
        const month = String(d.getMonth() + 1).padStart(2, "0");
        const day = String(d.getDate()).padStart(2, "0");
        return `${year}-${month}-${day}`;
    }

    /* ============================= */
    /* 🔹 Build date set */
    /* ============================= */
    const reportDates = new Set(
        dailyReports.map(r => {
            const dateStr = r.title.replace("Entry ", "").trim();
            return getLocalDateKey(dateStr);
        })
    );

    /* ============================= */
    /* 🔥 STRICT STREAK */
    /* ============================= */
    let current = new Date();

    const todayKey = getLocalDateKey(current);

    if (!reportDates.has(todayKey)) {
        current.setDate(current.getDate() - 1);
    }
    let streak = 0;

    while (true) {
        const key = getLocalDateKey(current);

        if (reportDates.has(key)) {
            streak++;
            current.setDate(current.getDate() - 1);
        } else {
            break;
        }
    }

    /* ============================= */
    /* 📊 CONSISTENCY (UNCHANGED) */
    /* ============================= */
    const dates = dailyReports.map(r => {
        let dateStr;

        if (r.date) {
            dateStr = r.date;
        } else if (r.title) {
            dateStr = r.title.replace("Entry ", "").trim();
        } else {
            return null;
        }

        const [y, m, d] = dateStr.split("-");
        return new Date(y, m - 1, d);
    }).filter(d => d !== null);
    const firstDate = new Date(Math.min(...dates));
    const today = new Date();
    today.setHours(0, 0, 0, 0);

    const totalDays =
        Math.ceil((today - firstDate) / (1000 * 60 * 60 * 24)) + 1;

    const activeDays = dates.length;

    const percent = Math.round((activeDays / totalDays) * 100);

    return {
        streak,        // 🔥 strict streak
        percent,       // consistency %
        activeDays,
        totalDays
    };
}

function getLocalDateKey(date) {
    const d = new Date(date);
    const year = d.getFullYear();
    const month = String(d.getMonth() + 1).padStart(2, "0");
    const day = String(d.getDate()).padStart(2, "0");
    return `${year}-${month}-${day}`;
}


function generateConsistencyData(dailyReports) {
    const today = new Date();

    const reportDates = new Set(
        dailyReports.map(r => {
            if (r.date) return getLocalDateKey(r.date);
            if (r.title) {
                const cleaned = r.title.replace("Entry ", "").trim();
                return getLocalDateKey(cleaned);
            }
            return null;
        }).filter(Boolean)
    );

    const data = [];

    // last 21 days
    for (let i = 20; i >= 0; i--) {

        let currentDay = new Date();
        currentDay.setDate(today.getDate() - i);

        let start = new Date(currentDay);
        start.setDate(start.getDate() - 20); // look back window

        let totalDays = 0;
        let activeDays = 0;

        let temp = new Date(start);

        while (temp <= currentDay) {
            const key = temp.toISOString().split("T")[0];

            totalDays++;

            if (reportDates.has(key)) {
                activeDays++;
            }

            temp.setDate(temp.getDate() + 1);
        }

        // percent for THAT day
        const percent = activeDays / totalDays;

        data.push(percent);
    }

    return data;
}


function renderConsistencyChart(dailyReports) {
    const canvas = document.getElementById("consistencyChart");
    if (!canvas) return;

    const dataPoints = generateConsistencyData(dailyReports);
    const ctx = canvas.getContext("2d");

    new Chart(ctx, {
        type: "line",
        data: {
            labels: dataPoints.map((_, i) => i),
            datasets: [{
                data: dataPoints,

                borderColor: "rgba(120,255,180,0.8)", // 🌿 soft green
                borderWidth: 1.5,                    // 🔥 thinner line

                tension: 0.4,
                fill: false,                         // ❌ remove gradient

                pointRadius: 0,
                pointHoverRadius: 0
            }]
        },
        options: {
            responsive: true,
            plugins: {
                legend: { display: false }
            },
            scales: {
                x: { display: false },
                y: {
                    display: false,
                    min: 0,
                    max: 1
                }
            }
        },

        // 🌫️ subtle glow plugin
        plugins: [{
            id: "lineGlow",
            beforeDatasetsDraw(chart) {
                const ctx = chart.ctx;
                ctx.save();
                ctx.shadowColor = "rgba(120,255,180,0.5)";
                ctx.shadowBlur = 6;
            },
            afterDatasetsDraw(chart) {
                chart.ctx.restore();
            }
        }]
    });
}


// =============================
// RENDER RIGHT WIDGET (REPORT COUNTS)
// =============================

function animateNumber(el, target, suffix = "", duration = 800) {
    let start = 0;
    const increment = target / (duration / 16);

    function update() {
        start += increment;

        if (start >= target) {
            el.textContent = Math.round(target) + suffix;
            return;
        }

        el.textContent = Math.round(start) + suffix;
        requestAnimationFrame(() => {
            document.documentElement.style.setProperty("--consistency", consistency.percent || 0);
        });
    }

    update();
}

function renderRightWidget(counts, missedDays) {
    const container = document.getElementById("right-widget");
    if (!container) return;

    let current = "daily";

    function render() {

        const missedCount = missedDays.length;

        let missedHTML = "";

        if (missedCount === 0) {
            missedHTML = `
                <div class="widget-box">
                    <h3>Missed days</h3>
                    <div class="widget-subtext">No missed days in this week</div>
                </div>
            `;
        } else {
            missedHTML = `
                <div class="widget-box missed-box">
                    <h3>Missed Days</h3>
                    <div class="widget-number">${missedCount}</div>
                    <div class="widget-subtext">This week</div>
                </div>
            `;
        }

        container.innerHTML = `
            <div class="widget-box reports-box">
                <h3>Reports Generated</h3>

                <div class="widget-number">
                    ${counts[current]}
                </div>

                <div class="widget-tabs">
                    <button data-type="daily" class="${current === "daily" ? "active" : ""}">Daily</button>
                    <button data-type="monthly" class="${current === "monthly" ? "active" : ""}">Monthly</button>
                </div>
            </div>

            ${missedHTML}
        `;

        const buttons = container.querySelectorAll("button");

        buttons.forEach(btn => {
            btn.addEventListener("click", () => {
                current = btn.dataset.type;
                render();
            });
        });
    }

    render();
}

// =============================
// RENDER LEFT WIDGET (STREAK)
// =============================

function renderLeftWidget(consistency, currentStreak, completion) {
    const container = document.getElementById("left-widget");
    if (!container) return;

    container.innerHTML = `
        ${renderCompletionWidget(completion)}

        <div class="widget-box consistency-box">
            <h3>Consistency</h3>

            <canvas id="consistencyChart" height="80"></canvas>

            <div class="widget-number">
                ${consistency.percent}%
            </div>

            <div class="widget-subtext">
                ${consistency.activeDays} / ${consistency.totalDays} days
            </div>
        </div>

        <div class="widget-box streak-box">
            <h3>Current Streak</h3>

            <div class="widget-number">
                ${currentStreak} days
            </div>

            <div class="widget-subtext">
                Keep it going
            </div>
        </div>
    `;
    const widget = document.getElementById("profileCompletionWidget");

    if (widget) {
        widget.addEventListener("click", () => {
            showCompletionActionPopup(completion);
        });
    }

    // ✅ FIX: set CSS vars AFTER render
    document.documentElement.style.setProperty("--consistency", consistency.percent || 0);
    document.documentElement.style.setProperty("--streak", currentStreak || 0);
}




function computeCurrentStreak(dailyReports) {
    if (!dailyReports.length) return 0;

    const dates = dailyReports
        .map(r => new Date(r.title))
        .sort((a, b) => b - a); // latest first

    // normalize all dates
    dates.forEach(d => d.setHours(0,0,0,0));

    let streak = 1;

    for (let i = 0; i < dates.length - 1; i++) {
        const current = dates[i];
        const next = dates[i + 1];

        const diff = (current - next) / (1000 * 60 * 60 * 24);

        if (diff === 1) {
            streak++;
        } else {
            break;
        }
    }

    return streak;
}


async function fetchMissedDays() {
    try {
        const res = await fetch("/api/missed-days/");
        const data = await res.json();

        return data.missed_days || [];
    } catch (err) {
        console.error("Missed days fetch failed:", err);
        return [];
    }
}

// =============================
// AUTO INIT
// =============================

document.addEventListener("DOMContentLoaded", initDashboardWidgets);