(function () {
  const search = document.getElementById("hub-search");
  const skip = document.querySelector(".md-skip");
  if (skip) {
    skip.href = `#${search.id}`;
    skip.addEventListener("click", (event) => {
      // Material closes search after a hash change, even if it was just opened.
      event.preventDefault();
      search.focus();
    });
  }

  search.addEventListener("click", () => {
    const toggle = document.getElementById("__search");
    if (!toggle.checked) toggle.click();
    document.querySelector('[data-md-component="search-query"]').focus();
    toggle.addEventListener("change", () => search.focus(), { once: true });
  });

  document.querySelectorAll(".hub-topic").forEach((button) => {
    const directory = document.getElementById(button.getAttribute("aria-controls"));
    button.addEventListener("click", () => directory.showModal());
    directory.addEventListener("close", () => {
      if (window.location.hash === `#${directory.id}`) {
        history.replaceState(history.state, "", window.location.pathname + window.location.search);
        button.focus();
      }
    });
    directory.addEventListener("keydown", (event) => {
      if (event.key === "Escape") {
        event.preventDefault();
        directory.close();
      }
    });
  });

  const overview = document.getElementById("docs-to-markdown-overview");
  function revealSection() {
    const target = document.getElementById(window.location.hash.slice(1));
    if (!target) return;
    if (overview.contains(target)) overview.open = true;
    if (target.matches(".hub-directory") && !target.open) target.showModal();
  }
  window.addEventListener("hashchange", revealSection);
  revealSection();
}());
