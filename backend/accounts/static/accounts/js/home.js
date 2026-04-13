// FADE-IN
document.addEventListener("DOMContentLoaded", () => {
    document.body.style.opacity = 0;

    setTimeout(() => {
        document.body.style.transition = "opacity 1s ease";
        document.body.style.opacity = 1;
    }, 50);
});

// ECLIPSE HOVER
document.addEventListener("DOMContentLoaded", () => {
    const eclipse = document.querySelector(".eclipse");
    if (!eclipse) return;

    eclipse.addEventListener("mouseenter", () => {
        eclipse.style.boxShadow = "0 0 40px rgba(139,174,141,0.4)";
    });

    eclipse.addEventListener("mouseleave", () => {
        eclipse.style.boxShadow = "0 0 10px rgba(139,174,141,0.2)";
    });
});