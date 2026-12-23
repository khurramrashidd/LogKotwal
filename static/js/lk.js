/* LogKotwal front end: the case room, tool forms, chat, sharing and small helpers. */
(function () {
  "use strict";
  var PD = window.PD, U = window.PDUI, $ = U.$, $$ = U.$$, t = PD.i18n, esc = U.esc;
  function attr(s) { return esc(s).replace(/"/g, "&quot;"); }
  function json(id) { var e = document.getElementById(id); try { return e ? JSON.parse(e.textContent) : {}; } catch (x) { return {}; } }

  /* ---------------- tool forms: post to /do/<tool>, get a piece of HTML back */
  function send(name, data) {
    data.append("csrf", PD.csrf);
    return fetch("/do/" + name, { method: "POST", credentials: "same-origin", headers: { "X-CSRF": PD.csrf }, body: data })
      .then(function (r) { return r.json(); }).catch(function () { return { ok: false, error: t.fail }; });
  }
  document.addEventListener("submit", function (e) {
    var f = e.target.closest("[data-tool]"); if (!f) return; e.preventDefault();
    if (!f.checkValidity()) { f.reportValidity(); return; }
    if (f.classList.contains("busy")) return;
    var err = $("[data-err]", f), out = f.nextElementSibling, b = (e.submitter && $("span", e.submitter)) || $("button[type=submit] span", f), old = b && b.textContent, data = new FormData(f);
    f.classList.add("busy"); if (b) b.textContent = t.working; err.hidden = true;
    send(f.dataset.tool, data).then(function (j) {
      f.classList.remove("busy"); if (b) b.textContent = old;
      if (!j.ok) { err.textContent = j.error || t.fail; err.hidden = false; return; }
      out.innerHTML = j.html; out.scrollIntoView({ behavior: "smooth", block: "start" });
    });
  });

  /* ---------------- buttons */
  function copy(text) {
    var ok = function () { U.toast(t.copied); };
    if (navigator.clipboard && isSecureContext) navigator.clipboard.writeText(text).then(ok);
    else { var a = document.createElement("textarea"); a.value = text; document.body.appendChild(a); a.select(); document.execCommand("copy"); a.remove(); ok(); }
  }
  document.addEventListener("click", function (e) {
    var b = e.target.closest("button"); if (!b) return; var d = b.dataset;
    if ("copy" in d) copy(d.copy);
    else if ("copyText" in d) copy($("[data-copy-from]", b.closest(".answer")).innerText.trim());
    else if ("shareImage" in d) {
      b.disabled = true;
      fetch(d.shareImage).then(function (r) { if (!r.ok) throw new Error("image"); return r.blob(); }).then(function (x) {
        var file = new File([x], "LogKotwal.png", { type: "image/png" });
        if (navigator.canShare && navigator.canShare({ files: [file] })) return navigator.share({ files: [file], text: d.shareText });
        var a = document.createElement("a"); a.href = URL.createObjectURL(x); a.download = "LogKotwal.png"; a.click(); setTimeout(function () { URL.revokeObjectURL(a.href); }, 5000); copy(d.shareText);
      }).catch(function (x) { if (x && x.name !== "AbortError") U.toast(t.fail); }).finally(function () { b.disabled = false; });
    }
    else if ("fill" in d) { var ta = document.getElementById(d.fill); ta.value = json(d.from); ta.focus(); }
    else if ("pdf" in d) b.closest("form").submit();
    else if ("chatQ" in d) { $("[data-chat-form] textarea").value = b.textContent; $("[data-chat-form]").requestSubmit(); }
    else if ("preset" in d) preset(JSON.parse(d.preset));
  });

  /* ---------------- rule builder presets */
  function preset(p) {
    var f = $("[data-rule]"); f.elements.by.value = p.by; f.elements.all.value = p.all ? "1" : "0";
    $$(".cond", f).forEach(function (row, i) { var c = p.conditions[i] || ["", ">=", ""]; $("[name=field]", row).value = c[0]; $("[name=op]", row).value = c[1]; $("[name=n]", row).value = c[2]; });
    $$("[name=skip]", f).forEach(function (x) { x.checked = p.skip.indexOf(x.value) >= 0; });
  }

  /* ---------------- chat */
  var cf = $("[data-chat-form]");
  if (cf) cf.addEventListener("submit", function (e) {
    e.preventDefault(); var log = $("[data-chat-log]"), area = $("textarea", cf), msg = area.value.trim(); if (!msg || cf.classList.contains("busy")) return;
    var data = new FormData(cf), me = document.createElement("div"), bot = document.createElement("div");
    me.className = "msg msg-you"; me.dir = "auto"; me.textContent = msg; bot.className = "msg msg-bot typing"; bot.dir = "auto"; bot.textContent = t.working; log.append(me, bot); area.value = ""; cf.classList.add("busy"); bot.scrollIntoView({ block: "nearest" });
    send("chat", data).then(function (j) {
      bot.classList.remove("typing"); cf.classList.remove("busy"); if (!j.ok) { bot.textContent = j.error || t.fail; return; }
      bot.innerHTML = j.html + (j.crisis ? '<p><a class="btn btn-small" href="tel:14416">14416</a> <a class="btn btn-small btn-ghost" href="tel:112">112</a></p>' : '<p class="msg-meta">' + esc(j.by) + "</p>");
      bot.scrollIntoView({ block: "nearest", behavior: "smooth" });
    });
  });

  /* ---------------- contest board refresh */
  var board = $("[data-refresh]");
  if (board) setInterval(function () { if (!document.hidden) fetch(board.dataset.refresh, { credentials: "same-origin" }).then(function (r) { return r.ok ? r.text() : null; }).then(function (h) { if (h) board.innerHTML = h; }).catch(function () {}); }, 20000);

  /* ---------------- finished cases of people without an account stay in this browser */
  var res = json("case-result");
  if (res.id && !PD.signedIn) { var mine = U.store("lk_done") || []; if (!mine.some(function (r) { return r.id === res.id; })) U.store("lk_done", mine.concat([res]).slice(-60)); }
  var gl = $("[data-guest-list]");
  if (gl) { var rows = (U.store("lk_done") || []).slice().reverse(); if (rows.length) { gl.hidden = false; $("tbody", gl).innerHTML = rows.slice(0, 20).map(function (r) { return "<tr><td>" + esc(r.at) + "</td><td>" + esc(r.level) + "</td><td>" + esc(r.title) + "</td><td>" + esc(r.score) + "</td></tr>"; }).join(""); } }

  /* ================================================================== the case room */
  var room = $("[data-case]"); if (!room) return;
  var T = json("case-i18n"), gid = room.dataset.case, out = $("[data-case-out]"), names = [], proof = [], busy = false, KEY = "lk_case_" + gid, last = null;
  var saved = null; try { saved = JSON.parse(sessionStorage.getItem(KEY)); } catch (x) { /* private mode */ }
  if (saved) { names = saved.names; proof = saved.proof; }
  function keep() { try { sessionStorage.setItem(KEY, JSON.stringify({ names: names, proof: proof })); } catch (x) { /* private mode */ } }

  function act(tool, args, label) {
    if (busy) return Promise.resolve(null); busy = true; room.classList.add("busy");
    return U.postJSON("/case/" + gid + "/act", { tool: tool, args: args }).then(function (r) {
      busy = false; room.classList.remove("busy"); var j = r.j;
      if (j.steps_left != null) $("[data-steps]").textContent = j.steps_left;
      if (j.next) { location.href = j.next; return null; }
      if (!r.ok || !j.ok) { note(j.error || t.fail); return null; }
      if (label) { var li = document.createElement("li"); li.textContent = label; $("[data-history]").appendChild(li); }
      return j;
    }).catch(function () { busy = false; room.classList.remove("busy"); note(t.fail); return null; });
  }
  function note(text) { var p = document.createElement("p"); p.className = "flash flash-error"; p.textContent = text; $$(".flash-error", out).forEach(function (x) { x.remove(); }); out.prepend(p); p.scrollIntoView({ block: "nearest", behavior: "smooth" }); }
  function show(html) { out.innerHTML = html; if (innerWidth < 960) out.scrollIntoView({ behavior: "smooth", block: "start" }); }
  function clean(o) { var x = {}; Object.keys(o).forEach(function (k) { if (o[k] !== "" && o[k] != null) x[k] = o[k]; }); return x; }
  function size(n) { return n >= 1e6 ? (n / 1e6).toFixed(n >= 1e7 ? 0 : 1) + " MB" : n >= 1e3 ? Math.round(n / 1e3) + " KB" : n + " B"; }
  function link(v) { return !v || v === "-" ? "-" : '<button class="ent" type="button" data-look="' + attr(v) + '">' + esc(v) + "</button>"; }

  function countView(j, args) {
    if (!j.total) return show('<div class="card empty">' + esc(T.none) + "</div>");
    var ent = args.by === "ip" || args.by === "user", max = Math.max.apply(null, j.top.map(function (x) { return x.lines; }));
    show('<p class="small muted">' + j.total + " " + esc(T.lines) + ", " + j.groups + " " + esc(T.groups) + '</p><div class="card pad0"><div class="table-scroll"><table class="logtable counts"><thead><tr><th></th><th>' + [T.lines, T.failed, T.users, T.errors, T.size].map(esc).join("</th><th>") + "</th></tr></thead><tbody>" +
      j.top.map(function (x) { return '<tr><td dir="ltr">' + (ent ? link(x.value) : '<button class="ent plain" type="button" data-find="' + attr(x.value) + '" data-by="' + attr(args.by) + '">' + esc(x.value.length > 60 ? x.value.slice(0, 60) + "..." : x.value) + "</button>") + '<i class="spark" style="width:' + Math.max(3, 100 * x.lines / max) + '%"></i></td><td>' + x.lines + "</td><td>" + (x.failed_logins || "") + "</td><td>" + (x.users || "") + "</td><td>" + (x.errors || "") + "</td><td>" + size(x.bytes) + "</td></tr>"; }).join("") + "</tbody></table></div></div>");
  }
  function lineRow(x) {
    var on = proof.indexOf(x.id) >= 0;
    return '<tr class="' + (on ? "ticked" : "") + '"><td><label class="tick"><input type="checkbox" data-proof="' + attr(x.id) + '"' + (on ? " checked" : "") + ' aria-label="' + attr(T.tick + " " + x.id) + '"> ' + esc(x.id) + "</label></td><td>" + esc(x.time.slice(11)) + "</td><td>" + link(x.ip) + "</td><td>" + link(x.user) + '</td><td class="st st' + String(x.status)[0] + '">' + x.status + '</td><td class="what"><b>' + esc(x.method + " " + x.path) + "</b><small>" + esc(x.source + " · " + size(x.bytes) + " · " + x.agent) + (x.note ? "<br>" + esc(x.note) : "") + "</small></td></tr>";
  }
  function searchView(j, args) {
    last = args;
    if (!j.total) return show('<div class="card empty">' + esc(T.none) + "</div>");
    show('<p class="small muted">' + j.total + " " + esc(T.lines) + " · " + esc(T.page) + " " + j.page + "/" + j.pages + '</p><div class="card pad0"><div class="table-scroll"><table class="logtable lines" dir="ltr"><tbody>' + j.lines.map(lineRow).join("") + "</tbody></table></div></div>" + (j.page < j.pages ? '<p><button class="btn btn-small btn-ghost" type="button" data-more="' + (j.page + 1) + '">' + esc(T.next) + "</button></p>" : ""));
  }
  function lookView(j) {
    var v = j.ip || j.user, rows = j.ip ? [[T.type, j.type + ", " + j.network], [T.country, j.country], [T.first, j.first_seen_days_ago ? j.first_seen_days_ago + " " + T.days : T.today]] : [[T.role, j.role], [T.hours, j.usual_hours], [T.country, j.usual_country], [T.mfa, j.mfa ? T.yes : T.no]];
    rows.push([T.here, j.lines_here]); if (j.note) rows.push([T.note, j.note]);
    show('<div class="card look"><h3 dir="ltr">' + esc(v) + '</h3><dl class="kv">' + rows.map(function (r) { return "<dt>" + esc(r[0]) + '</dt><dd dir="auto">' + esc(r[1]) + "</dd>"; }).join("") + '</dl><div class="row"><button class="btn btn-small" type="button" data-lines="' + attr(v) + '" data-as="' + (j.ip ? "ip" : "user") + '">' + esc(T.show) + '</button><button class="btn btn-small btn-ghost" type="button" data-suspect="' + attr(v) + '">' + esc(T.suspect) + '</button><button class="btn btn-small btn-ghost" type="button" data-block="' + attr(v) + '">' + esc(T.block) + "</button></div></div>");
  }
  function isIp(v) { return /^[\d.]+$/.test(v) || v.indexOf(":") >= 0; }
  function doLook(v) { var ip = isIp(v); act(ip ? "lookup_ip" : "lookup_user", ip ? { ip: v } : { user: v }, T.lookup + ": " + v).then(function (j) { if (j) lookView(j); }); }
  function doSearch(args) { act("search", args, Object.keys(args).map(function (k) { return k + "=" + args[k]; }).join(", ") || "search").then(function (j) { if (j) searchView(j, args); }); }

  $$("[data-tab]").forEach(function (b) { b.addEventListener("click", function () {
    $$("[data-tab]").forEach(function (x) { x.classList.toggle("on-chip", x === b); x.setAttribute("aria-selected", x === b ? "true" : "false"); });
    $$("[data-form]").forEach(function (f) { f.hidden = f.dataset.form !== b.dataset.tab; });
  }); });
  $$("[data-form]").forEach(function (f) { f.addEventListener("submit", function (e) {
    e.preventDefault(); var a = {}; new FormData(f).forEach(function (v, k) { a[k] = String(v).trim(); }); a = clean(a);
    if (f.dataset.form === "count") act("count", a, "count " + Object.keys(a).map(function (k) { return k + "=" + a[k]; }).join(", ")).then(function (j) { if (j) countView(j, a); });
    else if (f.dataset.form === "search") doSearch(a);
    else if (f.dataset.form === "lookup") doLook(a.name);
    else act("calendar", {}, T.planned).then(function (j) { if (j) show('<div class="card"><h3>' + esc(T.planned) + '</h3><ul dir="ltr">' + j.entries.map(function (x) { return "<li>" + esc(x) + "</li>"; }).join("") + "</ul></div>"); });
  }); });

  function pins() {
    var chip = function (v, k) { return '<span class="pin" dir="ltr">' + esc(v) + '<button type="button" data-un="' + k + '" data-v="' + attr(v) + '" aria-label="x ' + attr(v) + '">&times;</button></span>'; };
    $("[data-names]").innerHTML = names.map(function (v) { return chip(v, "names"); }).join(""); $("[data-evidence]").innerHTML = proof.map(function (v) { return chip(v, "proof"); }).join(""); $("[data-ev-n]").textContent = proof.length; keep();
  }
  function addName(v) { v = v.trim(); if (v && names.indexOf(v) < 0 && names.length < 20) names.push(v); pins(); }
  room.addEventListener("click", function (e) {
    var b = e.target.closest("button"); if (!b) return; var d = b.dataset;
    if ("look" in d) doLook(d.look);
    else if ("find" in d) { var a = {}; if (d.by === "status") a.status = d.find; else if (d.by === "source") a.source = d.find; else if (d.by === "hour") { a.after = d.find; a.before = d.find.slice(0, 2) + ":59"; } else a.text = d.find.slice(0, 118); doSearch(a); }
    else if ("lines" in d) { var q = {}; q[d.as] = d.lines; doSearch(q); }
    else if ("more" in d) doSearch(Object.assign({}, last, { page: +d.more }));
    else if ("suspect" in d) { addName(d.suspect); U.toast(T.added); }
    else if ("block" in d) act("block", { name: d.block }, T.blocked + ": " + d.block).then(function (j) { if (j) { b.disabled = true; b.textContent = T.blocked; U.toast(j.message); act("brief", {}).then(function (k) { if (k) $("[data-total]").textContent = k.brief.lines; }); } });
    else if ("un" in d) { if (d.un === "names") names = names.filter(function (x) { return x !== d.v; }); else { proof = proof.filter(function (x) { return x !== d.v; }); $$('[data-proof="' + d.v + '"]').forEach(function (c) { c.checked = false; c.closest("tr").classList.remove("ticked"); }); } pins(); }
    else if ("addName" in d) { var i = b.parentNode.querySelector("input"); addName(i.value); i.value = ""; }
    else if ("hint" in d) { var f = new FormData(); f.append("gid", gid); b.disabled = true; send("hint", f).then(function (j) { if (!j.ok) return note(j.error); $("[data-steps]").textContent = j.steps_left; b.disabled = !j.left; var p = document.createElement("div"); p.className = "card hintbox"; p.innerHTML = "<b>" + esc(T.hint) + "</b><p>" + esc(j.text) + "</p>"; out.prepend(p); }); }
  });
  room.addEventListener("change", function (e) {
    var c = e.target; if (!c.dataset || !c.dataset.proof) return;
    if (c.checked && proof.length >= 12) { c.checked = false; U.toast(T.max); return; }
    proof = proof.filter(function (x) { return x !== c.dataset.proof; }); if (c.checked) proof.push(c.dataset.proof); proof.sort(); c.closest("tr").classList.toggle("ticked", c.checked); pins();
  });
  var vf = $("[data-verdict]"), add = $("[name=add]", vf);
  add.addEventListener("keydown", function (e) { if (e.key === "Enter") { e.preventDefault(); addName(add.value); add.value = ""; } });
  vf.elements.confidence.addEventListener("input", function () { $("[data-conf]").textContent = this.value + "%"; });
  vf.elements.kind.addEventListener("change", function () { var none = this.value === "none"; $$("[data-need-names]").forEach(function (x) { x.hidden = none; }); });
  vf.addEventListener("submit", function (e) {
    e.preventDefault(); if (add.value.trim()) { addName(add.value); add.value = ""; }
    var kind = vf.elements.kind.value, none = kind === "none", er = $("[data-verdict-err]"); er.hidden = true;
    if (!none && names.length && !proof.length && !confirm(T.sure)) return;
    if (busy) return; busy = true;
    U.postJSON("/case/" + gid + "/act", { tool: "verdict", args: { kind: kind, names: none ? [] : names, evidence: none ? [] : proof, confidence: vf.elements.confidence.value / 100 } }).then(function (r) {
      busy = false; if (r.j.next) { try { sessionStorage.removeItem(KEY); } catch (x) { /* private mode */ } location.href = r.j.next; return; }
      if (r.j.steps_left != null) $("[data-steps]").textContent = r.j.steps_left; er.textContent = r.j.error || t.fail; er.hidden = false;
    }).catch(function () { busy = false; er.textContent = t.fail; er.hidden = false; });
  });
  var fab = $(".verdict-fab");
  if ("IntersectionObserver" in window) new IntersectionObserver(function (r) { fab.hidden = r[0].isIntersecting; }).observe($("#verdict"));
  pins();
})();
