// The site menu: on a phone, one Menu button opens the links; elsewhere the links show in a row.
"use strict";
(() => {
  const btn = document.querySelector(".menu-button");
  const nav = document.getElementById("site-nav");
  if (!btn || !nav) return;
  document.documentElement.classList.add("menu-js");
  const set = (open) => { btn.setAttribute("aria-expanded", String(open)); nav.classList.toggle("open", open); };
  btn.addEventListener("click", () => set(btn.getAttribute("aria-expanded") !== "true"));
  nav.addEventListener("click", (e) => { if (e.target.closest("a")) set(false); });
  document.addEventListener("keydown", (e) => { if (e.key === "Escape" && nav.classList.contains("open")) { set(false); btn.focus(); } });
  document.addEventListener("click", (e) => { if (nav.classList.contains("open") && !e.target.closest(".nav-block")) set(false); });
})();
// Links to features still being tested (data-dev-only) show only on the development site or a local copy.
(() => {
  if (!["dev.gencost2050.au", "localhost", "127.0.0.1"].includes(location.hostname)) return;
  for (const e of document.querySelectorAll("[data-dev-only]")) e.hidden = false;
})();
