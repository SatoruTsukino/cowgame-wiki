import re, json
D = './'
body = open(D + 'wiki-body.html').read()
head = open(D + 'shell_head.html').read()
main = body[body.index('<main>') + 6: body.index('<footer>')]
script = body[body.index('<script>'): body.index('</script>') + 9]
footer = body[body.index('<footer>'): body.index('</footer>') + 9]
lede = main[: main.index('<h2 ')]
secs = {}
for m in re.finditer(r'<h2 id="([\w-]+)">.*?(?=<h2 id=|\Z)', main, re.S):
    secs[m.group(1)] = m.group(0)

PAGES = [
    ('home', 'Home', 'Start here', ['basics', 'first-hour', 'glossary']),
    ('grazing', 'Grazing', 'Calories, upgrades, pastures and forage', ['grazing', 'upgrades', 'zones', 'forage']),
    ('progress', 'Progression', 'Rebirths, auras, mastery and multipliers', ['unlocks', 'rebirth', 'auras', 'mastery', 'boosts']),
    ('danger', 'Farmers & raids', 'Staying uncaught, and the Field Raids', ['farmers', 'raids']),
    ('animals', 'Animals & herds', 'Herds, cats and dogs, personalities, bunnies', ['herds', 'companions', 'personality', 'bunnies']),
    ('skins', 'Skins', 'Every coat, where it comes from, and crate odds', ['skins', 'accessories', 'crates']),
    ('badges', 'Badges, titles & emotes', 'Badges, titles and emotes, and how to earn them', ['badges']),
    ('activities', 'Activities', 'Caravan, Caverns, fishing and rafting', ['caravan', 'caverns', 'fishing', 'rafting']),
    ('quests', 'Quests & events', 'Quests, daily rewards, auctions and events', ['worldmap', 'quests', 'dailies', 'auction', 'events', 'world']),
]

secs['skins'] = '''<h2 id="skins">Skins</h2>
<p>Every coat you can get in the live game right now (163 as of 1 December 2026), with what it takes to get one. Each picture is a 3D model rebuilt from the coat's real parts, meshes and textures, captured from a live server. Click any coat to turn it around.</p>
<p class="note">Event, legacy and gift-only coats that can't be earned right now aren't listed. They'll be added when they come back.</p>
<div class="customizer" id="cow-customizer">
  <div class="cz-stage"><canvas id="cz-canvas" aria-label="Custom cow 3D preview"></canvas><p class="v-status" id="cz-status">Loading 3D preview…</p></div>
  <div class="cz-controls">
    <label>Coat / outfit <select id="cz-coat"></select></label>
    <label id="cz-mod-wrap" hidden>Coat mod <select id="cz-mod"><option value="">None</option></select></label>
    <label>Hat <select id="cz-Headwear"><option value="">None</option></select></label>
    <label>Horns <select id="cz-Horns"><option value="">Default</option></select></label>
    <label>Hooves <select id="cz-Hooves"><option value="">Default</option></select></label>
    <label>Bell <select id="cz-Bell"><option value="">None</option></select></label>
    <label>Coat detail <select id="cz-CoatDetail"><option value="">None</option></select></label>
    <div class="cz-btns"><button type="button" id="cz-rand">Randomize</button><button type="button" id="cz-reset">Reset</button></div>
  </div>
</div>
<div class="filters" role="search">
  <label for="sk-q">Search <input id="sk-q" type="search" placeholder="Name or source"></label>
  <label for="sk-src">Source <select id="sk-src"><option value="">All</option></select></label>
  <label for="sk-r">Rarity <select id="sk-r"><option value="">All</option></select></label>
  <span class="count" id="sk-count" aria-live="polite"></span>
</div>
<div class="skins" id="sk-grid"></div>
'''
secs['accessories'] = '''<h2 id="accessories">Accessories</h2>
<p>Hats, horns, hooves, bells, coat details and trails you can get right now. Hover a card to see it on a Classic cow; click for details.</p>
<div class="filters" role="search">
  <label for="ac-q">Search <input id="ac-q" type="search" placeholder="Name or source"></label>
  <label for="ac-slot">Type <select id="ac-slot"><option value="">All</option></select></label>
  <span class="count" id="ac-count" aria-live="polite"></span>
</div>
<div class="skins" id="ac-grid"></div>
'''
secs['badges'] = '''<h2 id="badges">Badges, titles &amp; emotes</h2>
<p>Badges, titles and emotes you can earn in the live game right now, and how to get each one. Click any card for details.</p>
<div class="filters" role="search">
  <label for="bt-q">Search <input id="bt-q" type="search" placeholder="Name or source"></label>
  <label for="bt-slot">Type <select id="bt-slot"><option value="">All</option></select></label>
  <span class="count" id="bt-count" aria-live="polite"></span>
</div>
<div class="skins" id="bt-grid"></div>
'''

