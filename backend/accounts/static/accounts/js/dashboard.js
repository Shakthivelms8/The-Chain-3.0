// === dashboard.js ===
let selectedDate = null;
// Base URL for media files
const MEDIA_BASE = "/media/";

// Helper to get CSRF token for POST requests
function getCookie(name) {
    let cookieValue = null;
    if (document.cookie && document.cookie !== "") {
        const cookies = document.cookie.split(";");
        for (let cookie of cookies) {
            cookie = cookie.trim();
            if (cookie.startsWith(name + "=")) {
                cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
                break;
            }
        }
    }
    return cookieValue;
}

// Fetch user profile from Django backend
async function fetchUserProfile() {
    try {
        const res = await fetch("/api/user-info/");
        if (!res.ok) throw new Error(`Failed to fetch user profile: ${res.status}`);
        const data = await res.json();
        return data;
    } catch (err) {
        console.error("Error fetching user profile:", err);
        return null;
    }
}

// Initialize dashboard
async function initDashboard() {
    const profile = await fetchUserProfile();
    if (!profile) {
        window.location.href = "/signin/";
        return;
    }

    // Populate username display
    const usernameDisplay = document.getElementById("username-display");
    if (usernameDisplay) usernameDisplay.textContent = profile.username || "";

    // Avatar setup
    const avatarImg = document.getElementById("avatar-image");
    const profileIcon = document.getElementById("profilee-icon");
    [avatarImg, profileIcon].forEach(imgEl => {
        if (!imgEl) return;
        imgEl.src = profile.profile_picture
            ? profile.profile_picture.startsWith("/media/")
                ? profile.profile_picture
                : MEDIA_BASE + profile.profile_picture
            : `https://api.dicebear.com/7.x/identicon/svg?seed=${encodeURIComponent(profile.username)}&backgroundColor=1A2320`;
        imgEl.onerror = function () {
            this.onerror = null;
            this.src = `https://api.dicebear.com/7.x/identicon/svg?seed=${encodeURIComponent(profile.username)}&backgroundColor=1A2320`;
        };
    });

    // Full name display
    const fullNameEl = document.getElementById("full-name-display");
    if (fullNameEl) fullNameEl.textContent = profile.full_name || "";

    // Email display
    const emailEl = document.getElementById("email-display");
    if (emailEl) emailEl.textContent = profile.email || "";

    // Phone number display
    const phoneEl = document.getElementById("phone-display");
    if (phoneEl) phoneEl.textContent = profile.phone_number || "";
}

// === Profile Dropdown ===
document.addEventListener("DOMContentLoaded", () => {
    const profileSection = document.getElementById("profile-section");
    const dropdown = document.getElementById("profile-dropdown");

    if (profileSection && dropdown) {
        // Toggle dropdown on profile click
        profileSection.addEventListener("click", (event) => {
            dropdown.classList.toggle("active");
            event.stopPropagation();
        });

        // Close dropdown when clicking outside
        document.addEventListener("click", (event) => {
            if (!profileSection.contains(event.target) && !dropdown.contains(event.target)) {
                dropdown.classList.remove("active");
            }
        });
    }
});

document.addEventListener("click", (event) => {
    const dropdown = document.getElementById("profile-dropdown");
    const profileSection = document.getElementById("profile-section");
    if (!profileSection?.contains(event.target) && !dropdown?.contains(event.target)) {
        dropdown?.classList.remove("show");
    }
});



