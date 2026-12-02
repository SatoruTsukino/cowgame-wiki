// Site search (dropdown of matching sections) and the crate odds calculator.
(function () {
  "use strict";
  const $ = (id) => document.getElementById(id);
  const esc = (t) => String(t).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);

  // ---------- search ----------
  let index = null;
  function buildIndex() {
    index = [];
    for (const page of document.querySelectorAll(".page")) {
      const pageName = page.getAttribute("aria-label");
      let head = null, headText = pageName;
      for (const el of page.querySelectorAll("h2, h3, p, li, tr, figcaption, article.skin")) {
        if (el.matches("h2, h3")) { head = el; headText = el.textContent.trim(); }
        const text = el.matches("article.skin") ? el.querySelector("h4").textContent + " — " + (el.querySelector(".src") || {}).textContent : el.textContent;
        const t = text.replace(/\s+/g, " ").trim();
        if (t) index.push({ page: page.dataset.page, pageName, head, headText, el, text: t, lower: t.toLowerCase() });
      }
    }
  }
  function search(q) {
    if (!index) buildIndex();
    const words = q.toLowerCase().split(/\s+/).filter(Boolean);
    const groups = new Map();
    for (const e of index) {
      if (!words.every((w) => e.lower.includes(w))) continue;
      const key = e.page + "|" + e.headText;
      const g = groups.get(key) || { e, hits: 0, inHead: e.headText.toLowerCase().includes(words[0]) };
      g.hits++;
      groups.set(key, g);
    }
    return [...groups.values()].sort((a, b) => (b.inHead - a.inHead) || (b.hits - a.hits)).slice(0, 12);
  }
  function snippet(text, q) {
    const w = q.toLowerCase().split(/\s+/).filter(Boolean)[0] || "";
    const i = text.toLowerCase().indexOf(w);
    const start = Math.max(0, i - 50);
    let s = (start ? "…" : "") + text.slice(start, start + 140) + (text.length > start + 140 ? "…" : "");
    s = esc(s);
    for (const word of q.split(/\s+/).filter(Boolean)) s = s.replace(new RegExp("(" + word.replace(/[.*+?^${}()|[\]\\]/g, "\\$&") + ")", "ig"), "<mark>$1</mark>");
    return s;
  }
  let results = [], active = -1;
  function render(q) {
    const box = $("q-results");
    results = q.trim().length >= 2 ? search(q.trim()) : [];
    active = -1;
    if (!q.trim()) { box.hidden = true; return; }
    box.innerHTML = results.length
      ? results.map((g, i) => `<button type="button" role="option" id="q-opt-${i}" data-i="${i}"><span class="q-where">${esc(g.e.pageName)} › ${esc(g.e.headText)}</span><span class="q-snip">${snippet(g.e.text, q.trim())}</span></button>`).join("")
      : `<p class="q-none">No matches for “${esc(q.trim())}”.</p>`;
    box.hidden = false;
  }
  function go(i) {
    const g = results[i]; if (!g) return;
    $("q-results").hidden = true;
    const target = g.e.el;
    if (target.closest("article.skin") && target.hidden) target.hidden = false;
    if (location.hash !== "#" + g.e.page) location.hash = g.e.page;
    setTimeout(() => {
      const el = target.closest("tr, li, p, article, h2, h3, figcaption") || target;
      el.scrollIntoView({ block: "center" });
      el.classList.remove("q-flash"); void el.offsetWidth; el.classList.add("q-flash");
    }, 60);
  }
  const input = $("q");
  input.addEventListener("input", () => render(input.value));
  input.addEventListener("keydown", (e) => {
    const opts = [...$("q-results").querySelectorAll("button")];
    if (e.key === "ArrowDown" || e.key === "ArrowUp") {
      e.preventDefault();
      if (!opts.length) return;
      active = (active + (e.key === "ArrowDown" ? 1 : -1) + opts.length) % opts.length;
      opts.forEach((o, i) => o.setAttribute("aria-selected", String(i === active)));
      input.setAttribute("aria-activedescendant", "q-opt-" + active);
      opts[active].scrollIntoView({ block: "nearest" });
    } else if (e.key === "Enter") { e.preventDefault(); go(active >= 0 ? active : 0); }
    else if (e.key === "Escape") { $("q-results").hidden = true; }
  });
  $("q-results").addEventListener("click", (e) => { const b = e.target.closest("button[data-i]"); if (b) go(+b.dataset.i); });
  document.addEventListener("click", (e) => { if (!e.target.closest(".search")) $("q-results").hidden = true; });
  input.addEventListener("focus", () => { if (input.value.trim()) render(input.value); });

  // ---------- crate odds calculator ----------
  const data = JSON.parse($("caravan-data").textContent);
  const items = data.map((s) => ({ Id: s.id, Rarity: s.rarity, Weight: s.chance }));
  const ORDER = { Mythic: 0, "Super Rare": 1, Rare: 2 };
  $("pc-list").innerHTML = data
    .map((s, i) => `<label><input type="checkbox" data-i="${i}" id="pc-own-${i}"> ${esc(s.name)} <small>${esc(s.rarity)}</small></label>`)
    .join("");
  const boxes = [...$("pc-list").querySelectorAll("input")];
  function pct(p) { return p >= 0.1 ? (p * 100).toFixed(1) + "%" : p >= 0.001 ? (p * 100).toFixed(2) + "%" : (p * 100).toFixed(3) + "%"; }
  function update() {
    const owned = new Set(boxes.filter((b) => b.checked).map((b) => data[+b.dataset.i].id));
    const luck = Math.min(100, Math.max(0, Math.floor(+$("pc-luck").value || 0)));
    const odds = window.CratePity.crateOdds(items, {
      owned, luck, event: +$("pc-event").value, trailLevel: +$("pc-trail").value, weekend: $("pc-weekend").checked,
      superRare: 6, rare: 1, copies: Object.fromEntries([...owned].map((id) => [id, 1])),
    });
    let fresh = 0;
    const rows = data.map((s, i) => ({ s, p: odds[i], own: owned.has(s.id) }));
    rows.forEach((r) => { if (!r.own) fresh += r.p; });
    rows.sort((a, b) => a.own - b.own || ORDER[a.s.rarity] - ORDER[b.s.rarity] || b.p - a.p);
    $("pc-table").tBodies[0].innerHTML = rows.map((r) => `<tr${r.own ? ' class="pc-have"' : ""}><td>${esc(r.s.name)}${r.own ? " <small>(owned)</small>" : ""}</td><td>${esc(r.s.rarity)}</td><td class="n">${pct(r.p)}</td><td class="n">${r.p > 0 ? Math.round(1 / r.p).toLocaleString("en-US") : "—"}</td></tr>`).join("");
    const myth = rows.find((r) => r.s.rarity === "Mythic");
    $("pc-new").textContent = owned.size === data.length ? "—" : pct(fresh);
    $("pc-myth").textContent = myth ? pct(myth.p) + (myth.own ? " (owned)" : "") : "—";
    $("pc-exp").textContent = fresh > 0 ? (1 / fresh).toFixed(1) : "—";
  }
  boxes.forEach((b) => b.addEventListener("change", update));
  ["pc-luck", "pc-event", "pc-trail", "pc-weekend"].forEach((id) => $(id).addEventListener("input", update));
  $("pc-all").addEventListener("click", () => { boxes.forEach((b) => (b.checked = data[+b.dataset.i].rarity !== "Mythic")); update(); });
  $("pc-none").addEventListener("click", () => { boxes.forEach((b) => (b.checked = false)); update(); });
  update();
})();

