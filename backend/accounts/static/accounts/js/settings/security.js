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

  initDeleteVerification(); // 🔥 ADD THIS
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
let countdown = null;
let timeLeft = 0;

function createOTPVerificationUI(email) {
  const dialog = document.getElementById('verification-dialog');
  if (!dialog) return; // ✅ safety

  dialog.innerHTML = `
    <div class="dialog-card">
      <h3>Verify</h3>
      <p class="dialog-email">${email}</p>

      <input id="otp-input" placeholder="Enter OTP" maxlength="6" />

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
      sendOtpBackend(email);
      document.getElementById("otp-input").value = "";
      startTimer();
    };
  }

  if (resendOtpBtn) {
    resendOtpBtn.onclick = async () => {
      await sendOtpBackend(email);
      document.getElementById("otp-input").value = "";
      startTimer();
    };
  }

  if (verifyOtpBtn) {
    verifyOtpBtn.onclick = async () => {
      const userCode = document.getElementById('otp-input')?.value.trim();
      const error = document.getElementById('otp-error');
      const success = document.getElementById('otp-success');

      if (error) error.style.display = 'none';
      if (success) success.style.display = 'none';

      const result = await verifyOtpBackend(email, userCode);

      if (result.valid) {
        clearInterval(countdown);

        if (success) {
          success.textContent = "✅ OTP Verified";
          success.style.display = 'block';
        }

        const timerEl = document.getElementById("verification-timer");
        if (timerEl) timerEl.style.display = "none";

        setTimeout(() => showPasswordChangeDialog(email), 800);

      } else {
        if (error) {
          error.textContent = "❌ Invalid or expired OTP";
          error.style.display = 'block';
        }
      }
    };
  }

  if (closeDialogBtn) {
    closeDialogBtn.onclick = () => {
      dialog.style.display = 'none';
      clearInterval(countdown);
    };
  }
}

async function sendOtpBackend(email, purpose = "change_password") {
  try {
    await fetch("/api/send-otp/", {
      method: "POST",
      headers: {
        "Content-Type": "application/json"
      },
      body: JSON.stringify({
        email: email,
        purpose: purpose
      })
    });

    return true;

  } catch (err) {
    console.error("OTP send failed:", err);
    return false;
  }
}


async function verifyOtpBackend(email, otp, purpose = "change_password") {
  try {
    const res = await fetch("/api/verify-otp/", {
      method: "POST",
      headers: {
        "Content-Type": "application/json"
      },
      body: JSON.stringify({
        email: email,
        otp: otp,
        purpose: purpose
      })
    });

    return await res.json();

  } catch (err) {
    console.error("Verify failed:", err);
    return { valid: false };
  }
}

function startTimer() {
  const timer = document.getElementById("verification-timer");
  const resendBtn = document.getElementById("resend-otp-btn");
  const sendBtn = document.getElementById("send-otp-btn");

  timeLeft = 60;

  if (timer) timer.textContent = `Time remaining: ${timeLeft} seconds`;
  if (resendBtn) resendBtn.style.display = "none";
  if (sendBtn) sendBtn.style.display = "none";

  clearInterval(countdown);

  countdown = setInterval(() => {
    timeLeft--;

    if (timer) timer.textContent = `⏳ Time remaining: ${timeLeft} seconds`;

    if (timeLeft <= 0) {
      clearInterval(countdown);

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


function initDeleteVerification() {
  const deleteBtn = document.getElementById("delete-account-btn");

  if (!deleteBtn) return;

  deleteBtn.addEventListener("click", async () => {
    const email = await fetchUserEmail();
    showDeleteOTPDialog(email);
  });
}


function showDeleteOTPDialog(email) {
  let dialog = document.getElementById("verification-dialog");

  if (!dialog) {
    dialog = document.createElement("div");
    dialog.id = "verification-dialog";
    document.body.appendChild(dialog);
  }

  dialog.style.display = "flex";

  dialog.innerHTML = `
    <div class="dialog-card">
      <h3>Confirm Account Deletion</h3>
      <p class="dialog-email">${email}</p>

      <input id="otp-input" placeholder="Enter OTP" maxlength="6" />

      <div class="dialog-messages">
        <p id="otp-error"></p>
        <p id="otp-success"></p>
      </div>

      <div class="dialog-actions">
        <button id="send-otp-btn">Send OTP</button>
        <button id="resend-otp-btn" style="display:none;">Resend OTP</button>
        <button id="verify-otp-btn" class="primary-btn">Verify</button>
        <button id="cancel-delete-btn" class="danger-btn">Cancel</button>
      </div>
    </div>
  `;

  const sendBtn = document.getElementById("send-otp-btn");
  const errorEl = document.getElementById("otp-error");
  const successEl = document.getElementById("otp-success");
  const resendBtn = document.getElementById("resend-otp-btn");

  sendBtn.onclick = async () => {
    sendBtn.disabled = true;
    sendBtn.textContent = "Sending...";

    const ok = await sendOtpBackend(email, "delete_account");

    if (ok === true) {
      successEl.textContent = "📩 OTP sent to your email";
      successEl.style.display = "block";
      errorEl.style.display = "none";

      startDeleteTimer(); // 👈 use separate timer

      sendBtn.textContent = "Sent";
    } else if (ok === "rate_limited") {
      errorEl.textContent = "⏳ Too many requests. Please wait.";
      errorEl.style.display = "block";

      sendBtn.disabled = false;
      sendBtn.textContent = "Send OTP";
    }
  };


  resendBtn.onclick = async () => {
    resendBtn.disabled = true;
    resendBtn.textContent = "Sending...";

    const ok = await sendOtpBackend(email, "delete_account");

    if (ok === true) {
      successEl.textContent = "📩 OTP resent";
      successEl.style.display = "block";
      errorEl.style.display = "none";

      startDeleteTimer();

      resendBtn.textContent = "Resent";
    } else {
      errorEl.textContent = "❌ Failed to resend OTP";
      errorEl.style.display = "block";

      resendBtn.disabled = false;
      resendBtn.textContent = "Resend OTP";
    }
  };



  function startDeleteTimer() {
    const timer = document.getElementById("verification-timer");
    const resendBtn = document.getElementById("resend-otp-btn");
    const sendBtn = document.getElementById("send-otp-btn");

    let timeLeft = 60;

    if (timer) timer.textContent = `⏳ ${timeLeft}s remaining`;

    resendBtn.style.display = "none";

    clearInterval(countdown);

    countdown = setInterval(() => {
      timeLeft--;

      if (timer) timer.textContent = `⏳ ${timeLeft}s remaining`;

      if (timeLeft <= 0) {
        clearInterval(countdown);

        if (timer) timer.textContent = "⌛ You can request a new OTP";

        resendBtn.style.display = "inline-block";

        // reset send button too
        sendBtn.disabled = false;
        sendBtn.textContent = "Send OTP";
      }
    }, 1000);
  }

  document.getElementById("verify-otp-btn").onclick = async () => {
    const code = document.getElementById("otp-input").value;

    const result = await verifyOtpBackend(email, code, "delete_account");

    if (result.valid) {
      document.getElementById("otp-success").textContent = "✅ Verified";

      setTimeout(() => {
        showFinalDeleteConfirmation();
      }, 500);
    } else {
      document.getElementById("otp-error").textContent =
        "❌ Invalid or expired OTP";
    }
  };

  function showFinalDeleteConfirmation() {
    let dialog = document.getElementById("verification-dialog");

    dialog.innerHTML = `
      <div class="dialog-card">
        <h3>⚠️ Final Confirmation</h3>

        <p style="margin-bottom: 10px;">
          This will permanently delete your account.
        </p>

        <p style="font-size: 13px; opacity: 0.8; margin-bottom: 15px;">
          You will receive a PDF containing all your journals,
          reports, and account data before deletion.
        </p>

        <p style="font-size: 13px; margin-bottom: 5px;">
          Type <b>DELETE</b> to confirm:
        </p>

        <input 
          id="delete-confirm-input" 
          placeholder="Type DELETE" 
          style="margin-bottom: 10px;"
        />

        <div class="dialog-actions">
          <button id="confirm-final-delete" class="primary-btn" disabled>
            Delete My Account
          </button>
          <button id="cancel-final-delete" class="danger-btn">Cancel</button>
        </div>
      </div>
    `;

    const input = document.getElementById("delete-confirm-input");
    const confirmBtn = document.getElementById("confirm-final-delete");

    // 🔥 Enable button only when user types DELETE
    input.addEventListener("input", () => {
      if (input.value.trim() === "DELETE") {
        confirmBtn.disabled = false;
        confirmBtn.style.opacity = "1";
      } else {
        confirmBtn.disabled = true;
        confirmBtn.style.opacity = "0.5";
      }
    });

    // 🔥 Final delete
    confirmBtn.onclick = () => {
      dialog.style.display = "none";
      triggerDeleteAccount();
    };

    // ❌ Cancel
    document.getElementById("cancel-final-delete").onclick = () => {
      dialog.style.display = "none";
    };
  }


}


async function triggerDeleteAccount() {
  const confirmBtn = document.getElementById("confirm-delete");

  try {
    const res = await fetch("/api/delete-account/", {
    method: "POST",
    credentials: "include", // 🔥 ADD THIS
    headers: {
      "X-CSRFToken": getCSRFToken()
    }
  });

    if (!res.ok) throw new Error("Delete failed");

    const blob = await res.blob();
    const url = window.URL.createObjectURL(blob);

    const a = document.createElement("a");
    a.href = url;
    a.download = "your_data.pdf";
    document.body.appendChild(a);
    a.click();
    a.remove();

    setTimeout(() => {
      window.location.href = "/";
    }, 1500);

  } catch (err) {
    console.error("Delete failed:", err);
  }
}



