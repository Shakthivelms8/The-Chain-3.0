function getCSRFToken() {
  const name = "csrftoken";
  const cookies = document.cookie.split(";");

  for (let cookie of cookies) {
    cookie = cookie.trim();
    if (cookie.startsWith(name + "=")) {
      return cookie.substring(name.length + 1);
    }
  }
  return null;
}

// === account.js ===

let originalValues = {};  // Track initial field values




function initAccountEdit() {
  const usernameInput = document.getElementById('username');
  const phoneInput = document.getElementById('phone-number');
  const usernameFeedback = document.getElementById('username-feedback');

  const saveBtn = document.getElementById('save-btn');
  const editBtn = document.getElementById('edit-btn');
  const cancelBtn = document.getElementById('cancel-btn');

  const editableFields = ['username', 'phone-number'];
  let usernameCheckTimeout;

  // Store original values
  editableFields.forEach(id => {
    const el = document.getElementById(id);
    if (el) originalValues[id] = el.value;
  });

  // Edit button click
  editBtn.addEventListener('click', () => {
    editableFields.forEach(id => {
      const el = document.getElementById(id);
      if (el) el.disabled = false;
    });
    editBtn.style.display = 'none';
    saveBtn.style.display = 'inline-block';
    cancelBtn.style.display = 'inline-block';
    saveBtn.disabled = true;
  });

  // Cancel button click
  cancelBtn.addEventListener('click', () => {
    editableFields.forEach(id => {
      const el = document.getElementById(id);
      if (el) {
        el.value = originalValues[id];
        el.disabled = true;
      }
    });
    usernameFeedback.textContent = '';
    saveBtn.style.display = 'none';
    cancelBtn.style.display = 'none';
    editBtn.style.display = 'inline-block';
    saveBtn.disabled = true;
  });

  // Username availability check
  if (usernameInput) {
    const initialUsername = usernameInput.value.trim();
    usernameInput.addEventListener('input', () => {
      clearTimeout(usernameCheckTimeout);
      const username = usernameInput.value.trim();

      if (!username) {
        usernameFeedback.textContent = '';
        saveBtn.disabled = true;
        return;
      }

      if (username === initialUsername) {
        usernameFeedback.textContent = '';
        checkForChanges();
        return;
      }

      usernameCheckTimeout = setTimeout(async () => {
        try {
          const response = await fetch(`/api/check-username?username=${encodeURIComponent(username)}`);
          const data = await response.json();

          if (!data.exists) {
            usernameFeedback.textContent = 'Username is available ✅';
            usernameFeedback.style.color = 'green';
            checkForChanges();
          } else {
            usernameFeedback.textContent = 'Username is already taken ❌';
            usernameFeedback.style.color = 'red';
            saveBtn.disabled = true;
          }
        } catch (err) {
          usernameFeedback.textContent = 'Error checking username';
          usernameFeedback.style.color = 'orange';
          saveBtn.disabled = true;
          console.error(err);
        }
      }, 500);
    });

    usernameInput.addEventListener('blur', () => { usernameFeedback.textContent = ''; });
    usernameInput.addEventListener('focus', () => {
      if (usernameInput.value.trim()) usernameInput.dispatchEvent(new Event('input'));
    });
  }

  // Enable change detection
  editableFields.forEach(id => {
    const el = document.getElementById(id);
    if (el) el.addEventListener('input', checkForChanges);
  });

  function checkForChanges() {
    let changed = false;
    editableFields.forEach(id => {
      const el = document.getElementById(id);
      if (el && el.value !== originalValues[id]) changed = true;
    });
    saveBtn.disabled = !changed;
  }

  // Save button click -> OTP verification
  saveBtn.addEventListener('click', (e) => {
    e.preventDefault();
    const email = document.getElementById('email').value.trim();
    showOtpDialog(email);
  });
}

