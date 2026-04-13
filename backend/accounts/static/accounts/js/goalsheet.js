document.addEventListener("DOMContentLoaded", () => {
    const createBtn = document.getElementById("create-goalsheet-btn");
    const editor = document.getElementById("goalsheet-editor");
    const noGoalMsg = document.getElementById("no-goal-message");
    const saveBtn = document.getElementById("save-goalsheet-btn");
    const goalText = document.getElementById("goal-text");
    const statusMsg = document.getElementById("goal-status");
    const previewContainer = document.getElementById("goalsheet-preview");
    const previewText = document.getElementById("preview-text");
    const editBtn = document.getElementById("edit-goal-btn");

    // Optional loader element
    const loader = document.createElement("div");
    loader.classList.add("loader");
    loader.style.display = "none";
    loader.innerHTML = `
        <div class="spinner"></div>
        <p class="loader-text">Processing your goals with AI...</p>
    `;
    document.body.appendChild(loader);

    // Loader animation style (injected CSS)
    const style = document.createElement("style");
    style.textContent = `
        .loader {
            position: fixed;
            top: 0; left: 0;
            width: 100%; height: 100%;
            background: rgba(0, 0, 0, 0.7);
            display: flex;
            flex-direction: column;
            align-items: center;
            justify-content: center;
            z-index: 9999;
            color: white;
            font-size: 1.1rem;
            text-align: center;
            backdrop-filter: blur(3px);
        }
        .spinner {
            border: 4px solid #fff3;
            border-top: 4px solid #00ffae;
            border-radius: 50%;
            width: 50px; height: 50px;
            animation: spin 1s linear infinite;
            margin-bottom: 15px;
        }
        @keyframes spin {
            0% { transform: rotate(0deg); }
            100% { transform: rotate(360deg); }
        }
    `;
    document.head.appendChild(style);

    // Utility: Get CSRF token
    function getCookie(name) {
        let cookieValue = null;
        if (document.cookie && document.cookie !== "") {
            const cookies = document.cookie.split(";");
            for (let cookie of cookies) {
                cookie = cookie.trim();
                if (cookie.startsWith(name + "=")) {
                    cookieValue = decodeURIComponent(cookie.split("=")[1]);
                    break;
                }
            }
        }
        return cookieValue;
    }

    // ✅ Fetch and display existing goalsheet
    async function loadGoalSheet() {
        try {
            const res = await fetch("/api/get-goalsheet/");
            const data = await res.json();

            if (data.text) {
                createBtn.textContent = "View Goalsheet";
                noGoalMsg.style.display = "none";
                editor.style.display = "none";
                previewContainer.style.display = "none";
            } else {
                createBtn.textContent = "Create Goalsheet";
                noGoalMsg.style.display = "block";
                editor.style.display = "none";
                previewContainer.style.display = "none";
            }

            // Store full text for later preview
            if (data.text) {
                previewText.textContent = data.text;
                previewContainer.dataset.fullText = data.text;
            }
        } catch (err) {
            console.error("Error loading goalsheet:", err);
        }
    }

    // Toggle create/view goalsheet button
    createBtn?.addEventListener("click", () => {
        if (createBtn.textContent === "Create Goalsheet") {
            noGoalMsg.style.display = "none";
            editor.style.display = "block";
            previewContainer.style.display = "none";
            saveBtn.style.display = "inline-block";
            goalText.value = `I want to build a life shaped by clarity, discipline, and quiet confidence.

            I see myself becoming someone who moves with intention — not rushed, not distracted — but focused on what truly matters.

            I value depth over noise, consistency over intensity, and growth over comfort.

            Each day, I want to act in alignment with who I am becoming.
            `;

        } else {
            // "View Goalsheet"
            noGoalMsg.style.display = "none";
            editor.style.display = "none";
            previewContainer.style.display = "block";
        }
    });

    // Save goalsheet
    saveBtn?.addEventListener("click", async () => {
        const text = goalText.value.trim();
        if (!text) {
            statusMsg.textContent = "❌ Please write something before saving.";
            return;
        }

        statusMsg.textContent = "Saving your goalsheet...";
        loader.style.display = "flex"; // Show loader

        try {
            const res = await fetch("/api/save-goalsheet/", {
                method: "POST",
                headers: {
                    "Content-Type": "application/json",
                    "X-CSRFToken": getCookie("csrftoken"),
                },
                body: JSON.stringify({ text }),
            });

            const data = await res.json();

            loader.style.display = "none"; // Hide loader

            if (res.ok) {
                statusMsg.textContent = "✅ Goalsheet saved and structured successfully!";
                setTimeout(() => {
                    editor.style.display = "none";
                    previewContainer.style.display = "block";
                    previewText.textContent = data.text || text;
                    createBtn.textContent = "View Goalsheet";
                    statusMsg.textContent = "";
                }, 800);
            } else {
                statusMsg.textContent = `❌ ${data.error || "Failed to save."}`;
            }
        } catch (err) {
            loader.style.display = "none";
            console.error(err);
            statusMsg.textContent = "❌ Network error.";
        }
    });

    // Edit existing goalsheet
    // Edit existing goalsheet
    // Edit existing goalsheet
    editBtn?.addEventListener("click", () => {
        previewContainer.style.display = "none";
        editor.style.display = "block";
        goalText.value = previewContainer.dataset.fullText || "";
        saveBtn.style.display = "inline-block";

        // 🆕 Create secondary "Save without AI" button (only once)
        let saveRawBtn = document.getElementById("save-raw-btn");
        if (!saveRawBtn) {
            saveRawBtn = document.createElement("button");
            saveRawBtn.id = "save-raw-btn";
            saveRawBtn.textContent = "Save with No AI Processing";
            saveRawBtn.classList.add("secondary-save-btn");
            saveRawBtn.style.marginLeft = "10px";
            saveBtn.insertAdjacentElement("afterend", saveRawBtn);
        }

        // 🆕 Create "Cancel" button (only once)
        let cancelBtn = document.getElementById("cancel-edit-btn");
        if (!cancelBtn) {
            cancelBtn = document.createElement("button");
            cancelBtn.id = "cancel-edit-btn";
            cancelBtn.textContent = "Cancel";
            cancelBtn.classList.add("secondary-save-btn");
            cancelBtn.style.marginLeft = "10px";
            saveRawBtn.insertAdjacentElement("afterend", cancelBtn);

            cancelBtn.addEventListener("click", () => {
                editor.style.display = "none";
                previewContainer.style.display = "block";
                goalText.value = previewContainer.dataset.fullText || "";
                statusMsg.textContent = "";
            });
        }

        // Attach save-without-AI functionality if not already
        if (!saveRawBtn.dataset.listenerAdded) {
            saveRawBtn.addEventListener("click", async () => {
                const text = goalText.value.trim();
                if (!text) {
                    statusMsg.textContent = "❌ Please write something before saving.";
                    return;
                }

                statusMsg.textContent = "Saving without AI...";
                loader.style.display = "flex";

                try {
                    const res = await fetch("/api/save-goalsheet/", {
                        method: "POST",
                        headers: {
                            "Content-Type": "application/json",
                            "X-CSRFToken": getCookie("csrftoken"),
                        },
                        body: JSON.stringify({ text, no_ai: true }),
                    });

                    const data = await res.json();
                    loader.style.display = "none";

                    if (res.ok) {
                        statusMsg.textContent = data.message;
                        setTimeout(() => {
                            editor.style.display = "none";
                            previewContainer.style.display = "block";
                            previewText.textContent = data.text || text;
                            createBtn.textContent = "View Goalsheet";
                            statusMsg.textContent = "";
                        }, 800);
                    } else {
                        statusMsg.textContent = `❌ ${data.error || "Failed to save."}`;
                    }
                } catch (err) {
                    loader.style.display = "none";
                    console.error(err);
                    statusMsg.textContent = "❌ Network error.";
                }
            });
            saveRawBtn.dataset.listenerAdded = "true";
        }

        // Disable Save buttons initially
        saveBtn.disabled = true;
        saveBtn.style.opacity = "0.6";
        saveBtn.style.cursor = "not-allowed";
        saveRawBtn.disabled = true;
        saveRawBtn.style.opacity = "0.6";
        saveRawBtn.style.cursor = "not-allowed";

        const originalText = goalText.value.trim();

        // Enable buttons only when user makes changes
        goalText.addEventListener("input", () => {
            const currentText = goalText.value.trim();

            // 🔥 Character-level difference check
            const diffLength = Math.abs(currentText.length - originalText.length);

            const hasEnoughChange = diffLength >= 5;

            // Save (AI) → requires meaningful change
            saveBtn.disabled = !hasEnoughChange;
            saveBtn.style.opacity = hasEnoughChange ? "1" : "0.6";
            saveBtn.style.cursor = hasEnoughChange ? "pointer" : "not-allowed";

            // Save without AI → any change is fine
            const hasAnyChange = currentText !== originalText;

            saveRawBtn.disabled = !hasAnyChange;
            saveRawBtn.style.opacity = hasAnyChange ? "1" : "0.6";
            saveRawBtn.style.cursor = hasAnyChange ? "pointer" : "not-allowed";
        });
    });




    // Load on page start
    loadGoalSheet();
});
