function loadCssFile(url) {
  const link = document.createElement('link');
  link.rel = 'stylesheet';
  link.href = url;
  document.head.appendChild(link);
}

// Load CSS

// 🔐 SECTION 1: Module Initialization & Change Password Trigger
export function initSecurityModule() {
  const changePasswordBtn = document.getElementById('trigger-password-change');
  changePasswordBtn.addEventListener('click', showVerificationDialog);
  waitForEmailJSInit(); // Initialize EmailJS after it's available
}

function waitForEmailJSInit() {
  const checkInterval = setInterval(() => {
    if (typeof emailjs !== "undefined") {
      emailjs.init("zBRbT5XIlTvBaeBLA");
      console.log("✅ EmailJS initialized");
      clearInterval(checkInterval);
    }
  }, 300);
}

// Fetch email from Django session
async function fetchUserEmail() {
  try {
    const response = await fetch('/api/user-profile/', {  // ✅ matches GET view
      credentials: 'include'
    });
    if (!response.ok) throw new Error(`HTTP error! status: ${response.status}`);
    const profile = await response.json();
    window.userProfile = profile;
    return profile.email;
  } catch (error) {
    console.error('❌ Failed to fetch user email:', error);
    return '';
  }
}

// 🔥 REMOVE OLD OTP OVERLAY (THIS IS THE WHITE BOX)
const oldOverlay = document.getElementById("otp-overlay");
if (oldOverlay) {
  oldOverlay.remove();
}

function showVerificationDialog() {
  const emailPromise = fetchUserEmail();

  emailPromise.then(email => {
    let dialog = document.getElementById('verification-dialog');

    if (!dialog) {
      dialog = document.createElement('div');
      dialog.id = 'verification-dialog';
      document.body.appendChild(dialog);
    }

    dialog.style.display = 'flex';
    createOTPVerificationUI(email);
  });
}
// ✉️ SECTION 2: OTP Mechanism
let verificationCode = null;
let codeValid = false;
let countdown = null;
let timeLeft = 0;

function createOTPVerificationUI(email) {
  const dialog = document.getElementById('verification-dialog');
  if (!dialog) return; // ✅ safety

  dialog.innerHTML = `
    <div class="dialog-card">
      <h3>Verify</h3>
      <p class="dialog-email">${email}</p>

      <input id="otp-input" placeholder="Enter OTP" />

      <div class="dialog-messages">
        <p id="otp-error"></p>
        <p id="otp-success"></p>
        <p id="verification-timer"></p>
      </div>

      <div class="dialog-actions">
        <button id="send-otp-btn">Send OTP</button>
        <button id="resend-otp-btn">Resend</button>
        <button id="verify-otp-btn" class="primary-btn">Verify</button>
        <button id="close-dialog-btn" class="danger-btn">Cancel</button>
      </div>
    </div>
  `;

  const sendOtpBtn = document.getElementById('send-otp-btn');
  const resendOtpBtn = document.getElementById('resend-otp-btn');
  const verifyOtpBtn = document.getElementById('verify-otp-btn');
  const closeDialogBtn = document.getElementById('close-dialog-btn');

  // ✅ SAFE STYLE ACCESS
  if (sendOtpBtn) sendOtpBtn.style.display = "inline-block";
  if (resendOtpBtn) resendOtpBtn.style.display = "none";

  if (sendOtpBtn) {
    sendOtpBtn.onclick = () => {
      generateAndSendOTP(email);
      startTimer();
    };
  }

  if (resendOtpBtn) {
    resendOtpBtn.onclick = () => {
      generateAndSendOTP(email);
      startTimer();
    };
  }

  if (verifyOtpBtn) {
    verifyOtpBtn.onclick = () => {
      const userCode = document.getElementById('otp-input')?.value.trim();
      const error = document.getElementById('otp-error');
      const success = document.getElementById('otp-success');

      if (error) error.style.display = 'none';
      if (success) success.style.display = 'none';

      if (userCode === verificationCode?.toString() && codeValid) {
        clearInterval(countdown);
        verificationCode = null;
        codeValid = false;

        if (success) {
          success.textContent = "✅ OTP Verified";
          success.style.display = 'block';
        }

        const timerEl = document.getElementById("verification-timer");
        if (timerEl) timerEl.style.display = "none";

        setTimeout(() => showPasswordChangeDialog(email), 800);

      } else if (!codeValid) {
        if (error) {
          error.textContent = "⏳ Code expired. Request a new code.";
          error.style.display = 'block';
        }
      } else {
        if (error) {
          error.textContent = "❌ Incorrect code";
          error.style.display = 'block';
          setTimeout(() => {
            if (error) error.style.display = 'none';
          }, 3000);
        }
      }
    };
  }

  if (closeDialogBtn) {
    closeDialogBtn.onclick = () => {
      dialog.style.display = 'none';
      clearInterval(countdown);
      verificationCode = null;
    };
  }
}