// OTP Dialog
function showOtpDialog(email) {
  const otpOverlay = document.createElement('div');
  otpOverlay.id = 'otp-overlay';
  otpOverlay.innerHTML = `
    <style>
      #otp-overlay { position: fixed; top:0; left:0; width:100vw; height:100vh; display:flex; justify-content:center; align-items:center; background-color: rgba(0,0,0,0.5); z-index:9999; }
      .otp-dialog { background:white; padding:2rem; border-radius:10px; text-align:center; max-width:300px; width:100%; color:black; }
      .otp-dialog input { font-size:1.2rem; text-align:center; margin:1rem 0; width:80%; }
      .otp-dialog button { margin:0.5rem; }
      .otp-dialog p { margin-top:10px; }
    </style>
    <div class="otp-dialog">
      <h3>Email Confirmation</h3>
      <p>Enter the OTP sent to your email</p>
      <input type="text" id="otp-input" maxlength="6" />
      <br>
      <button id="verify-otp-btn">Verify & Save</button>
      <button id="resend-otp-btn">Resend OTP</button>
      <p id="otp-message"></p>
    </div>
  `;
  document.body.appendChild(otpOverlay);
  sendOtpBackend(email);

  document.getElementById('verify-otp-btn').onclick = async () => {
    const entered = document.getElementById('otp-input').value.trim();
    const msg = document.getElementById('otp-message');
    const result = await verifyOtpBackend(email, entered);

    if (result.valid) {
      document.body.removeChild(otpOverlay);
      await handleAccountSave();
    } else {
      msg.textContent = '❌ Invalid or expired OTP';
      msg.style.color = 'red';
    }
  };

  document.getElementById('resend-otp-btn').onclick = async () => {
    await sendOtpBackend(email);
    document.getElementById('otp-input').value = ""; // 🔥 add this
    document.getElementById('otp-message').textContent = '🔁 OTP resent';
  };
}

// Send OTP via backend
async function sendOtpBackend(email) {
  try {
    await fetch("/api/send-otp/", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "X-CSRFToken": getCSRFToken()
      },
      body: JSON.stringify({
        email: email,
        purpose: "profile_update"
      })
    });

    return true;

  } catch (err) {
    console.error("OTP send failed:", err);
    return false;
  }
}


async function verifyOtpBackend(email, otp) {
  try {
    const res = await fetch("/api/verify-otp/", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "X-CSRFToken": getCSRFToken()
      },
      body: JSON.stringify({
        email: email,
        otp: otp,
        purpose: "profile_update"
      })
    });

    return await res.json();

  } catch (err) {
    console.error("Verify failed:", err);
    return { valid: false };
  }
}

// Save account changes to backend
// Save account changes to backend
async function handleAccountSave(e) {

  // Stop default form submission completely
  if (e) e.preventDefault();

  const form = document.getElementById("profile-form");
  if (form) {
    form.onsubmit = (event) => event.preventDefault();
  }

  const updatedData = {};
  const editableFields = ['username', 'phone-number'];

  editableFields.forEach(id => {
    const el = document.getElementById(id);
    if (el) {
      const key = id === 'phone-number' ? 'phoneNumber' : id;
      updatedData[key] = el.value.trim();
    }
  });

  try {

    // Send PUT request to Django
    const res = await fetch('/api/user-profile/update/', {
      method: 'PUT',
      headers: {
        'Content-Type': 'application/json',
        'X-CSRFToken': getCSRFToken()
      },
      credentials: 'include',
      body: JSON.stringify(updatedData)
    });

    // Safely read response
    const text = await res.text();

    let data;
    try {
      data = JSON.parse(text);
    } catch {
      throw new Error("Server returned non-JSON response");
    }

    if (!res.ok || !data.success) {
      throw new Error(data.message || 'Failed to update user data');
    }

    // Reset UI after successful update
    const saveBtn = document.getElementById('save-btn');
    const editBtn = document.getElementById('edit-btn');
    const cancelBtn = document.getElementById('cancel-btn');

    ['username', 'phone-number'].forEach(id => {
      const el = document.getElementById(id);
      if (el) el.disabled = true;
    });

    saveBtn.style.display = 'none';
    cancelBtn.style.display = 'none';
    editBtn.style.display = 'inline-block';
    saveBtn.disabled = true;

    // Update original values
    editableFields.forEach(id => {
      const el = document.getElementById(id);
      if (el) originalValues[id] = el.value;
    });

    // console.log('✅ Account updated successfully');

  } catch (err) {
    console.error('❌ Error updating account:', err);
    alert(`Failed to save changes: ${err.message}`);
  }
}

// Initialize account edit on DOM ready
document.addEventListener('DOMContentLoaded', initAccountEdit);