cards = ''.join(
    f'<a class="pagecard" href="#{pid}"><b>{t}</b><span>{d}</span></a>' for pid, t, d, _ in PAGES[1:])
pages_html = ''
for pid, title, desc, ids in PAGES:
    inner = ''.join(secs[i] for i in ids)
    if pid == 'home':
        inner = lede + inner + '<h2 id="pages">Pages</h2><div class="cards">' + cards + '</div>'
    pages_html += f'<section class="page" id="page-{pid}" data-page="{pid}" aria-label="{title}"' + ('' if pid == 'home' else ' hidden') + f'>\n{inner}\n</section>\n'

used = {i for p in PAGES for i in p[3]}
missing = set(secs) - used
assert not missing, missing

nav = '<nav class="toc" aria-label="Guide">\n<a class="brand" href="#home">Cow Game <span>Field Guide</span></a>\n<div class="search" role="search"><label for="q" class="label">Search</label><input id="q" type="search" placeholder="Try “pity” or “Doubloon”" autocomplete="off" role="combobox" aria-expanded="false" aria-controls="q-results"><div id="q-results" role="listbox" hidden></div></div>\n<ol>' + ''.join(
    f'<li><a class="pg" href="#{pid}">{t}</a></li>' for pid, t, _, _ in PAGES) + '''</ol>
<div><p class="label">On this page</p><div class="onpage" id="onpage"></div></div>
<div><p class="label">Colour scheme</p><div class="schemes" id="schemes"></div></div>
</nav>'''

