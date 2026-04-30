import { initInstallApp } from "./installapp.js";
// ==============================
// DOM READY (MERGED CLEANLY)
// ==============================
document.addEventListener("DOMContentLoaded", () => {

    // 🔥 FORCE SCROLL TO TOP ON RELOAD
    if ("scrollRestoration" in history) {
        history.scrollRestoration = "manual";
    }
    window.scrollTo(0, 0);

    // ==============================
    // FADE-IN
    // ==============================
    document.body.style.opacity = 0;

    setTimeout(() => {
        document.body.style.transition = "opacity 1s ease";
        document.body.style.opacity = 1;
    }, 50);

    // ==============================
    // ECLIPSE HOVER
    // ==============================
    const eclipse = document.querySelector(".eclipse");
    if (eclipse) {
        eclipse.addEventListener("mouseenter", () => {
            eclipse.style.boxShadow = "0 0 40px rgba(139,174,141,0.4)";
        });

        eclipse.addEventListener("mouseleave", () => {
            eclipse.style.boxShadow = "0 0 10px rgba(139,174,141,0.2)";
        });
    }


    
    initInstallApp();
});


// ==============================
// LEARN MORE MODAL (UNCHANGED)
// ==============================
function openLearnMore() {
    document.getElementById("learnMoreModal").classList.remove("hidden");
    document.body.classList.add("no-scroll");
}

function closeLearnMore() {
    document.getElementById("learnMoreModal").classList.add("hidden");
    document.body.classList.remove("no-scroll");
}


// ==============================
// CONTACT MODAL (NEW)
// ==============================
function openContactModal() {
    const modal = document.getElementById("contactModal");
    if (!modal) return;

    modal.classList.remove("hidden");
    document.body.classList.add("no-scroll");
}

function closeContactModal() {
    const modal = document.getElementById("contactModal");
    if (!modal) return;

    modal.classList.add("hidden");
    document.body.classList.remove("no-scroll");
}


// ==============================
// GLOBAL CLICK HANDLER (MERGED)
// ==============================
window.onclick = function (event) {

    const learnModal = document.getElementById("learnMoreModal");
    const contactModal = document.getElementById("contactModal");

    // Learn More close
    if (learnModal && event.target === learnModal) {
        learnModal.classList.add("hidden");
        document.body.classList.remove("no-scroll");
    }

    // Contact close
    if (contactModal && event.target === contactModal) {
        contactModal.classList.add("hidden");
        document.body.classList.remove("no-scroll");
    }
};


// ==============================
// OPTIONAL: SCROLL TO CONTACT
// ==============================
function scrollToContact() {
    const section = document.querySelector(".contact");
    if (!section) return;

    section.scrollIntoView({
        behavior: "smooth"
    });
}