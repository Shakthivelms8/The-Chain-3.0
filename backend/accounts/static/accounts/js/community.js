document.addEventListener("DOMContentLoaded", () => {

    const learnMoreBtn = document.querySelector(".btn.outline");
    const joinBtn = document.querySelector(".btn.bronze");

    /* ============================= */
    /* 🔹 LEARN MORE MODAL */
    /* ============================= */

    if (learnMoreBtn) {

        const modalOverlay = document.createElement("div");
        modalOverlay.id = "communityModal";

        const modalBox = document.createElement("div");
        modalBox.className = "community-modal-box";

        modalBox.innerHTML = `
            <button class="close-btn">×</button>

            <h2>Community</h2>

            <p>Taking a step forward, the Community is a space where users move beyond personal reflection and begin to connect with others.</p>

            <p>It is not just a feed — it is a different layer of the application where users can share thoughts, journals, and experiences.</p>

            <p>Once shared, these become visible to people who are meaningfully connected — not randomly selected.</p>

            <p>The system understands behavioral patterns through your journals and connects you with people who think and feel similarly.</p>

            <p>This creates a space where interactions are intentional and meaningful.</p>

            <p>If something resonates, you can reach out — but only through requests.</p>

            <p class="highlight">
                The goal is to bring people closer to those who truly understand them.
            </p>
        `;

        modalOverlay.appendChild(modalBox);
        document.body.appendChild(modalOverlay);

        learnMoreBtn.addEventListener("click", () => {
            modalOverlay.style.display = "flex";
            document.body.style.overflow = "hidden";
        });

        const closeBtn = modalBox.querySelector(".close-btn");

        closeBtn.addEventListener("click", closeModal);

        modalOverlay.addEventListener("click", (e) => {
            if (e.target === modalOverlay) closeModal();
        });

        document.addEventListener("keydown", (e) => {
            if (e.key === "Escape") closeModal();
        });

        function closeModal() {
            modalOverlay.style.display = "none";
            document.body.style.overflow = "";
        }
    }


    /* ============================= */
    /* 🔹 JOIN COMMUNITY (POLL) */
    /* ============================= */

    if (joinBtn) {
        joinBtn.addEventListener("click", openPollModal);
    }

    function openPollModal() {

        const overlay = document.createElement("div");
        overlay.className = "poll-overlay";

        const box = document.createElement("div");
        box.className = "poll-box";

        box.innerHTML = `
            <h3>Community Feature</h3>

            <p>
                This feature is currently in the planning phase.
                It will only be implemented if users are interested.
            </p>

            <p class="highlight">
                Would you like to be part of this community?
            </p>

            <p id="poll-current-status" style="margin-top:10px; font-size:0.85rem; color:#8BAE8D;">
                Checking your response...
            </p>

            <div class="poll-actions">
                <button id="poll-yes" class="btn bronze">Yes</button>
                <button id="poll-no" class="btn outline">No</button>
            </div>

            <p id="poll-status" style="margin-top:10px; font-size:0.85rem;"></p>
        `;

        overlay.appendChild(box);
        document.body.appendChild(overlay);

        const yesBtn = box.querySelector("#poll-yes");
        const noBtn = box.querySelector("#poll-no");
        const status = box.querySelector("#poll-status");
        const currentStatus = box.querySelector("#poll-current-status");

        let loading = false;

        /* ============================= */
        /* 🔹 FETCH CURRENT VOTE */
        /* ============================= */
        fetch("/api/community-poll-status/", {
            credentials: "include"
        })
        .then(res => res.json())
        .then(data => {

            // RESET


            // THEN apply based on previous vote
            if (!data.voted) {
                currentStatus.textContent = "You haven't responded yet.";
            } else if (data.interested) {
                currentStatus.textContent = "You previously voted YES.";

            } else {
                currentStatus.textContent = "You previously voted NO.";

            } 

        })
        .catch(() => {
            currentStatus.textContent = "Unable to fetch your response.";
        });


        /* ============================= */
        /* 🔹 HANDLE VOTE */
        /* ============================= */
        async function handleVote(choice) {
            if (loading) return;
            loading = true;

            yesBtn.disabled = true;
            noBtn.disabled = true;

            status.textContent = "Submitting...";

            try {
                const res = await fetch("/api/community-poll/", {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    credentials: "include",
                    body: JSON.stringify({ interested: choice })
                });

                await res.json();

                status.textContent = "Response recorded ✓";

                // 🔥 Update UI instantly
                if (choice) {
                    currentStatus.textContent = "You voted YES.";
                } else {
                    currentStatus.textContent = "You voted NO.";
                }

                setTimeout(() => {
                    overlay.remove();
                    loadPollStats();
                }, 700);

            } catch (err) {
                console.error("Poll failed", err);
                status.textContent = "Something went wrong";
                yesBtn.disabled = false;
                noBtn.disabled = false;
                loading = false;
            }
        }

        yesBtn.addEventListener("click", () => handleVote(true));
        noBtn.addEventListener("click", () => handleVote(false));

        overlay.addEventListener("click", (e) => {
            if (e.target === overlay) overlay.remove();
        });
    }


    /* ============================= */
    /* 🔹 LOAD POLL STATS */
    /* ============================= */

    async function loadPollStats() {
        try {
            const res = await fetch("/api/community-poll-stats/", {
                credentials: "include"
            });

            const data = await res.json();

            const section = document.querySelector(".poll-placeholder .box");

            if (!section) return;

            section.innerHTML = `
                <h2>Community Pulse</h2>
                <p><strong>${data.interested_votes}</strong> users are interested</p>
                <p>Total responses: ${data.total_votes}</p>
            `;

        } catch (err) {
            console.error("Failed to load stats", err);
        }
    }

    loadPollStats();

});