document.addEventListener("DOMContentLoaded", () => {

    const isMobile = window.innerWidth <= 768;

    const sidebar = document.getElementById("sidebar");
    const overlay = document.getElementById("overlay");
    const originalToggle = document.getElementById("toggleSidebar");

    if (isMobile && originalToggle) {

        // 🔥 Clone toggle for mobile
        const mobileToggle = originalToggle.cloneNode(true);
        mobileToggle.id = "mobileToggleSidebar";

        document.body.appendChild(mobileToggle);

        // Hide original (inside sidebar)
        originalToggle.style.display = "none";

        // ✅ MOBILE CLICK
        mobileToggle.addEventListener("click", (e) => {
            e.stopPropagation();

            sidebar.classList.toggle("active");   // slide
            sidebar.classList.add("expanded");    // 🔥 ensure content visible

            overlay.classList.toggle("active");
        });

        // ✅ CLOSE HANDLER
        overlay.addEventListener("click", () => {
            sidebar.classList.remove("active");
            overlay.classList.remove("active");
        });

    } else if (originalToggle) {

        // ✅ DESKTOP BEHAVIOR
        originalToggle.addEventListener("click", () => {

            const isExpanded = sidebar.classList.toggle("expanded");

            // 🔥 Sync overlay with sidebar state
            if (isExpanded) {
                overlay.classList.add("active");
            } else {
                overlay.classList.remove("active");
            }
        });
    }
});

// === Journaling logic (fixed version) ===
const startJournalingBtn = document.getElementById("start-journaling-btn");
const lowerMid = document.getElementById("lower-mid");

let sessionJournalText = ""; // Local unsaved text
let journalVisible = false;  // UI toggle flag
let imagesChanged = false;

// === Fetch existing journal to determine button text ===
async function initializeJournalButton() {
    try {
        const res = await fetch("/api/get-today-journal/");
        if (res.ok) {
            const data = await res.json();
            if (data.text && data.text.trim() !== "") {
                sessionJournalText = data.text;
                startJournalingBtn.textContent = "Continue Journaling";
            } else {
                startJournalingBtn.textContent = "Start Journaling";
            }
        }
    } catch (err) {
        console.error("Error fetching today's journal:", err);
    }
}
initializeJournalButton();


// ambient binary effect


function generateBinaryLine() {
    let line = "";
    for (let i = 0; i < 30; i++) {
        line += Math.random() > 0.5 ? "1" : "0";
    }
    return line;
}

function spawnGlitch() {
    const container = document.getElementById("ambient-binary");
    if (!container) return;

    const char = document.createElement("div");
    char.className = "glitch-char";

    // random binary char
    char.textContent = Math.random() > 0.5 ? "1" : "0";

    // random position on right side
    char.style.top = Math.random() * 100 + "%";
    char.style.left = Math.random() * 100 + "%";
    char.style.fontSize = (10 + Math.random() * 6) + "px";
    char.style.opacity = 0.1 + Math.random() * 0.2;

    container.appendChild(char);

    setTimeout(() => {
        char.remove();
    }, 600);
}

