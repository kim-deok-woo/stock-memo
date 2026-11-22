(function () {
  const KEY = "invest-memo-theme";
  const meta = document.querySelector('meta[name="theme-color"]');

  function systemTheme() {
    return window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches
      ? "dark" : "light";
  }
  function current() {
    return localStorage.getItem(KEY) || "system";
  }
  function resolved() {
    const saved = current();
    return saved === "system" ? systemTheme() : saved;
  }
  function apply() {
    const theme = resolved();
    document.documentElement.setAttribute("data-theme", theme);
    if (meta) meta.setAttribute("content", theme === "dark" ? "#12151a" : "#f6f3ee");
    const btn = document.getElementById("theme-toggle");
    if (btn) {
      btn.textContent = theme === "dark" ? "라이트" : "다크";
      btn.setAttribute("aria-label", theme === "dark" ? "밝은 화면으로 바꾸기" : "어두운 화면으로 바꾸기");
    }
  }
  window.toggleTheme = function () {
    localStorage.setItem(KEY, resolved() === "dark" ? "light" : "dark");
    apply();
  };
  apply();
  document.getElementById("theme-toggle")?.addEventListener("click", window.toggleTheme);
})();
