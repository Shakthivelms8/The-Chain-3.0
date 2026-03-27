let profilePicInitialized = false;

function initProfilePic() {
  if (profilePicInitialized) return;
  profilePicInitialized = true;

  const profilePicPreview = document.getElementById('profile-pic-preview');
  const profilePicUpload = document.getElementById('profile-pic-upload');
  const editPicIcon = document.getElementById('edit-pic-icon');

  if (!profilePicUpload || !editPicIcon) return;

  profilePicUpload.accept = 'image/jpeg,image/jpg';

  editPicIcon.addEventListener('click', () => profilePicUpload.click());

  profilePicUpload.addEventListener('change', (e) => {
    const file = e.target.files[0];
    if (!file) return;

    if (!['image/jpeg', 'image/jpg'].includes(file.type)) {
      alert('Please select a JPEG or JPG image.');
      profilePicUpload.value = '';
      return;
    }

    const reader = new FileReader();
    reader.onload = (event) => openEditDialog(event.target.result, file);
    reader.readAsDataURL(file);
  });

  function openEditDialog(imageSrc, file) {
    const dialog = document.createElement('div');
    dialog.className = 'profile-pic-dialog';

    dialog.innerHTML = `
      <div class="dialog-content">
        <div class="dialog-frame">
          <img src="${imageSrc}" class="dialog-img" />
        </div>
        <div class="dialog-buttons">
          <button id="dialog-save-btn">Save</button>
          <button id="dialog-cancel-btn">Cancel</button>
        </div>
      </div>
    `;

    document.body.appendChild(dialog);

    const img = dialog.querySelector('.dialog-img');
    const frame = dialog.querySelector('.dialog-frame');

    // ===== PAN LOGIC =====
    let isDragging = false;
    let startX = 0, startY = 0;
    let imgX = 0, imgY = 0;

    img.style.position = 'absolute';
    img.style.height = '100%';
    img.style.transform = `translate(0px, 0px)`;
    img.style.cursor = 'grab';

    const onMouseDown = (e) => {
      isDragging = true;
      startX = e.clientX - imgX;
      startY = e.clientY - imgY;
      img.style.cursor = 'grabbing';
      e.preventDefault();
    };

    const onMouseUp = () => {
      isDragging = false;
      img.style.cursor = 'grab';
    };

    const onMouseMove = (e) => {
      if (!isDragging) return;

      imgX = e.clientX - startX;
      imgY = e.clientY - startY;

      const minX = frame.clientWidth - img.offsetWidth;
      const minY = frame.clientHeight - img.offsetHeight;

      imgX = Math.min(0, Math.max(minX, imgX));
      imgY = Math.min(0, Math.max(minY, imgY));

      img.style.transform = `translate(${imgX}px, ${imgY}px)`;
    };

    img.addEventListener('mousedown', onMouseDown);
    document.addEventListener('mouseup', onMouseUp);
    document.addEventListener('mousemove', onMouseMove);

    // CLEANUP FUNCTION
    function cleanup() {
      document.removeEventListener('mouseup', onMouseUp);
      document.removeEventListener('mousemove', onMouseMove);
      if (dialog.parentNode) document.body.removeChild(dialog);
    }

    dialog.querySelector('#dialog-cancel-btn').addEventListener('click', cleanup);

    dialog.querySelector('#dialog-save-btn').addEventListener('click', async () => {
      try {
        const formData = new FormData();
        formData.append('profile_picture', file);

        const csrfToken = getCSRFToken?.() || '';

        const response = await fetch('/api/upload-profile-picture/', {
          method: 'POST',
          headers: { 'X-CSRFToken': csrfToken },
          body: formData
        });

        const data = await response.json();

        if (response.ok) {
          profilePicPreview.src = img.src;
        } else {
          alert(data.error || 'Upload failed');
        }

      } catch (err) {
        console.error(err);
        alert('Error uploading image');
      } finally {
        cleanup();
      }
    });
  }
}