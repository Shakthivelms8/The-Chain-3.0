// === settings.js ===

document.addEventListener('DOMContentLoaded', () => {
    const profileForm = document.getElementById('profile-form');

    // Populate settings from template context
    function populateSettings(profile) {
        if (!profile) return;

        const fullNameInput = document.getElementById('full-name');
        const usernameInput = document.getElementById('username');
        const emailInput = document.getElementById('email');
        const phoneInput = document.getElementById('phone-number');
        const profilePicPreview = document.getElementById('profile-pic-preview');

        if (fullNameInput) fullNameInput.value = profile.full_name || '';
        if (usernameInput) usernameInput.value = profile.username || '';
        if (emailInput) emailInput.value = profile.email || '';
        if (phoneInput) phoneInput.value = profile.phone_number || '';

        // Fallback avatar
        const fallbackUrl = `https://api.dicebear.com/7.x/identicon/svg?seed=${encodeURIComponent(profile.username)}&backgroundColor=1A2320`;

        let avatarUrl = profile.profile_picture || fallbackUrl;
        if (profilePicPreview) {
            profilePicPreview.onerror = () => {
                profilePicPreview.onerror = null;
                profilePicPreview.src = fallbackUrl;
            };
            profilePicPreview.src = avatarUrl;
        }
    }

    // Get profile data from Django template variables
    const userProfile = {
        username: window.USERNAME || '',
        full_name: window.FULL_NAME || '',
        email: window.EMAIL || '',
        phone_number: window.PHONE_NUMBER || '',
        profile_picture: window.PROFILE_PICTURE || ''
    };

    populateSettings(userProfile);

    // === Import child modules ===
    importAccountModule();
    importProfilePicModule();
    importSecurityModule();
    importProfileInfoModule();
});

function getCSRFToken() {
    return document.cookie
        .split("; ")
        .find(row => row.startsWith("csrftoken="))
        ?.split("=")[1];
}


const dialog = document.getElementById("delete-dialog");
const openBtn = document.getElementById("delete-account-btn");
const cancelBtn = document.getElementById("cancel-delete");
const confirmBtn = document.getElementById("confirm-delete");

// ----------------------------
// 🔓 Open dialog
// ----------------------------
openBtn?.addEventListener("click", () => {
    dialog.style.display = "flex";
});

// ----------------------------
// ❌ Cancel delete
// ----------------------------
cancelBtn?.addEventListener("click", () => {
    dialog.style.display = "none";
});

// ----------------------------
// 🗑️ Confirm delete
// ----------------------------
confirmBtn?.addEventListener("click", async () => {
    try {
        const res = await fetch("/api/delete-account/", {
            method: "POST",
            headers: {
                "X-CSRFToken": getCSRFToken()
            }
        });


    confirmBtn.disabled = true;
    confirmBtn.textContent = "Deleting...";
        if (!res.ok) {
            confirmBtn.disabled = false;
            confirmBtn.textContent = "Delete";
            throw new Error("Delete failed");
        }

        // 📄 Download PDF
        const blob = await res.blob();
        const url = window.URL.createObjectURL(blob);

        const a = document.createElement("a");
        a.href = url;
        a.download = "your_data.pdf";
        document.body.appendChild(a);
        a.click();
        a.remove();

        // Close dialog
        dialog.style.display = "none";

        // 🔄 Redirect after short delay
        setTimeout(() => {
            window.location.href = "/";
        }, 1500);

    } catch (err) {
        console.error("Delete failed:", err);
    }
});

function importAccountModule() {
    const script = document.createElement('script');
    script.src = `/static/accounts/js/settings/account.js?v=${Date.now()}`; // cache-buster
    script.onload = () => {
        if (typeof initAccountEdit === 'function') initAccountEdit();
    };
    document.body.appendChild(script);
}

function importProfilePicModule() {
    const script = document.createElement('script');
    script.src = `/static/accounts/js/settings/profilepic.js?v=${Date.now()}`;
    script.onload = () => {
        if (typeof initProfilePic === 'function') initProfilePic();
    };
    document.body.appendChild(script);
}

function importSecurityModule() {
    const script = document.createElement('script');
    script.src = `/static/accounts/js/settings/security.js?v=${Date.now()}`;
    script.type = 'module';
    script.onload = () => {
        import(`/static/accounts/js/settings/security.js?v=${Date.now()}`)
            .then(module => {
                if (typeof module.initSecurityModule === 'function') module.initSecurityModule();
            })
            .catch(err => console.error('Failed to dynamically import security.js', err));
    };
    document.body.appendChild(script);
}

function importProfileInfoModule() {
    const script = document.createElement('script');
    script.src = `/static/accounts/js/settings/profileinfo.js?v=${Date.now()}`;
    script.onload = () => {
        if (typeof initProfileInfoModule === 'function') {
            initProfileInfoModule();
        }
    };
    document.body.appendChild(script);
}