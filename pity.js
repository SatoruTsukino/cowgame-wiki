// Crate odds, ported from the live game's LuckRules + CollectionLuckRules (+ CaravanRules options).
// crateOdds(items, {owned, luck, event, trailLevel, weekend, superRare, rare}) -> per-item probability.
(function (root) {
  "use strict";
  const CAPS = { Mythic: 2, "Super Rare": 1.5, Rare: 1.25 };
  const FLOOR = 0.1, REPEAT_FLOOR = 0.1, MAX_LUCK = 100;
  const COMPLETED = { Mythic: 4, "Super Rare": 1.5 };
  const RANK = { Common: 1, Uncommon: 2, Rare: 3, "Super Rare": 4, Mythic: 5 };
  const TB_LUCK = [0.1, 0.15, 0.25, 0.3, 0.4];
  const clamp = (v, a, b) => Math.min(b, Math.max(a, v));
  const fin = (v, d) => (typeof v === "number" && isFinite(v) ? v : d);

  function trailEffect(level) {
    const l = clamp(Math.floor(level || 0), 0, 5);
    return l ? { LuckBonus: TB_LUCK[l - 1], RarityBonus: Math.floor(l / 2) * 0.1 } : {};
  }
  function rarityMultiplier(r, luck, event, trail) {
    const cap = CAPS[r];
    if (!cap) return 1;
    const base = 1 + (cap - 1) * clamp(fin(luck, 0), 0, MAX_LUCK) / MAX_LUCK;
    let m = Math.min(cap, base * 1);
    if (trail && trail.LuckBonus) m = 1 + (m - 1) * (1 + trail.LuckBonus);
    const rb = trail && (r === "Mythic" || r === "Super Rare") ? trail.RarityBonus || 0 : 0;
    return m * (1 + rb) * clamp(fin(event, 1), 1, 2);
  }
  // LuckRules redistribute(); prev = weights to re-shape for the weekend pass
  function redistribute(items, luck, event, trail, prev) {
    const order = ["Mythic", "Super Rare", "Rare"];
    const donors = { Mythic: ["Rare", "Super Rare"], "Super Rare": ["Rare"], Rare: [] };
    const w = [], tier = [];
    const tot = { Common: 0, Uncommon: 0, Rare: 0, "Super Rare": 0, Mythic: 0 };
    let total = 0;
    items.forEach((it, i) => {
      const v = prev ? prev[i] : Math.max(0, fin(it.Weight, 0));
      w[i] = v; tier[i] = it.Rarity; total += v;
      if (it.Rarity in tot) tot[it.Rarity] += v;
    });
    const cur = { ...tot }, floor = { Common: 0, Uncommon: 0, Rare: 0, "Super Rare": 0, Mythic: 0 }, want = { ...tot };
    let gain = 0;
    for (const r of order) {
      const k = prev ? (r === "Rare" ? 1 : 2) : rarityMultiplier(r, luck, event, trail);
      want[r] = tot[r] * k; gain += want[r] - tot[r];
    }
    if (gain <= 0) return [w, total];
    for (const r of ["Common", "Uncommon"]) {
      const f = total * FLOOR;
      if (f <= tot[r] + total * 1e-12) floor[r] = Math.min(tot[r], f);
    }
    for (const r of order) {
      const need = Math.max(0, want[r] - cur[r]);
      const c = Math.max(0, cur.Common - floor.Common);
      const pool = c + Math.max(0, cur.Uncommon - floor.Uncommon);
      const take = Math.min(need, pool);
      if (take > 0) {
        const fromC = (take * c) / pool;
        cur.Common = Math.max(floor.Common, cur.Common - fromC);
        cur.Uncommon = Math.max(floor.Uncommon, cur.Uncommon - (take - fromC));
      }
      let left = need - take;
      for (const d of donors[r]) {
        if (prev && d === "Super Rare") break;
        const t = Math.min(left, cur[d]); cur[d] -= t; left -= t;
      }
      cur[r] += need - left;
    }
    let sum = 0;
    w.forEach((v, i) => { const t = tier[i]; if (t in cur && v > 0) w[i] = v * (cur[t] / tot[t]); sum += w[i]; });
    let rest = total - sum;
    w.forEach((v, i) => {
      const t = tier[i];
      if (!(t in cur) || !(v > 0) || rest === 0) return;
      const lo = Math.max(0, Math.min(v, cur[t] - floor[t])), hi = Math.max(0, want[t] - cur[t]);
      const d = clamp(rest, -lo, hi); w[i] += d; cur[t] += d; rest -= d;
    });
    return [w, total];
  }
  // CollectionLuckRules.Weights()
  function crateOdds(items, o) {
    o = o || {};
    const owned = o.owned || new Set(), trail = trailEffect(o.trailLevel);
    let [w, total] = redistribute(items, o.luck, o.event, trail, null);
    const prog = { found: {}, earned: 0, total: 0, tiers: {} };
    for (const it of items) {
      if (!(fin(it.Weight, 0) > 0) || it.Id in prog.found) continue;
      const has = owned.has(it.Id);
      prog.found[it.Id] = has; prog.total++; if (has) prog.earned++;
      const t = prog.tiers[it.Rarity] || (prog.tiers[it.Rarity] = { total: 0, earned: 0 });
      t.total++; if (has) t.earned++;
    }
    prog.complete = prog.total > 0 && prog.earned === prog.total;
    const mult = (it) => {
      if (!(it.Id in prog.found)) return 1;
      if (prog.complete) return COMPLETED[it.Rarity] || 1;
      if (prog.found[it.Id] || prog.total <= 1) return 1;
      const f = prog.earned / (prog.total - 1);
      if (it.Rarity === "Mythic") return Math.pow(100, f);
      const k = it.Rarity === "Super Rare" ? (o.superRare ?? 3) : it.Rarity !== "Rare" ? 1 : (o.rare ?? 1.5);
      return 1 + Math.max(0, k - 1) * f;
    };
    const extra = [], donorList = [];
    let need = 0, cap = 0;
    items.forEach((it, i) => {
      extra[i] = Math.max(0, fin(it.Weight, 0)) * (mult(it) - 1); need += extra[i];
      if (extra[i] !== 0 || prog.found[it.Id] !== true || !(RANK[it.Rarity] && w[i] > 0)) return;
      const t = prog.tiers[it.Rarity];
      const c = w[i] * (1 - REPEAT_FLOOR);
      donorList.push({ i, c, comp: t.earned / t.total, copies: (o.copies && o.copies[it.Id]) || 0, rank: RANK[it.Rarity], id: it.Id });
      cap += c;
    });
    if (need > 0 && cap > 0) {
      donorList.sort((a, b) => a.comp !== b.comp ? b.comp - a.comp : a.copies !== b.copies ? b.copies - a.copies : a.rank !== b.rank ? a.rank - b.rank : (a.id < b.id ? -1 : 1));
      let left = Math.min(need, cap); const take = left;
      for (const d of donorList) { const t = Math.min(left, d.c); w[d.i] -= t; left -= t; if (left <= 0) break; }
      const ratio = (take - left) / need;
      extra.forEach((e, i) => (w[i] += e * ratio));
    }
    if (o.weekend) [w, total] = redistribute(items, null, null, null, w);
    return w.map((v) => v / total);
  }
  root.CratePity = { crateOdds };
  if (typeof module !== "undefined") module.exports = root.CratePity;
})(typeof window !== "undefined" ? window : globalThis);
