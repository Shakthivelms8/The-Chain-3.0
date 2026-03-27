window.addEventListener('DOMContentLoaded', () => {
  // Select elements
  const emailInput = document.getElementById('email');
  const sendOtpBtn = document.getElementById('send-otp-btn');
  const verifyOtpBtn = document.getElementById('verify-otp-btn');
  const submitBtn = document.getElementById('submit-btn');
  const passwordFieldsContainer = document.getElementById('password-fields-container');

  // Add OTP input dynamically if not in HTML
  let otpInputGroup = document.getElementById('otp-input-group');
  if (!otpInputGroup) {
    otpInputGroup = document.createElement('div');
    otpInputGroup.id = 'otp-input-group';
    otpInputGroup.style.display = 'none';
    otpInputGroup.className = 'form-group';

    const otpLabel = document.createElement('label');
    otpLabel.setAttribute('for', 'otp-input');
    otpLabel.textContent = 'Enter OTP';

    const otpInput = document.createElement('input');
    otpInput.type = 'text';
    otpInput.id = 'otp-input';
    otpInput.name = 'otp-input';
    otpInput.maxLength = 6;
    otpInput.placeholder = 'Enter the OTP';

    otpInputGroup.appendChild(otpLabel);
    otpInputGroup.appendChild(otpInput);

    submitBtn.parentNode.insertBefore(otpInputGroup, passwordFieldsContainer);
  }

  const otpInput = document.getElementById('otp-input');

  // Message below email
  let userMessage = document.createElement('div');
  userMessage.style.marginTop = '6px';
  userMessage.style.fontSize = '0.9rem';
  emailInput.parentNode.appendChild(userMessage);

  // Status message
  const statusMessage = document.getElementById('status-message');

  // Disable buttons initially
  sendOtpBtn.disabled = true;
  verifyOtpBtn.disabled = true;
  submitBtn.disabled = true;

  // 🔥 NEW UI FLOW CONTROL
  verifyOtpBtn.style.display = "none";
  submitBtn.style.display = "none";

  // Initialize EmailJS
  if (typeof emailjs !== "undefined") {
    emailjs.init("zBRbT5XIlTvBaeBLA");
    console.log("EmailJS initialized");
  } else {
    console.error("EmailJS not loaded");
  }

  let generatedOtp = null;

  const otpCooldown = 60;
  let otpTimerInterval = null;

  function startOtpCooldown() {
    sendOtpBtn.disabled = true;
    let timeLeft = otpCooldown;
    sendOtpBtn.textContent = `Send OTP (${timeLeft}s)`;

    otpTimerInterval = setInterval(() => {
      timeLeft--;
      sendOtpBtn.textContent = `Send OTP (${timeLeft}s)`;
      if (timeLeft <= 0) {
        clearInterval(otpTimerInterval);
        sendOtpBtn.textContent = "Send OTP";
        if (emailInput.value.trim().length > 0) sendOtpBtn.disabled = false;
      }
    }, 1000);
  }

  async function checkUserAvailability(email) {
    console.log("Checking:", email);
    try {
      const response = await fetch(`/api/check-user/?email=${encodeURIComponent(email)}`);
      const result = await response.json();

      if (result.status === "exists") {
        userMessage.textContent = "✅ Email recognized";
        userMessage.style.color = "green";
        sendOtpBtn.disabled = false;
      } else if (result.status === "google") {
        userMessage.textContent = "⚠️ Please sign in with Google";
        userMessage.style.color = "orange";
        sendOtpBtn.disabled = true;
      } else {
        userMessage.textContent = "❌ Email not found";
        userMessage.style.color = "red";
        sendOtpBtn.disabled = true;
      }
    } catch (error) {
      console.error("Error checking email:", error);
      userMessage.textContent = "⚠️ Error checking email";
      userMessage.style.color = "orange";
      sendOtpBtn.disabled = true;
    }
  }

  emailInput.addEventListener("input", () => {
    const email = emailInput.value.trim();

    if (email) {
      checkUserAvailability(email);
    } else {
      userMessage.textContent = "";
      sendOtpBtn.disabled = true;
    }

    // 🔥 RESET FLOW UI
    verifyOtpBtn.disabled = true;
    submitBtn.disabled = true;

    verifyOtpBtn.style.display = "none";
    submitBtn.style.display = "none";
    sendOtpBtn.style.display = "block";

    passwordFieldsContainer.style.display = 'none';
    otpInputGroup.style.display = 'none';
    statusMessage.textContent = "";
  });

  async function sendOtpEmail(email) {
    generatedOtp = Math.floor(100000 + Math.random() * 900000).toString();
    console.log("Generated OTP:", generatedOtp);

    try {
      const response = await emailjs.send("service_k2fe6nn", "template_atkh446", {
        user_email: email,
        verification_code: generatedOtp,
      });
      console.log("EmailJS response:", response);
      return true;
    } catch (error) {
      console.error("Failed to send OTP email:", error);
      return false;
    }
  }

  sendOtpBtn.addEventListener("click", async () => {
    const email = emailInput.value.trim();
    if (!email) return;

    sendOtpBtn.disabled = true;
    statusMessage.textContent = "";

    const success = await sendOtpEmail(email);
    if (success) {
      statusMessage.textContent = `✅ OTP sent to ${email}`;
      statusMessage.style.color = "#4caf50";

      startOtpCooldown();

      verifyOtpBtn.disabled = false;
      verifyOtpBtn.style.display = "block";   // 🔥 NEW

      otpInputGroup.style.display = 'block';

      sendOtpBtn.style.display = "none";      // 🔥 NEW

      otpInput.value = '';
      otpInput.focus();
    } else {
      statusMessage.textContent = "❌ Failed to send OTP. Please try again.";
      statusMessage.style.color = "#f44336";
      sendOtpBtn.disabled = false;
    }
  });

  verifyOtpBtn.addEventListener("click", () => {
    const userOtp = otpInput.value.trim();

    if (userOtp === generatedOtp) {
      statusMessage.textContent = "✅ OTP verified! You can now reset your password.";
      statusMessage.style.color = "#4caf50";

      verifyOtpBtn.style.display = 'none';
      otpInputGroup.style.display = 'none';

      passwordFieldsContainer.style.display = 'block';

      submitBtn.style.display = "block";   // 🔥 NEW
      submitBtn.disabled = false;
    } else {
      statusMessage.textContent = "❌ Invalid OTP. Please try again.";
      statusMessage.style.color = "#f44336";
    }
  });

  // PASSWORD VALIDATION
  function setupPasswordValidationAndToggle() {
    function togglePasswordVisibility(toggleBtnId, inputId) {
      const toggleBtn = document.getElementById(toggleBtnId);
      const input = document.getElementById(inputId);
      if (!toggleBtn || !input) return;

      toggleBtn.addEventListener('click', () => {
        if (input.type === 'password') {
          input.type = 'text';
          toggleBtn.textContent = '🙈';
        } else {
          input.type = 'password';
          toggleBtn.textContent = '👁️';
        }
      });
    }

    const newPasswordInput = document.getElementById('new-password');
    const confirmPasswordInput = document.getElementById('confirm-password');
    const matchMsg = document.getElementById('password-match-msg');
    const validMsg = document.getElementById('password-valid-msg');

    const passwordPattern = /^(?=.*[a-z])(?=.*[A-Z])(?=.*\d)(?=.*[\W_]).{8,}$/;

    function checkPasswordMatch() {
      if (newPasswordInput.value === confirmPasswordInput.value) {
        matchMsg.textContent = '✅ Passwords match';
        matchMsg.style.color = 'green';
        return true;
      } else {
        matchMsg.textContent = '❌ Passwords do not match';
        matchMsg.style.color = 'red';
        return false;
      }
    }

    function validatePassword() {
      if (passwordPattern.test(newPasswordInput.value)) {
        validMsg.textContent = '✅ Password meets all requirements';
        validMsg.style.color = 'green';
        return true;
      } else {
        validMsg.textContent = '❌ Password must include upper, lower, number & special char.';
        validMsg.style.color = 'red';
        return false;
      }
    }

    function updateSubmitButton() {
      submitBtn.disabled = !(validatePassword() && checkPasswordMatch());
    }

    newPasswordInput.addEventListener('input', updateSubmitButton);
    confirmPasswordInput.addEventListener('input', updateSubmitButton);

    togglePasswordVisibility('toggle-new-password', 'new-password');
    togglePasswordVisibility('toggle-confirm-password', 'confirm-password');

    submitBtn.disabled = true;
  }

  setupPasswordValidationAndToggle();

  // RESET PASSWORD
  document.getElementById('forgot-password-form').addEventListener('submit', async (e) => {
    e.preventDefault();

    const email = emailInput.value.trim();
    const newPassword = document.getElementById('new-password').value.trim();
    const confirmPassword = document.getElementById('confirm-password').value.trim();

    if (!email || !newPassword || !confirmPassword) {
      statusMessage.textContent = "Please fill all required fields.";
      statusMessage.style.color = "red";
      return;
    }

    if (newPassword !== confirmPassword) {
      statusMessage.textContent = "Passwords do not match.";
      statusMessage.style.color = "red";
      return;
    }

    try {
      const response = await fetch('/api/reset-password/', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email, new_password: newPassword })
      });

      const result = await response.json();

      if (response.ok && result.success) {
        statusMessage.textContent = result.message || "Password reset successful! Redirecting...";
        statusMessage.style.color = "green";
        submitBtn.disabled = true;

        setTimeout(() => {
          window.location.href = '/signin';
        }, 2000);
      } else {
        statusMessage.textContent = result.message || "Failed to reset password.";
        statusMessage.style.color = "red";
      }
    } catch (error) {
      statusMessage.textContent = "An error occurred. Please try again later.";
      statusMessage.style.color = "red";
      console.error("Reset password error:", error);
    }
  });

});