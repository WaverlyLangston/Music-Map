/* Music Map PWA — static data, no backend.
   address -> NYC GeoSearch -> H3 res-9 cell -> precomputed walk times -> venues with a show in the next 24h */
(() => {
  const GEOSEARCH = "https://geosearch.planninglabs.nyc/v2";
  const STYLE = "https://tiles.openfreemap.org/styles/positron";
  const COLORS = { 10: "#e4572e", 20: "#f3a712", 30: "#7a9e7e" };
  const $ = (id) => document.getElementById(id);
  const state = { venues: [], events: [], walk: {}, pilot: null, meta: {}, here: null, cell: null, force: false };

  // ---------- data
  const load = (f) => fetch(`data/${f}`, { cache: "no-cache" }).then((r) => r.json());
  const ready = Promise.all(["venues.json", "events.json", "walk.json", "pilot.geojson", "meta.json"].map(load))
    .then(([v, e, w, p, m]) => Object.assign(state, { venues: v, events: e, walk: w, pilot: p, meta: m }))
    .catch(() => setStatus("Couldn't load data. Check your connection.", true));

  // ---------- map
  const map = (window.__mm = new maplibregl.Map({ container: "map", style: STYLE, center: [-73.985, 40.7235], zoom: 14.2,
    attributionControl: { compact: true } }));
  map.addControl(new maplibregl.NavigationControl({ showCompass: false }), "bottom-right");
  const youEl = document.createElement("div"); youEl.className = "you";
  const youMarker = new maplibregl.Marker({ element: youEl });
  // If the basemap can't load (offline, tile outage), keep the app usable on a plain background.
  const FALLBACK = { version: 8, sources: {}, layers: [{ id: "bg", type: "background", paint: { "background-color": "#efe9df" } }] };
  let fellBack = false;
  map.on("error", (e) => {
    if (!fellBack && !map.isStyleLoaded()) { fellBack = true; console.warn("basemap failed, using fallback", e?.error?.message); map.setStyle(FALLBACK); }
  });
  map.on("load", async () => {
    await ready;
    map.addSource("pilot", { type: "geojson", data: state.pilot });
    map.addLayer({ id: "pilot-line", type: "line", source: "pilot", paint: { "line-color": "#14110f", "line-width": 1.2, "line-dasharray": [2, 2], "line-opacity": 0.5 } });
    map.addSource("venues", { type: "geojson", data: fc([]) });
    map.addLayer({ id: "venue-halo", type: "circle", source: "venues", paint: { "circle-radius": 14, "circle-color": ["get", "color"], "circle-opacity": 0.18 } });
    map.addLayer({ id: "venue-dot", type: "circle", source: "venues",
      paint: { "circle-radius": 7.5, "circle-color": ["get", "color"], "circle-stroke-color": "#fff", "circle-stroke-width": 2 } });
    if (!fellBack) map.addLayer({ id: "venue-label", type: "symbol", source: "venues", minzoom: 14.5,
      layout: { "text-field": ["get", "name"], "text-size": 12, "text-offset": [0, 1.3], "text-anchor": "top", "text-optional": true },
      paint: { "text-color": "#14110f", "text-halo-color": "#fff", "text-halo-width": 1.5 } });
    map.on("click", "venue-dot", (ev) => openVenue(ev.features[0].properties.i));
    map.on("mouseenter", "venue-dot", () => (map.getCanvas().style.cursor = "pointer"));
    map.on("mouseleave", "venue-dot", () => (map.getCanvas().style.cursor = ""));
    map.on("click", (ev) => { if (!map.queryRenderedFeatures(ev.point, { layers: ["venue-dot"] }).length) closeSheet(); });
    const saved = sessionStorageGet("mm_here");
    if (saved) setHere(saved.lat, saved.lon, saved.label, false);
  });

  const fc = (features) => ({ type: "FeatureCollection", features });

  // ---------- time
  function upcoming(e, now) {
    if (e.status === "cancelled") return false;
    if (e.start && e.tk !== false) {
      const t = new Date(e.start).getTime();
      return t >= now - 0 && t <= now + 24 * 3600e3;
    }
    return e.day === eventDay(new Date(now)); // date-only: show on its own event day
  }
  function eventDay(d) { // 06:00-06:00 America/New_York
    const ny = new Date(d.toLocaleString("en-US", { timeZone: "America/New_York" }));
    ny.setHours(ny.getHours() - 6);
    return `${ny.getFullYear()}-${String(ny.getMonth() + 1).padStart(2, "0")}-${String(ny.getDate()).padStart(2, "0")}`;
  }
  const fmtTime = (iso) => new Date(iso).toLocaleTimeString("en-US", { timeZone: "America/New_York", hour: "numeric", minute: "2-digit" });
  const fmtDay = (iso) => new Date(iso).toLocaleDateString("en-US", { timeZone: "America/New_York", weekday: "short" });

  // ---------- core
  function inPilot(lat, lon) {
    return state.pilot.features.some((f) => {
      const polys = f.geometry.type === "Polygon" ? [f.geometry.coordinates] : f.geometry.coordinates;
      return polys.some((poly) => pip([lon, lat], poly[0]) && !poly.slice(1).some((h) => pip([lon, lat], h)));
    });
  }
  function pip(p, ring) {
    let c = false;
    for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) {
      const [xi, yi] = ring[i], [xj, yj] = ring[j];
      if ((yi > p[1]) !== (yj > p[1]) && p[0] < ((xj - xi) * (p[1] - yi)) / (yj - yi) + xi) c = !c;
    }
    return c;
  }

  function setHere(lat, lon, label, fly = true) {
    state.here = { lat, lon, label };
    sessionStorageSet("mm_here", state.here);
    youMarker.setLngLat([lon, lat]).addTo(map);
    state.cell = h3.latLngToCell(lat, lon, state.meta.h3_res || 9);
    const inside = inPilot(lat, lon);
    if (!inside && !state.force) {
      map.getSource("venues").setData(fc([]));
      const near = !!state.walk[state.cell];
      $("status").innerHTML = `<b>Outside the pilot area.</b> This pilot covers the Lower East Side &amp; East Village (ZIPs ${state.meta.pilot_zctas.join(", ")}).` +
        (near ? ` <button id="anyway">Show pilot venues in walking range anyway</button>` : "");
      $("status").className = "warn";
      if (near) $("anyway").onclick = () => { state.force = true; setHere(lat, lon, label); };
      if (fly) map.flyTo({ center: [lon, lat], zoom: 14 });
      closeSheet();
      return;
    }
    state.force = false;
    render(fly);
  }

  function render(fly) {
    const now = Date.now();
    const reach = state.walk[state.cell] || [];
    const byVenue = new Map();
    state.events.forEach((e, k) => { if (upcoming(e, now)) (byVenue.get(e.v) || byVenue.set(e.v, []).get(e.v)).push(k); });
    const feats = [];
    for (const [vi, min] of reach) {
      if (!byVenue.has(vi)) continue;
      const v = state.venues[vi];
      feats.push({ type: "Feature", geometry: { type: "Point", coordinates: [v.lon, v.lat] },
        properties: { i: vi, name: v.name, min, color: COLORS[min <= 10 ? 10 : min <= 20 ? 20 : 30] } });
    }
    map.getSource("venues").setData(fc(feats));
    const nShows = feats.reduce((s, f) => s + byVenue.get(f.properties.i).length, 0);
    setStatus(feats.length
      ? `${feats.length} venue${feats.length > 1 ? "s" : ""} · ${nShows} show${nShows > 1 ? "s" : ""} in the next 24 h within a 30-min walk. Tap a dot.`
      : "No shows found in the next 24 hours within a 30-minute walk (pilot data).");
    if (fly) {
      const b = new maplibregl.LngLatBounds([state.here.lon, state.here.lat], [state.here.lon, state.here.lat]);
      feats.forEach((f) => b.extend(f.geometry.coordinates));
      map.fitBounds(b, { padding: { top: 130, bottom: 60, left: 40, right: 40 }, maxZoom: 15.5, duration: 700 });
    }
  }

  function openVenue(vi) {
    const v = state.venues[vi], now = Date.now();
    const min = (state.walk[state.cell] || []).find(([i]) => i === vi)?.[1];
    const shows = state.events.filter((e) => e.v === vi && (upcoming(e, now) || (e.status === "cancelled" && e.start &&
      new Date(e.start) >= now && new Date(e.start) <= now + 864e5)))
      .sort((a, b) => (a.start || a.day).localeCompare(b.start || b.day));
    const color = COLORS[min <= 10 ? 10 : min <= 20 ? 20 : 30];
    const html = [`<div class="vhead"><h2>${esc(v.name)}</h2><div class="sub">${min != null ? `<span class="walk" style="background:${color}">${min} min walk</span>` : ""}${esc(v.addr || "")}${v.web ? ` · <a href="${attr(v.web)}" target="_blank" rel="noopener">website</a>` : ""}</div></div>`];
    if (!shows.length) html.push(`<div class="empty">No shows in the next 24 hours.</div>`);
    for (const e of shows) {
      const when = e.start && e.tk !== false ? `${fmtDay(e.start)} ${fmtTime(e.start)}` : "Time TBA";
      const doors = e.doors ? ` · doors ${fmtTime(e.doors)}` : "";
      const arts = (e.artists || []).map((a) => a.website ? `<a href="${attr(a.website)}" target="_blank" rel="noopener">${esc(a.name)}</a>` : esc(a.name));
      const title = e.t || arts.join(", ");
      const tl = (e.t || "").toLowerCase();
      const showArtists = arts.length && !(e.t && e.artists.every((a) => tl.includes((a.name || "").toLowerCase())));
      html.push(`<div class="show ${e.status === "cancelled" ? "cancelled" : ""}">
        <div class="when">${when}${doors}${e.status && e.status !== "scheduled" ? `<span class="badge">${esc(e.status)}</span>` : ""}${e.room ? `<span class="badge">${esc(e.room)}</span>` : ""}</div>
        <div class="title">${esc(title)}</div>
        ${showArtists ? `<div class="meta">${arts.join(" · ")}</div>` : ""}
        <div class="meta">${price(e)}${e.age ? ` · ${esc(e.age)}` : ""}</div>
        <div class="acts">${e.tix ? `<a class="tix" href="${attr(e.tix)}" target="_blank" rel="noopener">Tickets</a>` : ""}${e.src ? `<a href="${attr(e.src)}" target="_blank" rel="noopener">Details</a>` : ""}</div>
      </div>`);
    }
    html.push(`<div class="foot">Data refreshed ${new Date(state.meta.generated_at).toLocaleString("en-US", { timeZone: "America/New_York", dateStyle: "medium", timeStyle: "short" })}. Check the venue before you go.</div>`);
    $("sheet-body").innerHTML = html.join("");
    $("sheet").hidden = false;
    $("sheet").scrollTop = 0;
  }
  const closeSheet = () => ($("sheet").hidden = true);
  $("grab").onclick = closeSheet;

  function price(e) {
    if (e.free) return "Free";
    if (e.pmin == null) return "Cover: see listing";
    return e.pmax != null && e.pmax !== e.pmin ? `$${num(e.pmin)}–$${num(e.pmax)}` : `$${num(e.pmin)}`;
  }
  const num = (x) => (Math.round(x * 100) / 100).toString();
  const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const attr = (u) => (/^https?:\/\//i.test(u || "") ? esc(u) : "#");
  function setStatus(msg, warn = false) { $("status").textContent = msg; $("status").className = warn ? "warn" : ""; }

  // ---------- search (NYC GeoSearch autocomplete)
  let timer, items = [], sel = -1;
  // Bias to the pilot: Pelias focus point, then rank by distance; if nothing lands near the pilot,
  // retry with ", Manhattan" ("85 Avenue A" otherwise autocompletes to "85 Avenue U, Brooklyn").
  const CENTER = { lat: 40.7245, lon: -73.9845 };
  const dist2 = (it) => (it.lat - CENTER.lat) ** 2 + ((it.lon - CENTER.lon) * 0.76) ** 2;
  const feats2items = (r) => (r.features || []).map((f) => ({ label: f.properties.label, lon: f.geometry.coordinates[0], lat: f.geometry.coordinates[1] }));
  async function suggestNear(q) {
    const focus = `&focus.point.lat=${CENTER.lat}&focus.point.lon=${CENTER.lon}`;
    let its = feats2items(await fetch(`${GEOSEARCH}/autocomplete?text=${encodeURIComponent(q)}&size=8${focus}`).then((x) => x.json()));
    if (!its.some((it) => dist2(it) < 0.03 ** 2) && !/manhattan|brooklyn|queens|bronx|staten/i.test(q)) {
      const more = feats2items(await fetch(`${GEOSEARCH}/autocomplete?text=${encodeURIComponent(q + ", Manhattan")}&size=6${focus}`).then((x) => x.json()));
      its = more.concat(its);
    }
    const seen = new Set();
    return its.filter((it) => !seen.has(it.label) && seen.add(it.label)).sort((a, b) => dist2(a) - dist2(b)).slice(0, 6);
  }
  $("q").addEventListener("input", () => {
    clearTimeout(timer);
    const q = $("q").value.trim();
    if (q.length < 3) return hideSuggest();
    timer = setTimeout(async () => {
      try {
        items = await suggestNear(q);
        showSuggest();
      } catch { hideSuggest(); }
    }, 220);
  });
  $("q").addEventListener("keydown", (ev) => {
    if ($("suggest").hidden) return;
    if (ev.key === "ArrowDown") { sel = Math.min(items.length - 1, sel + 1); showSuggest(); ev.preventDefault(); }
    if (ev.key === "ArrowUp") { sel = Math.max(0, sel - 1); showSuggest(); ev.preventDefault(); }
  });
  $("search").addEventListener("submit", async (ev) => {
    ev.preventDefault();
    if (sel >= 0 && items[sel]) return choose(items[sel]);
    const q = $("q").value.trim(); if (!q) return;
    try {
      const its = await suggestNear(q);
      if (!its.length) return setStatus("Address not found in NYC. Try a street address.", true);
      choose(its[0]);
    } catch { setStatus("Address lookup failed. Check your connection.", true); }
  });
  function showSuggest() {
    const ul = $("suggest");
    ul.innerHTML = items.map((it, k) => `<li role="option" data-k="${k}" class="${k === sel ? "on" : ""}">${esc(it.label)}</li>`).join("");
    ul.hidden = !items.length;
    ul.querySelectorAll("li").forEach((li) => (li.onclick = () => choose(items[+li.dataset.k])));
  }
  function hideSuggest() { $("suggest").hidden = true; items = []; sel = -1; }
  async function choose(it) {
    hideSuggest(); $("q").value = it.label.replace(/, USA$/, ""); $("q").blur();
    await ready; setHere(it.lat, it.lon, it.label);
  }
  $("locate").onclick = () => {
    if (!navigator.geolocation) return setStatus("Location isn't available on this device.", true);
    setStatus("Finding you…");
    navigator.geolocation.getCurrentPosition(async (p) => { await ready; $("q").value = "My location"; setHere(p.coords.latitude, p.coords.longitude, "My location"); },
      () => setStatus("Couldn't get your location. Type an address instead.", true), { enableHighAccuracy: true, timeout: 10000 });
  };

  function sessionStorageGet(k) { try { return JSON.parse(sessionStorage.getItem(k)); } catch { return null; } }
  function sessionStorageSet(k, v) { try { sessionStorage.setItem(k, JSON.stringify(v)); } catch { /* private mode */ } }

  // refresh "next 24h" every 5 minutes while open
  setInterval(() => { if (state.here && (inPilot(state.here.lat, state.here.lon) || state.force)) render(false); }, 300e3);

  if ("serviceWorker" in navigator) navigator.serviceWorker.register("sw.js").catch(() => {});
})();
