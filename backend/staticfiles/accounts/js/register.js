console.log("✅ JavaScript file loaded successfully!");


// GOOGLE SIGN-IN
window.handleCredentialResponse = function(response) {
    console.log("🔥 Google callback triggered");

    fetch("/api/google-signin/", {
        method: "POST",
        headers: {
            "Content-Type": "application/json",
            "X-CSRFToken": csrftoken
        },
        body: JSON.stringify({
            credential: response.credential
        })
    })
    .then(res => res.json())
    .then(data => {
        console.log("✅ Backend response:", data);

        if (data.status === "success") {
            window.location.href = data.redirect;
        } else {
            alert(data.message);
        }
    })
    .catch(err => {
        console.error(err);
        alert("Google Sign-In failed");
    });
};

// CSRF helper function for Django POST requests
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

const csrftoken = getCookie('csrftoken');



// DOMContentLoaded
document.addEventListener("DOMContentLoaded", function () {

    let verificationCode;
    let countdown;
    let codeValid = false;
    let timeLeft = 20;

    const registerForm = document.getElementById("register-form");
    const verifySection = document.getElementById("verify-section");
    const verifyButton = document.getElementById("verify-button");
    const verificationCodeInput = document.getElementById("verification-code");
    const createAccountButton = document.getElementById("create-account");
    const submitButton = document.getElementById("submit-btn");

    // User profile inputs
    const Firstname = document.getElementById("firstname");
    const Lastname = document.getElementById("lastname");
    const Email = document.getElementById("email");

    // User credentials inputs
    const usernameInput = document.getElementById("username");
    const passwordInput = document.getElementById("password");
    const confirmPasswordInput = document.getElementById("confirm-password");

    // Message elements
    const passwordMessage = document.createElement("p");
    passwordMessage.id = "password-message";
    passwordInput.parentNode.appendChild(passwordMessage);

    const usernameMessage = document.createElement("p");
    usernameMessage.id = "username-message";
    usernameInput.parentNode.appendChild(usernameMessage);

    const emailMessage = document.createElement("p");
    emailMessage.id = "email-message";
    Email.parentNode.appendChild(emailMessage);

    // -------- Email Availability Check --------
    let emailTimeout;

    async function checkEmailAvailability(email) {
        try {
            const response = await fetch(`/api/check-email/?email=${encodeURIComponent(email)}`);
            const result = await response.json();

            if (result.exists) {
                emailMessage.textContent = "❌ Email already exists";
                emailMessage.style.color = "red";
                submitButton.disabled = true;
            } else {
                emailMessage.textContent = "✅ Newbie";
                emailMessage.style.color = "green";
                submitButton.disabled = false;
            }
        } catch (error) {
            console.error("Error checking email:", error);
            emailMessage.textContent = "⚠️ Error checking email";
            emailMessage.style.color = "orange";
            submitButton.disabled = true;
        }
    }

    Email.addEventListener("input", function () {
        clearTimeout(emailTimeout);
        const email = Email.value.trim();
        if (email.length > 5 && email.includes("@") && email.includes(".")) {
            emailTimeout = setTimeout(() => checkEmailAvailability(email), 500);
        } else {
            emailMessage.textContent = "";
            submitButton.disabled = true;
        }
    });

    // -------- Password Validation --------
    function validatePassword(password) {
        const regex = /^(?=.*[a-z])(?=.*[A-Z])(?=.*\d)(?=.*[@$!%*?&])[A-Za-z\d@$!%*?&]{8,}$/;
        return regex.test(password);
    }

    function checkPasswordMatch() {
        const password = passwordInput.value.trim();
        const confirmPassword = confirmPasswordInput.value.trim();

        if (!validatePassword(password)) {
            passwordMessage.textContent = "Password must be at least 8 characters, contain one uppercase, one lowercase, one number, and one special character.";
            passwordMessage.style.color = "red";
            createAccountButton.disabled = true;
            return;
        }

        if (password === confirmPassword) {
            passwordMessage.textContent = "✅ Passwords match";
            passwordMessage.style.color = "green";
            createAccountButton.disabled = false;
        } else {
            passwordMessage.textContent = "❌ Passwords do not match";
            passwordMessage.style.color = "red";
            createAccountButton.disabled = true;
        }
    }

    passwordInput.addEventListener("input", checkPasswordMatch);
    confirmPasswordInput.addEventListener("input", checkPasswordMatch);

    // -------- Username Availability --------
    let usernameTimeout;

    function validateUsername(username) {
        return /^[A-Za-z0-9]{5,}$/.test(username);
    }

    async function checkUsername() {
        const username = usernameInput.value.trim();

        if (!username) {
            usernameMessage.textContent = "";
            return;
        }

        if (!validateUsername(username)) {
            usernameMessage.textContent = "❌ Username must be at least 5 characters long and contain only letters and numbers.";
            usernameMessage.style.color = "red";
            createAccountButton.disabled = true;
            return;
        }

        try {
            const response = await fetch(`/api/check-username/?username=${encodeURIComponent(username)}`);
            const result = await response.json();

            if (result.exists) {
                usernameMessage.textContent = "❌ Username already exists";
                usernameMessage.style.color = "red";
                createAccountButton.disabled = true;
            } else {
                usernameMessage.textContent = "✅ Username is available";
                usernameMessage.style.color = "green";
                createAccountButton.disabled = false;
            }
        } catch (error) {
            console.error("Error checking username:", error);
            usernameMessage.textContent = "⚠️ Error checking username";
            usernameMessage.style.color = "orange";
            createAccountButton.disabled = true;
        }
    }

    usernameInput.addEventListener("input", function () {
        clearTimeout(usernameTimeout);
        usernameTimeout = setTimeout(checkUsername, 500);
    });

    // -------- Account Creation --------
    createAccountButton.addEventListener("click", async function () {
        const fullName = `${Firstname.value.trim()} ${Lastname.value.trim()}`;
        const email = Email.value.trim();
        const username = usernameInput.value.trim();
        const password = passwordInput.value.trim();
        const phoneNumber = document.getElementById("phone").value.trim();

        try {
            const response = await fetch("/api/register/", {
                method: "POST",
                headers: {
                    "Content-Type": "application/json",
                    "X-CSRFToken": csrftoken
                },
                body: JSON.stringify({ fullName, email, username, password, phoneNumber })
            });

            const result = await response.json();

            if (response.ok) {
                window.location.href = "/signin/";
            } else {
                usernameMessage.textContent = result.error || "Something went wrong. Please try again.";
                usernameMessage.style.color = "red";
            }
        } catch (error) {
            console.error("Request failed:", error);
            usernameMessage.textContent = "Server error. Please try again.";
            usernameMessage.style.color = "red";
        }
    });

    // -------- Email Verification Section --------
    if (typeof emailjs !== "undefined") {
        emailjs.init("zBRbT5XIlTvBaeBLA");
        console.log("EmailJS initialized");
    }

    function lockRegistrationForm() {
        const formInputs = document.querySelectorAll("#register-form input");
        formInputs.forEach(input => input.disabled = true);

        submitButton.disabled = true;

        // Optional visual effect
        registerForm.classList.add("disabled");
    }

    registerForm.addEventListener("submit", function (event) {
        event.preventDefault();

        // 🚫 Prevent duplicate submissions
        if (verifySection.style.display === "block") {
            return;
        }

        // 🔒 Lock form
        lockRegistrationForm();

        verifySection.style.display = "block";
        generateVerificationCode();
        startTimer();
    });

    function generateVerificationCode() {
        verificationCode = Math.floor(1000 + Math.random() * 9000);
        codeValid = true;
        const Email = document.getElementById("email").value.trim();

        emailjs.send("service_k2fe6nn", "template_atkh446", {
            verification_code: verificationCode,
            user_email: Email
        }).then(
            function(response) {
                console.log("Email sent successfully", response);
            },
            function(error) {
                console.log("Failed to send email", error);
            }
        );
    }

    function startTimer() {

        // 🔥 Clear previous timer
        if (countdown) {
            clearInterval(countdown);
        }

        let timerElement = document.getElementById("verification-timer");
        if (!timerElement) {
            timerElement = document.createElement("p");
            timerElement.id = "verification-timer";
            verifySection.appendChild(timerElement);
        }

        timeLeft = 20;

        let resendButton = document.getElementById("resend-button");

        // ✅ Create button ONLY once
        if (!resendButton) {
            resendButton = document.createElement("button");
            resendButton.id = "resend-button";
            resendButton.textContent = "Resend Code";
            resendButton.classList.add("btn");
            resendButton.style.display = "none";
            verifySection.appendChild(resendButton);

            // ✅ Attach listener ONLY once
            resendButton.addEventListener("click", function () {
                resendButton.style.display = "none";
                generateVerificationCode();
                startTimer();
            });
        }

        countdown = setInterval(() => {
            timeLeft--;
            timerElement.textContent = `Time remaining: ${timeLeft} seconds`;

            if (timeLeft <= 0) {
                clearInterval(countdown);
                timerElement.textContent = "Time expired. Request a new code.";
                resendButton.style.display = "block";
                codeValid = false;
            }
        }, 1000);
    }

    verifyButton.addEventListener("click", function () {
        const userCode = verificationCodeInput.value;
        const errorElement = document.createElement("p");
        const successMessage = document.createElement("p");
        errorElement.style.color = "red";
        successMessage.style.color = "green";
        verifySection.appendChild(errorElement);
        verifySection.appendChild(successMessage);

        if (userCode == verificationCode && codeValid) {
            document.getElementById("account-section").style.display = "block";
            errorElement.textContent = "";
            successMessage.textContent = "✅ Successfully verified";
            clearInterval(countdown);
            document.getElementById("verification-timer").style.display = "none";

            setTimeout(() => {
                errorElement.style.display = "none";
            }, 2000);
        } else if (!codeValid) {
            errorElement.textContent = "⏳ Code expired. Request a new code.";
            successMessage.textContent = "";
        } else {
            errorElement.textContent = "❌ Incorrect code";
            successMessage.textContent = "";
            setTimeout(() => { errorElement.textContent = ""; }, 3000);
        }
    });


});


// GOOGLE SIGN-IN
window.handleCredentialResponse = function(response) {
    console.log("🔥 Google callback triggered");

    fetch("/api/google-signin/", {
        method: "POST",
        headers: {
            "Content-Type": "application/json",
            "X-CSRFToken": csrftoken
        },
        body: JSON.stringify({
            credential: response.credential
        })
    })
    .then(res => res.json())
    .then(data => {
        console.log("✅ Backend response:", data);

        if (data.status === "success") {
            window.location.href = data.redirect;
        } else {
            alert(data.message);
        }
    })
    .catch(err => {
        console.error(err);
        alert("Google Sign-In failed");
    });
};