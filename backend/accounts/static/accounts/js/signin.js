// 🔹 1. CSRF helper (TOP)
function getCookie(name) {
    let cookieValue = null;

    if (document.cookie && document.cookie !== '') {
        const cookies = document.cookie.split(';');

        for (let cookie of cookies) {
            cookie = cookie.trim();

            if (cookie.startsWith(name + '=')) {
                cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
                break;
            }
        }
    }

    return cookieValue;
}


// 🔹 2. Prevent double execution
let googleProcessing = false;


// 🔹 3. Google callback
window.handleGoogleSignIn = function(response) {
    if (googleProcessing) return;
    googleProcessing = true;

    // console.log("🔥 Google Sign-In callback triggered");

    if (!response.credential) {
        console.error("❌ No credential received");
        return;
    }

    const messageElement = document.getElementById("google-signin-message");

    fetch("/api/google-signin/", {
        method: "POST",
        headers: {
            "Content-Type": "application/json",
            "X-CSRFToken": getCookie("csrftoken")  // 👈 now works
        },
        body: JSON.stringify({
            credential: response.credential
        })
    })
    .then(res => res.json())
    .then(data => {
        // console.log("✅ Backend:", data);

        if (data.status === "success") {
            window.location.href = data.redirect;
        } else {
            messageElement.textContent = "❌ " + data.message;
            googleProcessing = false;
        }
    })
    .catch(error => {
        console.error("❌ Error:", error);
        googleProcessing = false;
    });
};

// Wait until the DOM is fully loaded
document.addEventListener("DOMContentLoaded", function () {
    // console.log("✅ Script Loaded Successfully");


    // Form elements
    const usernameInput = document.getElementById("username");
    const passwordInput = document.getElementById("password");
    const submitButton = document.querySelector("button[type='submit']");
    const signInForm = document.querySelector("form");
    const signinButton = document.querySelector(".signin-container button");

    // Messages
    const userMessage = document.createElement("span");
    usernameInput.parentNode.insertBefore(userMessage, usernameInput.nextSibling);
    const passwordMessage = document.createElement("span");
    passwordInput.parentNode.insertBefore(passwordMessage, passwordInput.nextSibling);

    // 🔹 Check email/username against Django API
    // 🔹 Check user availability by email OR username
    async function checkUserAvailability(userInput) {
        // console.log("Checking:", userInput);
        try {
            let response, result;

            if (userInput.includes("@")) {
                // Email check
                response = await fetch(`/api/check-email/?email=${encodeURIComponent(userInput)}`);
                result = await response.json();

                if (result.exists) {
                    if (result.userType === "GoogleUser") {
                        userMessage.textContent = "⚠️ Please sign in with Google";
                        userMessage.style.color = "orange";
                        submitButton.disabled = true;
                    } else {
                        userMessage.textContent = "✅ Welcome back!";
                        userMessage.style.color = "green";
                        submitButton.disabled = false;
                    }
                } else {
                    userMessage.textContent = "❌ Email not registered";
                    userMessage.style.color = "red";
                    submitButton.disabled = true;
                }
            } else {
                // Username check
                response = await fetch(`/api/check-username/?username=${encodeURIComponent(userInput)}`);
                result = await response.json();

                if (result.exists) {
                    userMessage.textContent = "✅ Welcome back!";
                    userMessage.style.color = "green";
                    submitButton.disabled = false;
                } else {
                    userMessage.textContent = "❌ Stranger (username not found)";
                    userMessage.style.color = "red";
                    submitButton.disabled = true;
                }
            }
        } catch (error) {
            console.error("Error checking user:", error);
            userMessage.textContent = "⚠️ Error checking user";
            userMessage.style.color = "orange";
            submitButton.disabled = true;
        }
    }


    // Real-time check
    usernameInput.addEventListener("input", function () {
        const userInput = usernameInput.value.trim();
        if (userInput) {
            checkUserAvailability(userInput);
        } else {
            userMessage.textContent = "";
            submitButton.disabled = true;
        }
    });

    // Submit form
    signInForm.addEventListener("submit", async function (event) {
        event.preventDefault();
        // console.log("🔍 Form submission intercepted");

        const user = usernameInput.value.trim();
        const password = passwordInput.value.trim();

        if (!user || !password) {
            passwordMessage.textContent = "⚠️ Please enter username and password";
            passwordMessage.style.color = "orange";
            return;
        }

        submitButton.disabled = true;
        await checkPasswordValidity(user, password);
    });

    // Manual sign-in button
    signinButton.addEventListener("click", async function (event) {
        event.preventDefault();
        const user = usernameInput.value.trim();
        const password = passwordInput.value.trim();

        if (!user) {
            usernameInput.placeholder = "Username is required";
            usernameInput.style.borderColor = "red";
            return;
        }
        if (!password) {
            passwordInput.placeholder = "Password is required";
            passwordInput.style.borderColor = "red";
            return;
        }
        await checkPasswordValidity(user, password);
    });

    // 🔹 Verify password with Django
    async function checkPasswordValidity(user, password) {
        // console.log("🔑 Checking password for:", user);
        try {
            const response = await fetch("/api/verify-password/", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ user: user, password: password }), // <-- 'user' key
                credentials: "include" 
            });

            const result = await response.json();
            // console.log("🔍 Password verification result:", result);

            if (result.valid) {
                passwordMessage.textContent = "✅ Success!";
                passwordMessage.style.color = "green";
                window.location.href = "/dashboard/";

                // ✅ New way (session-based, no query params)
                const userInfo = await fetch("/api/user-info/", {
                    method: "GET",
                    credentials: "include"   // ensures Django session cookie is sent
                });

                const data = await userInfo.json();
                // console.log("🆔 User profile:", data);
            } else {
                passwordMessage.textContent = "❌ Invalid Username or Password";
                passwordMessage.style.color = "red";
                submitButton.disabled = false;
            }
        } catch (error) {
            console.error("❌ Error verifying password:", error);
            passwordMessage.textContent = "⚠️ Error checking password";
            passwordMessage.style.color = "orange";
            submitButton.disabled = false;
        }
    }

});

