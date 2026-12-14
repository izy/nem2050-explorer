"use strict";
// Small cartoon scenes, one per assumption. Self-drawn SVG animated with CSS (see style.css, ".scene").
// They show what each assumption is about, never a result: no numbers appear in them.
// Each scene plays a few times when its row is opened, then rests; tap it to play again.
// With "reduce motion" switched on, scenes stay still.

const SCENES = (() => {
  const G = 100; // ground line
  // The class sits on an inner group, so a CSS animation never replaces the position.
  const at = (x, y, body, cls = "") => `<g transform="translate(${x},${y})">${cls ? `<g class="${cls}">${body}</g>` : body}</g>`;
  const ground = `<line class="ground" x1="0" y1="${G}" x2="240" y2="${G}"/>`;

  const sun = (x, y, cls = "") => at(x, y,
    `<g class="rays">${[0, 45, 90, 135, 180, 225, 270, 315].map((a) => `<line x1="0" y1="-13" x2="0" y2="-18" transform="rotate(${a})"/>`).join("")}</g><circle r="9"/>`,
    `sun ${cls}`);
  const moon = (x, y) => at(x, y, `<circle class="disc" r="9"/><circle class="cut" cx="5" cy="-3" r="8"/>`, "moon");
  const cloud = (x, y, cls = "") => at(x, y,
    `<path d="M-14,4 a6,6 0 0,1 2,-11 a8,8 0 0,1 15,-3 a6,6 0 0,1 10,6 a5,5 0 0,1 -1,8Z"/>`, `cloud ${cls}`);
  const blade = (a, len) => `<path d="M0,0 C2.2,-4 1.6,-${len * 0.6} 0,-${len} C-1.6,-${len * 0.6} -2.2,-4 0,0Z" transform="rotate(${a})"/>`;
  const turbine = (x, h = 46, cls = "") => at(x, G,
    `<path class="pole" d="M-1.6,0 L-0.7,-${h} L0.7,-${h} L1.6,0Z"/>` +
    at(0, -h, `<g class="blades">${blade(0, 16) + blade(120, 16) + blade(240, 16)}</g><circle class="hub" r="2"/>`),
    `turbine ${cls}`);
  const panel = (x, cls = "", y = G) => at(x, y,
    `<line class="leg" x1="0" y1="0" x2="0" y2="-7"/><path class="pv" d="M-12,-7 L12,-7 L8,-17 L-8,-17Z"/><path class="pvline" d="M-4,-7 L-2.7,-17 M4,-7 L2.7,-17 M-10,-12 L10,-12"/>`,
    `panel ${cls}`);
  const puffs = (x, y, cls) => [1, 2, 3].map((i) => `<circle class="${cls} d${i}" cx="${x}" cy="${y}" r="${3 + i}"/>`).join("");
  const coal = (x, cls = "") => at(x, G,
    `<rect class="plant" x="-20" y="-20" width="26" height="20"/><rect class="stack" x="8" y="-40" width="7" height="40"/><rect class="win" x="-15" y="-13" width="5" height="5"/><rect class="win" x="-6" y="-13" width="5" height="5"/>` +
    `<g class="smoke">${puffs(11.5, -45, "puff")}</g>`, `coal ${cls}`);
  const gas = (x, cls = "") => at(x, G,
    `<rect class="plant" x="-16" y="-18" width="24" height="18"/><rect class="stack thin" x="4" y="-30" width="4" height="12"/><path class="flame" d="M6,-31 C2,-36 5,-40 6,-44 C8,-40 10,-36 6,-31Z"/>`,
    `gas ${cls}`);
  const nuke = (x, cls = "") => at(x, G,
    `<path class="tower" d="M-14,0 C-8,-12 -8,-24 -11,-36 L11,-36 C8,-24 8,-12 14,0Z"/><path class="band" d="M-9.4,-28 L9.4,-28"/>` +
    `<g class="steam">${puffs(0, -42, "puff light")}</g>`, `nuke ${cls}`);
  const house = (x, cls = "", w = 1) => at(x, G,
    `<path class="roof" d="M-14,-16 L0,-28 L14,-16Z"/><rect class="wall" x="-11" y="-16" width="22" height="16"/>` +
    `<rect class="win lamp d${w}" x="-7" y="-12" width="5" height="5"/><rect class="win lamp d${w + 1}" x="2" y="-12" width="5" height="5"/>`,
    `house ${cls}`);
  const pylon = (x) => at(x, G, `<path class="pylon" d="M-7,0 L0,-40 L7,0 M-10,-32 L10,-32 M-7,-22 L7,-22 M-4,-12 L4,-12"/>`);
  const battery = (x, y, w, h, cls = "") => at(x, y,
    `<rect class="shell" width="${w}" height="${h}" rx="3"/><rect class="cap" x="${w / 2 - 4}" y="-3" width="8" height="3" rx="1"/>` +
    `<rect class="level" x="3" y="3" width="${w - 6}" height="${h - 6}" rx="1.5"/>`, `battery ${cls}`);
  const coin = (x, y, cls = "") => at(x, y, `<ellipse rx="9" ry="3.5" class="coin-top"/><path class="coin-side" d="M-9,0 L-9,3 A9,3.5 0 0,0 9,3 L9,0"/>`, `coin ${cls}`);
  const stack = (x, n, cls = "") => Array.from({ length: n }, (_, i) => coin(x, G - 4 - i * 4.5, `${cls} d${i + 1}`)).join("");
  const clock = (x, y) => at(x, y, `<circle class="face" r="14"/><line class="hand slow" x1="0" y1="0" x2="0" y2="-8"/><line class="hand fast" x1="0" y1="0" x2="0" y2="-11"/><circle class="hub" r="1.6"/>`, "clock");
  const car = (x) => at(x, G, `<path class="car" d="M-14,-4 L-14,-9 L-8,-10 L-4,-15 L6,-15 L10,-10 L14,-9 L14,-4Z"/><circle class="tyre" cx="-8" cy="-3" r="3"/><circle class="tyre" cx="8" cy="-3" r="3"/>`);
  const label = (x, y, t, cls = "") => `<text class="scene-text ${cls}" x="${x}" y="${y}" text-anchor="middle">${t}</text>`;

  return {
    C01: ["A first nuclear plant being built.",
      ground + `<path class="crane" d="M70,100 L70,34 L118,34 M70,40 L80,34 M112,34 L112,50"/><rect class="hook" x="109" y="50" width="6" height="5"/>` +
      nuke(130, "rise") + house(190, "", 1) + house(215, "", 3)],
    C02: ["What it costs to build a nuclear plant.",
      ground + nuke(70) + stack(140, 5, "drop") + stack(166, 3, "drop late")],
    C03: ["How much of the time a nuclear plant runs.",
      ground + nuke(80, "onoff") + clock(170, 50)],
    C04: ["Paying off a power plant over many years.",
      ground + gas(40) + `<line class="track" x1="70" y1="90" x2="225" y2="90"/>` +
      [90, 120, 150, 180, 210].map((x, i) => `<line class="tick-mark" x1="${x}" y1="86" x2="${x}" y2="94"/>` + coin(x, 80, `pay d${i + 1}`)).join("")],
    C05: ["The cost of borrowing money to build.",
      ground + stack(70, 4) + stack(110, 4, "grow") + `<text class="pct bob" x="160" y="70">%</text>` + coal(212)],
    C06: ["The model looks at the grid one step of time after another.",
      `<path class="demand" d="M10,70 C40,40 60,40 90,62 S140,88 170,60 S215,36 232,50"/>` +
      [30, 70, 110, 150, 190, 230].map((x, i) => `<line class="step d${i + 1}" x1="${x}" y1="24" x2="${x}" y2="96"/>`).join("") +
      `<rect class="flash" x="0" y="0" width="240" height="110"/>`],
    C07: ["Keeping the grid steady as wind and solar grow.",
      ground + turbine(40) + panel(78) + `<path class="wave wobble" d="M100,55 q10,-18 20,0 t20,0 t20,0 t20,0 t20,0 t20,0"/>`],
    C08: ["Different weather years: sunny and windy, or dull and calm.",
      ground + sun(70, 30, "dim") + cloud(20, 30, "drift") + cloud(-20, 45, "drift late") + turbine(150, 50, "gusty") + turbine(190, 42, "gusty") + panel(105)],
    C09: ["Limits on how much coal and gas plants run, and the coal price.",
      ground + coal(70, "limited") + gas(140) + `<path class="gauge" d="M180,80 A22,22 0 0,1 224,80"/><line class="needle" x1="202" y1="80" x2="202" y2="62"/>`],
    C10: ["Splitting the grid into regions.",
      [[40, 30], [70, 55], [110, 40], [150, 70], [190, 50], [210, 85], [95, 85]].map(([x, y], i) =>
        `<circle class="node pop d${i + 1}" cx="${x}" cy="${y}" r="6"/>`).join("") +
      `<path class="link flow" d="M40,30 L70,55 L110,40 L150,70 L190,50 M150,70 L210,85 M70,55 L95,85 L150,70"/>`],
    C11: ["Power lines that link wind and solar farms to towns.",
      ground + turbine(20, 40) + pylon(75) + pylon(135) + pylon(185) +
      `<path class="wire" d="M75,68 Q105,78 135,68 Q160,76 185,68 Q205,74 222,80"/><path class="wire pulse" d="M28,70 Q50,74 75,68 Q105,78 135,68 Q160,76 185,68 Q205,74 222,80"/>` + house(222, "small")],
    C12: ["How fast the cost of new wind, solar and batteries falls.",
      ground + turbine(50) + panel(105) + battery(150, 60, 26, 40) +
      at(200, 50, `<path class="tag" d="M-12,-10 L8,-10 L16,0 L8,10 L-12,10Z"/><circle class="tag-hole" cx="9" cy="0" r="2"/><text class="scene-text" x="-2" y="4" text-anchor="middle">$</text>`, "shrink")],
    C13: ["The price of gas and how much can be burned.",
      ground + gas(170, "flicker") + `<path class="pipe" d="M10,88 L120,88 L120,94 L155,94"/><path class="pipe-flow" d="M10,88 L120,88 L120,94 L155,94"/>` + label(60, 76, "gas")],
    C14: ["How much electricity homes, businesses and cars use.",
      ground + house(40, "", 1) + house(80, "", 2) + house(120, "", 3) + house(160, "", 4) + car(205) +
      `<path class="plug" d="M190,92 Q180,82 168,90"/>`],
    C15: ["Rooftop solar panels and home batteries.",
      ground + sun(40, 28) + house(110, "big") + panel(110, "roof-pv", 70) + battery(150, 74, 16, 26, "charge") + car(200)],
    C16: ["The cost of big batteries and pumped hydro.",
      ground + battery(40, 48, 36, 52, "charge") +
      `<path class="hill" d="M100,100 L150,40 L232,40 L232,100Z"/><rect class="pool high" x="165" y="34" width="55" height="6"/>` +
      `<path class="water flow" d="M165,40 L120,94"/><rect class="pool low" x="100" y="94" width="40" height="6"/>`],
    C17: ["Backup power for still, dark nights.",
      `<rect class="night" x="0" y="0" width="240" height="110"/>` + ground + moon(40, 26) + turbine(80, 44, "still") +
      at(150, G, `<rect class="plant h2" x="-16" y="-20" width="30" height="20"/><text class="scene-text" x="-1" y="-6" text-anchor="middle">H₂</text>`, "kick") +
      house(200, "", 1)],
    C18: ["How much spare power the grid keeps for emergencies.",
      ground + house(40, "", 1) + house(80, "", 2) + house(120, "", 3) + battery(170, 50, 28, 44, "reserve") + label(184, 42, "spare")],
    C19: ["How fast new wind and solar farms can be built.",
      ground + [30, 70, 110, 150, 190].map((x, i) => turbine(x, 40 + (i % 2) * 8, `pop d${i + 1}`)).join("") +
      [50, 90, 130, 170, 210].map((x, i) => panel(x, `pop d${i + 2}`)).join("")],
    C20: ["A fixed share of coal and gas, or letting the model find the cheapest mix.",
      ground + `<rect class="mixbar fossil" x="20" y="40" width="200" height="22" rx="4"/><rect class="mixbar renew slide" x="20" y="40" width="140" height="22" rx="4"/>` +
      at(120, 82, `<rect class="lock-body" x="-8" y="0" width="16" height="12" rx="2"/><path class="lock-loop" d="M-5,0 L-5,-5 A5,5 0 0,1 5,-5 L5,0"/>`, "unlock") +
      label(60, 32, "wind, sun, water") + label(195, 32, "coal, gas")],
  };
})();

// Build a scene into a container; tap to replay.
function drawScene(id, box) {
  const s = SCENES[id];
  if (!s || !box || box.firstChild) return;
  const node = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  node.setAttribute("viewBox", "0 0 240 110");
  node.setAttribute("role", "img");
  node.setAttribute("aria-label", s[0]);
  node.setAttribute("class", `scene scene-${id} play`);
  node.innerHTML = `<title>${s[0]} Tap to play again.</title>` + s[1];
  node.addEventListener("click", () => {
    node.classList.remove("play");
    void node.getBoundingClientRect();
    node.classList.add("play");
  });
  box.append(node);
  const cap = document.createElement("p");
  cap.className = "scene-cap";
  cap.textContent = s[0];
  box.append(cap);
}
