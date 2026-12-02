// VrikshaDB region map: shaded states; click a state or draw your own plot (polygon) to list the trees recorded there.
// A plot is stored in the link as #p=lat,lng;lat,lng;... (the same format Replantio uses). All database text is inserted with
// textContent, never as HTML.
(function () {
  "use strict";

  var ALIAS = { "Andaman & Nicobar": "Andaman and Nicobar Islands", "Jammu & Kashmir": "Jammu and Kashmir" };
  var RAMP = ["#e9f3ed", "#c3e1d0", "#93caab", "#52ab82", "#1f7a55", "#124d36"];
  var METRIC_LABEL = { species: "Species recorded", threatened: "Threatened species (CR, EN, VU)", endemic: "Endemic records" };
  var S = { map: null, geo: null, stats: {}, layers: {}, index: [], selected: [], metric: "species", mode: "click",
            obsGroup: null, obsMarkers: [], finder: null, timer: null, trees: [], names: {},
            plot: null, draft: [], draftLayers: [], rubber: null };

  function $(id) { return document.getElementById(id); }
  function el(tag, cls, text) {
    var e = document.createElement(tag);
    if (cls) { e.className = cls; }
    if (text !== undefined && text !== null) { e.textContent = text; }
    return e;
  }
  function dbName(g) { return ALIAS[g] || g; }
  function fetchJSON(url) { return fetch(url).then(function (r) { if (!r.ok) { throw new Error(url); } return r.json(); }); }
  function srcChip(kind, detail) {
    var labels = { pg: "PostgreSQL", mongo: "MongoDB", flask: "Flask", dem: "Open-Meteo" };
    var s = el("span", "src " + (kind === "dem" ? "flask" : kind));
    s.appendChild(document.createElement("i"));
    s.appendChild(document.createTextNode(labels[kind]));
    if (detail) { s.appendChild(el("small", null, detail)); }
    s.title = labels[kind] + (detail ? ": " + detail : "");
    return s;
  }
  function badge(code) { return el("span", "badge st-" + code, code); }
  function setStatus(t) { $("map-status").textContent = t; }

  // ---------------------------------------------------------------- geometry
  function ringContains(ring, x, y) {
    var inside = false;
    for (var i = 0, j = ring.length - 1; i < ring.length; j = i++) {
      var xi = ring[i][0], yi = ring[i][1], xj = ring[j][0], yj = ring[j][1];
      if (((yi > y) !== (yj > y)) && (x < (xj - xi) * (y - yi) / (yj - yi) + xi)) { inside = !inside; }
    }
    return inside;
  }
  function buildIndex(geo) {
    geo.features.forEach(function (f) {
      var polys = f.geometry.type === "Polygon" ? [f.geometry.coordinates] : f.geometry.coordinates;
      var minx = 999, miny = 999, maxx = -999, maxy = -999;
      polys.forEach(function (p) { p[0].forEach(function (c) {
        if (c[0] < minx) { minx = c[0]; } if (c[0] > maxx) { maxx = c[0]; }
        if (c[1] < miny) { miny = c[1]; } if (c[1] > maxy) { maxy = c[1]; }
      }); });
      S.index.push({ name: dbName(f.properties.ST_NM), polys: polys, bbox: [minx, miny, maxx, maxy] });
    });
  }
  function stateAt(lat, lon) {
    for (var i = 0; i < S.index.length; i++) {
      var s = S.index[i], b = s.bbox;
      if (lon < b[0] || lon > b[2] || lat < b[1] || lat > b[3]) { continue; }
      for (var k = 0; k < s.polys.length; k++) { if (ringContains(s.polys[k][0], lon, lat)) { return s.name; } }
    }
    return null;
  }
  // plot geometry: vertices are [lat, lng]; planar maths on a local metric projection is accurate enough for plots
  function project(pts) {
    var lat0 = pts.reduce(function (a, p) { return a + p[0]; }, 0) / pts.length;
    var kx = 111320 * Math.cos(lat0 * Math.PI / 180), ky = 110574;
    return pts.map(function (p) { return [p[1] * kx, p[0] * ky]; });
  }
  function plotArea(pts) {                       // square metres
    var q = project(pts), a = 0;
    for (var i = 0, j = q.length - 1; i < q.length; j = i++) { a += q[j][0] * q[i][1] - q[i][0] * q[j][1]; }
    return Math.abs(a) / 2;
  }
  function plotCentroid(pts) {
    var lat = 0, lng = 0;
    pts.forEach(function (p) { lat += p[0]; lng += p[1]; });
    return [lat / pts.length, lng / pts.length];
  }
  function inPlot(lat, lon, pts) { return ringContains(pts.map(function (p) { return [p[1], p[0]]; }), lon, lat); }
  function plotStates(pts) {
    var hits = {}, lats = pts.map(function (p) { return p[0]; }), lons = pts.map(function (p) { return p[1]; });
    var s = Math.min.apply(null, lats), n = Math.max.apply(null, lats), w = Math.min.apply(null, lons), e = Math.max.apply(null, lons);
    var g = 28, i, j;
    for (i = 0; i < g; i++) {
      for (j = 0; j < g; j++) {
        var lat = s + (n - s) * (i + 0.5) / g, lon = w + (e - w) * (j + 0.5) / g;
        if (inPlot(lat, lon, pts)) { var st = stateAt(lat, lon); if (st) { hits[st] = (hits[st] || 0) + 1; } }
      }
    }
    var names = Object.keys(hits);
    if (!names.length) {                                   // very small plot: use its centre and corners
      var c = plotCentroid(pts), st2 = stateAt(c[0], c[1]);
      if (st2) { names.push(st2); }
    }
    return names;
  }
  function squareAround(latlng, km) {
    var dlat = km / 2 / 110.574, dlon = km / 2 / (111.32 * Math.cos(latlng.lat * Math.PI / 180));
    return [[latlng.lat - dlat, latlng.lng - dlon], [latlng.lat - dlat, latlng.lng + dlon],
            [latlng.lat + dlat, latlng.lng + dlon], [latlng.lat + dlat, latlng.lng - dlon]];
  }
  function areaText(m2) {
    if (m2 >= 1e6) { return (m2 / 1e6).toFixed(2) + " km² (" + Math.round(m2 / 1e4).toLocaleString() + " ha)"; }
    return (m2 / 1e4).toFixed(2) + " ha (" + Math.round(m2).toLocaleString() + " m²)";
  }

  // ---------------------------------------------------------------- colours and styles
  function value(name) { var s = S.stats[name]; return s ? s[S.metric] : null; }
  function maxValue() {
    var m = 1;
    Object.keys(S.stats).forEach(function (k) { if (S.stats[k][S.metric] > m) { m = S.stats[k][S.metric]; } });
    return m;
  }
  function colourFor(v, max) {
    if (v === null) { return "#e4e4e4"; }
    if (v === 0) { return RAMP[0]; }
    return RAMP[1 + Math.min(4, Math.floor((v / max) * 5 - 0.0001))];
  }
  function styleFor(f) {
    var name = dbName(f.properties.ST_NM), max = maxValue();
    var sel = !S.plot && S.selected.indexOf(name) >= 0;
    var under = S.plot && S.selected.indexOf(name) >= 0;
    var fin = S.finder && S.finder.states[name];
    var close = S.map && S.map.getZoom() >= 9;                // zoomed in: let the street map show through the shading
    var st = { weight: 1, color: "#ffffff", fillColor: colourFor(value(name), max), fillOpacity: close ? 0.1 : 0.8, dashArray: null };
    if (fin) { st.weight = 3; st.color = "#6d28d9"; st.dashArray = "5 3"; }
    if (under) { st.weight = 2; st.color = "#c2740c"; }
    if (sel) { st.weight = 3.5; st.color = "#c2740c"; st.dashArray = null; st.fillOpacity = close ? 0.14 : 0.95; }
    return st;
  }
  function restyle() {
    S.geo.setStyle(styleFor);
    S.selected.forEach(function (n) { if (S.layers[n]) { S.layers[n].bringToFront(); } });
    if (S.plot && S.plot.layer) { S.plot.layer.bringToFront(); }
    updateLegend();
    styleObservations();
  }

  // ---------------------------------------------------------------- legend
  var legendDiv;
  function updateLegend() {
    if (!legendDiv) { return; }
    var max = maxValue();
    legendDiv.textContent = "";
    legendDiv.appendChild(el("b", null, METRIC_LABEL[S.metric]));
    var steps = [[0, 0]];
    for (var i = 1; i <= 5; i++) { steps.push([Math.max(1, Math.round(max * (i - 1) / 5) + (i > 1 ? 1 : 0)), Math.round(max * i / 5)]); }
    steps.forEach(function (st, i) {
      var row = el("div");
      var sw = el("i"); sw.style.background = RAMP[i]; row.appendChild(sw);
      row.appendChild(document.createTextNode(i === 0 ? "0" : (st[0] >= st[1] ? String(st[1]) : st[0] + " to " + st[1])));
      legendDiv.appendChild(row);
    });
    var n = el("div"); var sw2 = el("i"); sw2.style.background = "#e4e4e4"; n.appendChild(sw2); n.appendChild(document.createTextNode("no data yet")); legendDiv.appendChild(n);
    var o = el("div"); var d = el("i", "dot"); o.appendChild(d); o.appendChild(document.createTextNode("field observation (MongoDB)")); legendDiv.appendChild(o);
    var s = el("div"); var sb = el("i"); sb.style.border = "2px solid #c2740c"; sb.style.background = "transparent"; s.appendChild(sb); s.appendChild(document.createTextNode("selected state or plot")); legendDiv.appendChild(s);
  }

  // ---------------------------------------------------------------- selection of states
  function known(name) { return Object.prototype.hasOwnProperty.call(S.stats, name); }
  function setSelection(names, keepPlot) {
    if (!keepPlot) { removePlot(); }
    S.selected = names.filter(known);
    restyle();
    writeHash();
    loadRegion();
  }
  function toggle(name, additive) {
    var i = S.selected.indexOf(name);
    if (additive && !S.plot) {
      var next = S.selected.slice();
      if (i >= 0) { next.splice(i, 1); } else { next.push(name); }
      setSelection(next);
    } else {
      setSelection(i >= 0 && S.selected.length === 1 && !S.plot ? [] : [name]);
    }
  }
  function clearAll() {
    cancelDraft();
    removePlot();
    S.finder = null;
    $("finder").value = "";
    $("p-finder").hidden = true;
    setMode("click");
    setSelection([]);
  }
  function writeHash() {
    var parts = [];
    if (S.plot) {
      parts.push("p=" + S.plot.pts.map(function (p) { return p[0].toFixed(5) + "," + p[1].toFixed(5); }).join(";"));
    } else if (S.selected.length) {
      parts.push("states=" + encodeURIComponent(S.selected.join(",")));
    }
    if (S.finder) { parts.push("species=" + S.finder.id); }
    history.replaceState(null, "", parts.length ? "#" + parts.join("&") : location.pathname + location.search);
  }

  // ---------------------------------------------------------------- drawing a plot
  function removePlot() {
    if (S.plot && S.plot.layer) { S.map.removeLayer(S.plot.layer); }
    S.plot = null;
  }
  function cancelDraft() {
    S.draftLayers.forEach(function (l) { S.map.removeLayer(l); });
    S.draftLayers = []; S.draft = [];
    if (S.rubber) { S.map.removeLayer(S.rubber); S.rubber = null; }
  }
  function setMode(mode) {
    S.mode = mode;
    $("btn-click").classList.toggle("active", mode === "click");
    $("btn-click").classList.toggle("ghost", mode !== "click");
    $("btn-draw").classList.toggle("active", mode === "draw");
    $("btn-draw").classList.toggle("ghost", mode !== "draw");
    $("map").style.cursor = mode === "draw" ? "crosshair" : "";
    if (mode === "draw") {
      S.map.doubleClickZoom.disable();
      setStatus("Click points around your plot. Double-click (or click the first point) to finish. One click = 1 km plot, two clicks = rectangle. Esc cancels.");
    } else {
      S.map.doubleClickZoom.enable();
      cancelDraft();
    }
  }
  function addVertex(latlng) {
    var first = S.draft.length === 0;
    S.draft.push([latlng.lat, latlng.lng]);
    var m = L.circleMarker(latlng, { radius: first ? 8 : 5, color: "#c2740c", weight: 2, fillColor: "#fff", fillOpacity: 1, interactive: false }).addTo(S.map);
    S.draftLayers.push(m);
    if (S.rubber) { S.map.removeLayer(S.rubber); }
    S.rubber = L.polyline(S.draft, { color: "#c2740c", weight: 2, dashArray: "5 4", interactive: false }).addTo(S.map);
  }
  function finishDraft() {
    var pts = S.draft.slice();
    cancelDraft();
    if (!pts.length) { return; }
    if (pts.length === 1) { pts = squareAround(L.latLng(pts[0][0], pts[0][1]), 1); }
    else if (pts.length === 2) {
      var a = pts[0], b = pts[1];
      pts = [[a[0], a[1]], [a[0], b[1]], [b[0], b[1]], [b[0], a[1]]];
    }
    setMode("click");
    applyPlot(pts);
  }
  function applyPlot(pts) {
    var names = plotStates(pts);
    if (!names.length) { setStatus("That plot is outside the states covered by the database."); return; }
    removePlot();
    var layer = L.polygon(pts, { color: "#c2740c", weight: 3, fillColor: "#f6b042", fillOpacity: 0.22 }).addTo(S.map);
    S.plot = { pts: pts, layer: layer, area: plotArea(pts), centre: plotCentroid(pts), states: names };
    S.map.fitBounds(layer.getBounds().pad(2.5), { maxZoom: 13 });
    setStatus("Plot of " + areaText(S.plot.area) + " in " + names.join(", ") + ".");
    setSelection(names, true);
  }
  function wireDrawing() {
    S.map.on("click", function (e) {
      if (S.mode !== "draw") { return; }
      var d = S.draft;
      if (d.length >= 3) {                                    // clicking the first point closes the shape
        var p0 = S.map.latLngToContainerPoint(L.latLng(d[0][0], d[0][1])), p1 = S.map.latLngToContainerPoint(e.latlng);
        if (p0.distanceTo(p1) < 12) { finishDraft(); return; }
      }
      addVertex(e.latlng);
    });
    S.map.on("dblclick", function () {
      if (S.mode !== "draw") { return; }
      if (S.draft.length >= 2) {                              // the two clicks of a double-click added the same point twice
        var a = S.draft[S.draft.length - 1], b = S.draft[S.draft.length - 2];
        if (Math.abs(a[0] - b[0]) < 1e-6 && Math.abs(a[1] - b[1]) < 1e-6) { S.draft.pop(); S.draftLayers.pop().remove(); }
      }
      finishDraft();
    });
    S.map.on("mousemove", function (e) {
      if (S.mode === "draw" && S.draft.length && S.rubber) { S.rubber.setLatLngs(S.draft.concat([[e.latlng.lat, e.latlng.lng]])); }
    });
    document.addEventListener("keydown", function (e) {
      if (e.key === "Escape") { cancelDraft(); setMode("click"); }
      if (e.key === "Enter" && S.mode === "draw") { finishDraft(); }
    });
  }

  // ---------------------------------------------------------------- observations (MongoDB)
  function popup(lines) {
    var box = el("div");
    lines.forEach(function (line, i) { if (line) { box.appendChild(el(i === 0 ? "strong" : "div", null, line)); } });
    return box;
  }
  function drawObservations(points) {
    S.obsGroup = L.layerGroup();
    points.forEach(function (o) {
      var m = L.circleMarker([o.lat, o.lon], { radius: 5, color: "#fff", weight: 1.5, fillColor: "#222", fillOpacity: 0.95 });
      m.bindPopup(popup([o.species, "Seen " + o.date + " by " + o.observer, o.state, o.notes]));
      m.vkState = o.state; m.vkPoint = o;
      S.obsMarkers.push(m);
      m.addTo(S.obsGroup);
    });
    S.obsGroup.addTo(S.map);
  }
  function observationInRegion(m) {
    if (S.plot) { return inPlot(m.vkPoint.lat, m.vkPoint.lon, S.plot.pts); }
    return S.selected.indexOf(m.vkState) >= 0;
  }
  function styleObservations() {
    S.obsMarkers.forEach(function (m) {
      var inSel = observationInRegion(m);
      m.setStyle({ fillColor: inSel ? "#c2740c" : "#222", radius: inSel ? 7 : 5 });
      if (inSel) { m.bringToFront(); }
    });
  }

  // ---------------------------------------------------------------- region panel
  function filterQuery() {
    var q = new URLSearchParams();
    q.set("states", S.selected.join(","));
    if (S.plot) { q.set("lat", S.plot.centre[0].toFixed(5)); q.set("lon", S.plot.centre[1].toFixed(5)); }
    if ($("f-habitat").value) { q.set("habitat", $("f-habitat").value); }
    if ($("f-leaf").value) { q.set("leaf", $("f-leaf").value); }
    if ($("f-maxh").value) { q.set("max_height", $("f-maxh").value); }
    if ($("f-use").value) { q.set("use", $("f-use").value); }
    Array.prototype.forEach.call($("f-status").querySelectorAll("input:checked"), function (c) { q.append("status", c.value); });
    if ($("f-native").checked) { q.set("native", "1"); }
    if ($("f-threatened").checked) { q.set("threatened", "1"); }
    if ($("f-endemic").checked) { q.set("endemic", "1"); }
    return q;
  }
  function loadRegion() {
    var intro = $("p-intro"), region = $("p-region");
    if (!S.selected.length) { intro.hidden = false; region.hidden = true; return; }
    intro.hidden = true; region.hidden = false;
    $("p-results").textContent = "Loading...";
    var q = filterQuery();
    fetchJSON("/api/region?" + q.toString()).then(function (d) { renderRegion(d, q); }).catch(function () {
      $("p-results").textContent = "The region data could not be loaded.";
    });
  }
  function scheduleLoad() { clearTimeout(S.timer); S.timer = setTimeout(loadRegion, 250); }

  function renderPlot(d) {
    var box = $("p-plot"); box.textContent = "";
    if (!S.plot) { return; }
    var card = el("div", "plotcard");
    var h = el("h3"); h.appendChild(document.createTextNode("Your plot ")); h.appendChild(srcChip("flask")); card.appendChild(h);
    var dl = el("dl");
    function row(k, v) { dl.appendChild(el("dt", null, k)); dl.appendChild(el("dd", null, v)); }
    row("Area", areaText(S.plot.area));
    row("Centre", S.plot.centre[0].toFixed(4) + ", " + S.plot.centre[1].toFixed(4));
    row("State", S.plot.states.join(", "));
    var elev = d.site && d.site.elevation_m !== null && d.site.elevation_m !== undefined ? d.site.elevation_m + " m above sea level" : "not available (needs Internet)";
    row("Elevation", elev);
    var clim = d.site && d.site.climate ? d.site.climate.rain_mm + " mm rain a year, " + d.site.climate.temp_c + " °C mean" : "not available (needs Internet)";
    row("Climate", clim);
    var inside = S.obsMarkers.filter(observationInRegion).length;
    row("Observations", inside + " field observation(s) inside the plot");
    card.appendChild(dl);
    if (d.site && d.site.elevation_m !== null && d.site.elevation_m !== undefined) {
      card.appendChild(el("p", "hint", "Elevation from " + d.site.elevation_source + " for the plot centre. Trees whose habitat covers this elevation get a higher fit."));
    }
    if (d.site && d.site.climate) {
      card.appendChild(el("p", "hint", "Climate from " + d.site.climate_source + " for the plot centre. Trees whose best habitat type has a similar rainfall and temperature range get a higher fit."));
    }
    var share = el("button", "btn small ghost", "Copy link to this plot"); share.type = "button";
    share.addEventListener("click", function () {
      var done = function () { share.textContent = "Link copied"; };
      if (navigator.clipboard) { navigator.clipboard.writeText(location.href).then(done, function () { share.textContent = "Copy the address bar link"; }); }
      else { share.textContent = "Copy the address bar link"; }
    });
    card.appendChild(share);
    box.appendChild(card);
  }

  function renderRegion(d, q) {
    var head = $("p-head"); head.textContent = "";
    var h = el("h2"); h.appendChild(document.createTextNode(S.plot ? "Trees for your plot " : "Selected region ")); h.appendChild(srcChip("pg"));
    head.appendChild(h);
    var chips = el("div");
    d.states.forEach(function (s) {
      var c = el("button", "chip sel", S.plot ? s : s + " ×"); c.type = "button"; c.title = S.plot ? s : "Remove " + s;
      c.style.border = "0"; c.style.cursor = "pointer";
      if (!S.plot) { c.addEventListener("click", function () { toggle(s, true); }); }
      chips.appendChild(c);
    });
    head.appendChild(chips);
    renderPlot(d);

    var sum = $("p-summary"); sum.textContent = "";
    var mini = el("div", "mini");
    [["species", d.totals.species], ["threatened", d.totals.threatened], ["endemic", d.totals.endemic], ["introduced", d.totals.introduced]].forEach(function (t) {
      var b = el("div"); b.appendChild(el("b", null, String(t[1]))); b.appendChild(el("span", null, t[0])); mini.appendChild(b);
    });
    sum.appendChild(mini);
    sum.appendChild(el("div", "small muted", S.plot ? "Recorded in the state(s) under your plot, by IUCN category:" : "Species recorded in the region by IUCN category:"));
    var st = el("div"); st.style.margin = "6px 0";
    d.by_status.forEach(function (s) { st.appendChild(badge(s.status)); st.appendChild(document.createTextNode(" " + s.n + "  ")); });
    sum.appendChild(st);
    var fam = el("div", "small"); fam.appendChild(el("strong", null, "Main families: "));
    d.families.forEach(function (f) { fam.appendChild(el("span", "chip", f.name + " " + f.n)); });
    sum.appendChild(fam);
    var hab = el("div", "small"); hab.appendChild(el("strong", null, "Main habitats: "));
    d.habitats.forEach(function (x) {
      var c = el("span", "chip" + (x.fits ? " sel" : ""), x.name + " " + x.n + (x.fits === true ? " ✓ fits" : x.fits === false ? " (other elevation)" : ""));
      c.title = "Elevation " + x.range; hab.appendChild(c);
    });
    sum.appendChild(hab);

    S.trees = d.trees;
    renderTrees(q, d.site);

    var mg = $("p-mongo"); mg.textContent = "";
    var mh = el("h3"); mh.appendChild(document.createTextNode("Field data in this region ")); mh.appendChild(srcChip("mongo"));
    mg.appendChild(mh);
    if (!d.mongo.ok) { mg.appendChild(el("p", "notice", "The MongoDB observation database is not reachable right now.")); return; }
    var inside = S.plot ? S.obsMarkers.filter(observationInRegion).length : d.mongo.observations;
    mg.appendChild(el("p", "small", inside + " field observation(s) " + (S.plot ? "inside your plot" : "(dark dots turn amber on the map)") + " and " + d.mongo.sightings + " seasonal sighting(s) in the state(s)."));
    var max = 1; d.mongo.sightings_by_month.forEach(function (m) { if (m[1] > max) { max = m[1]; } });
    var tbl = el("table", "bars"), tb = el("tbody");
    d.mongo.sightings_by_month.forEach(function (m) {
      var tr = el("tr"); tr.appendChild(el("td", null, m[0]));
      var td = el("td", "barcell"); var p = el("progress"); p.max = max; p.value = m[1]; td.appendChild(p); tr.appendChild(td);
      tr.appendChild(el("td", null, String(m[1]))); tb.appendChild(tr);
    });
    tbl.appendChild(tb); mg.appendChild(tbl);
  }

  function renderTrees(q, site) {
    var hasElev = site && site.elevation_m !== null && site.elevation_m !== undefined, hasClim = site && site.climate;
    var box = $("p-results"); box.textContent = "";
    var h = el("h3"); h.appendChild(document.createTextNode("Suitable trees (" + S.trees.length + ") ")); h.appendChild(srcChip("pg")); h.appendChild(document.createTextNode(" ")); h.appendChild(srcChip("flask", "fit score"));
    box.appendChild(h);
    var note;
    if (hasElev && hasClim) { note = "Fit = 30% coverage of the state(s) + 20% abundance + 20% habitat elevation match + 30% climate match (rainfall and temperature); introduced species keep 70%."; }
    else if (hasElev) { note = "Fit = 45% coverage + 30% abundance + 25% habitat elevation match (climate data was not available); introduced species keep 70%."; }
    else if (hasClim) { note = "Fit = 40% coverage + 25% abundance + 35% climate match (elevation was not available); introduced species keep 70%."; }
    else { note = "Fit = 60% coverage of the selected states + 40% abundance; introduced species keep 70%. Draw a plot to add its elevation and climate."; }
    box.appendChild(el("p", "notice", note + " It ranks recorded presence and habitat-type fit, not soil, slope or frost: a shortlist to check, not a planting recommendation."));
    var actions = el("div"); actions.style.cssText = "display:flex;gap:6px;flex-wrap:wrap;margin:6px 0";
    var plan = new URLSearchParams(q.toString());
    if (S.plot) { plan.set("p", S.plot.pts.map(function (p) { return p[0].toFixed(5) + "," + p[1].toFixed(5); }).join(";")); }
    var pdf = el("a", "btn small amber", "Planting plan (PDF)"); pdf.href = "/plan.pdf?" + plan.toString(); pdf.target = "_blank"; pdf.rel = "noopener"; actions.appendChild(pdf);
    var csv = el("a", "btn small ghost", "Download CSV"); csv.href = "/region.csv?" + q.toString(); actions.appendChild(csv);
    if (S.trees.length >= 2) {
      var cmp = new URLSearchParams(); S.trees.slice(0, 3).forEach(function (t) { cmp.append("id", t.id); });
      var c = el("a", "btn small ghost", "Compare top " + Math.min(3, S.trees.length)); c.href = "/compare?" + cmp.toString(); actions.appendChild(c);
    }
    box.appendChild(actions);
    var search = el("input"); search.type = "search"; search.placeholder = "Search within these results"; search.setAttribute("aria-label", "Search within results");
    box.appendChild(search);
    var list = el("div"); box.appendChild(list);
    function draw() {
      var needle = search.value.trim().toLowerCase();
      list.textContent = "";
      var shown = S.trees.filter(function (t) { return !needle || (t.common + " " + t.sci + " " + t.family + " " + (t.sanskrit || "")).toLowerCase().indexOf(needle) >= 0; });
      if (!shown.length) { list.appendChild(el("p", "muted", "No trees match these filters in the selected region.")); return; }
      shown.slice(0, 60).forEach(function (t) { list.appendChild(treeItem(t)); });
      if (shown.length > 60) { list.appendChild(el("p", "small muted", "Showing the first 60 of " + shown.length + ". Use the search box or download the CSV for all.")); }
    }
    search.addEventListener("input", draw);
    draw();
  }

  function treeItem(t) {
    var outer = el("div", "tree");
    var line = el("div", "row"); outer.appendChild(line);
    if (t.photo) { var im = el("img", "tphoto"); im.src = t.photo; im.alt = ""; im.loading = "lazy"; line.appendChild(im); }
    var row = el("div", "body"); line.appendChild(row);
    var top = el("div", "top2");
    var left = el("div");
    var a = el("a", null, t.common); a.href = "/species/" + t.id; left.appendChild(a);
    left.appendChild(el("em", null, t.sci + (t.sanskrit ? " · " + t.sanskrit : "")));
    top.appendChild(left); top.appendChild(badge(t.status)); row.appendChild(top);
    var fit = el("div", "fit"); var p = el("progress"); p.max = 100; p.value = t.fit; fit.appendChild(p);
    fit.appendChild(el("span", null, "fit " + t.fit + "%")); row.appendChild(fit);
    var tags = el("div", "tags");
    tags.appendChild(el("span", "tag", t.family));
    if (t.endemic) { tags.appendChild(el("span", "tag endemic", "endemic")); }
    if (t.introduced) { tags.appendChild(el("span", "tag intro", "introduced")); }
    if (t.elev_ok === true) { tags.appendChild(el("span", "tag", "fits elevation")); }
    if (t.elev_ok === false) { tags.appendChild(el("span", "tag intro", "other elevation")); }
    if (t.climate_ok !== null && t.climate_ok !== undefined) {
      tags.appendChild(el("span", t.climate_ok >= 0.7 ? "tag" : "tag intro", "climate " + Math.round(t.climate_ok * 100) + "%"));
    }
    t.uses.forEach(function (u) { tags.appendChild(el("span", "tag ayur", u)); });
    tags.appendChild(el("span", "tag", t.height + " m"));
    tags.appendChild(el("span", "tag", t.leaf));
    if (!S.plot) { tags.appendChild(el("span", "tag", t.states_in_region + " of " + S.selected.length + " states")); }
    row.appendChild(tags);
    if (t.habitats && t.habitats.length) { row.appendChild(el("div", "small muted", t.habitats.join(" · "))); }
    return outer;
  }

  // ---------------------------------------------------------------- top states list
  function renderTop() {
    var box = $("p-top"); box.textContent = "";
    var names = Object.keys(S.stats).sort(function (a, b) { return S.stats[b][S.metric] - S.stats[a][S.metric] || a.localeCompare(b); }).slice(0, 6);
    names.forEach(function (n) {
      var b = el("button", "chip", n + " · " + S.stats[n][S.metric]); b.type = "button";
      b.style.border = "0"; b.style.cursor = "pointer";
      b.addEventListener("click", function () { setSelection([n]); });
      box.appendChild(b);
    });
    box.appendChild(el("p", "small muted", "Ranked by: " + METRIC_LABEL[S.metric].toLowerCase()));
  }

  // ---------------------------------------------------------------- species finder
  function findSpecies(label) {
    var id = S.names[label];
    if (!id) { return; }
    fetchJSON("/api/species/" + id + "/states").then(function (d) {
      var set = {};
      d.states.forEach(function (s) { set[s.state] = s; });
      S.finder = { id: id, states: set, info: d };
      restyle(); writeHash(); renderFinder();
    });
  }
  function renderFinder() {
    var box = $("p-finder");
    if (!S.finder) { box.hidden = true; return; }
    var d = S.finder.info;
    box.hidden = false; box.textContent = "";
    var h = el("h2"); h.appendChild(document.createTextNode("Where it grows ")); h.appendChild(srcChip("pg", "species_distribution")); box.appendChild(h);
    var line = el("div"); line.appendChild(el("strong", null, d.species.common + " ")); line.appendChild(badge(d.species.status));
    line.appendChild(el("em", null, "  " + d.species.sci)); box.appendChild(line);
    box.appendChild(el("p", "small muted", "Purple dashed outlines mark the " + d.states.length + " state(s) where it is recorded."));
    var chips = el("div");
    d.states.forEach(function (s) { chips.appendChild(el("span", "chip", s.state + " (" + s.abundance.toLowerCase() + ", " + s.nativity.toLowerCase() + ")")); });
    box.appendChild(chips);
    var acts = el("div"); acts.style.cssText = "display:flex;gap:6px;margin:8px 0 12px;flex-wrap:wrap";
    var sel = el("button", "btn small", "Select these states"); sel.type = "button";
    sel.addEventListener("click", function () { setSelection(d.states.map(function (s) { return s.state; })); });
    var page = el("a", "btn small ghost", "Species page"); page.href = "/species/" + d.species.id;
    var clr = el("button", "btn small ghost", "Clear"); clr.type = "button";
    clr.addEventListener("click", function () { S.finder = null; $("finder").value = ""; box.hidden = true; restyle(); writeHash(); });
    acts.appendChild(sel); acts.appendChild(page); acts.appendChild(clr); box.appendChild(acts);
    box.appendChild(el("hr"));
  }

  // ---------------------------------------------------------------- start up
  function wireUI() {
    $("btn-click").addEventListener("click", function () { setMode("click"); });
    $("btn-draw").addEventListener("click", function () { setMode(S.mode === "draw" ? "click" : "draw"); });
    $("btn-clear").addEventListener("click", clearAll);
    $("metric").addEventListener("change", function () { S.metric = this.value; restyle(); renderTop(); });
    $("show-obs").addEventListener("change", function () {
      if (this.checked) { S.obsGroup.addTo(S.map); } else { S.map.removeLayer(S.obsGroup); }
    });
    $("finder").addEventListener("change", function () { if (this.value) { findSpecies(this.value); } });
    ["f-habitat", "f-leaf", "f-maxh", "f-use", "f-native", "f-threatened", "f-endemic"].forEach(function (id) { $(id).addEventListener("input", scheduleLoad); $(id).addEventListener("change", scheduleLoad); });
    $("f-status").addEventListener("change", scheduleLoad);
  }

  function parsePlot(text) {                      // "lat,lng;lat,lng;..."  (Replantio format)
    var pts = [];
    text.split(";").forEach(function (pair) {
      var m = pair.split(",");
      var lat = parseFloat(m[0]), lng = parseFloat(m[1]);
      if (isFinite(lat) && isFinite(lng) && lat > -90 && lat < 90 && lng > -180 && lng < 180) { pts.push([lat, lng]); }
    });
    if (pts.length === 1) { pts = squareAround(L.latLng(pts[0][0], pts[0][1]), 1); }
    return pts.length >= 3 ? pts : null;
  }
  function applyHash() {
    var p = new URLSearchParams(location.hash.slice(1));
    var sp = p.get("species");
    if (sp && /^\d+$/.test(sp)) {
      var label = Object.keys(S.names).filter(function (k) { return String(S.names[k]) === sp; })[0];
      if (label) { $("finder").value = label; findSpecies(label); }
    }
    var plot = p.get("p");
    if (plot) { var pts = parsePlot(plot); if (pts) { applyPlot(pts); return; } }
    var st = p.get("states");
    if (st) { setSelection(st.split(",")); }
  }

  document.addEventListener("DOMContentLoaded", function () {
    if (typeof L === "undefined") { setStatus("The map library could not be loaded (it needs an Internet connection)."); return; }
    S.map = L.map("map", { zoomSnap: 0.25, minZoom: 4, maxZoom: 18 }).setView([22.8, 80.5], 4.6);
    // Base maps. Esri's public street map is the default. OpenStreetMap's own tile servers reject some browsers with
    // "403 Access blocked" under their tile usage policy (the error tile is a valid image, so it cannot be detected and
    // replaced automatically), and CARTO's free tiles now need an API key, so OpenStreetMap is only an option here.
    var esriAttr = "Tiles &copy; Esri &mdash; Esri, HERE, Garmin, OpenStreetMap contributors, and the GIS user community";
    function esri(service) {
      return L.tileLayer("https://server.arcgisonline.com/ArcGIS/rest/services/" + service + "/MapServer/tile/{z}/{y}/{x}",
        { maxZoom: 18, attribution: esriAttr });
    }
    var street = esri("World_Street_Map");
    var topo = esri("World_Topo_Map");
    var sat = esri("World_Imagery");
    var osm = L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png",
      { maxZoom: 19, referrerPolicy: "origin", attribution: "&copy; OpenStreetMap contributors" });
    street.addTo(S.map);
    L.control.layers({ "Street map (Esri)": street, "Topographic (Esri)": topo, "Satellite (Esri)": sat, "OpenStreetMap": osm },
                     null, { position: "topright", collapsed: true }).addTo(S.map);
    var legend = L.control({ position: "bottomleft" });
    legend.onAdd = function () { legendDiv = el("div", "legend"); return legendDiv; };
    legend.addTo(S.map);
    setStatus("Loading map data...");
    Promise.all([fetchJSON("/static/data/india_states.geojson"), fetchJSON("/api/map.json"), fetchJSON("/api/species_names")]).then(function (r) {
      var geo = r[0], data = r[1], names = r[2];
      data.states.forEach(function (s) { S.stats[s.state] = s; });
      buildIndex(geo);
      var dl = $("names");
      names.forEach(function (n) {
        var label = n.common + " (" + n.sci + ")"; S.names[label] = n.id;
        var o = document.createElement("option"); o.value = label; dl.appendChild(o);
      });
      S.geo = L.geoJSON(geo, {
        style: styleFor,
        onEachFeature: function (f, layer) {
          var name = dbName(f.properties.ST_NM);
          S.layers[name] = layer;
          layer.bindTooltip(function () {
            var st = S.stats[name];
            return name + (st ? " · " + st[S.metric] + " " + (S.metric === "species" ? "species" : S.metric === "threatened" ? "threatened" : "endemic") : " · no data yet");
          }, { sticky: true, className: "vk" });
          layer.on("mouseover", function () { if (S.mode === "click" && S.selected.indexOf(name) < 0) { layer.setStyle({ weight: 2.5, color: "#16382c" }); } });
          layer.on("mouseout", function () { S.geo.resetStyle(layer); layer.setStyle(styleFor(f)); });
          layer.on("click", function (e) {
            if (S.mode !== "click") { return; }
            if (!known(name)) { setStatus(name + " has no species recorded in the database yet."); return; }
            toggle(name, e.originalEvent.shiftKey || e.originalEvent.ctrlKey || $("multi").checked);
          });
        }
      }).addTo(S.map);
      drawObservations(data.observations);
      wireDrawing(); wireUI(); updateLegend(); renderTop();
      S.map.on("zoomend", function () { if (S.geo) { S.geo.setStyle(styleFor); } });
      setStatus(data.states.length + " states and territories with data, " + data.observations.length + " field observations." +
                (data.mongo_ok ? "" : " (MongoDB is not reachable.)"));
      applyHash();
      window.addEventListener("hashchange", applyHash);           // links such as /map#p=... work on an open map too
    }).catch(function () { setStatus("The map data could not be loaded."); });
  });
})();
