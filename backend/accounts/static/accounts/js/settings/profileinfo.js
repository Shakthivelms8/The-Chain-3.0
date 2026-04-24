// === profileinfo.js ===

function initProfileInfoModule() {
    populateDropdowns();
    setFormDisabledState(true); 
    loadPersonalInfo();   // 🔥 fetch existing data
    setupEditControls();
}

// ----------------------------
// 🔽 Populate dropdowns
// ----------------------------
function populateDropdowns() {
    const dropdowns = {
        "gender": ["Male", "Female", "Other"],
        "relationship-status": ["Single", "In a relationship", "Married"],
        "sleep-pattern": ["Early bird", "Night owl", "Irregular"],
        "physical-activity": ["Low", "Moderate", "High"],
        "smoking": ["No", "Occasionally", "Yes"],
        "alcohol": ["No", "Occasionally", "Yes"]
    };

    Object.entries(dropdowns).forEach(([id, values]) => {
        const select = document.getElementById(id);
        if (!select) return;

        select.innerHTML = "";

        // Default option
        const defaultOption = document.createElement("option");
        defaultOption.value = "";
        defaultOption.textContent = "Select";
        select.appendChild(defaultOption);

        // Populate values
        values.forEach(val => {
            const option = document.createElement("option");
            option.value = val.toLowerCase().replace(/\s+/g, "_");
            option.textContent = val;
            select.appendChild(option);
        });

        select.disabled = true; // locked initially
    });
}

const section = document.querySelector(".personal-info-section");

// On edit
section?.classList.add("editing");

// On save / cancel
section?.classList.remove("editing");

// ----------------------------
// 🔽 Load existing data (GET)
// ----------------------------
async function loadPersonalInfo() {
    try {
        const res = await fetch("/api/personal-info/");
        if (!res.ok) throw new Error("Failed to fetch");

        const data = await res.json();
        const info = data.personal_info || {};

        // Inputs
        document.getElementById("age").value = info.age || "";
        document.getElementById("occupation").value = info.occupation || "";
        document.getElementById("mental-state").value = info.mental_state || "";

        // Dropdowns
        setSelectValue("gender", info.gender);
        setSelectValue("relationship-status", info.relationship_status);
        setSelectValue("sleep-pattern", info.sleep_pattern);
        setSelectValue("physical-activity", info.physical_activity);
        setSelectValue("smoking", info.smoking);
        setSelectValue("alcohol", info.alcohol);

    } catch (err) {
        console.error("Error loading personal info:", err);
    }
}

// ----------------------------
// 🔽 Helper for selects
// ----------------------------
function setSelectValue(id, value) {
    const el = document.getElementById(id);
    if (!el) return;
    el.value = value || "";
}

// ----------------------------
// ✏️ Edit / Save / Cancel
// ----------------------------
function setupEditControls() {
    const editBtn = document.getElementById("personal-edit-btn");
    const saveBtn = document.getElementById("personal-save-btn");
    const cancelBtn = document.getElementById("personal-cancel-btn");

    const inputs = document.querySelectorAll("#personal-info-form input, #personal-info-form select");

    // Enable editing
    editBtn?.addEventListener("click", () => {
        inputs.forEach(el => el.disabled = false);

        editBtn.style.display = "none";
        saveBtn.style.display = "inline-block";
        cancelBtn.style.display = "inline-block";
    });

    // Cancel editing
    cancelBtn?.addEventListener("click", () => {
        inputs.forEach(el => el.disabled = true);

        saveBtn.style.display = "none";
        cancelBtn.style.display = "none";
        editBtn.style.display = "inline-block";

        // 🔥 Reload original data (important)
        loadPersonalInfo();
    });

    // Save data (POST)
    saveBtn?.addEventListener("click", async () => {

        const payload = {
            age: document.getElementById("age").value,
            gender: document.getElementById("gender").value,
            occupation: document.getElementById("occupation").value,
            relationship_status: document.getElementById("relationship-status").value,
            sleep_pattern: document.getElementById("sleep-pattern").value,
            physical_activity: document.getElementById("physical-activity").value,
            smoking: document.getElementById("smoking").value,
            alcohol: document.getElementById("alcohol").value,
            mental_state: document.getElementById("mental-state").value,
        };

        try {
            const res = await fetch("/api/personal-info/", {
                method: "POST",
                headers: {
                    "Content-Type": "application/json",
                },
                body: JSON.stringify(payload),
            });

            const data = await res.json();

            if (res.ok) {
                // Lock again
                inputs.forEach(el => el.disabled = true);

                saveBtn.style.display = "none";
                cancelBtn.style.display = "none";
                editBtn.style.display = "inline-block";

                // console.log("Personal info saved");
            } else {
                console.error("Save error:", data.error);
            }

        } catch (err) {
            console.error("Save failed:", err);
        }
    });
}

function setFormDisabledState(disabled = true) {
    const inputs = document.querySelectorAll("#personal-info-form input, #personal-info-form select");
    inputs.forEach(el => el.disabled = disabled);
}