// ==============================
// INSTALL APP MODULE
// ==============================

let deferredPrompt = null;

// Detect platform label
function getPlatformLabel() {
    const ua = navigator.userAgent.toLowerCase();

    if (ua.includes("windows")) return "Install for Windows";
    if (ua.includes("android")) return "Install for Android";
    if (ua.includes("iphone") || ua.includes("ipad")) return "Install on iPhone";

    return "Install App";
}

// 🔥 STRONG standalone detection
function isRunningStandalone() {
    return (
        window.matchMedia('(display-mode: standalone)').matches ||
        window.matchMedia('(display-mode: fullscreen)').matches ||
        window.navigator.standalone === true ||
        document.referrer.includes('android-app://')
    );
}

// Initialize install system
export function initInstallApp() {

    const installBtn = document.getElementById("install-app-btn");
    if (!installBtn) return;

    // 🔥 HARD BLOCK (no delay, no flicker)
    if (isRunningStandalone()) {
        console.log("✅ Running inside installed app — hiding button");
        installBtn.style.display = "none";
        return; // 🔥 STOP everything else
    }

    // Set dynamic label
    installBtn.textContent = getPlatformLabel();

    // Capture install prompt
    window.addEventListener("beforeinstallprompt", (e) => {
        e.preventDefault();
        deferredPrompt = e;
        console.log("✅ Install prompt ready");
    });

    // Handle install click
    installBtn.addEventListener("click", async () => {

        if (deferredPrompt) {
            deferredPrompt.prompt();

            const choice = await deferredPrompt.userChoice;

            if (choice.outcome === "accepted") {
                console.log("🎉 User installed app");
                installBtn.style.display = "none";
            }

            deferredPrompt = null;

        } else {
            if (typeof openInstallModal === "function") {
                openInstallModal();
            } else {
                alert("Install not supported on this device.");
            }
        }
    });

    // 🔥 Hide after install event
    window.addEventListener("appinstalled", () => {
        console.log("🎉 App installed (event)");
        installBtn.style.display = "none";
    });
}