function generateAndSendOTP(email) {
  verificationCode = Math.floor(1000 + Math.random() * 9000); // 4-digit code
  codeValid = true;

  console.log("🔐 Generated OTP:", verificationCode); // for debug

  if (window.emailjs) {
    emailjs.send("service_k2fe6nn", "template_atkh446", {
      verification_code: verificationCode,
      user_email: email
    }).then(response => {
      console.log("📧 Email sent successfully:", response);
    }).catch(error => {
      console.error("❌ Failed to send email:", error);
    });
  }
}

function startTimer() {
  const timer = document.getElementById("verification-timer");
  const resendBtn = document.getElementById("resend-otp-btn");
  const sendBtn = document.getElementById("send-otp-btn");

  timeLeft = 20;

  if (timer) timer.textContent = `⏳ Time remaining: ${timeLeft} seconds`;
  if (resendBtn) resendBtn.style.display = "none";
  if (sendBtn) sendBtn.style.display = "none";

  clearInterval(countdown);

  countdown = setInterval(() => {
    timeLeft--;

    if (timer) timer.textContent = `⏳ Time remaining: ${timeLeft} seconds`;

    if (timeLeft <= 0) {
      clearInterval(countdown);
      codeValid = false;

      if (timer) timer.textContent = "⌛ Time expired. Request a new code.";
      if (resendBtn) resendBtn.style.display = "inline-block";
    }
  }, 1000);
}

