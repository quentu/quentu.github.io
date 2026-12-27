// Apply the saved choice before loading CSS to avoid a flash on navigation.
(() => {
  const root = document.documentElement;
  const key = "quentu-theme";
  let theme = "dark";
  try {
    if (localStorage.getItem(key) === "light") theme = "light";
  } catch { /* Storage may be disabled. */ }
  root.dataset.theme = theme;

  document.addEventListener("DOMContentLoaded", () => {
    document.querySelectorAll("[data-copyright-year]").forEach((year) => {
      year.textContent = new Date().getFullYear();
    });

    const button = document.getElementById("theme");
    function update() {
      const next = root.dataset.theme === "dark" ? "light" : "dark";
      button.title = "Switch to " + next + " mode";
      button.setAttribute("aria-label", button.title);
    }
    update();
    button.hidden = false;
    button.addEventListener("click", () => {
      root.dataset.theme = root.dataset.theme === "dark" ? "light" : "dark";
      update();
      try { localStorage.setItem(key, root.dataset.theme); } catch {}
    });
  });
})();
