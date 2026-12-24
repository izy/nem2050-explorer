// Connect your AI agent: a tab for each app, and the copy buttons, which show only where the browser can copy.
(() => {
  const tabs = [...document.querySelectorAll("[data-app]")], panels = [...document.querySelectorAll("[data-panel]")];
  const show = (app) => { tabs.forEach((t) => t.setAttribute("aria-selected", String(t.dataset.app === app))); panels.forEach((p) => { p.hidden = p.dataset.panel !== app; }); };
  tabs.forEach((t) => { t.onclick = () => show(t.dataset.app); });
  for (const b of document.querySelectorAll("[data-copy]")) {
    if (!navigator.clipboard) continue;
    b.hidden = false;
    b.onclick = async () => {
      try { await navigator.clipboard.writeText(b.dataset.copy); b.textContent = "Copied"; } catch { b.textContent = "Can't copy"; }
      setTimeout(() => { b.textContent = "Copy"; }, 2000);
    };
  }
})();
