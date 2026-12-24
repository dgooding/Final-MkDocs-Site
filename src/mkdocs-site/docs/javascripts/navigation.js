(function () {
  document.querySelectorAll(".md-nav__toggle + label.md-nav__link").forEach((label) => {
    const toggle = label.control;
    const update = () => label.setAttribute("aria-expanded", String(toggle.checked));
    label.setAttribute("role", "button");
    update();
    toggle.addEventListener("change", update);
    // Material already handles Enter for navigation groups.
    label.addEventListener("keydown", (event) => {
      if (event.key !== " ") return;
      event.preventDefault();
      if (!event.repeat) label.click();
    });
  });

  const documentPath = window.location.pathname.match(/\/(mkdocs\/)?markdown\/[^/]+\/$/);
  const documentBody = document.querySelector("article.md-content__inner");

  if (!documentPath || !documentBody || window.history.length <= 1) {
    return;
  }

  const backButton = document.createElement("button");
  backButton.type = "button";
  backButton.className = "document-back-button";
  backButton.textContent = "Back";
  backButton.setAttribute("aria-label", "Go back to the previous page");
  backButton.addEventListener("click", function () {
    window.history.back();
  });
  documentBody.prepend(backButton);
}());