/**
 * profilepic.js - Final Version with Auto-Compression & Mobile Pan Fix
 */

function getCSRFToken() {
  const hiddenInput = document.querySelector('[name=csrfmiddlewaretoken]');
  if (hiddenInput) return hiddenInput.value;
  return document.cookie.split('; ').find(row => row.startsWith('csrftoken='))?.split('=')[1];
}

// Helper: Compresses image using Canvas before upload
async function compressImage(file, maxWidth = 1200, quality = 0.7) {
  return new Promise((resolve) => {
    const reader = new FileReader();
    reader.readAsDataURL(file);
    reader.onload = (event) => {
      const img = new Image();
      img.src = event.target.result;
      img.onload = () => {
        const canvas = document.createElement('canvas');
        let width = img.width;
        let height = img.height;

        if (width > maxWidth) {
          height = Math.round((height * maxWidth) / width);
          width = maxWidth;
        }

        canvas.width = width;
        canvas.height = height;
        const ctx = canvas.getContext('2d');
        ctx.drawImage(img, 0, 0, width, height);

        canvas.toBlob((blob) => {
          resolve(new File([blob], file.name, { type: 'image/jpeg', lastModified: Date.now() }));
        }, 'image/jpeg', quality);
      };
    };
  });
}

function initProfilePic() {
  const profilePicPreview = document.getElementById('profile-pic-preview');
  const profilePicUpload = document.getElementById('profile-pic-upload');
  const editPicIcon = document.getElementById('edit-pic-icon');

  // console.log("✅ initProfilePic loaded");
  profilePicUpload.accept = 'image/*';

  if (editPicIcon) {
    editPicIcon.onclick = () => profilePicUpload.click();
  }

  profilePicUpload.addEventListener('change', (e) => {
    const file = e.target.files[0];
    if (!file) return;

    const reader = new FileReader();
    reader.onload = (event) => openEditDialog(event.target.result, file);
    reader.readAsDataURL(file);
  });

  function openEditDialog(imageSrc, originalFile) {
    const dialog = document.createElement('div');
    dialog.className = 'profile-pic-dialog';
    dialog.innerHTML = `
      <div class="dialog-content">
        <div class="dialog-frame" style="position:relative; overflow:hidden; width:300px; height:300px; margin:0 auto; border-radius:50%; background:#eee;">
          <img src="${imageSrc}" alt="Preview" class="dialog-img" 
               style="position:absolute; cursor:grab; user-select:none; touch-action:none; height:100%; width:auto; left:0; top:0;" />
        </div>
        <div class="dialog-buttons" style="margin-top:20px; display:flex; justify-content:center; gap:10px;">
          <button id="dialog-save-btn">Save</button>
          <button id="dialog-cancel-btn">Cancel</button>
        </div>
      </div>
    `;
    document.body.appendChild(dialog);

    const img = dialog.querySelector('.dialog-img');
    const frame = dialog.querySelector('.dialog-frame');

    let isDragging = false, startX = 0, startY = 0, imgX = 0, imgY = 0;

    const move = (clientX, clientY) => {
      if (!isDragging) return;
      imgX = clientX - startX;
      imgY = clientY - startY;
      const minX = frame.clientWidth - img.offsetWidth;
      const minY = frame.clientHeight - img.offsetHeight;
      imgX = Math.min(0, Math.max(minX, imgX));
      imgY = Math.min(0, Math.max(minY, imgY));
      img.style.transform = `translate(${imgX}px, ${imgY}px)`;
    };

    // --- Desktop Events ---
    img.addEventListener('mousedown', (e) => {
      isDragging = true;
      startX = e.clientX - imgX;
      startY = e.clientY - imgY;
      img.style.cursor = 'grabbing';
      e.preventDefault();
    });
    window.addEventListener('mousemove', (e) => move(e.clientX, e.clientY));
    window.addEventListener('mouseup', () => { isDragging = false; if(img) img.style.cursor = 'grab'; });

    // --- Mobile Events (FIXED: added index [0] to touches) ---
    img.addEventListener('touchstart', (e) => {
      isDragging = true;
      const t = e.touches[0];
      startX = t.clientX - imgX;
      startY = t.clientY - imgY;
    }, { passive: false });

    img.addEventListener('touchmove', (e) => {
      if (isDragging) {
        e.preventDefault(); 
        const t = e.touches[0];
        move(t.clientX, t.clientY);
      }
    }, { passive: false });

    img.addEventListener('touchend', () => isDragging = false);

    dialog.querySelector('#dialog-cancel-btn').onclick = () => {
      profilePicUpload.value = '';
      dialog.remove();
    };

    dialog.querySelector('#dialog-save-btn').onclick = async () => {
      const saveBtn = dialog.querySelector('#dialog-save-btn');
      saveBtn.disabled = true;
      saveBtn.innerText = "Compressing...";

      try {
        // 🔥 STEP 1: Compress the high-res mobile photo
        const compressedFile = await compressImage(originalFile);
        saveBtn.innerText = "Uploading...";

        const formData = new FormData();
        formData.append('profile_picture', compressedFile);

        const response = await fetch('/api/upload-profile-picture/', {
          method: 'POST',
          headers: { 'X-CSRFToken': getCSRFToken() },
          body: formData
        });

        const text = await response.text();
        if (response.ok) {
            profilePicPreview.src = imageSrc;
            dialog.remove();
        } else {
            alert(`Upload Failed: ${text.includes('413') ? 'Still too large' : 'Server error'}`);
        }

      } catch (err) {
        alert('Error: ' + err.message);
      } finally {
        profilePicUpload.value = '';
        saveBtn.disabled = false;
      }
    };
  }
}