// === Main button click logic ===
startJournalingBtn?.addEventListener("click", async () => {
    if (!journalVisible) {
        // === SHOW JOURNAL SECTION ===
        journalVisible = true;
        startJournalingBtn.textContent = "Hide";

        const now = new Date();
        const formattedDate = now.toLocaleDateString(undefined, {
            year: "numeric",
            month: "long",
            day: "numeric",
        });

        setTimeout(() => {
            lowerMid.classList.add("active");
        }, 10);
        lowerMid.innerHTML = `
            <div id="journal-wrapper" style="display:flex; gap:20px;">

                <!-- LEFT: JOURNAL -->
                <div id="journal-content" style="flex:3;">
                    <div style="display:flex; align-items:center; gap:10px;">
                        <strong id="journal-date-label">${formattedDate}</strong>
                        <button id="go-today-btn">Today</button>
                    </div>

                    <textarea placeholder="Write your journal entry here..." rows="8">${sessionJournalText}</textarea>

                    <div class="journal-buttons">
                        <button id="save-journal-btn">Save</button>
                        <button id="ai-rephrase-btn">AI Rephrase</button>
                        <button id="undo-btn" style="display: none;">Undo</button>
                    </div>

                    <p id="status-msg"></p>

                    <div class="image-section">
                        <input type="file" id="image-upload" multiple accept="image/*" style="display:none;" />
                        <button id="add-image-btn">Add Picture</button>
                        <div id="image-preview-container"></div>
                    </div>

                    <div id="ambient-binary"></div>
                </div>

                <!-- RIGHT: MISSED DAYS -->
                <div id="missed-days-panel" style="flex:1;">
                    <h4>Missed Days</h4>
                    <div id="missed-days-list"></div>
                </div>

            </div>
        `;
        

        document.getElementById("go-today-btn").addEventListener("click", async () => {
            const today = new Date().toISOString().split("T")[0];
            selectedDate = today;

            try {
                const res = await fetch(`/api/get-journal-by-date/?date=${today}`);
                const data = await res.json();

                const textarea = document.querySelector("#journal-content textarea");
                const previewContainer = document.getElementById("image-preview-container");
                const saveBtn = document.getElementById("save-journal-btn");
                const statusMsg = document.getElementById("status-msg");

                // 🔥 Load content
                textarea.value = data.text || "";

                previewContainer.innerHTML = "";
                (data.images || []).forEach(url => {
                    const imgWrapper = document.createElement("div");
                    imgWrapper.className = "image-thumb";

                    imgWrapper.innerHTML = `
                        <img src="${url}" />
                        <span class="delete-img">×</span>
                    `;

                    previewContainer.appendChild(imgWrapper);
                });

                // 🔒 Lock logic
                if (data.is_locked) {
                    textarea.disabled = true;
                    saveBtn.disabled = true;
                    statusMsg.textContent = "🔒 This entry is finalized";
                } else {
                    textarea.disabled = false;
                    saveBtn.disabled = false;
                    statusMsg.textContent = "";
                }

                // 🔥 Update header
                document.getElementById("journal-date-label").textContent =
                    formatDatePretty(today);

            } catch (err) {
                console.error("Failed to load today's journal", err);
            }
        });


        (async () => {
            try {
                const res = await fetch("/api/get-today-journal/");
                if (!res.ok) return;

                const data = await res.json();

                const textarea = document.querySelector("#journal-content textarea");
                const saveBtn = document.getElementById("save-journal-btn");
                const statusMsg = document.getElementById("status-msg");
                const previewContainer = document.getElementById("image-preview-container");

                // 🔥 Set text
                textarea.value = data.text || "";

                // 🔥 Load images
                previewContainer.innerHTML = "";

                (data.images || []).forEach(url => {
                    const imgWrapper = document.createElement("div");
                    imgWrapper.className = "image-thumb";

                    imgWrapper.innerHTML = `
                        <img src="${url}" />
                        <span class="delete-img">×</span>
                    `;

                    previewContainer.appendChild(imgWrapper);
                });

                // 🔥 LOCK LOGIC (THIS IS THE MAIN PART)
                if (data.is_locked) {
                    textarea.disabled = true;
                    saveBtn.disabled = true;
                    statusMsg.textContent = "🔒 This entry is finalized";
                } else {
                    textarea.disabled = false;
                    saveBtn.disabled = false;
                    statusMsg.textContent = "";
                }

            } catch (err) {
                console.error("Failed to load today's journal", err);
            }
        })();

        // ✅ ADD HERE
        setTimeout(() => {
            loadMissedDays();
        }, 100);




        const saveBtn = document.getElementById("save-journal-btn");
        if (saveBtn) {
            saveBtn.disabled = false;
            saveBtn.classList.remove("disabled-btn");
        }
        
        // 📎 Image Upload Logic
        const addImageBtn = document.getElementById("add-image-btn");
        const imageInput = document.getElementById("image-upload");
        const previewContainer = document.getElementById("image-preview-container");

        previewContainer.addEventListener("click", async (event) => {
            const deleteBtn = event.target.closest(".delete-img");
            if (!deleteBtn) return;

            const imgWrapper = deleteBtn.closest(".image-thumb");
            const img = imgWrapper.querySelector("img");
            const fullUrl = img.src;
            const urlObj = new URL(fullUrl);
            const imageUrl = urlObj.pathname;

            console.log("Delete clicked:", imageUrl);
                // 🔥 ADD THIS BLOCK HERE
            if (imageUrl.startsWith("data:")) {
                imgWrapper.remove();
                updateSaveButtonState();
                return;
            }

            // Case 1: Unsaved preview
            if (imageUrl.startsWith("data:")) {
                const index = Array.from(previewContainer.children).indexOf(imgWrapper);

                if (index > -1 && index < pendingImages.length) {
                    pendingImages.splice(index, 1);
                }

                imgWrapper.remove();
                updateSaveButtonState();
                return;
            }

            // Case 2: Saved image
            try {
                const response = await fetch("/api/delete-journal-image/", {
                    method: "POST",
                    credentials: "include",   // 🔥 VERY IMPORTANT
                    headers: {
                        "X-CSRFToken": getCookie("csrftoken")
                    },
                    body: JSON.stringify({ url: imageUrl })
                });

                let result;
                try {
                    result = await response.json();
                } catch (e) {
                    console.error("Non-JSON response (likely CSRF error)");
                    return;
                }

                if (response.ok) {
                    imgWrapper.remove();
                    lastSavedImageCount = previewContainer.children.length;
                    updateSaveButtonState();
                } else {
                    console.error(result.error);
                }

            } catch (error) {
                console.error("Delete failed:", error);
            }
        });
        addImageBtn?.addEventListener("click", () => {
            imageInput.click();
        });

        async function compressImage(file) {
            return new Promise((resolve) => {
                const img = new Image();
                const reader = new FileReader();

                reader.onload = function (e) {
                    img.src = e.target.result;
                };

                img.onload = function () {
                    const canvas = document.createElement("canvas");

                    const MAX_WIDTH = 1280;
                    const scale = Math.min(1, MAX_WIDTH / img.width);

                    canvas.width = img.width * scale;
                    canvas.height = img.height * scale;

                    const ctx = canvas.getContext("2d");
                    ctx.drawImage(img, 0, 0, canvas.width, canvas.height);

                    canvas.toBlob(
                        (blob) => {
                            const compressedFile = new File([blob], file.name, {
                                type: "image/jpeg",
                            });
                            resolve(compressedFile);
                        },
                        "image/jpeg",
                        0.7
                    );
                };

                reader.readAsDataURL(file);
            });
        }


        let pendingImages = [];

        imageInput.addEventListener("change", async (e) => {
            const files = Array.from(e.target.files);
            if (!files.length) return;

            const MAX_SIZE = 5 * 1024 * 1024; // 5MB

            for (const file of files) {

                // ✅ Allow only images
                if (!file.type.startsWith("image/")) {
                    alert("Invalid file");
                    continue;
                }

                // ✅ Prevent huge raw files
                if (file.size > MAX_SIZE) {
                    alert("Image too large (max 5MB)");
                    continue;
                }

                // 🔥 COMPRESS HERE
                const compressedFile = await compressImage(file);

                pendingImages.push(compressedFile);

                const reader = new FileReader();
                reader.onload = function (event) {
                    const imgWrapper = document.createElement("div");
                    imgWrapper.className = "image-thumb";

                    imgWrapper.innerHTML = `
                        <img src="${event.target.result}" />
                        <span class="delete-img">×</span>
                    `;

                    previewContainer.appendChild(imgWrapper);
                    updateSaveButtonState();
                };

                reader.readAsDataURL(compressedFile);
            }

            imageInput.value = "";
        });

        const journalTextArea = document.querySelector("#journal-content textarea");
        // Load existing images
        try {
            const res = await fetch("/api/get-today-journal/");
            if (res.ok) {
                const data = await res.json();
                if (data.images && data.images.length > 0) {
                    data.images.forEach(url => {
                        const imgWrapper = document.createElement("div");
                        imgWrapper.className = "image-thumb";

                        imgWrapper.innerHTML = `
                            <img src="${url}" />
                            <span class="delete-img">×</span>
                        `;

                        previewContainer.appendChild(imgWrapper);
                    });
                }
            }
        } catch (err) {
            console.error("Failed to load images", err);
        }
        const statusMsg = document.getElementById("status-msg");
        let originalText = journalTextArea.value;

        // === AI Rephrase ===
        const aiRephraseBtn = document.getElementById("ai-rephrase-btn");
        const undoBtn = document.getElementById("undo-btn");

        aiRephraseBtn?.addEventListener("click", async () => {
            const userText = journalTextArea.value.trim();
            if (!userText) return alert("Please enter some text before clicking Rephrase.");

            statusMsg.textContent = "Rephrasing with AI...";
            try {
                const response = await fetch("/api/rephrase/", {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify({ text: userText }),
                });
                if (response.ok) {
                    const data = await response.json();
                    originalText = journalTextArea.value;
                    journalTextArea.value = data.rephrased || "";
                    undoBtn.style.display = "inline-block";
                    statusMsg.textContent = "Rephrased successfully.";
                } else {
                    statusMsg.textContent = "Error: Failed to rephrase.";
                }
            } catch (err) {
                console.error(err);
                statusMsg.textContent = "Network error.";
            }
        });

        undoBtn?.addEventListener("click", () => {
            journalTextArea.value = originalText;
            undoBtn.style.display = "none";
            statusMsg.textContent = "Rephrasing undone.";
        });

        // === Save button ===
        // === Save button ===
        let lastSavedText = sessionJournalText;
        let lastSavedImageCount = previewContainer.children.length;

        // 🔥 Central save state controller
        function updateSaveButtonState() {
            const currentText = journalTextArea.value.trim();
            const currentImageCount = previewContainer.children.length;

            const textChanged = currentText !== lastSavedText.trim();
            const imagesChanged = currentImageCount !== lastSavedImageCount;

            if (textChanged || imagesChanged) {
                saveBtn.disabled = false;
                saveBtn.classList.remove("disabled-btn");
            } else {
                saveBtn.disabled = true;
                saveBtn.classList.add("disabled-btn");
            }
        }
        // 🔥 Initial check
        updateSaveButtonState();

        let typingTimeout;
        // 🧠 Enable/disable when typing
        journalTextArea.addEventListener("input", () => {
            updateSaveButtonState();
            spawnGlitch();
                
        });

        // 💾 Save button click
        saveBtn?.addEventListener("click", async () => {

            const text = journalTextArea.value.trim();
            const hasText = text.length > 0;
            const hasImages = previewContainer.children.length > 0;

            if (!hasText && !hasImages) {
                statusMsg.textContent = "Cannot save empty entry.";
                return;
            }

            statusMsg.textContent = "Saving journal...";

            try {

                // 🔥 Use FormData instead of JSON
                const formData = new FormData();
                formData.append("text", text);

                // pendingImages must exist in your outer scope
                pendingImages.forEach(file => {
                    formData.append("images", file);
                });

                const today = new Date().toISOString().split("T")[0];

                // 🔥 Decide endpoint safely
                let url = "/api/save-journal/";

                if (selectedDate && selectedDate !== today) {
                    url = "/api/save-journal-for-date/";
                }

                // 🔥 Always send date (safe even for today)
                formData.append("date", selectedDate || today);

                const res = await fetch(url, {
                    method: "POST",
                    headers: {
                        "X-CSRFToken": getCookie("csrftoken"),
                    },
                    body: formData,
                });

                const data = await res.json();

                if (res.ok) {

                    lastSavedText = text;
                    pendingImages = [];

                    // 🔥 Reload images from backend to replace base64 previews
                    let refreshUrl = "/api/get-today-journal/";

                    if (selectedDate && selectedDate !== today) {
                        refreshUrl = `/api/get-journal-by-date/?date=${selectedDate}`;
                    }
                    
                    const refresh = await fetch(refreshUrl);
                    const freshData = await refresh.json();

                    previewContainer.innerHTML = "";

                    freshData.images.forEach(url => {
                        const imgWrapper = document.createElement("div");
                        imgWrapper.className = "image-thumb";

                        imgWrapper.innerHTML = `
                            <img src="${url}" />
                            <span class="delete-img">×</span>
                        `;

                        previewContainer.appendChild(imgWrapper);
                    });

                    lastSavedImageCount = previewContainer.children.length;

                    statusMsg.textContent =
                        `✅ Saved successfully at ${new Date().toLocaleTimeString()}`;

                    updateSaveButtonState();
                } else {
                    statusMsg.textContent =
                        `❌ Failed: ${data.error || "Unknown error"}`;
                }

            } catch (err) {
                console.error(err);
                statusMsg.textContent = "❌ Network error.";
            }
        });


    } else {
        // === HIDE JOURNAL SECTION ===
        journalVisible = false;
        lowerMid.classList.remove("active");
        lowerMid.innerHTML = "";

        // Restore button label based on content presence
        startJournalingBtn.textContent =
            sessionJournalText.trim() !== ""
                ? "Continue Journaling"
                : "Start Journaling";
    }
});


