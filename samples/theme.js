/* Light / dark toggle shared by the samples. Sets data-theme on <html>; pages style both with CSS variables.
   Remembers the choice in localStorage when available; otherwise follows the system setting. */
(function(){
  const root = document.documentElement, KEY = "cholakSampleTheme";
  let saved = null; try { saved = localStorage.getItem(KEY); } catch(e){}
  const sys = matchMedia("(prefers-color-scheme: dark)");
  const set = t => { root.dataset.theme = t; const b = document.getElementById("themeBtn");
    if (b){ b.textContent = t === "dark" ? "☀ Claro" : "☾ Escuro"; b.setAttribute("aria-label", t === "dark" ? "Mudar para tema claro" : "Mudar para tema escuro"); } };
  set(saved || root.dataset.theme || (sys.matches ? "dark" : "light"));
  addEventListener("DOMContentLoaded", () => {
    const b = document.createElement("button");
    b.id = "themeBtn"; b.type = "button"; b.className = "theme-btn";
    b.addEventListener("click", () => { const t = root.dataset.theme === "dark" ? "light" : "dark"; set(t);
      try { localStorage.setItem(KEY, t); } catch(e){} dispatchEvent(new Event("themechange")); });
    document.body.appendChild(b); set(root.dataset.theme);
  });
})();