// 🔁 SECTION 3: Password Change Dialog and Submission
function showPasswordChangeDialog(email) {
  const dialog = document.getElementById('verification-dialog');

  dialog.innerHTML = "";

  dialog.innerHTML = `
    <div class="dialog-card">
      <h3>Change Password</h3>
      <p class="dialog-email">${email}</p>

      <div class="input-group">
        <div class="password-wrapper">
          <input type="password" id="new-password" placeholder="New Password" />
          <label class="show-password-toggle">
            <input type="checkbox" id="toggle-new-password" />
            <span>Show</span>
          </label>
        </div>
      </div>

      <div class="input-group">
        <div class="password-wrapper">
          <input type="password" id="confirm-password" placeholder="Confirm Password" />
          <label class="show-password-toggle">
            <input type="checkbox" id="toggle-confirm-password" />
            <span>Show</span>
          </label>
        </div>
      </div>

      <div class="dialog-messages">
        <p id="password-match-msg"></p>
        <p id="password-valid-msg"></p>
        <div id="password-status"></div>
      </div>

      <div class="dialog-actions">
        <button id="submit-password-btn" class="primary-btn">Submit</button>
        <button id="close-password-dialog" class="danger-btn">Cancel</button>
      </div>
    </div>
  `;

  const closeBtn = document.getElementById("close-password-dialog");
  if (closeBtn) {
    closeBtn.onclick = () => {
      const dialog = document.getElementById('verification-dialog');
      if (dialog) dialog.style.display = 'none';
    };
  }

  function togglePasswordVisibility(checkboxId, inputId) {
    const checkbox = document.getElementById(checkboxId);
    const input = document.getElementById(inputId);
    checkbox.addEventListener('change', () => {
      input.type = checkbox.checked ? 'text' : 'password';
    });
  }

  togglePasswordVisibility('toggle-new-password', 'new-password');
  togglePasswordVisibility('toggle-confirm-password', 'confirm-password');

  const newPasswordInput = document.getElementById('new-password');
  const confirmPasswordInput = document.getElementById('confirm-password');
  const matchMsg = document.getElementById('password-match-msg');
  const validMsg = document.getElementById('password-valid-msg');
  const statusMsg = document.getElementById('password-status');

  const passwordPattern = /^(?=.*[a-z])(?=.*[A-Z])(?=.*\d)(?=.*[\W_]).{8,}$/;

  newPasswordInput.addEventListener('input', () => {
    validatePassword();
    checkPasswordMatch();
  });
  confirmPasswordInput.addEventListener('input', checkPasswordMatch);

  function checkPasswordMatch() {
    const newPass = newPasswordInput.value;
    const confirmPass = confirmPasswordInput.value;

    if (!confirmPass) {
      matchMsg.textContent = '';
      return;
    }

    if (newPass === confirmPass) {
      matchMsg.textContent = '✅ Passwords match';
      matchMsg.style.color = 'green';
    } else {
      matchMsg.textContent = '❌ Passwords do not match';
      matchMsg.style.color = 'red';
    }
  }

  function validatePassword() {
    const password = newPasswordInput.value;
    if (!password) {
      validMsg.textContent = '';
      return;
    }

    if (passwordPattern.test(password)) {
      validMsg.textContent = '✅ Password meets all requirements';
      validMsg.style.color = 'green';
    } else {
      validMsg.textContent = '❌ Password must be at least 8 characters and include uppercase, lowercase, number, and special character.';
      validMsg.style.color = 'red';
    }
  }

  document.getElementById("submit-password-btn").onclick = () => {
    const newPass = newPasswordInput.value;
    const confirm = confirmPasswordInput.value;

    statusMsg.textContent = "";

    if (!passwordPattern.test(newPass)) {
      statusMsg.textContent = "❌ Password does not meet requirements.";
      statusMsg.style.color = "red";
      return;
    }
    if (newPass !== confirm) {
      statusMsg.textContent = "❌ Passwords do not match.";
      statusMsg.style.color = "red";
      return;
    }

    handlePasswordChangeSubmit(email, newPass, dialog, statusMsg, newPasswordInput, confirmPasswordInput);
  };

  document.getElementById("close-password-dialog").onclick = () => {
    dialog.style.display = 'none';
  };
}

function handlePasswordChangeSubmit(email, newPassword, dialogElement, statusElement, input1, input2) {
  fetch('/api/update_password/', {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    credentials: 'include',
    body: JSON.stringify({ email, new_password: newPassword })
  })
  .then(async response => {
    const data = await response.json().catch(() => ({}));
    if (!response.ok) throw new Error(data.error || data.message || `HTTP ${response.status}`);
    return data;
  })
  .then(data => {
    dialogElement.style.display = 'none';
    showToast("✅ " + (data.message || "Password changed successfully"), "success");
    input1.value = "";
    input2.value = "";
  })
  .catch(error => {
    console.error("Error updating password:", error);
    statusElement.textContent = "❌ " + (error.message || "Failed to update password.");
    statusElement.style.color = "red";
  });
}

function showToast(message, type = "info") {
  const toast = document.createElement("div");
  toast.textContent = message;
  toast.style.position = "fixed";
  toast.style.bottom = "20px";
  toast.style.right = "20px";
  toast.style.padding = "10px 20px";
  toast.style.borderRadius = "6px";
  toast.style.color = "#fff";
  toast.style.fontSize = "14px";
  toast.style.zIndex = "9999";
  toast.style.backgroundColor = type === "success" ? "green" : type === "error" ? "red" : "#333";
  toast.style.boxShadow = "0 2px 6px rgba(0,0,0,0.2)";
  document.body.appendChild(toast);
  setTimeout(() => { toast.remove(); }, 3000);
}



