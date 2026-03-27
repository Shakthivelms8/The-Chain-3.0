document.addEventListener('DOMContentLoaded', () => {

    const userProfile = {
        username: window.USERNAME || '',
        full_name: window.FULL_NAME || '',
        email: window.EMAIL || '',
        phone_number: window.PHONE_NUMBER || '',
        profile_picture: window.PROFILE_PICTURE || ''
    };

    populateSettings(userProfile);

    // 🔥 Initialize modules ONCE
    try {
        if (typeof initAccountEdit === 'function') initAccountEdit();
        if (typeof initProfilePic === 'function') initProfilePic();
        if (typeof initSecurityModule === 'function') initSecurityModule();
    } catch (err) {
        console.error("Module init failed:", err);
    }
});

function populateSettings(profile) {
    if (!profile) return;

    const fullName = document.getElementById('full-name');
    const username = document.getElementById('username');
    const email = document.getElementById('email');
    const phone = document.getElementById('phone-number');
    const img = document.getElementById('profile-pic-preview');

    if (fullName) fullName.value = profile.full_name || '';
    if (username) username.value = profile.username || '';
    if (email) email.value = profile.email || '';
    if (phone) phone.value = profile.phone_number || '';

    const fallback = `https://api.dicebear.com/7.x/identicon/svg?seed=${encodeURIComponent(profile.username)}`;

    if (img) {
        img.onerror = () => img.src = fallback;
        img.src = profile.profile_picture || fallback;
    }
}