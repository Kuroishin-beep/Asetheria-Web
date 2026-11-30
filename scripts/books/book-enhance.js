/* Asetheria codex books: search dropdown, one part per page, paged tables and card lists.
   Injected into public/books/*.html by scripts/books/inject.py (between the ASE-ENHANCE markers). */
(function () {
  "use strict";
  var parts = [].slice.call(document.querySelectorAll("section.part[id]"));
  if (!parts.length) return;
  var ROWS = 20, CARDS = 24;

  function esc(s) { return String(s == null ? "" : s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); }
  function norm(s) { return String(s || "").normalize("NFKD").replace(/[̀-ͯ]/g, "").replace(/['’‘`]/g, "").toLowerCase(); }
  function firstText(el) {
    var h = el.matches("h2,h3,h4,h5") ? el : el.querySelector("h2, h3, h4, h5");
    if (!h) return "";
    var t = "";
    for (var i = 0; i < h.childNodes.length; i++) { var n = h.childNodes[i]; if (n.nodeType === 3 || (n.nodeType === 1 && n.tagName !== "SMALL" && n.tagName !== "SPAN")) t += n.textContent; }
    return (t || h.textContent).replace(/\s+/g, " ").trim();
  }
  function partTitle(p) { var h = p.querySelector("h2"); return h ? h.textContent.replace(/\s+/g, " ").trim() : p.id; }

  // ------------------------------------------------------------------ paging of long lists
  var pagers = [];
  function makePager(host, items, size, label) {
    if (items.length <= size) return;
    var pages = Math.ceil(items.length / size), page = 0, all = false;
    var bar = document.createElement("div");
    bar.className = "ase-pager";
    bar.setAttribute("role", "navigation");
    bar.setAttribute("aria-label", label + " pages");
    host.parentNode.insertBefore(bar, host.nextSibling);
    function render() {
      items.forEach(function (it, i) { it.hidden = !all && Math.floor(i / size) !== page; });
      var html = '<button type="button" data-p="prev"' + (all || page === 0 ? " disabled" : "") + '>‹ Prev</button>';
      for (var p = 0; p < pages; p++) {
        if (pages > 9 && p > 1 && p < pages - 2 && Math.abs(p - page) > 1) { if (p === 2 || p === pages - 3) html += '<span class="gap">…</span>'; continue; }
        html += '<button type="button" data-p="' + p + '"' + (!all && p === page ? ' aria-current="page" class="cur"' : "") + ">" + (p + 1) + "</button>";
      }
      html += '<button type="button" data-p="next"' + (all || page === pages - 1 ? " disabled" : "") + ">Next ›</button>";
      html += '<button type="button" data-p="all" class="all">' + (all ? "Show pages" : "Show all " + items.length) + "</button>";
      html += '<span class="count">' + (all ? items.length + " " + label : (page * size + 1) + " to " + Math.min(items.length, (page + 1) * size) + " of " + items.length + " " + label) + "</span>";
      bar.innerHTML = html;
    }
    bar.addEventListener("click", function (e) {
      var b = e.target.closest("button"); if (!b || b.disabled) return;
      var v = b.getAttribute("data-p");
      if (v === "prev") page--; else if (v === "next") page++; else if (v === "all") all = !all; else { page = +v; all = false; }
      render();
      var top = host.getBoundingClientRect().top;
      if (top < 0) host.scrollIntoView({ block: "start" });
    });
    render();
    pagers.push({ items: items, reveal: function (el) { var i = items.findIndex(function (it) { return it === el || it.contains(el); }); if (i >= 0 && !all && Math.floor(i / size) !== page) { page = Math.floor(i / size); render(); } } });
  }
  parts.forEach(function (part) {
    part.querySelectorAll("table").forEach(function (t) {
      if (t.closest("#bestiary-app, #spellbook-app")) return;
      var body = t.tBodies[0]; if (!body) return;
      makePager(t.closest(".table-wrap") || t, [].slice.call(body.rows), ROWS, "rows");
    });
    part.querySelectorAll(".cards").forEach(function (c) {
      if (c.closest("#bestiary-app, #spellbook-app")) return;
      var kids = [].slice.call(c.children).filter(function (k) { return /^(ARTICLE|DIV|SECTION)$/.test(k.tagName); });
      makePager(c, kids, CARDS, "cards");
    });
  });

  // ------------------------------------------------------------------ one part per page
  var current = null;
  parts.forEach(function (p, i) {
    var bar = document.createElement("nav");
    bar.className = "ase-partnav";
    bar.setAttribute("aria-label", "Previous and next part");
    var prev = parts[i - 1], next = parts[i + 1];
    bar.innerHTML = (prev ? '<a class="prev" href="#' + prev.id + '">‹ ' + esc(partTitle(prev)) + "</a>" : "<span></span>") +
      '<span class="where">Part ' + (i + 1) + " of " + parts.length + "</span>" +
      (next ? '<a class="next" href="#' + next.id + '">' + esc(partTitle(next)) + " ›</a>" : "<span></span>");
    p.appendChild(bar);
  });
  function show(part) {
    if (current === part) return;
    parts.forEach(function (p) { p.hidden = p !== part; });
    current = part;
    document.querySelectorAll("#nav a.ase-cur").forEach(function (a) { a.classList.remove("ase-cur"); });
    var a = document.querySelector('#nav a[href="#' + part.id + '"]'); if (a) a.classList.add("ase-cur");
  }
  function go() {
    var id = decodeURIComponent(location.hash.slice(1));
    var el = id ? document.getElementById(id) : null;
    var part = el ? (el.matches("section.part") ? el : el.closest("section.part[id]")) : null;
    show(part || current || parts[0]);
    if (el) {
      pagers.forEach(function (pg) { pg.reveal(el); });
      var d = el.closest("details"); if (d) d.open = true;
      requestAnimationFrame(function () { el.scrollIntoView({ block: "start" }); });
    } else if (!id) window.scrollTo(0, 0);
  }
  window.addEventListener("hashchange", go);

  // ------------------------------------------------------------------ search dropdown
  var input = document.getElementById("jump");
  if (input) {
    input.removeAttribute("list");
    input.setAttribute("autocomplete", "off");
    input.setAttribute("role", "combobox");
    input.setAttribute("aria-expanded", "false");
    input.setAttribute("aria-controls", "ase-jump-menu");
    input.placeholder = "Search places, people, houses, gods…";
    var KIND = { city: "city", town: "town", village: "village", dist: "district", house: "house", champ: "champion", ruler: "ruler", god: "god",
      order: "order", site: "site", sys: "system", item: "item", heir: "heirloom", relic: "relic", arc: "arc", wild: "wilds", tbl: "table",
      folk: "folklore", myth: "myth", origin: "origin", muster: "foe", faction: "faction", rival: "company", handout: "handout", temples: "temples", beast: "creature" };
    var index = [], seen = {};
    document.querySelectorAll("section.part[id] [id]").forEach(function (el) {
      if (!el.matches("section, article, div.card, h3, h4")) return;
      if (el.closest("#bestiary-app, #spellbook-app") && !el.matches("section.place")) return;
      var label = firstText(el); if (!label || label.length > 90) return;
      var pre = el.id.split("-")[0];
      var kind = KIND[pre] || (el.classList.contains("district") ? "district" : el.classList.contains("house") ? "house" : el.classList.contains("champ") ? "champion" : el.classList.contains("system") ? "system" : "");
      var key = label + "|" + kind; if (seen[key]) return; seen[key] = 1;
      var part = el.closest("section.part[id]");
      index.push({ id: el.id, label: label, n: norm(label), kind: kind, part: part ? partTitle(part) : "" });
    });
    parts.forEach(function (p) { index.push({ id: p.id, label: partTitle(p), n: norm(partTitle(p)), kind: "part", part: "" }); });

    var menu = document.createElement("div");
    menu.id = "ase-jump-menu";
    menu.className = "ase-menu";
    menu.setAttribute("role", "listbox");
    menu.hidden = true;
    input.parentNode.insertBefore(menu, input.nextSibling);
    var results = [], active = -1;

    function score(item, q, words) {
      if (item.n === q) return 0;
      if (item.n.indexOf(q) === 0) return 1;
      if (new RegExp("\\b" + q.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")).test(item.n)) return 2;
      if (item.n.indexOf(q) >= 0) return 3;
      if (words.every(function (w) { return item.n.indexOf(w) >= 0; })) return 4;
      return -1;
    }
    function highlight(label, q) {
      var i = norm(label).indexOf(q);
      if (i < 0) return esc(label);
      return esc(label.slice(0, i)) + "<mark>" + esc(label.slice(i, i + q.length)) + "</mark>" + esc(label.slice(i + q.length));
    }
    function render(q) {
      if (!q) { menu.hidden = true; input.setAttribute("aria-expanded", "false"); return; }
      var words = q.split(/\s+/).filter(Boolean), ranked = [];
      index.forEach(function (it) { var s = score(it, q, words); if (s >= 0) ranked.push([s, it.label.length, it]); });
      ranked.sort(function (a, b) { return a[0] - b[0] || a[1] - b[1]; });
      results = ranked.slice(0, 14).map(function (r) { return r[2]; });
      active = results.length ? 0 : -1;
      menu.innerHTML = results.length
        ? results.map(function (it, i) {
            return '<div class="opt' + (i === active ? " on" : "") + '" role="option" id="ase-opt-' + i + '" data-i="' + i + '"' + (i === active ? ' aria-selected="true"' : "") + ">" +
              '<span class="lab">' + highlight(it.label, q) + "</span>" + (it.kind ? '<span class="kind">' + esc(it.kind) + "</span>" : "") +
              (it.part ? '<span class="in">' + esc(it.part) + "</span>" : "") + "</div>";
          }).join("") + (ranked.length > results.length ? '<div class="more">' + (ranked.length - results.length) + " more: keep typing</div>" : "")
        : '<div class="none">Nothing called that. Try fewer letters.</div>';
      menu.hidden = false;
      input.setAttribute("aria-expanded", "true");
      input.setAttribute("aria-activedescendant", active >= 0 ? "ase-opt-" + active : "");
    }
    function move(d) {
      if (!results.length) return;
      active = (active + d + results.length) % results.length;
      menu.querySelectorAll(".opt").forEach(function (o, i) { o.classList.toggle("on", i === active); o.setAttribute("aria-selected", i === active ? "true" : "false"); });
      var o = menu.querySelector("#ase-opt-" + active); if (o) o.scrollIntoView({ block: "nearest" });
      input.setAttribute("aria-activedescendant", "ase-opt-" + active);
    }
    function pick(i) {
      var it = results[i]; if (!it) return;
      menu.hidden = true; input.value = ""; input.setAttribute("aria-expanded", "false");
      if (location.hash === "#" + it.id) go(); else location.hash = it.id;
    }
    input.addEventListener("input", function () { render(norm(input.value).trim()); });
    input.addEventListener("focus", function () { if (input.value) render(norm(input.value).trim()); });
    input.addEventListener("keydown", function (e) {
      if (e.key === "ArrowDown") { e.preventDefault(); if (menu.hidden) render(norm(input.value).trim()); else move(1); }
      else if (e.key === "ArrowUp") { e.preventDefault(); move(-1); }
      else if (e.key === "Enter") { e.preventDefault(); pick(active); }
      else if (e.key === "Escape") { menu.hidden = true; input.setAttribute("aria-expanded", "false"); }
    });
    menu.addEventListener("mousedown", function (e) { var o = e.target.closest(".opt"); if (o) { e.preventDefault(); pick(+o.getAttribute("data-i")); } });
    document.addEventListener("click", function (e) { if (e.target !== input && !menu.contains(e.target)) { menu.hidden = true; input.setAttribute("aria-expanded", "false"); } });
  }

  go();
})();
