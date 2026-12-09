const themeButton = document.querySelector(".theme");
const systemTheme = window.matchMedia("(prefers-color-scheme: dark)");
let preference;

try {
  preference = localStorage.getItem("sensor-portal-theme");
} catch {
  // The theme still works when browser storage is unavailable.
}

function applyTheme() {
  const dark = preference ? preference === "dark" : systemTheme.matches;
  document.documentElement.dataset.theme = dark ? "dark" : "light";
  themeButton.setAttribute("aria-pressed", String(dark));
  themeButton.textContent = dark ? "Tema claro" : "Tema oscuro";
}

themeButton.addEventListener("click", () => {
  preference = document.documentElement.dataset.theme === "dark" ? "light" : "dark";
  try {
    localStorage.setItem("sensor-portal-theme", preference);
  } catch {
    // Keep the preference for this page even if it cannot be stored.
  }
  applyTheme();
});
systemTheme.addEventListener("change", applyTheme);
applyTheme();
themeButton.hidden = false;
