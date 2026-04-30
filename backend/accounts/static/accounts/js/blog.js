// === blog.js (Fully Updated) ===

document.addEventListener("DOMContentLoaded", () => {
    let allBlogs = [];
    const months = [
    "January","February","March","April","May","June",
    "July","August","September","October","November","December"
    ];

    const monthSelect = document.getElementById("monthSelect");
    const yearSelect = document.getElementById("yearSelect");


    function buildCalendar(blogs) {
        const monthYearSet = new Set();

        blogs.forEach(blog => {
            const date = new Date(blog.date);
            const key = `${date.getFullYear()}-${date.getMonth()}`;
            monthYearSet.add(key);
        });

        const sorted = Array.from(monthYearSet).sort((a, b) => new Date(b) - new Date(a));

        monthSelect.innerHTML = "";
        yearSelect.innerHTML = "";

        const addedYears = new Set();

        sorted.forEach(entry => {
            const [year, month] = entry.split("-");
            const m = parseInt(month);

            const monthOption = document.createElement("option");
            monthOption.value = m;
            monthOption.textContent = months[m];
            monthSelect.appendChild(monthOption);

            if (!addedYears.has(year)) {
                const yearOption = document.createElement("option");
                yearOption.value = year;
                yearOption.textContent = year;
                yearSelect.appendChild(yearOption);
                addedYears.add(year);
            }
        });
    }

    function filterBlogs() {
        const selectedMonth = parseInt(monthSelect.value);
        const selectedYear = parseInt(yearSelect.value);

        // 🔥 GUARD
        if (isNaN(selectedMonth) || isNaN(selectedYear)) {
            console.warn("Invalid month/year, skipping fetch");
            return;
        }

        // 🔥 call backend instead of filtering locally
        fetchBlogs(selectedMonth, selectedYear);
    }

    function setDefaultMonth() {
        const now = new Date();

        const hasCurrent = allBlogs.some(blog => {
            const d = new Date(blog.date);
            return d.getMonth() === now.getMonth() && d.getFullYear() === now.getFullYear();
        });

        if (hasCurrent) {
            monthSelect.value = now.getMonth();
            yearSelect.value = now.getFullYear();
        } else {
            const latest = new Date(allBlogs[0].date);
            monthSelect.value = latest.getMonth();
            yearSelect.value = latest.getFullYear();
        }
    }

    const blogContainer = document.getElementById("blogContainer");
    const loadingSpinner = document.getElementById("loadingSpinner");
    const noBlogsMessage = document.getElementById("noBlogs");

    // Format readable date
    function formatDate(dateStr) {
        const date = new Date(dateStr);
        if (isNaN(date)) return "Unknown Date";
        return date.toLocaleDateString(undefined, {
            weekday: "short",
            year: "numeric",
            month: "short",
            day: "numeric",
        });
    }

    // Fetch blogs from backend
    async function fetchBlogs(month = null, year = null) {
        try {
            loadingSpinner.style.display = "block";
            noBlogsMessage.style.display = "none";

            let url = "/api/get-blogs/";

            if (month !== null && year !== null) {
                url += `?month=${month + 1}&year=${year}`;
            }

            const response = await fetch(url, {
                cache: "no-store"
            });
            if (!response.ok) throw new Error("Failed to fetch blogs.");

            const data = await response.json();
            loadingSpinner.style.display = "none";

            if (!data.blogs || data.blogs.length === 0) {
                noBlogsMessage.style.display = "block";
                blogContainer.innerHTML = "";
                return;
            }

            allBlogs = data.blogs;

            // 🔥 IMPORTANT: only build calendar once
            if (month === null && year === null) {
                buildCalendar(allBlogs);
                setDefaultMonth();
            }

            renderBlogs(allBlogs);

        } catch (err) {
            console.error("Error fetching blogs:", err);
            loadingSpinner.style.display = "none";
            noBlogsMessage.style.display = "block";
            noBlogsMessage.textContent = "⚠️ Unable to load your journals right now.";
        }
    }

    // Render blogs dynamically
    function renderBlogs(blogs) {
        blogContainer.innerHTML = "";

        blogs.forEach((blog) => {
            const blogId = blog.id;
            const title = blog.title || "Untitled Journal";
            const dateStr = blog.date || "";
            const formattedDate = formatDate(dateStr);
            const preview =
                blog.preview ||
                (blog.content
                    ? blog.content.substring(0, 120) + "..."
                    : "(Preview unavailable)");
            const fileUrl = blog.url || "#";

            const blogCard = document.createElement("div");
            blogCard.className = "col-md-6 col-lg-4 mb-4";

            blogCard.innerHTML = `
                <div class="journal-wrapper">

                    <div class="card p-3 blog-card">
                        <div class="card-header d-flex justify-content-between align-items-center">
                            <h5 class="card-title mb-0">${title}</h5>

                            <div class="menu-wrapper">
                                <button class="menu-btn">⋮</button>

                                <div class="dropdown-menu">
                                    <button class="dropdown-item download-btn">Download PDF</button>
                                    <button class="dropdown-item disabled">Publish (Coming Soon)</button>
                                </div>
                            </div>
                        </div>

                        <div class="card-body">
                            <p class="card-text">${preview}...</p>

                            ${blog.images && blog.images.length > 0 ? `
                                <div class="image-thumbs">
                                    ${blog.images.slice(0, 3).map(img => `
                                        <div class="thumb">
                                            <img src="${img}" alt="Journal Image">
                                        </div>
                                    `).join('')}
                                </div>
                            ` : ""}
                        </div>
                    </div>
                </div>
            `;

            blogContainer.appendChild(blogCard);

            // =========================
            // 🔥 MODAL CLICK (SAFE)
            // =========================
            const card = blogCard.querySelector(".blog-card");
            card.addEventListener("click", (e) => {
                if (e.target.closest(".menu-wrapper")) return;
                openModal(title, null, blog.images || [], blogId, blog.date);
            });

            // =========================
            // 🔥 DROPDOWN LOGIC (PER CARD)
            // =========================
            const menuBtn = blogCard.querySelector(".menu-btn");
            const dropdown = blogCard.querySelector(".dropdown-menu");
            const downloadBtn = blogCard.querySelector(".download-btn");

            // Toggle dropdown
            menuBtn.addEventListener("click", (e) => {
                e.stopPropagation();
                e.preventDefault();

                closeAllDropdowns();
                dropdown.classList.toggle("show");
            });

            // Download click
            downloadBtn.addEventListener("click", (e) => {
                e.stopPropagation();

                window.open(`/api/download-blog/${blogId}/`, "_blank");
            });

            // Prevent dropdown clicks bubbling
            dropdown.addEventListener("click", (e) => {
                e.stopPropagation();
            });
            console.log("BLOG DATA:", blog);  // ✅ HERE

        });

    }


    // Close all dropdowns
    function closeAllDropdowns() {
        document.querySelectorAll(".dropdown-menu").forEach(menu => {
            menu.classList.remove("show");
        });
    }

    // Close when clicking anywhere
    document.addEventListener("click", () => {
        closeAllDropdowns();
    });

    // 🔒 Scroll Lock Helpers
    let scrollPosition = 0;

    function lockScroll() {
        scrollPosition = window.scrollY;

        document.documentElement.style.overflow = "hidden"; // 🔥 important
        document.body.style.overflow = "hidden";

        document.body.style.position = "fixed";
        document.body.style.top = `-${scrollPosition}px`;
        document.body.style.width = "100%";
    }

    function unlockScroll() {
        document.documentElement.style.overflow = "";
        document.body.style.overflow = "";

        document.body.style.position = "";
        document.body.style.top = "";
        document.body.style.width = "";

        window.scrollTo(0, scrollPosition);
    }

    // --- Modal setup ---
    const modalOverlay = document.createElement("div");
    modalOverlay.id = "blogModalOverlay";
    modalOverlay.style.cssText = `
        position: fixed;
        top: 0; left: 0; right:0; bottom:0;
        background: rgba(0,0,0,0.6);
        display: none;
        justify-content: center;
        align-items: center;
        z-index: 9999;
    `;



    const modalContent = document.createElement("div");
    modalContent.style.cssText = `
        background: #ffffff;
        color: #2c2c2c;
        max-width: 700px;
        width: 90%;
        max-height: 80%;
        overflow-y: auto;
        border-radius: 14px;
        padding: 25px;
        position: relative;
        border: 2px solid #7A997D;
        box-shadow: 0 0 25px rgba(122, 153, 125, 0.35);
    `;

    const modalTitle = document.createElement("h4");
    modalTitle.style.marginBottom = "15px";
    modalTitle.style.color = "#C49B66";  // Gold accent
    modalTitle.style.fontWeight = "600";

    const modalText = document.createElement("div");
    modalContent.classList.add("modal-content");
    modalText.style.whiteSpace = "pre-wrap";
    modalText.style.wordWrap = "break-word";
    modalText.style.fontFamily = "Inter, sans-serif";
    modalText.style.background = "#ffffff";
    modalText.style.color = "#2c2c2c";
    modalText.style.padding = "0";
    modalText.style.borderRadius = "0";

    const closeBtn = document.createElement("button");
    closeBtn.textContent = "×";
    closeBtn.style.cssText = `
        position: absolute;
        top: 10px;
        right: 15px;
        background: none;
        border: none;
        font-size: 24px;
        cursor: pointer;
    `;

    closeBtn.addEventListener("click", () => {
        modalOverlay.style.display = "none";
        modalText.textContent = "";
        unlockScroll();   // 🔥 ADD THIS
    });

    // --- Action Buttons Container ---
    const actionBar = document.createElement("div");
    actionBar.className = "modal-actions";

    const downloadBtn = document.createElement("button");
    downloadBtn.className = "modal-btn download";
    downloadBtn.textContent = "Download PDF";

    const publishBtn = document.createElement("button");
    publishBtn.className = "modal-btn publish disabled";
    publishBtn.textContent = "Publish";

    actionBar.appendChild(downloadBtn);
    actionBar.appendChild(publishBtn);

    // Append in order
    modalContent.appendChild(closeBtn);
    modalContent.appendChild(modalTitle);
    modalContent.appendChild(actionBar);
    modalContent.appendChild(modalText);
    // 🔥 ADD THESE
    modalOverlay.appendChild(modalContent);
    document.body.appendChild(modalOverlay);

    modalOverlay.addEventListener("click", (e) => {
    if (e.target === modalOverlay) {
        modalOverlay.style.display = "none";
        modalText.textContent = "";
        unlockScroll();
    }
    });
    // Open modal function
    async function openModal(title, fileUrl, images = [], blogId, date) {
        modalTitle.textContent = title;

        // Attach actions
        downloadBtn.onclick = () => {
            window.open(`/api/download-blog/${blogId}/`, "_blank");
        };

        publishBtn.onclick = () => {};

        modalText.innerHTML = "Fetching journal...";

        let journalText = "";

        try {
            // 🔥 FIX: call API instead of file
            const res = await fetch(`/api/get-journal-by-date/?date=${date}`);
            const data = await res.json();

            journalText = data.text || "(No content available)";

        } catch (err) {
            console.error("❌ Failed to fetch journal:", err);
            journalText = "(Error loading content)";
        }

        modalText.innerHTML = "";

        // ---------- TEXT ----------
        const textBlock = document.createElement("div");
        textBlock.style.whiteSpace = "pre-wrap";
        textBlock.style.marginBottom = "20px";
        textBlock.style.fontFamily = "Inter, sans-serif";
        textBlock.style.color = "#333";
        textBlock.style.lineHeight = "1.7";
        textBlock.textContent = journalText;

        modalText.appendChild(textBlock);

        // ---------- IMAGES ----------
        if (images && images.length > 0) {
            const imageContainer = document.createElement("div");
            imageContainer.className = "modal-image-grid";

            images.forEach(url => {
                const imgWrapper = document.createElement("div");
                imgWrapper.className = "modal-image-item";

                const img = document.createElement("img");
                img.src = url;

                imgWrapper.appendChild(img);
                imageContainer.appendChild(imgWrapper);
            });

            modalText.appendChild(imageContainer);
        }

        modalOverlay.style.display = "flex";
        lockScroll();
    }



    const downloadBtnMain = document.getElementById("downloadBtn");
    const downloadMenu = document.getElementById("downloadMenu");

    // Toggle menu
    downloadBtnMain.addEventListener("click", (e) => {
        e.stopPropagation();
        downloadMenu.classList.toggle("show");
    });

    // Handle selection
    downloadMenu.addEventListener("click", (e) => {
        e.stopPropagation();

        const btn = e.target.closest("button");  // 🔥 KEY FIX
        if (!btn) return;

        const type = btn.dataset.type;

        const month = document.getElementById("monthSelect").value;
        const year = document.getElementById("yearSelect").value;

        //console.log("DOWNLOAD TYPE:", type); // 🔥 DEBUG

        window.location.href = `/api/download-blogs/?type=${type}&month=${month}&year=${year}`;
    });

    // Close on outside click
    document.addEventListener("click", () => {
        downloadMenu.classList.remove("show");
    });



    monthSelect.addEventListener("change", filterBlogs);
    yearSelect.addEventListener("change", filterBlogs);
    // Init
    async function initBlogs() {
        // First load (no filters) → just to build calendar
        await fetchBlogs();

        // Then load selected month properly
        const month = parseInt(monthSelect.value);
        const year = parseInt(yearSelect.value);

        fetchBlogs(month, year);
    }

    initBlogs();
});
