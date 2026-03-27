document.addEventListener("DOMContentLoaded", async () => {
    const container = document.getElementById("library-container");

    // 💬 Helper to show messages
    const showMessage = (msg, color = "#aaa") => {
        container.innerHTML = `
            <div class="placeholder" style="color: ${color};">
                <p>${msg}</p>
            </div>
        `;
    };

    // Load library (optionally force refresh)
    async function loadLibrary(forceRefresh = false) {
        showMessage("📚 Generating your personalized library... Please wait.");

        try {
            const endpoint = forceRefresh ? "/api/refresh-library/" : "/api/generate-library/";
            const response = await fetch(endpoint);
            const data = await response.json();

            if (!response.ok) {

                // 🧠 No goalsheet case
                if (data.error && data.error.toLowerCase().includes("goalsheet")) {
                    container.innerHTML = `
                        <div class="placeholder">
                            <p style="color:#6a9efc;">
                                📌 Please create a goalsheet first to browse a library based on your interests.
                            </p>
                            <a href="/goalsheet/" class="goalsheet-link">
                                Click here to create your Goalsheet →
                            </a>
                        </div>
                    `;
                    return;
                }

                throw new Error(data.error || "Failed to generate library");
            }

            // 🕮 Handle empty state
            if (!data.books || data.books.length === 0) {
                showMessage("📖 No books present in your library yet. Update your goalsheet to generate personalized recommendations.");
                return;
            }

            // ✅ Clear container
            container.innerHTML = "";

            // 📚 Render grid
            const grid = document.createElement("div");
            grid.className = "library-grid";

            data.books.slice(0, 4).forEach(book => {
                const card = document.createElement("div");
                card.className = "book-card square-tile";
                card.innerHTML = `<h3>${book.title || "Untitled"}</h3>`;
                card.addEventListener("click", () => openPreviewBox(book.title));
                grid.appendChild(card);
            });

            container.appendChild(grid);

            // ✅ Footer info + refresh button
            const footer = document.createElement("div");
            footer.className = "library-footer";

            const info = document.createElement("p");
            info.textContent = data.from_cache
                ? "✅ Loaded from your saved library."
                : "✨ New recommendations generated.";
            info.style.color = data.from_cache ? "#00bfa5" : "#6a9efc";
            footer.appendChild(info);

            const refreshBtn = document.createElement("button");
            refreshBtn.className = "refresh-btn";
            refreshBtn.textContent = "🔁 Refresh Library";
            refreshBtn.addEventListener("click", async () => {
                refreshBtn.textContent = "⏳ Refreshing...";
                refreshBtn.disabled = true;
                await loadLibrary(true);
                refreshBtn.textContent = "🔁 Refresh Library";
                refreshBtn.disabled = false;
            });

            footer.appendChild(refreshBtn);
            container.appendChild(footer);

        } catch (error) {
            console.error("Library error:", error);
            showMessage("⚠️ Error loading your library. Please try again later.", "red");
        }
    }

    // Load the library initially
    await loadLibrary();
});


// 🪟 Preview Modal + Takeaways
async function openPreviewBox(title) {
    const oldModal = document.getElementById("preview-modal");
    if (oldModal) oldModal.remove();

    const modal = document.createElement("div");
    modal.id = "preview-modal";

    const box = document.createElement("div");
    box.className = "modal-box";

    // 🔥 Scrollable content wrapper
    const contentWrapper = document.createElement("div");
    contentWrapper.className = "modal-content-scroll";

    const titleEl = document.createElement("h2");
    titleEl.textContent = title;
    contentWrapper.appendChild(titleEl);

    const desc = document.createElement("div");
    desc.className = "takeaways";
    desc.innerHTML = "<p>⏳ Fetching takeaways...</p>";
    contentWrapper.appendChild(desc);

    // ✅ Close button (sticky)
    const closeBtn = document.createElement("button");
    closeBtn.textContent = "Close";
    closeBtn.className = "modal-close";
    closeBtn.addEventListener("click", () => modal.remove());

    box.appendChild(closeBtn);
    box.appendChild(contentWrapper);
    modal.appendChild(box);
    document.body.appendChild(modal);

    // ✅ Close when clicking outside box
    modal.addEventListener("click", (e) => {
        if (e.target === modal) {
            modal.remove();
        }
    });

    // ⚙️ Fetch takeaways
    try {
        const res = await fetch("/api/book-takeaways/", {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
                "X-CSRFToken": getCSRFToken()
            },
            body: JSON.stringify({ title })
        });

        const data = await res.json();
        if (!res.ok) throw new Error(data.error || "Failed to fetch takeaways");

        if (data.takeaways && data.takeaways.length > 0) {
            desc.innerHTML = `
                <ol>
                    ${data.takeaways.map(point => `<li>${point}</li>`).join("")}
                </ol>
                
            `;
        } else {
            desc.innerHTML = "<p>No takeaways available for this book yet.</p>";
        }
    } catch (err) {
        console.error(err);
        desc.innerHTML = "<p style='color:red;'>⚠️ Error fetching takeaways.</p>";
    }
}


// 🔒 Helper to get CSRF token
function getCSRFToken() {
    const cookieValue = document.cookie
        .split("; ")
        .find(row => row.startsWith("csrftoken="));
    return cookieValue ? cookieValue.split("=")[1] : "";
}
