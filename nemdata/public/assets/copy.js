// Data for developers: copies the MCP server's address. The button shows only where the browser can copy.
(() => {
  const b = document.getElementById("mcp-copy"), code = document.getElementById("mcp-address");
  if (!b || !code || !navigator.clipboard) return;
  b.hidden = false;
  b.onclick = async () => {
    try { await navigator.clipboard.writeText(code.textContent); b.textContent = "Copied"; }
    catch { b.textContent = "Can't copy"; }
    setTimeout(() => { b.textContent = "Copy"; }, 2000);
  };
})();
