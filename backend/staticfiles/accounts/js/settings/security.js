let securityInitialized = false;

// 🔐 INIT FUNCTION (NO export)
function initSecurityModule() {
  if (securityInitialized) return;
  securityInitialized = true;

  const changePasswordBtn = document.getElementById('trigger-password-change');
  if (!changePasswordBtn) return;

  changePasswordBtn.addEventListener('click', showVerificationDialog);

  waitForEmailJSInit();
}

// Wait for EmailJS
function waitForEmailJSInit() {
  const checkInterval = setInterval(() => {
    if (typeof emailjs !== "undefined") {
      emailjs.init("zBRbT5XIlTvBaeBLA");
      console.log("✅ EmailJS initialized");
      clearInterval(checkInterval);
    }
  }, 300);
}

// Fetch email
async function fetchUserEmail() {
  try {
    const response = await fetch('/api/user-profile/', {
      credentials: 'include'
    });
    const profile = await response.json();
    return profile.email;
  } catch (error) {
    console.error('❌ Failed to fetch user email:', error);
    return '';
  }
}

// Show OTP dialog
async function showVerificationDialog() {
  const email = await fetchUserEmail();

  let dialog = document.getElementById('verification-dialog');
  if (!dialog) {
    dialog = document.createElement('div');
    dialog.id = 'verification-dialog';
    document.body.appendChild(dialog);
  }

  dialog.style.display = 'block';
  createOTPVerificationUI(email);
}

// ===== OTP SYSTEM =====
let securityVerificationCode = null;
let securityCodeValid = false;
let securityCountdown = null;

function createOTPVerificationUI(email) {
  const dialog = document.getElementById('verification-dialog');

  dialog.innerHTML = `
    <h3>Verify</h3>
    <p>${email}</p>
    <input id="otp-input" placeholder="Enter OTP" />
    <p id="otp-error"></p>
    <p id="otp-success"></p>
    <p id="verification-timer"></p>

    <button id="send-otp-btn">Send OTP</button>
    <button id="resend-otp-btn" style="display:none;">Resend OTP</button>
    <button id="verify-otp-btn">Verify</button>
    <button id="close-dialog-btn">Cancel</button>
  `;

  document.getElementById('send-otp-btn').onclick = () => {
    generateAndSendOTP(email);
    startTimer();
  };

  document.getElementById('resend-otp-btn').onclick = () => {
    generateAndSendOTP(email);
    startTimer();
  };

  document.getElementById('verify-otp-btn').onclick = handleOTPVerification;
  document.getElementById('close-dialog-btn').onclick = closeDialog;
}

function handleOTPVerification() {
  const userCode = document.getElementById('otp-input').value.trim();
  const error = document.getElementById('otp-error');
  const success = document.getElementById('otp-success');

  error.textContent = '';
  success.textContent = '';

  if (userCode === String(securityVerificationCode) && securityCodeValid) {
    clearInterval(securityCountdown);
    showPasswordChangeDialog();
  } else {
    error.textContent = securityCodeValid ? "❌ Incorrect code" : "⏳ Code expired";
  }
}

function generateAndSendOTP(email) {
  securityVerificationCode = Math.floor(1000 + Math.random() * 9000);
  securityCodeValid = true;

  if (window.emailjs) {
    emailjs.send("service_k2fe6nn", "template_atkh446", {
      verification_code: securityVerificationCode,
      user_email: email
    });
  }
}

function startTimer() {
  const timer = document.getElementById("verification-timer");
  const resendBtn = document.getElementById("resend-otp-btn");
  const sendBtn = document.getElementById("send-otp-btn");

  let timeLeft = 20;

  sendBtn.style.display = "none";
  resendBtn.style.display = "none";

  clearInterval(securityCountdown);

  securityCountdown = setInterval(() => {
    timeLeft--;
    timer.textContent = `⏳ ${timeLeft}s`;

    if (timeLeft <= 0) {
      clearInterval(securityCountdown);
      securityCodeValid = false;
      resendBtn.style.display = "inline-block";
    }
  }, 1000);
}

function closeDialog() {
  const dialog = document.getElementById('verification-dialog');
  if (dialog) dialog.style.display = 'none';
  clearInterval(securityCountdown);
}

// ===== PASSWORD CHANGE =====
function showPasswordChangeDialog() {
  const dialog = document.getElementById('verification-dialog');

  dialog.innerHTML = `
    <h3>Change Password</h3>
    <input type="password" id="new-password" placeholder="New Password" />
    <input type="password" id="confirm-password" placeholder="Confirm Password" />
    <p id="password-status"></p>

    <button id="submit-password-btn">Submit</button>
    <button id="close-password-dialog">Cancel</button>
  `;

  document.getElementById("submit-password-btn").onclick = submitPassword;
  document.getElementById("close-password-dialog").onclick = closeDialog;
}

function submitPassword() {
  const newPass = document.getElementById('new-password').value;
  const confirm = document.getElementById('confirm-password').value;
  const status = document.getElementById('password-status');

  if (newPass !== confirm) {
    status.textContent = "❌ Passwords do not match";
    return;
  }

  fetch('/api/update_password/', {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    credentials: 'include',
    body: JSON.stringify({ new_password: newPass })
  })
  .then(() => {
    closeDialog();
    showToast("✅ Password updated", "success");
  })
  .catch(() => {
    status.textContent = "❌ Failed to update password";
  });
}

// Toast
function showToast(message, type = "info") {
  const toast = document.createElement("div");
  toast.textContent = message;

  toast.style.position = "fixed";
  toast.style.bottom = "20px";
  toast.style.right = "20px";
  toast.style.padding = "10px 20px";
  toast.style.borderRadius = "6px";
  toast.style.color = "#fff";
  toast.style.zIndex = "9999";
  toast.style.background = type === "success" ? "green" : "#333";

  document.body.appendChild(toast);
  setTimeout(() => toast.remove(), 3000);
}