// ---------- world map: quest layers + area/place legend ----------
(function () {
  "use strict";
  const el = document.getElementById("world-map");
  const src = document.getElementById("map-data");
  if (!el || !src) return;
  const M = JSON.parse(src.textContent);
  // whole live map underneath (M.base), sharper pasture tiles on top (M.box); zoom/pan limits use the whole map
  const [X0, Z0, W, H] = M.base ? M.base.box : M.box;
  const esc = (t) => String(t).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
  const NS = "http://www.w3.org/2000/svg";
  const tag = (name, attrs, parent) => { const n = document.createElementNS(NS, name); for (const k in attrs) n.setAttribute(k, attrs[k]); if (parent) parent.appendChild(n); return n; };

  const controls = el.querySelector(".wm-controls");
  const V = M.view || [X0, Z0, W, H];
  const svg = tag("svg", { viewBox: V.join(" "), role: "img", "aria-label": "Map of the island from the in-game Barn Book atlas" });
  el.querySelector(".wm-stage").appendChild(svg);
  if (M.base) tag("image", { href: M.base.img, x: X0, y: Z0, width: W, height: H, preserveAspectRatio: "none" }, svg);
  tag("image", { href: M.img, x: M.box[0], y: M.box[1], width: M.box[2], height: M.box[3], preserveAspectRatio: "none" }, svg);
  const info = el.querySelector(".wm-info");

  const gAreas = tag("g", { class: "wm-areas" }, svg);
  for (const a of M.areas) for (const poly of a.polys || []) {
    tag("polygon", { points: poly.map((p) => p.join(",")).join(" "), class: "wm-zone" }, gAreas);
  }
  for (const a of M.areas) {
    const g = tag("g", {}, gAreas);
    const w = a.name.length * 21 + 44;
    tag("rect", { x: a.x - w / 2, y: a.z - 30, width: w, height: 54, rx: 12, class: "wm-area-bg" }, g);
    tag("text", { x: a.x, y: a.z + 10, "text-anchor": "middle", class: "wm-area-text" }, g).textContent = a.name;
  }
  const gPlaces = tag("g", { class: "wm-places" }, svg);
  for (const p of M.places) {
    const g = tag("g", {}, gPlaces);
    tag("circle", { cx: p.x, cy: p.z, r: 9, class: "wm-place-dot" }, g);
    tag("text", { x: p.x + 16, y: p.z + 7, class: "wm-place-text" }, g).textContent = p.name;
  }
  const layerGroups = {};
  for (const L of M.layers) {
    const g = tag("g", { class: "wm-layer" }, svg);
    layerGroups[L.id] = g;
    for (const pin of L.pins) {
      const b = tag("g", { class: "wm-pin", tabindex: "0", role: "button", "aria-label": pin.label }, g);
      tag("circle", { cx: pin.x, cy: pin.z, r: 22, fill: pin.color, class: "wm-pin-dot" }, b);
      tag("text", { x: pin.x, y: pin.z + 9, "text-anchor": "middle", class: "wm-pin-num", fill: pin.color === "#ffd21f" || pin.color === "#e0a21b" ? "#222" : "#fff" }, b).textContent = pin.n;
      const show = () => { info.innerHTML = `<b>${esc(pin.label)}</b><span>${esc(pin.detail || "")}</span>`; };
      b.addEventListener("click", show);
      b.addEventListener("keydown", (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); show(); } });
      b.addEventListener("mouseenter", show);
    }
  }

  // toggles: one per quest layer (new quests just add a layer to map-data), plus the legend layers
  const legend = el.querySelector(".wm-legend");
  function renderLegend() {
    const parts = [];
    if (!gAreas.hasAttribute("hidden")) parts.push(`<div><h4>Areas</h4><ul>${M.areas.map((a) => `<li><b>${esc(a.name)}</b> — ${esc(a.how)}</li>`).join("")}</ul></div>`);
    if (!gPlaces.hasAttribute("hidden")) parts.push(`<div><h4>Places</h4><ul>${M.places.map((p) => `<li>${esc(p.name)}</li>`).join("")}</ul></div>`);
    legend.innerHTML = parts.join("");
    legend.hidden = !parts.length;
  }
  function toggle(id, label, on, apply) {
    const lab = document.createElement("label");
    lab.innerHTML = `<input type="checkbox" id="wm-${id}"${on ? " checked" : ""}> ${esc(label)}`;
    const box = lab.querySelector("input");
    const run = () => { apply(box.checked); renderLegend(); };
    box.addEventListener("change", run);
    controls.appendChild(lab);
    apply(on);
  }
  const vis = (g) => (on) => (on ? g.removeAttribute("hidden") : g.setAttribute("hidden", ""));
  const qWrap = document.createElement("span"); qWrap.className = "wm-group"; qWrap.textContent = "Quests:"; controls.appendChild(qWrap);
  for (const L of M.layers) toggle(L.id, L.name, L.on, vis(layerGroups[L.id]));
  const lWrap = document.createElement("span"); lWrap.className = "wm-group"; lWrap.textContent = "Legend:"; controls.appendChild(lWrap);
  toggle("areas", "Area names", true, vis(gAreas));
  toggle("places", "Places", false, vis(gPlaces));
  renderLegend();

  // zoom & pan: wheel / pinch / drag, plus buttons
  const stage = el.querySelector(".wm-stage");
  const ASPECT = V[2] / V[3];
  let vb = { x: V[0], y: V[1], w: V[2], h: V[3] };
  const apply = () => svg.setAttribute("viewBox", `${vb.x} ${vb.y} ${vb.w} ${vb.h}`);
  const clampVb = () => {
    vb.w = Math.min(W, Math.max(V[2] / 6, vb.w)); vb.h = vb.w / ASPECT;
    vb.x = vb.w <= W ? Math.min(X0 + W - vb.w, Math.max(X0, vb.x)) : X0 + (W - vb.w) / 2;
    vb.y = vb.h <= H ? Math.min(Z0 + H - vb.h, Math.max(Z0, vb.y)) : Z0 + (H - vb.h) / 2;
  };
  function zoomAt(f, cx, cy) {
    const r = svg.getBoundingClientRect();
    const px = cx == null ? 0.5 : (cx - r.left) / r.width, py = cy == null ? 0.5 : (cy - r.top) / r.height;
    const wx = vb.x + px * vb.w, wy = vb.y + py * vb.h;
    vb.w /= f; vb.h /= f; vb.x = wx - px * vb.w; vb.y = wy - py * vb.h; clampVb(); apply();
  }
  stage.addEventListener("wheel", (e) => { if (!e.ctrlKey && !e.metaKey) return; e.preventDefault(); zoomAt(e.deltaY < 0 ? 1.25 : 0.8, e.clientX, e.clientY); }, { passive: false });
  const pts = new Map(); let last = null, pinch = null;
  stage.addEventListener("pointerdown", (e) => { if (e.target.closest(".wm-pin, .wm-zoom")) return; pts.set(e.pointerId, e); stage.setPointerCapture(e.pointerId); last = e; });
  stage.addEventListener("pointermove", (e) => {
    if (!pts.has(e.pointerId)) return;
    pts.set(e.pointerId, e);
    const r = svg.getBoundingClientRect();
    if (pts.size === 2) {
      const [a, b] = [...pts.values()]; const d = Math.hypot(a.clientX - b.clientX, a.clientY - b.clientY);
      if (pinch) zoomAt(d / pinch, (a.clientX + b.clientX) / 2, (a.clientY + b.clientY) / 2);
      pinch = d; return;
    }
    if (last) { vb.x -= ((e.clientX - last.clientX) / r.width) * vb.w; vb.y -= ((e.clientY - last.clientY) / r.height) * vb.h; clampVb(); apply(); }
    last = e;
  });
  const end = (e) => { pts.delete(e.pointerId); pinch = null; last = pts.size ? [...pts.values()][0] : null; };
  stage.addEventListener("pointerup", end); stage.addEventListener("pointercancel", end);
  const zb = document.createElement("div"); zb.className = "wm-zoom";
  zb.innerHTML = '<button type="button" data-z="in" aria-label="Zoom in">+</button><button type="button" data-z="out" aria-label="Zoom out">−</button><button type="button" data-z="reset">Reset</button>';
  zb.addEventListener("click", (e) => { const z = e.target.dataset.z; if (z === "in") zoomAt(1.5); else if (z === "out") zoomAt(1 / 1.5); else if (z === "reset") { vb = { x: V[0], y: V[1], w: V[2], h: V[3] }; apply(); } });
  stage.appendChild(zb);
})();

// links that open a page and then scroll to a section on it
document.addEventListener("click", (e) => {
  const a = e.target.closest && e.target.closest("a[data-jump]");
  if (!a) return;
  const id = a.dataset.jump;
  setTimeout(() => { const t = document.getElementById(id); if (t) t.scrollIntoView({ block: "start" }); }, 60);
});