function formatDatePretty(dateStr) {
    const date = new Date(dateStr);
    return date.toLocaleDateString(undefined, {
        year: "numeric",
        month: "long",
        day: "numeric"
    });
}



async function loadMissedDays() {
    try {
        const res = await fetch("/api/missed-days/");
        if (!res.ok) return;

        const data = await res.json();
        renderMissedDays(data.missed_days || []);
    } catch (err) {
        console.error("Failed to load missed days", err);
    }
}

function renderMissedDays(days) {
    const container = document.getElementById("missed-days-list");
    if (!container) return;

    container.innerHTML = "";

    if (days.length === 0) {
        container.innerHTML = "<p>No missed days</p>";
        return;
    }

    days.forEach(date => {
        const btn = document.createElement("div");
        btn.className = "missed-day-card";
        btn.textContent = formatDatePretty(date);

        btn.addEventListener("click", () => {
            openMissedDay(date);
        });

        container.appendChild(btn);
    });
}


async function openMissedDay(date) {
    selectedDate = date;

    try {
        const res = await fetch(`/api/get-journal-by-date/?date=${date}`);
        const data = await res.json();

        const textarea = document.querySelector("#journal-content textarea");
        const saveBtn = document.getElementById("save-journal-btn");
        const previewContainer = document.getElementById("image-preview-container");
        const statusMsg = document.getElementById("status-msg");

        // 🔥 Set text
        textarea.value = data.text || "";

        // 🔥 Reset images
        previewContainer.innerHTML = "";

        (data.images || []).forEach(url => {
            const imgWrapper = document.createElement("div");
            imgWrapper.className = "image-thumb";

            imgWrapper.innerHTML = `
                <img src="${url}" />
                <span class="delete-img">×</span>
            `;

            previewContainer.appendChild(imgWrapper);
        });

        // 🔥 LOCK / UNLOCK LOGIC
        if (data.is_locked) {
            textarea.disabled = true;
            saveBtn.disabled = true;
            statusMsg.textContent = "🔒 This entry is finalized";
        } else {
            textarea.disabled = false;
            saveBtn.disabled = false;
            statusMsg.textContent = "";
        }

        // 🔥 Update header
        const header = document.querySelector("#journal-content strong");
        header.textContent = formatDatePretty(date) + " (Missed)";

    } catch (err) {
        console.error("Failed to load missed journal", err);
    }
}

// === Initialize Dashboard ===
document.addEventListener("DOMContentLoaded", initDashboard);



