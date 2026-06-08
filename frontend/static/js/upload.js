(function () {
  const dropzone = document.getElementById("dropzone");
  const fileInput = document.getElementById("file-input");
  const chooseBtn = document.getElementById("choose-btn");
  const uploadBtn = document.getElementById("upload-btn");
  const fileName = document.getElementById("file-name");
  const status = document.getElementById("status");
  const callInfo = document.getElementById("call-info");
  let selectedFile = null;

  function setFile(file) {
    selectedFile = file;
    fileName.textContent = file ? `${file.name} (${(file.size / 1024).toFixed(1)} KB)` : "";
    uploadBtn.disabled = !file;
  }

  if (chooseBtn && fileInput) {
    chooseBtn.addEventListener("click", () => fileInput.click());
    fileInput.addEventListener("change", (e) => setFile(e.target.files[0] || null));
  }
  if (dropzone) {
    ["dragenter", "dragover"].forEach((evt) =>
      dropzone.addEventListener(evt, (e) => { e.preventDefault(); dropzone.classList.add("dragover"); })
    );
    ["dragleave", "drop"].forEach((evt) =>
      dropzone.addEventListener(evt, (e) => { e.preventDefault(); dropzone.classList.remove("dragover"); })
    );
    dropzone.addEventListener("drop", (e) => {
      const f = e.dataTransfer.files[0];
      if (f) setFile(f);
    });
  }

  if (uploadBtn) {
    uploadBtn.addEventListener("click", async () => {
      if (!selectedFile) return;
      const formData = new FormData();
      formData.append("file", selectedFile);
      uploadBtn.disabled = true;
      SCA.showMessage(status, "info", "Uploading...");
      try {
        const data = await SCA.api("/upload/", { method: "POST", body: formData });
        SCA.showMessage(status, "success", `Uploaded as ${data.filename} (call ${data.call_id}).`);
        callInfo.innerHTML = "";
        callInfo.appendChild(SCA.el("div", { class: "row" }, [
          SCA.el("span", { text: "Call ID:" }),
          SCA.el("code", { text: data.call_id }),
        ]));
        callInfo.appendChild(SCA.el("p", { class: "muted", text: "Head to the dashboard to start the analysis pipeline." }));
      } catch (err) {
        SCA.showMessage(status, "error", err.message || "Upload failed");
      } finally {
        uploadBtn.disabled = false;
      }
    });
  }
})();