skins = open(D + 'skins.json').read().replace('</', '<\\/')
L = json.load(open(D + 'live.json'))['Modules']
names = {k: v.get('DisplayName') for k, v in L['CosmeticConfig']['Definitions'].items()}
caravan = '<script id="caravan-data" type="application/json">' + json.dumps([{'id': c['Id'], 'name': names.get(c['Id']) or c['Id'], 'rarity': c['Rarity'], 'chance': c['Chance']} for c in L['CaravanConfig']['Skins']]) + '</script>'
acc = open(D + 'acc.json').read().replace('</', '<\\/')
app = '''<script id="skin-data" type="application/json">''' + skins + '''</script>
<script id="acc-data" type="application/json">''' + acc + '''</script>
<script>
(function () {
  const $ = (id) => document.getElementById(id);
  const store = { get(k) { try { return localStorage.getItem(k); } catch (e) { return null; } }, set(k, v) { try { localStorage.setItem(k, v); } catch (e) {} } };

  // ---- colour schemes ----
  const SCHEMES = [["auto", "Pasture (follows light/dark)", "#a8372b", "#f2f5ec"], ["hayloft", "Hayloft", "#b4521c", "#f7efdf"], ["fjord", "Fjord", "#1f6f9a", "#eef3f7"],
    ["clover", "Clover night", "#6fd58f", "#0f1a14"], ["moonlit", "Moonlit", "#9fb2ff", "#10121f"], ["pumpkin", "Pumpkin", "#f08a2c", "#17110d"]];
  function applyScheme(id) {
    if (id === "auto") document.documentElement.removeAttribute("data-scheme"); else document.documentElement.setAttribute("data-scheme", id);
    document.querySelectorAll("#schemes button").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.s === id)));
    store.set("cg-scheme", id);
  }
  SCHEMES.forEach(([id, name, a, b]) => {
    const btn = document.createElement("button");
    btn.type = "button"; btn.dataset.s = id; btn.title = name; btn.setAttribute("aria-label", name);
    btn.style.background = `linear-gradient(135deg, ${b} 50%, ${a} 50%)`;
    btn.addEventListener("click", () => applyScheme(id));
    $("schemes").appendChild(btn);
  });
  applyScheme(SCHEMES.some((s) => s[0] === store.get("cg-scheme")) ? store.get("cg-scheme") : "auto");

  // ---- pages ----
  const pages = [...document.querySelectorAll(".page")];
  function show() {
    const want = location.hash.slice(1);
    const page = pages.find((p) => p.dataset.page === want) || pages[0];
    pages.forEach((p) => (p.hidden = p !== page));
    document.querySelectorAll("a.pg").forEach((a) => { if (a.getAttribute("href") === "#" + page.dataset.page) a.setAttribute("aria-current", "page"); else a.removeAttribute("aria-current"); });
    const on = $("onpage"); on.textContent = "";
    page.querySelectorAll("h2").forEach((h) => {
      const b = document.createElement("button"); b.type = "button"; b.textContent = h.textContent;
      b.addEventListener("click", () => h.scrollIntoView()); on.appendChild(b);
    });
    window.scrollTo(0, 0);
  }
  window.addEventListener("hashchange", show);
  show();

  // ---- skins gallery ----
  const skins = JSON.parse($("skin-data").textContent);
  const RC = { "Common": "var(--r-common)", "Uncommon": "var(--r-uncommon)", "Rare": "var(--r-rare)", "Super Rare": "var(--r-superrare)", "Mythic": "var(--r-mythic)", "Unique": "var(--r-unique)" };
  const RORDER = ["Mythic", "Super Rare", "Rare", "Uncommon", "Common", "Unique", "—"];
  const group = (s) => /Halloween/.test(s) ? "Halloween" : /Auction/.test(s) ? "Auctions" : /Field Raid|North River|Beastmaster/.test(s) ? "Field Raids" : /Fjord/.test(s) ? "Fjord Outfitters" : /Caravan/.test(s) ? "Caravan crate" : /Mastery/.test(s) ? "Mastery"
    : /calories|Closet/.test(s) ? "Shop" : /Fishing|crab/i.test(s) ? "Fishing" : /Daily/.test(s) ? "Daily rewards" : /Developer/.test(s) ? "Developer awards" : "Other";
  const esc = (t) => String(t ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
  const lum = (h) => { const n = parseInt(h.slice(1), 16); return (0.3 * (n >> 16) + 0.59 * ((n >> 8) & 255) + 0.11 * (n & 255)) / 255; };
  const far = (a, b) => { const x = parseInt(a.slice(1), 16), y = parseInt(b.slice(1), 16); return Math.abs((x >> 16) - (y >> 16)) + Math.abs(((x >> 8) & 255) - ((y >> 8) & 255)) + Math.abs((x & 255) - (y & 255)) > 60; };

  function cow(v) {
    if (!v) return '<svg viewBox="0 0 120 80" role="img" aria-label="No preview"><text x="60" y="44" text-anchor="middle" font-size="9" fill="currentColor" opacity=".55">no preview</text></svg>';
    const p = v.parts || {}, acc = v.accents || [], base = v.base;
    const others = acc.filter((c) => c !== base && far(c, base));
    const dark = p.Dark || others[0] || base;
    const legs = p.Legs || base, hoof = p.Hooves || (lum(legs) > 0.5 ? "#3a302a" : "#1c1816");
    const ears = p.Ears || dark, muzzle = p.Muzzle || "#e4ada4", tail = p.Tail || legs, tip = p.TailTip || dark;
    const band = others[1], dot = others[2];
    const line = lum(base) > 0.75 ? "#00000033" : "#00000055";
    return `<svg viewBox="0 0 120 80" role="img" aria-label="Coat colours">
      <path d="M17 34 C9 40 9 50 12 56" stroke="${tail}" stroke-width="2.4" fill="none" stroke-linecap="round"/><circle cx="12" cy="57" r="3" fill="${tip}"/>
      ${[24, 34, 66, 76].map((x) => `<rect x="${x}" y="50" width="7" height="18" rx="2" fill="${legs}" stroke="${line}" stroke-width=".6"/><rect x="${x}" y="65" width="7" height="5" rx="1.2" fill="${hoof}"/>`).join("")}
      <rect x="16" y="24" width="72" height="32" rx="15" fill="${base}" stroke="${line}" stroke-width=".8"/>
      <path d="M30 26 q10 -2 14 8 q-2 10 -14 7 q-8 -6 0 -15z" fill="${dark}" opacity=".95"/>
      <path d="M58 40 q9 -6 16 2 q2 9 -9 11 q-10 -2 -7 -13z" fill="${dark}" opacity=".95"/>
      ${band ? `<rect x="50" y="24.5" width="6" height="31" fill="${band}" opacity=".9"/>` : ""}
      ${dot ? `<circle cx="44" cy="47" r="2.6" fill="${dot}"/><circle cx="70" cy="30" r="2" fill="${dot}"/>` : ""}
      <path d="M88 16 q-2 -6 2 -8" stroke="#efe6d2" stroke-width="2.4" fill="none" stroke-linecap="round"/><path d="M104 16 q2 -6 -2 -8" stroke="#efe6d2" stroke-width="2.4" fill="none" stroke-linecap="round"/>
      <ellipse cx="83" cy="22" rx="6" ry="3.2" fill="${ears}" transform="rotate(-20 83 22)"/><ellipse cx="109" cy="22" rx="6" ry="3.2" fill="${ears}" transform="rotate(20 109 22)"/>
      <rect x="85" y="14" width="22" height="28" rx="9" fill="${base}" stroke="${line}" stroke-width=".8"/>
      <rect x="86" y="32" width="20" height="12" rx="6" fill="${muzzle}"/><circle cx="92" cy="38" r="1.3" fill="#00000066"/><circle cx="100" cy="38" r="1.3" fill="#00000066"/>
      <circle cx="91" cy="24" r="1.8" fill="#1a1414"/><circle cx="101" cy="24" r="1.8" fill="#1a1414"/>
    </svg>`;
  }

  const sources = [...new Set(skins.map((s) => group(s.source)))].sort();
  sources.forEach((s) => $("sk-src").add(new Option(s, s)));
  RORDER.filter((r) => skins.some((s) => s.rarity === r)).forEach((r) => $("sk-r").add(new Option(r === "—" ? "No rarity" : r, r)));
  skins.sort((a, b) => RORDER.indexOf(a.rarity) - RORDER.indexOf(b.rarity) || a.name.localeCompare(b.name));
  const cardsHtml = skins.map((s) => {
    const odds = s.chance ? ` · 1 in ${Math.round(1 / s.chance).toLocaleString("en-US")}` : "";
    const chip = s.rarity !== "—" ? `<span class="chip" style="background:${RC[s.rarity] || "var(--muted)"}">${esc(s.rarity)}</span>` : "";
    return `<article class="skin" data-g="${esc(group(s.source))}" data-r="${esc(s.rarity)}" data-q="${esc((s.name + " " + s.source).toLowerCase())}">
      <button type="button" class="thumb" style="--tint:${s.v ? s.v.base : "var(--panel)"}" data-kind="coat" data-id="${esc(s.id)}" data-coat="${esc(s.id)}" data-name="${esc(s.name)}" data-meta="${esc((s.rarity !== "—" ? s.rarity + " · " : "") + s.source)}" aria-label="View ${esc(s.name)} in 3D">${cow(s.v)}</button><h4>${esc(s.name)}</h4>
      <div><div class="meta">${chip}<span class="src">${esc(s.source)}${odds}</span></div>${s.tag ? `<p>${esc(s.tag)}</p>` : ""}</div></article>`;
  });
  $("sk-grid").innerHTML = cardsHtml.join("");
  const all = [...$("sk-grid").children];
  const thumbs = () => document.querySelectorAll("#sk-grid .thumb, #ac-grid .thumb, #bt-grid .thumb");
  const A = JSON.parse($("acc-data").textContent);
  const coatById = Object.fromEntries(skins.map((s) => [s.id, s]));
  const accById = Object.fromEntries(A.acc.map((a) => [a.id, a]));
  const SLOT_NAMES = { Headwear: "Hats", Horns: "Horns", Hooves: "Hooves", Bell: "Bells", CoatDetail: "Coat details", Pin: "Badges", Title: "Titles", Trail: "Trails", Emote: "Emotes" };
  const BADGE_SLOTS = new Set(["Pin", "Title", "Emote"]);
  const ACC_TINT = "#c9a46a";
  // accessory + badge/title/emote cards
  A.acc.sort((a, b) => Object.keys(SLOT_NAMES).indexOf(a.slot) - Object.keys(SLOT_NAMES).indexOf(b.slot) || RORDER.indexOf(a.rarity) - RORDER.indexOf(b.rarity) || a.name.localeCompare(b.name));
  const accCard = (a) => {
    const chip = a.rarity !== "—" ? `<span class="chip" style="background:${RC[a.rarity] || "var(--muted)"}">${esc(a.rarity)}</span>` : "";
    return `<article class="skin" data-slot="${esc(a.slot)}" data-q="${esc((a.name + " " + a.source).toLowerCase())}">
      <button type="button" class="thumb" style="--tint:${ACC_TINT}" data-kind="acc" data-id="${esc(a.id)}" data-coat="acc:${esc(a.id)}" data-name="${esc(a.name)}" aria-label="${esc(a.name)} details"></button><h4>${esc(a.name)}</h4>
      <div><div class="meta">${chip}<span class="src">${esc(SLOT_NAMES[a.slot] || a.slot)} · ${esc(a.source)}</span></div>${a.tag ? `<p>${esc(a.tag)}</p>` : ""}</div></article>`;
  };
  const accItems = A.acc.filter((a) => !BADGE_SLOTS.has(a.slot));
  const btItems = A.acc.filter((a) => BADGE_SLOTS.has(a.slot));
  $("ac-grid").innerHTML = accItems.map(accCard).join("");
  Object.keys(SLOT_NAMES).filter((k) => !BADGE_SLOTS.has(k) && accItems.some((a) => a.slot === k)).forEach((k) => $("ac-slot").add(new Option(SLOT_NAMES[k], k)));
  const accAll = [...$("ac-grid").children];
  function accFilter() {
    const q = $("ac-q").value.trim().toLowerCase(), sl = $("ac-slot").value; let n = 0;
    accAll.forEach((el) => { const ok = (!q || el.dataset.q.includes(q)) && (!sl || el.dataset.slot === sl); el.hidden = !ok; if (ok) n++; });
    $("ac-count").textContent = `${n} of ${accAll.length} items`;
  }
  ["ac-q", "ac-slot"].forEach((id) => $(id).addEventListener("input", accFilter)); accFilter();
  $("bt-grid").innerHTML = btItems.map(accCard).join("");
  Object.keys(SLOT_NAMES).filter((k) => BADGE_SLOTS.has(k) && btItems.some((a) => a.slot === k)).forEach((k) => $("bt-slot").add(new Option(SLOT_NAMES[k], k)));
  const btAll = [...$("bt-grid").children];
  function btFilter() {
    const q = $("bt-q").value.trim().toLowerCase(), sl = $("bt-slot").value; let n = 0;
    btAll.forEach((el) => { const ok = (!q || el.dataset.q.includes(q)) && (!sl || el.dataset.slot === sl); el.hidden = !ok; if (ok) n++; });
    $("bt-count").textContent = `${n} of ${btAll.length} items`;
  }
  ["bt-q", "bt-slot"].forEach((id) => $(id).addEventListener("input", btFilter)); btFilter();

  // detail panel, laid out like the in-game closet detail
  let ICONS = null;
  function detail(kind, id) {
    const it = kind === "coat" ? coatById[id] : accById[id];
    if (!it) return;
    const tint = kind === "coat" && it.v ? it.v.base : ACC_TINT;
    const body = [];
    if (it.tag) body.push(`<p class="d-tag">“${esc(it.tag)}”</p>`);
    if (it.desc && it.desc !== it.tag) body.push(`<p class="d-desc">${esc(it.desc)}</p>`);
    // coats whose art the client can't export (merged "union" parts): show frames from the in-game preview
    const INGAME = { WindmillAtDusk: "windmill", HatsuneMiCow: "micow" };
    if (kind === "coat" && INGAME[id]) {
      const pics = [1, 2, 3, 4].map((n) => `<img src="ingame/${INGAME[id]}-${n}.jpg" width="420" height="540" alt="${esc(it.name)} in the in-game preview, view ${n}" loading="lazy">`).join("");
      const note = id === "WindmillAtDusk"
        ? "Captured from the game's own preview. The game builds this coat's body art from merged shapes it doesn't let us export, so the art on the 3D model is recreated from in-game footage."
        : "Captured from the game's own preview. Part of this coat is built from merged shapes the game doesn't let us export, so the 3D model is an approximation.";
      body.push(`<h4 class="d-h">In-game look</h4><p class="d-sub">${note}</p><div class="d-shots">${pics}</div>`);
    }
    const mods = kind === "coat" ? Object.entries(A.mods).filter(([, m]) => m.coats.includes(id)) : [];
    if (mods.length) {
      body.push(`<h4 class="d-h">Mods</h4><p class="d-sub">Extras your ${esc(it.name)} grows into as you graze in it.</p>`);
      mods.forEach(([mid, m]) => {
        const blocks = ICONS && (ICONS.i[mid === "Spots" ? "SpotsCoatCard" : ICONS.n[id]] || ICONS.i[ICONS.n[id]]);
        body.push(`<div class="d-mod"><div class="d-ico">${blocks ? iconSvg(blocks, tint, "-4 -4 104 104") : ""}</div><div><b>${esc(m.name)}</b><p>${esc(m.req)}.</p></div><button type="button" class="d-try" aria-pressed="false" data-mod="mod:${esc(mid)}:${esc(id)}">Try on</button></div>`);
      });
    }
    body.push(`<div class="d-how"><b>How to get it</b><p>${esc(it.how || it.source)}</p></div>`);
    $("cv-body").innerHTML = body.join("");
    const meta = (it.rarity && it.rarity !== "—" ? it.rarity + " · " : "") + (kind === "acc" ? (SLOT_NAMES[it.slot] || it.slot) + " · " : "") + it.source;
    const key = kind === "coat" ? id : "acc:" + id;
    const canvasWrap = document.querySelector("#cow-viewer .v-stage");
    const has3d = kind === "coat" || it.model;
    canvasWrap.hidden = !has3d;
    if (has3d && window.CowModels) window.CowModels.open(key, it.name, meta);
    else { document.getElementById("cv-title").textContent = it.name; document.querySelector("#cow-viewer .v-meta").textContent = meta; const d = $("cow-viewer"); if (!d.open) d.showModal(); }
    $("cv-body").querySelectorAll(".d-try").forEach((btn) => btn.addEventListener("click", () => {
      const on = btn.getAttribute("aria-pressed") !== "true";
      $("cv-body").querySelectorAll(".d-try").forEach((o) => { o.setAttribute("aria-pressed", "false"); o.textContent = "Try on"; });
      btn.setAttribute("aria-pressed", String(on)); btn.textContent = on ? "Take off" : "Try on";
      window.CowModels.open(on ? btn.dataset.mod : key, it.name, meta);
    }));
  }
  document.addEventListener("click", (e) => {
    const b = e.target.closest && e.target.closest(".thumb[data-kind]"); if (b) detail(b.dataset.kind, b.dataset.id);
  });
  // closet icons: the game's own pixel art, drawn from blocks captured live (#ff00ff = the coat's colour)
  function iconSvg(blocks, tint, vb) {
    const defs = [], body = [];
    blocks.forEach((b, i) => {
      const [x, y, w, h, col, tr, rot, , , rad, grad] = b;
      if (tr >= 0.99) return;
      let fill = col === "ff00ff" ? tint : "#" + col;
      if (grad) {
        const id = "g" + Math.random().toString(36).slice(2, 8);
        const stops = grad[1].map(([t, c]) => `<stop offset="${t}" stop-color="${c === "ff00ff" ? tint : "#" + c}"/>`).join("");
        defs.push(`<linearGradient id="${id}" gradientTransform="rotate(${grad[0]} .5 .5)">${stops}</linearGradient>`);
        fill = `url(#${id})`;
      }
      const t = rot ? ` transform="rotate(${rot} ${x + w / 2} ${y + h / 2})"` : "";
      body.push(`<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="${Math.min(rad, w / 2, h / 2)}" fill="${fill}"${tr ? ` fill-opacity="${1 - tr}"` : ""}${t}/>`);
    });
    return `<svg class="icon" viewBox="${vb || "-96 -42 288 192"}" role="img" aria-hidden="true" shape-rendering="crispEdges"><defs>${defs.join("")}</defs>${body.join("")}</svg>`;
  }
  let iconsLoaded = false;
  function loadIcons() {
    if (iconsLoaded || ($("page-skins").hidden && $("page-badges").hidden)) return;
    iconsLoaded = true;
    fetch("icons.json").then((r) => r.json()).then((I) => {
      ICONS = I;
      thumbs().forEach((b) => {
        const blocks = I.i[I.n[b.dataset.id]];
        if (!blocks) return;
        const old = b.querySelector("svg"); if (old) old.remove();
        b.insertAdjacentHTML("afterbegin", iconSvg(blocks, b.style.getPropertyValue("--tint") || "#c8b89a"));
      });
    }).catch(() => {});
  }
  window.addEventListener("hashchange", loadIcons); loadIcons();
  // custom cow previewer
  const czSlots = ["Headwear", "Horns", "Hooves", "Bell", "CoatDetail"];
  [...skins].sort((a, b) => a.name.localeCompare(b.name)).forEach((s) => $("cz-coat").add(new Option(s.name, s.id)));
  if (coatById.ClassicCoat) $("cz-coat").value = "ClassicCoat";
  czSlots.forEach((sl) => A.acc.filter((a) => a.slot === sl && a.model).sort((a, b) => a.name.localeCompare(b.name)).forEach((a) => $("cz-" + sl).add(new Option(a.name, a.id))));
  let czPrev = null, czBooted = false;
  function czCfg() {
    const o = { coat: $("cz-coat").value, mod: $("cz-mod").value };
    czSlots.forEach((sl) => { o[sl] = $("cz-" + sl).value; });
    return o;
  }
  function czSyncMods() {
    const cid = $("cz-coat").value, mSel = $("cz-mod");
    mSel.length = 1;
    const ms = Object.entries(A.mods).filter(([, m]) => m.coats.includes(cid));
    ms.forEach(([mid, m]) => mSel.add(new Option(m.name, mid)));
    $("cz-mod-wrap").hidden = !ms.length;
    if (!ms.length) mSel.value = "";
  }
  czSyncMods();
  function czBoot() {
    if (czBooted || $("page-skins").hidden || !window.CowModels) return;
    czBooted = true;
    window.CowModels.preview($("cz-canvas"), $("cz-status"), czCfg()).then((p) => { czPrev = p; });
  }
  window.addEventListener("hashchange", czBoot); czBoot();
  $("cz-coat").addEventListener("change", () => { czSyncMods(); if (czPrev) czPrev.set(czCfg()); });
  ["cz-mod", ...czSlots.map((s) => "cz-" + s)].forEach((id) => $(id).addEventListener("change", () => { if (czPrev) czPrev.set(czCfg()); }));
  $("cz-rand").addEventListener("click", () => {
    const pick = (sel) => { sel.selectedIndex = Math.floor(Math.random() * sel.options.length); };
    pick($("cz-coat")); czSyncMods();
    if (!$("cz-mod-wrap").hidden) pick($("cz-mod"));
    czSlots.forEach((sl) => pick($("cz-" + sl)));
    if (czPrev) czPrev.set(czCfg());
  });
  $("cz-reset").addEventListener("click", () => {
    $("cz-coat").value = coatById.ClassicCoat ? "ClassicCoat" : skins[0].id;
    czSyncMods(); $("cz-mod").value = "";
    czSlots.forEach((sl) => { $("cz-" + sl).value = ""; });
    if (czPrev) czPrev.set(czCfg(), true);
  });
  const warm = (e) => { const b = e.target.closest && e.target.closest(".thumb"); if (b && window.CowModels) window.CowModels.render(b); };
  ["sk-grid", "ac-grid", "bt-grid"].forEach((g) => { $(g).addEventListener("pointerover", warm); $(g).addEventListener("focusin", warm); });
  function filter() {
    const q = $("sk-q").value.trim().toLowerCase(), g = $("sk-src").value, r = $("sk-r").value;
    let n = 0;
    all.forEach((el) => { const ok = (!q || el.dataset.q.includes(q)) && (!g || el.dataset.g === g) && (!r || el.dataset.r === r); el.hidden = !ok; if (ok) n++; });
    $("sk-count").textContent = `${n} of ${all.length} coats`;
  }
  ["sk-q", "sk-src", "sk-r"].forEach((id) => $(id).addEventListener("input", filter));
  filter();
})();
</script>'''

dialog = '''<dialog id="cow-viewer" aria-labelledby="cv-title"><form method="dialog" class="v-top"><button class="v-close" aria-label="Close">Close</button></form><div class="v-grid"><div class="v-stage"><canvas aria-label="3D model"></canvas><p class="v-status">Loading model…</p></div><div class="v-info"><h3 id="cv-title"></h3><p class="v-meta"></p><div id="cv-body"></div></div></div></dialog>'''
out = head + '\n<div class="shell">\n' + nav + '\n<main>\n' + pages_html + footer + '\n</main>\n</div>\n' + dialog + '\n<script src="models.js"></script>\n<script src="pity.js"></script>\n' + script + '\n' + app + '\n' + caravan + '\n<script id="map-data" type="application/json">' + open(D + 'mapdata.json').read().replace('</', '<\\/') + '</script>\n<script src="extras.js"></script>\n'
open(D + 'cow-game-wiki.html', 'w').write(out)
print(len(out), [p[0] for p in PAGES])
