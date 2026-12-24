(function () {
  const root = document.querySelector("#library-converter");
  if (!root) {
    return;
  }

  const form = root.querySelector("#library-converter-form");
  const fileInput = root.querySelector("#library-document");
  const dropZone = root.querySelector("#library-drop-zone");
  const selectedFile = root.querySelector("#library-selected-file");
  const choose = root.querySelector("#library-choose");
  const submit = root.querySelector("#library-submit");
  const convert = root.querySelector("#library-convert");
  const status = root.querySelector("#library-status");
  const progressPanel = root.querySelector("#library-progress-panel");
  const progressTime = root.querySelector("#library-progress-time");
  const review = root.querySelector("#library-review");
  const markdown = root.querySelector("#library-markdown");
  const preview = root.querySelector("#library-preview");
  const download = root.querySelector("#library-download");
  const publish = root.querySelector("#library-publish");
  const sample = root.querySelector("#try-sample");
  const copy = root.querySelector("#copy-markdown");

  let selectedDocument;
  let conversion;
  let previewTimer;
  let previewRequest;
  let progressTimer;

  function setStatus(message, tone) {
    status.textContent = message;
    status.className = `converter-status status-${tone}`;
    status.hidden = false;
  }

  function estimateSeconds(file) {
    return Math.max(8, Math.min(180, Math.round(10 + (file.size / (1024 * 1024)) * 10)));
  }

  function formatSeconds(seconds) {
    return seconds < 60 ? `${seconds}s` : `${Math.floor(seconds / 60)}m ${seconds % 60}s`;
  }

  function updateActions() {
    convert.disabled = fileInput.disabled || !selectedDocument || !!conversion;
    download.disabled = fileInput.disabled || !conversion || !markdown.value.trim();
    publish.disabled = download.disabled || conversion?.published;
    copy.disabled = download.disabled;
    sample.disabled = fileInput.disabled;
  }

  function setBusy(busy) {
    fileInput.disabled = busy;
    dropZone.disabled = busy;
    markdown.readOnly = busy;
    updateActions();
  }

  function setSelectedFiles(files) {
    if (dropZone.disabled) return;
    const file = files[0];
    const multiple = files.length > 1;
    fileInput.value = "";
    if (multiple) {
      setStatus("Choose one document, or use batch conversion for multiple files.", "error");
      return;
    }
    if (!file || !/\.(docx|pdf)$/i.test(file.name)) {
      setStatus("Choose a DOCX or PDF file.", "error");
      return;
    }
    if (!file.size) {
      setStatus("This file is empty. Choose a document with content.", "error");
      return;
    }
    selectedDocument = file;
    root.querySelector("#sample-actions").hidden = true;
    conversion = undefined;
    markdown.value = "";
    schedulePreview();
    review.hidden = true;
    submit.hidden = false;
    status.hidden = true;
    dropZone.classList.add("has-file");
    selectedFile.textContent = `${file.name} (${Math.ceil(file.size / 1024).toLocaleString()} KB)`;
    choose.textContent = "Choose another file";
    updateActions();
  }

  function startProgress(message, file) {
    setBusy(true);
    setStatus(message, "info");
    const startedAt = Date.now();
    const estimate = file ? ` · Estimated ${formatSeconds(estimateSeconds(file))}` : "";
    progressPanel.hidden = false;
    const update = () => {
      const elapsed = Math.floor((Date.now() - startedAt) / 1000);
      progressTime.textContent = `Elapsed ${formatSeconds(elapsed)}${estimate}`;
    };
    update();
    progressTimer = window.setInterval(update, 1000);
  }

  function finishProgress() {
    window.clearInterval(progressTimer);
    progressPanel.hidden = true;
    setBusy(false);
    status.focus();
  }

  async function sendDocument(url, file, content) {
    const data = new FormData();
    data.append("file", file);
    if (content !== undefined) data.append("markdown", content);
    const response = await fetch(url, { method: "POST", body: data });
    if (!response.headers.get("content-type")?.includes("application/json")) {
      throw new Error(`Unexpected server response (${response.status}).`);
    }
    const result = await response.json();
    if (!response.ok) throw new Error(result.detail || `Server error (${response.status}).`);
    return result;
  }

  function schedulePreview(delay = 0) {
    window.clearTimeout(previewTimer);
    previewRequest?.abort();
    if (!markdown.value.trim()) {
      preview.removeAttribute("aria-busy");
      preview.textContent = conversion ? "Enter Markdown to see a preview." : "";
      return;
    }
    preview.setAttribute("aria-busy", "true");
    if (!delay) preview.textContent = "Rendering preview...";
    previewTimer = window.setTimeout(renderPreview, delay);
  }

  async function renderPreview() {
    previewRequest = new AbortController();
    const { signal } = previewRequest;
    try {
      const response = await fetch("/api/render", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ markdown: markdown.value }),
        signal,
      });
      if (!response.ok) throw new Error("Preview failed.");
      const result = await response.json();
      if (typeof result.html !== "string") throw new Error("Invalid preview response.");
      if (!signal.aborted) preview.innerHTML = result.html;
    } catch (error) {
      if (signal.aborted) return;
      const warning = document.createElement("p");
      warning.className = "converter-status status-error";
      warning.setAttribute("role", "alert");
      warning.textContent = "Preview unavailable. Edit the Markdown to try again. You can still download it.";
      preview.replaceChildren(warning);
      console.error(error);
    } finally {
      if (!signal.aborted) preview.removeAttribute("aria-busy");
    }
  }

  markdown.addEventListener("input", () => {
    if (conversion?.published) {
      conversion.published = false;
      setStatus("You edited the published Markdown. Publishing again creates a new document.", "info");
    }
    updateActions();
    schedulePreview(200);
  });
  dropZone.addEventListener("click", () => fileInput.click());
  fileInput.addEventListener("change", () => setSelectedFiles(fileInput.files));
  ["dragenter", "dragover"].forEach((eventName) => dropZone.addEventListener(eventName, (event) => {
    event.preventDefault();
    if (!dropZone.disabled) dropZone.classList.add("drop-zone-active");
  }));
  ["dragleave", "drop"].forEach((eventName) => dropZone.addEventListener(eventName, (event) => {
    event.preventDefault();
    dropZone.classList.remove("drop-zone-active");
  }));
  dropZone.addEventListener("drop", (event) => setSelectedFiles(event.dataTransfer.files));

  sample.addEventListener("click", async () => {
    setBusy(true);
    setStatus("Preparing the example DOCX...", "info");
    try {
      const response = await fetch("/api/sample.docx");
      if (!response.ok) throw new Error(`Server error (${response.status}).`);
      const file = new File([await response.blob()], "night-sky.docx");
      setBusy(false);
      setSelectedFiles([file]);
      if (selectedDocument === file) form.requestSubmit();
    } catch (error) {
      setBusy(false);
      setStatus(`Could not load the example. ${error.message}`, "error");
    }
  });

  copy.addEventListener("click", async () => {
    try {
      await navigator.clipboard.writeText(markdown.value);
      setStatus("Markdown copied to the clipboard.", "success");
    } catch (error) {
      markdown.select();
      setStatus("Clipboard unavailable. Use Ctrl+C or Command+C to copy the selected Markdown.", "error");
      console.error(error);
    }
  });

  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    if (convert.disabled) return;
    const file = selectedDocument;
    startProgress("Converting the document. Scans and large images can take longer.", file);
    try {
      const result = await sendDocument("/api/convert", file);
      if (!result.filename || !result.markdown?.trim()) {
        throw new Error("No Markdown was returned. Check the document and try again.");
      }
      conversion = { file, filename: result.filename, published: false };
      markdown.value = result.markdown;
      submit.hidden = true;
      review.hidden = false;
      setStatus("Conversion complete. Check the result against the original before publishing.", "success");
      schedulePreview();
    } catch (error) {
      setStatus(`Conversion failed. ${error.message}`, "error");
    } finally {
      finishProgress();
    }
  });

  download.addEventListener("click", () => {
    const link = document.createElement("a");
    link.href = URL.createObjectURL(new Blob([markdown.value], { type: "text/markdown;charset=utf-8" }));
    link.download = conversion.filename;
    link.click();
    URL.revokeObjectURL(link.href);
  });

  publish.addEventListener("click", async () => {
    startProgress("Publishing both files and updating the search index...");
    try {
      const result = await sendDocument("/api/publish", conversion.file, markdown.value);
      if (!result.slug) throw new Error("The server did not return a document link.");
      conversion.published = true;
      const link = document.createElement("a");
      link.href = `${root.querySelector("#library-browse").href}${encodeURIComponent(result.slug)}/`;
      link.textContent = "Open document";
      setStatus("Published to the library. ", "success");
      status.append(link);
    } catch (error) {
      setStatus(`Could not confirm publication. ${error.message} Check the library before retrying.`, "error");
    } finally {
      finishProgress();
    }
  });
}());