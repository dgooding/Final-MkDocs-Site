(async function () {
  const manager = document.getElementById("document-manager");
  const recent = document.getElementById("hub-recent");
  if (!manager && !recent) return;

  const notice = document.getElementById("document-notice");
  const dates = new Intl.DateTimeFormat(undefined, recent
    ? { dateStyle: "medium" }
    : { dateStyle: "medium", timeStyle: "short" });

  function publicationDate(entry) {
    const date = document.createElement("time");
    date.dateTime = entry.published_at;
    date.textContent = dates.format(new Date(entry.published_at));
    return date;
  }

  function newestFirst(a, b) {
    return b.published_at.localeCompare(a.published_at);
  }

  let documents;
  try {
    const response = await fetch("/api/published");
    if (!response.ok) throw new Error("Could not load the document library.");
    const result = await response.json();
    if (!Array.isArray(result.documents)) throw new Error("Invalid document list.");
    documents = result.documents;
  } catch (error) {
    const warning = recent ? document.createElement("p") : notice;
    warning.hidden = false;
    warning.setAttribute("role", "alert");
    warning.textContent = "Could not refresh the document library. Reload the page to try again.";
    if (recent) recent.replaceWith(warning);
    console.error(error);
    return;
  }

  if (recent) {
    recent.replaceChildren();
    if (!documents.length) {
      const empty = document.createElement("p");
      empty.textContent = "No documents have been published yet.";
      recent.replaceWith(empty);
      return;
    }
    for (const entry of documents.sort(newestFirst).slice(0, 3)) {
      const item = document.createElement("li");
      const link = document.createElement("a");
      link.href = entry.markdown_url;
      link.textContent = entry.title;
      if (entry.published_at) link.append(publicationDate(entry));
      item.append(link);
      recent.append(item);
    }
    return;
  }

  const pageSize = 25;
  const controls = manager.querySelector("fieldset");
  const filter = controls.querySelector('input[type="search"]');
  const sort = controls.querySelector("select");
  const count = controls.querySelector(".document-count");
  const selectAll = controls.querySelector(".select-all");
  const deleteButton = controls.querySelector(".delete-selected");
  const list = controls.querySelector(".document-list");
  const pager = controls.querySelector(".document-pages");
  const previous = pager.querySelector(".previous-page");
  const next = pager.querySelector(".next-page");
  const dialog = manager.querySelector("dialog");
  const row = manager.querySelector("#document-row").content.firstElementChild;
  const originals = manager.hasAttribute("data-originals");
  const titles = new Intl.Collator(undefined, { numeric: true, sensitivity: "base" });
  let page = 1;
  let range;
  let pendingDeletion;

  function documentRow(entry) {
    const item = row.cloneNode(true);
    const check = item.querySelector("input");
    check.value = entry.markdown_file;
    const title = item.querySelector(".document-title");
    title.textContent = entry.title;
    title.href = originals && entry.backup_url ? entry.backup_url : entry.markdown_url;
    const meta = item.querySelector(".document-meta");
    if (entry.published_at) meta.append(publicationDate(entry));
    else meta.textContent = "Date unavailable";
    check.setAttribute("aria-label", `Select ${entry.title}, ${meta.textContent}`);
    item.querySelector(".document-type").textContent = entry.backup_file
      ? entry.backup_file.split(".").pop().toUpperCase() : "MD";

    const source = item.querySelector(".document-source");
    if (entry.backup_url) {
      source.href = originals ? entry.markdown_url : entry.backup_url;
      source.textContent = originals ? "View Markdown" : "Original file";
      source.setAttribute("aria-label", `${source.textContent}: ${entry.title}`);
    } else {
      meta.append(" - Markdown only");
      source.remove();
    }
    return item;
  }

  function updateSelection() {
    const selected = list.querySelectorAll(":checked").length;
    count.textContent = selected ? `${selected} selected on this page` : range;
    deleteButton.disabled = !selected;
    deleteButton.textContent = selected ? `Delete ${selected}` : "Delete selected";
    selectAll.disabled = !list.children.length;
    selectAll.textContent = selected && selected === list.children.length ? "Clear this page" : "Select this page";
  }

  function render(requestedPage) {
    const query = filter.value.trim().toLocaleLowerCase();
    const matches = documents.filter((entry) => entry.title.toLocaleLowerCase().includes(query));
    matches.sort((a, b) => {
      if (sort.value === "title") return titles.compare(a.title, b.title);
      if (sort.value === "oldest" && a.published_at && b.published_at) return newestFirst(b, a);
      return newestFirst(a, b);
    });

    const pages = Math.max(1, Math.ceil(matches.length / pageSize));
    page = Math.min(pages, Math.max(1, requestedPage));
    const start = (page - 1) * pageSize;
    const visible = matches.slice(start, start + pageSize);
    list.replaceChildren(...visible.map(documentRow));
    range = `${matches.length} document${matches.length === 1 ? "" : "s"}`;
    if (!matches.length) range = "No matching documents.";
    if (pages > 1) range = `${start + 1} to ${start + visible.length} of ${range}`;
    controls.hidden = !documents.length;
    manager.querySelector(".document-empty").hidden = !!documents.length;
    pager.hidden = pages === 1;
    pager.querySelector("span").textContent = `Page ${page} of ${pages}`;
    previous.disabled = page === 1;
    next.disabled = page === pages;
    notice.hidden = true;
    updateSelection();
  }

  function switchPage(target) {
    render(target);
    list.querySelector(".document-title").focus({ preventScroll: true });
    controls.scrollIntoView({ block: "start" });
  }

  filter.addEventListener("input", () => render(1));
  sort.addEventListener("change", () => render(1));
  previous.addEventListener("click", () => switchPage(page - 1));
  next.addEventListener("click", () => switchPage(page + 1));
  list.addEventListener("change", updateSelection);
  selectAll.addEventListener("click", () => {
    const checked = !!list.querySelector("input:not(:checked)");
    list.querySelectorAll("input").forEach((check) => { check.checked = checked; });
    updateSelection();
  });

  deleteButton.addEventListener("click", () => {
    const selected = new Set(Array.from(list.querySelectorAll(":checked"), (check) => check.value));
    pendingDeletion = documents.filter((entry) => selected.has(entry.markdown_file));
    dialog.querySelector("strong").textContent = `Delete ${selected.size} document${selected.size === 1 ? "" : "s"}?`;
    dialog.querySelector("ul").replaceChildren(...pendingDeletion.map((entry) => {
      const item = document.createElement("li");
      item.textContent = [entry.markdown_file, entry.backup_file].filter(Boolean).join("\n");
      return item;
    }));
    dialog.showModal();
  });

  dialog.addEventListener("keydown", (event) => {
    if (event.key === "Escape") dialog.close();
  });

  dialog.querySelector(".confirm-delete").addEventListener("click", async () => {
    const filenames = pendingDeletion.map((entry) => entry.markdown_file);
    dialog.close();
    controls.disabled = true;
    notice.className = "status-info";
    notice.textContent = "Deleting selected documents...";
    notice.hidden = false;
    try {
      const response = await fetch("/api/published/delete", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ filenames }),
      });
      const result = await response.json();
      if (!response.ok) throw new Error(result.detail || "Delete failed.");
      if (!Array.isArray(result.documents) || !Number.isInteger(result.removed)) {
        throw new Error("Could not confirm deletion. Refresh the library before retrying.");
      }
      documents = result.documents;
      render(page);
      notice.className = result.removed === filenames.length ? "status-success" : "status-info";
      notice.textContent = `Deleted ${result.removed} of ${filenames.length}. ${documents.length} remaining.`;
    } catch (error) {
      notice.className = "status-error";
      notice.textContent = error instanceof Error ? error.message : "Delete failed.";
    } finally {
      controls.disabled = false;
      notice.hidden = false;
      notice.focus();
    }
  });

  render(1);
  document.querySelector(".library-index > ul")?.remove();
  manager.hidden = false;
}());