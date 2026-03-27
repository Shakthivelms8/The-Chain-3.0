// Optional gentle fade-in animation
document.addEventListener("DOMContentLoaded", () => {
    document.body.style.opacity = 0;
    setTimeout(() => {
        document.body.style.transition = "opacity 2s";
        document.body.style.opacity = 1;
    }, 100);
});

document.addEventListener("DOMContentLoaded", () => {
    const eclipse = document.querySelector(".eclipse");

    eclipse.addEventListener("mouseenter", () => {
        eclipse.style.boxShadow = "0 0 40px rgba(139,174,141,0.6), 0 0 80px rgba(139,174,141,0.3)";
    });

    eclipse.addEventListener("mouseleave", () => {
        eclipse.style.boxShadow = "0 0 20px rgba(139,174,141,0.2)";
    });
});
