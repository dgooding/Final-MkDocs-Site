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
  const samples = root.querySelector("#sample-actions");
  const reset = root.querySelector("#studio-reset");
  const structure = root.querySelector("#studio-structure");
  const formatTools = root.querySelector("#format-tools");
  const fullscreen = root.querySelector("#studio-fullscreen");
  const sync = root.querySelector("#sync-scroll");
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
    reset.disabled = fileInput.disabled;
    for (const button of root.querySelectorAll("#sample-actions button, #format-tools button")) {
      button.disabled = fileInput.disabled;
    }
  }

  function setBusy(busy) {
    fileInput.disabled = busy;
    dropZone.disabled = busy;
    markdown.readOnly = busy;
    updateActions();
  }

  function canReplace() {
    return !conversion || conversion.published || conversion.original === markdown.value ||
      window.confirm("Discard your Markdown edits and start over?");
  }

  function clearWorkspace() {
    selectedDocument = undefined;
    conversion = undefined;
    markdown.value = "";
    schedulePreview();
    review.hidden = true;
    submit.hidden = false;
    status.hidden = true;
    if (document.fullscreenElement === root) document.exitFullscreen();
    samples.hidden = false;
    dropZone.classList.remove("has-file");
    selectedFile.textContent = "Drop a DOCX or PDF here";
    choose.textContent = "Choose a file";
    updateActions();
  }

  reset.addEventListener("click", () => {
    if (!canReplace()) return;
    clearWorkspace();
    dropZone.focus();
  });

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
    if (!canReplace()) return;
    clearWorkspace();
    selectedDocument = file;
    samples.hidden = true;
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
    structure.textContent = "";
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
      if (signal.aborted) return;
      preview.innerHTML = result.html;
      const counts = [
        ["heading", "h1,h2,h3,h4,h5,h6"],
        ["list item", "li:not(.footnote-item)"],
        ["table", "table"],
        ["image", "img"],
      ].map(([name, selector]) => {
        const count = preview.querySelectorAll(selector).length;
        return count ? `${count} ${name}${count === 1 ? "" : "s"}` : "";
      });
      structure.textContent = counts.filter(Boolean).join(" / ") || "No headings, lists, tables or images";
      syncPosition(markdown, preview);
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

  const linkedPositions = new WeakMap();
  function syncPosition(source, target) {
    const range = source.scrollHeight - source.clientHeight;
    if (!sync.checked || range <= 0) return;
    target.scrollTop = (source.scrollTop / range) * (target.scrollHeight - target.clientHeight);
    linkedPositions.set(target, target.scrollTop);
  }

  for (const [source, target] of [[markdown, preview], [preview, markdown]]) {
    source.addEventListener("scroll", () => {
      const position = linkedPositions.get(source);
      linkedPositions.delete(source);
      if (position !== source.scrollTop) syncPosition(source, target);
    });
  }
  sync.addEventListener("change", () => syncPosition(markdown, preview));

  fullscreen.hidden = !document.fullscreenEnabled;
  document.addEventListener("fullscreenchange", () => {
    fullscreen.textContent = document.fullscreenElement === root ? "Exit full screen" : "Full screen";
  });
  fullscreen.addEventListener("click", async () => {
    try {
      if (document.fullscreenElement === root) await document.exitFullscreen();
      else await root.requestFullscreen();
    } catch (error) {
      setStatus(`Full screen unavailable. ${error.message}`, "error");
    }
  });

  formatTools.addEventListener("click", (event) => {
    const button = event.target.closest("button");
    if (!button || markdown.readOnly) return;
    const { mark, prefix } = button.dataset;
    let start = markdown.selectionStart;
    const end = markdown.selectionEnd;
    const top = markdown.scrollTop;
    if (prefix) {
      start = markdown.value.slice(0, start).lastIndexOf("\n") + 1;
      const lines = markdown.value.slice(start, end).replace(/\n(?!$)/g, `\n${prefix}`);
      markdown.setRangeText(prefix + lines, start, end, "end");
    } else {
      const selection = markdown.value.slice(start, end);
      markdown.setRangeText(mark + selection + mark, start, end);
      markdown.setSelectionRange(start + mark.length, end + mark.length);
    }
    markdown.focus();
    markdown.scrollTop = top;
    markdown.dispatchEvent(new Event("input", { bubbles: true }));
  });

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

  samples.addEventListener("click", async (event) => {
    const button = event.target.closest("button");
    if (!button || button.disabled) return;
    setBusy(true);
    setStatus("Preparing the example...", "info");
    try {
      const source = button.closest(".sample-card").querySelector("a[download]");
      const response = await fetch(source.href);
      if (!response.ok) throw new Error(`Server error (${response.status}).`);
      const file = new File([await response.blob()], source.download);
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
    const started = performance.now();
    startProgress("Converting the document. Scans and large images can take longer.", file);
    try {
      const result = await sendDocument("/api/convert", file);
      if (!result.filename || !result.markdown?.trim()) {
        throw new Error("No Markdown was returned. Check the document and try again.");
      }
      conversion = { file, filename: result.filename, original: result.markdown, published: false };
      root.querySelector("#studio-elapsed").textContent = `Converted in ${((performance.now() - started) / 1000).toFixed(2)} s`;
      markdown.value = result.markdown;
      submit.hidden = true;
      review.hidden = false;
      const scan = file.name.toLowerCase().endsWith(".pdf") && result.markdown.includes("![Image from page ");
      setStatus(scan || result.markdown.includes("[^ocr-")
        ? "Check images and scanned text against the original. OCR can miss words and spacing."
        : "Conversion complete. Check the result against the original before publishing.", "success");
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

  if (new URLSearchParams(location.search).get("demo") === "night-sky") {
    root.querySelector("#try-sample").click();
  }
}());