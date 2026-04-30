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

    const loader = document.getElementById("global-loader");
    const loaderText = document.getElementById("loader-text");

    /* ============================= */
    /* 🔹 CSRF */
    /* ============================= */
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

    /* ============================= */
    /* 🔹 LOAD GOALSHEET */
    /* ============================= */
    async function loadGoalSheet() {
        try {
            const res = await fetch("/api/get-goalsheet/");
            const data = await res.json();

            if (data.text) {
                createBtn.textContent = "View Goalsheet";
                noGoalMsg.style.display = "none";
                previewContainer.dataset.fullText = data.text;
                previewText.textContent = data.text;
            } else {
                createBtn.textContent = "Create Goalsheet";
                noGoalMsg.style.display = "block";
            }

            editor.style.display = "none";
            previewContainer.style.display = "none";

        } catch (err) {
            console.error("Error loading goalsheet:", err);
        }
    }

    /* ============================= */
    /* 🔹 CREATE / VIEW / HIDE TOGGLE */
    /* ============================= */
    createBtn?.addEventListener("click", () => {

        if (createBtn.textContent === "Create Goalsheet") {

            noGoalMsg.style.display = "none";
            editor.style.display = "block";
            previewContainer.style.display = "none";
            saveBtn.style.display = "inline-block";

            goalText.value = `(EXAMPLE)
            I want to build a life shaped by clarity, discipline, and quiet confidence.

I see myself becoming someone who moves with intention — not rushed, not distracted — but focused on what truly matters.

I value depth over noise, consistency over intensity, and growth over comfort.

Each day, I want to act in alignment with who I am becoming.`;

        } else if (createBtn.textContent === "View Goalsheet") {

            previewContainer.style.display = "block";
            editor.style.display = "none";
            noGoalMsg.style.display = "none";

            createBtn.textContent = "Hide Goalsheet";

        } else {

            previewContainer.style.display = "none";
            createBtn.textContent = "View Goalsheet";
        }
    });

    /* ============================= */
    /* 🔹 INITIAL SAVE (NO LIMIT) */
    /* ============================= */
    saveBtn?.addEventListener("click", async () => {

        // ⚠️ This will be overridden in edit mode
        if (saveBtn.dataset.mode === "edit") return;

        const text = goalText.value.trim();

        if (!text) {
            statusMsg.textContent = "❌ Please write something before saving.";
            return;
        }

        loaderText.textContent = "Saving your goalsheet...";
        loader.style.display = "flex";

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
            loader.style.display = "none";

            if (res.ok) {
                statusMsg.textContent = "✅ Goalsheet saved successfully!";

                setTimeout(() => {
                    editor.style.display = "none";
                    previewContainer.style.display = "block";
                    previewText.textContent = data.text || text;
                    previewContainer.dataset.fullText = data.text || text;

                    createBtn.textContent = "Hide Goalsheet";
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

    /* ============================= */
    /* 🔹 EDIT MODE */
    /* ============================= */
    editBtn?.addEventListener("click", () => {

        previewContainer.style.display = "none";
        editor.style.display = "block";
        goalText.value = previewContainer.dataset.fullText || "";

        saveBtn.style.display = "inline-block";
        saveBtn.dataset.mode = "edit";

        /* ===== Create Raw Save Button ===== */
        let saveRawBtn = document.getElementById("save-raw-btn");

        if (!saveRawBtn) {
            saveRawBtn = document.createElement("button");
            saveRawBtn.id = "save-raw-btn";
            saveRawBtn.textContent = "Save with No AI Processing";
            saveRawBtn.classList.add("secondary-save-btn");
            saveRawBtn.style.marginLeft = "10px";
            saveBtn.insertAdjacentElement("afterend", saveRawBtn);
        }

        /* ===== AI SAVE (LIMITED) ===== */
        saveBtn.onclick = async () => {

            const text = goalText.value.trim();

            if (!text) {
                statusMsg.textContent = "❌ Please write something before saving.";
                return;
            }

            loaderText.textContent = "Processing your goals with AI...";
            loader.style.display = "flex";

            try {
                const res = await fetch("/api/save-goalsheet/", {
                    method: "POST",
                    headers: {
                        "Content-Type": "application/json",
                        "X-CSRFToken": getCookie("csrftoken"),
                    },
                    body: JSON.stringify({ text, no_ai: false }),
                });

                const data = await res.json();
                loader.style.display = "none";

                if (res.ok) {

                    if (data.remaining === 0) {
                        saveBtn.disabled = true;
                        saveBtn.textContent = "Limit Reached";
                        statusMsg.textContent = "Daily limit reached (3/3 used)";
                    } else {
                        saveBtn.textContent = `Save (${data.remaining})`;
                        statusMsg.textContent = data.message;
                    }

                    setTimeout(() => {
                        editor.style.display = "none";
                        previewContainer.style.display = "block";
                        previewText.textContent = data.text || text;
                        previewContainer.dataset.fullText = data.text || text;

                        createBtn.textContent = "Hide Goalsheet";
                        statusMsg.textContent = "";
                    }, 800);

                } else {
                    statusMsg.textContent = data.error || "Failed to save.";
                }

            } catch (err) {
                loader.style.display = "none";
                console.error(err);
                statusMsg.textContent = "❌ Network error.";
            }
        };

        /* ===== RAW SAVE ===== */
        saveRawBtn.onclick = async () => {

            const text = goalText.value.trim();

            loaderText.textContent = "Saving your goalsheet...";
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
                    previewText.textContent = data.text || text;
                    previewContainer.dataset.fullText = data.text || text;

                    editor.style.display = "none";
                    previewContainer.style.display = "block";
                    createBtn.textContent = "Hide Goalsheet";

                    statusMsg.textContent = "";
                } else {
                    statusMsg.textContent = data.error;
                }

            } catch (err) {
                loader.style.display = "none";
                console.error(err);
                statusMsg.textContent = "❌ Network error.";
            }
        };
    });

    /* ============================= */
    loadGoalSheet();
});