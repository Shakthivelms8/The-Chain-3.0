// === blog.js (Fully Updated) ===

document.addEventListener("DOMContentLoaded", () => {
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
    async function fetchBlogs() {
        try {
            loadingSpinner.style.display = "block";
            noBlogsMessage.style.display = "none";

            const response = await fetch("/api/get-blogs/");
            if (!response.ok) throw new Error("Failed to fetch blogs.");

            const data = await response.json();
            loadingSpinner.style.display = "none";

            if (!data.blogs || data.blogs.length === 0) {
                noBlogsMessage.style.display = "block";
                blogContainer.innerHTML = "";
                return;
            }

            renderBlogs(data.blogs);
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
            const title = blog.title || "Untitled Journal";
            const dateStr = blog.date || "";
            const formattedDate = formatDate(dateStr);
            const preview =
                blog.preview ||
                (blog.content
                    ? blog.content.substring(0, 120) + "..."
                    : "(Preview unavailable)");
            const fileUrl = blog.url || "#";
            const imageUrl = blog.image || "";

            const blogCard = document.createElement("div");
            blogCard.className = "col-md-6 col-lg-4 mb-4";

            blogCard.innerHTML = `
                <div class="journal-wrapper">
                    ${blog.images && blog.images.length > 0 ? `
                        <div class="journal-clip-stack">
                            ${blog.images.slice(0, 2).map((img, index) => `
                                <div class="journal-clip-image clip-${index}">
                                    <img src="${img}" alt="Journal Image">
                                </div>
                            `).join('')}
                        </div>
                    ` : ""}

                    <div class="card p-3 blog-card">
                        <div class="card-header d-flex justify-content-between align-items-center">
                            <h5 class="card-title mb-0">${title}</h5>
                            <span class="date-label">${formattedDate}</span>
                        </div>
                        <div class="card-body">
                            <p class="card-text">${preview}...</p>
                        </div>
                    </div>

                </div>
            `;

            blogContainer.appendChild(blogCard);

            blogCard.querySelector(".blog-card").addEventListener("click", async () => {
                openModal(title, fileUrl, blog.images || []);
            });
        });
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
    });

    modalContent.appendChild(closeBtn);
    modalContent.appendChild(modalTitle);
    modalContent.appendChild(modalText);
    modalOverlay.appendChild(modalContent);
    document.body.appendChild(modalOverlay);

    // Open modal function
    async function openModal(title, fileUrl, images = []) {
        modalTitle.textContent = title;

        // Clear previous content
        modalText.innerHTML = "Fetching preview...";

        let journalText = "";

        // Fetch journal text file
        if (fileUrl && fileUrl !== "#") {
            try {
                const res = await fetch(fileUrl);
                if (res.ok) {
                    journalText = await res.text();
                } else {
                    journalText = "(Unable to load content)";
                }
            } catch (err) {
                console.error(err);
                journalText = "(Error loading content)";
            }
        } else {
            journalText = "(No content available)";
        }

        // Clear loading message
        modalText.innerHTML = "";

        // ---------- TEXT BLOCK ----------
        const textBlock = document.createElement("div");
        textBlock.style.whiteSpace = "pre-wrap";
        textBlock.style.marginBottom = "20px";
        textBlock.style.fontFamily = "Inter, sans-serif";
        textBlock.style.color = "#333333";
        textBlock.style.lineHeight = "1.7";
        textBlock.textContent = journalText || "(Empty entry)";
        modalText.appendChild(textBlock);

        // ---------- IMAGE BLOCK ----------
        // ---------- IMAGE BLOCK ----------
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
    }

    // Init
    fetchBlogs();
});
