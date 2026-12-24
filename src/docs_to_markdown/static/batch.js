(function () {
  const form = document.querySelector("#batch-form");
  const fileInput = form.querySelector("#documents");
  const dropZone = form.querySelector("#batch-drop-zone");
  const summary = form.querySelector("#batch-summary");
  const choose = form.querySelector("#batch-choose");
  const submitPanel = form.querySelector("#batch-submit");
  const convert = form.querySelector("#batch-convert");
  const status = document.querySelector("#batch-status");
  const progressPanel = document.querySelector("#batch-progress-panel");
  const progressTime = document.querySelector("#batch-progress-time");
  const actions = document.querySelector("#batch-actions");
  const note = document.querySelector("#batch-note");
  const download = document.querySelector("#batch-download");
  const publish = document.querySelector("#batch-publish");
  const browse = document.querySelector("#batch-browse");
  const filesPanel = document.querySelector("#batch-files");
  const fileList = document.querySelector("#selected-files");
  const clear = document.querySelector("#batch-clear");

  let entries = [];
  let batch;
  let progressTimer;

  function setStatus(message, tone) {
    status.textContent = message;
    status.className = `converter-status status-${tone}`;
    status.hidden = !message;
  }

  function countText(count, noun) {
    return `${count} ${noun}${count === 1 ? "" : "s"}`;
  }

  function fileSize(bytes) {
    return bytes >= 1024 * 1024 ? `${(bytes / (1024 * 1024)).toFixed(1)} MB` : `${Math.ceil(bytes / 1024)} KB`;
  }

  function showFiles() {
    filesPanel.hidden = !entries.length;
    fileList.replaceChildren();
    for (const entry of entries) {
      const row = document.createElement("li");
      const type = document.createElement("span");
      type.className = "document-type";
      type.textContent = entry.file.name.match(/\.(docx|pdf)$/i)?.[1].toUpperCase() || "FILE";
      const title = document.createElement("span");
      title.className = "document-title";
      title.textContent = entry.file.name;
      const size = document.createElement("span");
      size.className = "document-meta";
      size.textContent = ` (${fileSize(entry.file.size)})`;
      title.append(size);

      const outcome = document.createElement("span");
      outcome.className = "batch-outcome";
      if (entry.slug) {
        const link = document.createElement("a");
        link.href = `${browse.href}${encodeURIComponent(entry.slug)}/`;
        link.textContent = "Open document";
        link.setAttribute("aria-label", `Open document: ${entry.file.name}`);
        outcome.append(link);
      } else if (entry.detail) {
        outcome.classList.add("status-error");
        outcome.textContent = entry.detail;
      } else {
        outcome.classList.add(batch ? "status-success" : "status-info");
        outcome.textContent = batch ? "Converted" : "Ready";
      }
      row.append(type, " ", title, " ", outcome);
      fileList.append(row);
    }
  }

  function setBusy(busy) {
    fileInput.disabled = busy;
    dropZone.disabled = busy;
    clear.disabled = busy;
    submitPanel.hidden = !!batch;
    convert.disabled = busy || !!batch || !entries.some((entry) => !entry.detail);
    actions.hidden = !batch;
    download.disabled = busy || !batch;
    publish.disabled = busy || !batch?.ready.length || batch.published;
  }

  function selectFiles(selected) {
    if (dropZone.disabled) return;
    const files = Array.from(selected);
    const bytes = files.reduce((total, file) => total + file.size, 0);
    fileInput.value = "";
    if (batch) URL.revokeObjectURL(batch.url);
    batch = undefined;
    entries = [];
    if (files.length > 25 || bytes > 100 * 1024 * 1024) {
      setStatus("Choose up to 25 files totalling no more than 100 MB.", "error");
    } else {
      entries = files.map((file) => {
        if (!/\.(docx|pdf)$/i.test(file.name)) return { file, detail: "Unsupported file type" };
        if (!file.size) return { file, detail: "Empty file" };
        return { file };
      });
      const skipped = entries.filter((entry) => entry.detail).length;
      if (skipped && skipped === entries.length) {
        setStatus("Nothing to convert. Choose non-empty DOCX or PDF files.", "error");
      } else {
        setStatus(skipped ? `${countText(skipped, "file")} will be skipped. Check the list below.` : "", "info");
      }
    }
    dropZone.classList.toggle("has-file", !!entries.length);
    summary.textContent = entries.length
      ? `${countText(entries.length, "file")} selected (${fileSize(bytes)})`
      : "Drop DOCX or PDF files here";
    choose.textContent = entries.length ? "Replace files" : "Choose files";
    showFiles();
    setBusy(false);
  }

  function startProgress(message) {
    setBusy(true);
    setStatus(message, "info");
    const startedAt = Date.now();
    progressPanel.hidden = false;
    const update = () => {
      const elapsed = Math.floor((Date.now() - startedAt) / 1000);
      const minutes = elapsed >= 60 ? `${Math.floor(elapsed / 60)}m ` : "";
      progressTime.textContent = `Elapsed ${minutes}${elapsed % 60}s`;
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

  function formData(items) {
    const data = new FormData();
    for (const { file } of items) data.append("files", file);
    return data;
  }

  async function checkResponse(response, expectedType) {
    const type = response.headers.get("Content-Type");
    if (!response.ok) {
      const detail = type?.includes("application/json") && (await response.json()).detail;
      throw new Error(typeof detail === "string" ? detail : `Server error (${response.status}).`);
    }
    if (!type?.includes(expectedType)) throw new Error("Unexpected server response.");
  }

  dropZone.addEventListener("click", () => fileInput.click());
  fileInput.addEventListener("change", () => {
    if (fileInput.files.length) selectFiles(fileInput.files);
  });
  dropZone.addEventListener("dragover", (event) => {
    event.preventDefault();
    if (!dropZone.disabled) dropZone.classList.add("drop-zone-active");
  });
  dropZone.addEventListener("dragleave", () => dropZone.classList.remove("drop-zone-active"));
  dropZone.addEventListener("drop", (event) => {
    event.preventDefault();
    dropZone.classList.remove("drop-zone-active");
    if (event.dataTransfer.files.length) selectFiles(event.dataTransfer.files);
  });
  clear.addEventListener("click", () => {
    selectFiles([]);
    dropZone.focus();
  });

  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    if (convert.disabled) return;
    startProgress("Converting files. Scans and large images can take longer.");
    try {
      const response = await fetch("/api/convert/batch", { method: "POST", body: formData(entries) });
      await checkResponse(response, "application/zip");
      const results = JSON.parse(response.headers.get("X-Batch-Results"));
      if (!Array.isArray(results) || results.length !== entries.length || !results.every((item) =>
        item?.status === "success" || (["empty", "unsupported", "error"].includes(item?.status) && item.detail)
      )) throw new Error("The server did not return a result for each file.");

      const blob = await response.blob();
      if (!blob.size) throw new Error("The server returned an empty ZIP.");
      const filename = response.headers.get("Content-Disposition")?.match(/filename="([^"]+)"/)?.[1];
      const ready = entries.filter((_, index) => results[index].status === "success");
      entries.forEach((entry, index) => { entry.detail = results[index].detail; });
      const proof = response.headers.get("X-Batch-Proof");
      batch = { url: URL.createObjectURL(blob), blob, proof, filename, ready, published: false };
      download.textContent = ready.length ? "Download ZIP" : "Download report (ZIP)";
      publish.textContent = ready.length ? `Publish ${countText(ready.length, "document")}` : "Publish to library";
      note.textContent = ready.length ? "Only converted documents and their originals will be published." : "The ZIP contains only the conversion report.";
      if (ready.length) {
        note.textContent += proof ? " The ZIP results will be reused." : " Publishing will run conversion again.";
      }
      const complete = ready.length === entries.length;
      setStatus(
        `${ready.length} of ${countText(entries.length, "file")} converted.${complete ? "" : " Check the results below."}`,
        complete ? "success" : ready.length ? "info" : "error"
      );
      showFiles();
    } catch (error) {
      setStatus(`Conversion failed. ${error.message}`, "error");
    } finally {
      finishProgress();
    }
  });

  download.addEventListener("click", () => {
    if (download.disabled) return;
    const link = document.createElement("a");
    link.href = batch.url;
    link.download = batch.filename || "markdown-batch.zip";
    link.click();
  });

  publish.addEventListener("click", async () => {
    if (publish.disabled) return;
    const count = batch.ready.length;
    startProgress(`Publishing ${countText(count, "document")} and updating the search index...`);
    try {
      const data = formData(batch.ready);
      if (batch.proof) {
        data.append("archive", batch.blob, batch.filename);
        data.append("proof", batch.proof);
      }
      const response = await fetch("/api/publish/batch", { method: "POST", body: data });
      await checkResponse(response, "application/json");
      const result = await response.json();
      if (result.count !== count || !Array.isArray(result.published) || result.published.length !== count ||
          !result.published.every((item) => typeof item?.slug === "string" && item.slug)) {
        throw new Error("The server did not confirm all documents.");
      }
      batch.published = true;
      batch.ready.forEach((entry, index) => { entry.slug = result.published[index].slug; });
      publish.textContent = "Published";
      note.textContent = "You can still download the ZIP or choose another batch.";
      setStatus(`Published ${countText(count, "document")} to the library. `, "success");
      const link = document.createElement("a");
      link.href = browse.href;
      link.textContent = "View library";
      status.append(link);
      showFiles();
    } catch (error) {
      setStatus(`Could not confirm publication. ${error.message} Check the library before retrying.`, "error");
    } finally {
      finishProgress();
    }
  });
}());
