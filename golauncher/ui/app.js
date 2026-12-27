"use strict";
const $ = (id) => document.getElementById(id);
let S = {};          // dil metinleri
let st = null;       // son durum
let view = "home";
let selSlot = null;
let lastErr = 0;
let errInit = false;
let modalOpen = false;
// The moving background is a matter of taste and of this PC, so it is kept here and not in the settings of the game.
let bgMove = !matchMedia("(prefers-reduced-motion: reduce)").matches;
try { const v = localStorage.getItem("bg"); if (v) bgMove = v === "move"; } catch (e) { /* no storage */ }

const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
function t(key, params) {
  const lang = (st && st.lang) || "tr";
  let s = (S[lang] && S[lang][key]) || (S.en && S.en[key]) || key;
  for (const k in params || {}) s = s.split("{" + k + "}").join(params[k]);
  return s;
}
async function api(path, body) {
  const r = await fetch("/api/" + path, { method: "POST", headers: { "Content-Type": "application/json", "X-Coop": "1" }, body: JSON.stringify(body || {}) });
  return r.json();
}

// ---------------------------------------------------------------- modal
let ruleSet = null; // the rules shown in the open window
function drawRules() {
  $("r-size").value = ruleSet.battle_size;
  $("r-size-v").textContent = ruleSet.battle_size;
  $("r-size").style.setProperty("--p", (ruleSet.battle_size - 100) / 4 + "%");
  document.querySelectorAll(".seg").forEach((el) => {
    el.innerHTML = el.dataset.values.split(",").map((v) => `<button type="button" data-v="${v}" aria-pressed="${ruleSet[el.dataset.rule] === +v}">${esc(t(el.dataset.key + "_" + v))}</button>`).join("");
  });
}

function modal({ title, text, input, ok, cancel, password, creation, rules }) {
  return new Promise((resolve) => {
    modalOpen = true;
    $("test-label").hidden = !creation || !st.test_build;
    $("rules-form").hidden = !rules;
    $("rule-world").hidden = !creation; // v56: a world is made once
    $("rule-cheats").hidden = !st.test_build; // v54d: not in the public release
    document.querySelector(".dialog").classList.toggle("wide", !!rules);
    if (rules) { ruleSet = Object.assign({}, rules, { loot: rules.loot || 100, soldier: rules.soldier || 1, bandit_scale: rules.bandit_scale || 100, campaign_ai: rules.campaign_ai || 2, combat_ai: rules.combat_ai || 2, time_speed: rules.time_speed || 100, world_kind: creation ? 0 : rules.world_kind || 0, cheats: rules.cheats || 0 }); drawRules(); }
    $("test-mode").checked = false;
    $("m-title").textContent = title || "";
    $("m-text").textContent = text || "";
    const inp = $("m-input");
    inp.hidden = !input;
    inp.type = password ? "password" : "text";
    inp.value = "";
    $("m-ok").textContent = ok || t("btn_ok");
    $("m-cancel").textContent = cancel || t("btn_cancel");
    $("m-cancel").hidden = cancel === false;
    $("modal").hidden = false;
    (input ? inp : $("m-ok")).focus();
    const done = (v) => {
      $("modal").hidden = true; modalOpen = false;
      $("m-ok").onclick = $("m-cancel").onclick = inp.onkeydown = null;
      resolve(v);
    };
    $("m-ok").onclick = () => done(input ? inp.value : true);
    $("m-cancel").onclick = () => done(null);
    inp.onkeydown = (e) => { if (e.key === "Enter") done(inp.value); if (e.key === "Escape") done(null); };
  });
}
const confirmBox = (text, ok) => modal({ title: t("title"), text, ok });
const alertBox = (text) => modal({ title: t("err_title"), text, cancel: false });

// ---------------------------------------------------------------- cizim
function applyTexts() {
  document.querySelectorAll("[data-t]").forEach((el) => { el.textContent = t(el.dataset.t); });
  document.documentElement.lang = st && st.lang === "cns" ? "zh-Hans" : (st && st.lang) || "tr";
}

function relTime(sec) {
  if (!sec) return t("never");
  const d = new Date(sec * 1000);
  return d.toLocaleDateString() + " " + d.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
}

function renderWorlds() {
  const ws = st.worlds || [];
  if (selSlot === null || !ws.some((w) => w.slot === selSlot)) selSlot = ws.length ? ws[0].slot : null;
  const html = ws.map((w) => `<li data-slot="${w.slot}" class="${w.slot === selSlot ? "sel" : ""}">
      <span class="nm">${esc(w.name)}${w.has_save ? "" : `<span class="tag new">${esc(t("never"))}</span>`}</span>
      <span class="meta">${esc(w.last ? relTime(w.last) : "")}</span></li>`).join("");
  const el = $("worlds");
  if (el.dataset.h !== html) { el.innerHTML = html; el.dataset.h = html; }
  const w = ws.find((x) => x.slot === selSlot);
  const busy = st.busy || !st.steam_ready;
  $("btn-host-go").disabled = busy || !w;
  $("btn-del-world").disabled = busy || !w;
  $("btn-new-world").disabled = ws.length >= st.world_max;
  $("btn-host-go").textContent = w && w.has_save ? t("btn_continue") : t("btn_new_game");
  $("btn-rules").disabled = !w;
  const r = w && w.rules;
  const sum = !w ? esc(t("err_select_world")) : !r ? esc(t("rules_old")) : [
    ["rule_battle_size", r.battle_size], ["rule_combat_speed", t("speed_" + r.combat_speed)], ["rule_player_damage", t("damage_" + r.player_damage)],
    ["rule_friendly_fire", t("fire_" + r.friendly_fire)], ["rule_lord_help", t("help_" + r.lord_help)], ["rule_loot", t("loot_" + (r.loot || 100))],
    ["rule_soldier", t("soldier_" + (r.soldier || 1))], ["rule_bandit_scale", t("bandit_" + (r.bandit_scale || 100))],
    ["rule_campaign_ai", t("ai_" + (r.campaign_ai || 2))], ["rule_combat_ai", t("ai_" + (r.combat_ai || 2))],
    ["rule_world", t("world_kind_" + (r.world_kind || 0))], ["rule_time_speed", t("time_" + (r.time_speed || 100))],
    ["rule_map_speed", t("map_speed_" + (r.map_speed || 1))], ["rule_map_speed_who", t("map_speed_who_" + (r.map_speed_who || 1))],
    ["rule_start", t("start_roles_" + (r.start_roles || 1))], ["rule_more", t("more_players_" + (r.more_players || 1))],
    ["rule_cheats", t("cheats_" + (r.cheats || 0))],
  ].filter(([k]) => k !== "rule_cheats" || st.test_build).map(([k, v]) => `<div><span>${esc(t(k))}</span><b>${esc(v)}</b></div>`).join("");
  const box = $("rules-sum");
  if (box.dataset.h !== sum) { box.innerHTML = sum; box.dataset.h = sum; }
}

function renderFriends() {
  const fr = (st.friends || []);
  const html = fr.length ? fr.map((f) => `<li><span><span class="nm">${esc(f.name)}</span><br><span class="st ${f.state ? "on" : ""}">${esc(f.state ? t("online") : t("offline"))}</span></span>
      <button class="btn small" data-inv="${f.id}">${esc(t("btn_invite"))}</button></li>`).join("")
    : `<li class="empty">${esc(t("no_friends"))}</li>`;
  const el = $("friends");
  if (el.dataset.h !== html) { el.innerHTML = html; el.dataset.h = html; }
}

function renderRooms() {
  const near = st.lan_rooms || [];
  const all = near.concat((st.lobbies || []).filter((l) => !near.some((n) => n.id === l.id)));
  const want = $("room-text").value.trim().toLowerCase();
  const free = $("room-open").checked;
  const ls = all.filter((l) => (!want || (l.name + " " + l.host).toLowerCase().includes(want)) && (!free || (!l.locked && l.members < l.max)))
    .sort((a, b) => !!b.lan - !!a.lan || b.members - a.members || a.name.localeCompare(b.name));
  $("room-text").placeholder = t("room_find");
  const html = ls.map((l) => `<tr><td><b>${esc(l.name)}</b>${l.lan ? ` <span class="tag lan">LAN</span>` : ""}${l.cheats ? ` <span class="tag cheat">${esc(t("badge_cheats"))}</span>` : ""}${l.version && l.version !== "step4" ? ` <span class="tag">${esc(l.version)}</span>` : ""}</td>
      <td>${esc(l.host)}</td><td>${l.members}/${l.max}</td><td>${l.locked ? "🔒 " + esc(t("yes")) : ""}</td>
      <td><button class="btn small primary" data-join="${l.id}" ${st.busy ? "disabled" : ""}>${esc(t("btn_join_go"))}</button></td></tr>`).join("");
  const el = $("rooms");
  if (el.dataset.h !== html) { el.innerHTML = html; el.dataset.h = html; }
  $("no-rooms").hidden = ls.length > 0;
  $("no-rooms").textContent = t(all.length ? "room_none" : st.lan_busy ? "lan_searching" : st.lan_asked ? "lan_none" : "no_rooms");
  $("btn-lan").disabled = st.busy || !st.steam_ready || !!st.lan_busy;
  $("btn-lan").textContent = t(st.lan_busy ? "lan_searching" : "btn_lan");
  $("btn-refresh").disabled = st.busy || !st.steam_ready;
}

function render() {
  if (!st) return;
  applyTexts();
  $("lang").value = st.lang;
  $("direct").checked = !!st.direct;
  $("lan").checked = !!st.lan;

  const ps = $("pill-steam");
  ps.className = "pill " + (st.steam_ready ? "ok" : st.steam_error ? "err" : "warn");
  $("build").textContent = st.build || "";
  ps.lastChild.textContent = st.steam_ready ? st.persona : st.steam_error ? t("steam_off") : t("steam_wait");
  const pn = $("pill-net");
  pn.hidden = !st.steam_ready;
  const netOk = st.relay >= 100 || st.relay === 1;
  pn.className = "pill " + (netOk ? "ok" : "warn");
  pn.lastChild.textContent = netOk ? t("net_ok") : t("net_wait");

  let v = view;
  if (st.setup_error) v = "setup";
  else if (st.hosting) v = "host";
  else if (st.joined) v = "join";
  document.body.dataset.view = v;
  for (const id of ["home", "host", "join", "setup"]) $("v-" + id).hidden = id !== v;
  $("go-host").disabled = $("go-join").disabled = !st.steam_ready;
  document.querySelectorAll(".back").forEach((b) => (b.hidden = st.hosting || st.joined));

  if (v === "setup") {
    $("setup-msg").textContent = t(st.setup_error, {file: st.setup_file || ""}) + (st.root ? "\n\n" + st.root : "");
    $("setup-root").placeholder = t("setup_root_hint");
  }
  if (v === "host") {
    $("host-setup").hidden = st.hosting;
    $("host-live").hidden = !st.hosting;
    if (st.hosting) {
      const w = (st.worlds || []).slice().sort((a, b) => b.last - a.last)[0];
      $("live-world").textContent = w ? w.name : "";
      $("battle-count").textContent = st.battles + " / " + st.battle_max;
      $("btn-stop").disabled = st.busy;
      $("btn-play").disabled = st.waiting || st.busy;
      $("btn-pause").disabled = st.waiting || st.busy;
      $("btn-pause").textContent = t(st.paused ? "btn_resume_map" : "btn_pause_map");
      $("btn-pause").classList.toggle("primary", !!st.paused);
      renderFriends();
    } else renderWorlds();
  }
  if (v === "join") {
    $("join-list").hidden = st.joined;
    $("join-live").hidden = !st.joined;
    if (!st.joined) renderRooms();
  }

  // durum satiri
  const s = st.status || {};
  const sEl = $("status");
  sEl.className = "status " + (s.tone || "");
  $("status-text").textContent = t(s.key || "st_idle", s.params);
  sEl.querySelector(".spinner").hidden = !(st.busy || st.waiting);

  const log = $("log");
  if (!log.hidden) {
    const txt = (st.log || []).join("\n");
    if (log.textContent !== txt) { const end = log.scrollTop + log.clientHeight >= log.scrollHeight - 8; log.textContent = txt; if (end) log.scrollTop = log.scrollHeight; }
  }

  Bg.set(bgMove, !!st.game);
  $("bg-toggle").setAttribute("aria-pressed", bgMove);
  $("bg-toggle").lastElementChild.textContent = t(bgMove ? "bg_move" : "bg_still");

  // yeni hatalar
  const errs = st.errors || [];
  if (!errInit) { lastErr = errs.length; errInit = true; }
  if (errs.length > lastErr && !modalOpen) {
    const e = errs[lastErr]; lastErr++;
    alertBox(t(e.key, e.params));
  }
}

async function poll() {
  try {
    const r = await fetch("/api/state", { cache: "no-store" });
    st = await r.json();
    render();
    if (st.invite_locked) askRoomPassword(st.invite_locked);
  } catch (e) { /* baslatici kapaniyor */ }
  setTimeout(poll, 500);
}

// ---------------------------------------------------------------- eylemler
async function launchGame() {
  await api("game");
}

$("setup-root-apply").onclick = () => api("setup/root", {root: $("setup-root").value});

async function joinRoom(id, pw) {
  const r = await api("join", { id, password: pw || "" });
  if (r.result === "need_password") await askRoomPassword(id);
}

async function askRoomPassword(id) {
  const p = await modal({ title: t("ask_pass_title"), text: t("ask_pass"), input: true, password: true });
  if (p) joinRoom(id, p);
}

function bind() {
  $("bg-toggle").onclick = () => { bgMove = !bgMove; try { localStorage.setItem("bg", bgMove ? "move" : "still"); } catch (e) { /* no storage */ } render(); };
  $("direct").onchange = (e) => { st.direct = e.target.checked; api("direct", { on: e.target.checked }); };
  $("lan").onchange = (e) => { st.lan = e.target.checked; api("lan", { on: e.target.checked }); };
  $("btn-lan").onclick = () => { st.lan_busy = true; render(); api("lan/search"); };
  $("go-host").onclick = () => { view = "host"; render(); };
  $("go-join").onclick = () => { view = "join"; render(); api("refresh"); };
  document.querySelectorAll(".back").forEach((b) => (b.onclick = () => { view = "home"; render(); }));
  $("lang").onchange = async (e) => { await api("lang", { lang: e.target.value }); st.lang = e.target.value; render(); };
  $("r-size").oninput = (e) => { ruleSet.battle_size = +e.target.value; $("r-size-v").textContent = ruleSet.battle_size; e.target.style.setProperty("--p", (ruleSet.battle_size - 100) / 4 + "%"); };
  $("rules-form").onsubmit = (e) => e.preventDefault();
  $("rules-form").onclick = (e) => {
    const b = e.target.closest(".seg button");
    if (!b) return;
    ruleSet[b.parentNode.dataset.rule] = +b.dataset.v;
    b.parentNode.querySelectorAll("button").forEach((x) => x.setAttribute("aria-pressed", x === b));
  };
  $("btn-rules").onclick = async () => {
    const w = (st.worlds || []).find((x) => x.slot === selSlot);
    if (w && (await modal({ title: t("rules_title") + " · " + w.name, rules: w.rules || st.rules, ok: t("rules_save") }))) api("world/rules", { slot: w.slot, rules: ruleSet });
  };
  document.addEventListener("click", (e) => {
    if (!e.target.closest("#reports summary")) $("reports").open = false;
    if (!e.target.closest("#settings")) $("settings").open = false;
  });
  $("toggle-log").onclick = () => { $("log").hidden = !$("log").hidden; render(); };

  $("worlds").onclick = (e) => { const li = e.target.closest("li[data-slot]"); if (li) { selSlot = +li.dataset.slot; render(); } };
  $("worlds").ondblclick = () => $("btn-host-go").click();
  $("btn-new-world").onclick = async () => {
    const name = await modal({ creation: true, rules: st.rules, title: t("btn_new_world"), text: t("ask_world_name"), input: true, ok: t("btn_create") });
    if (name === null) return;
    const r = await api("world/new", { name, test_mode: $("test-mode").checked, rules: ruleSet });
    if (r.result === "ok") selSlot = r.slot;
  };
  $("btn-host-go").onclick = async () => {
    const w = (st.worlds || []).find((x) => x.slot === selSlot);
    if (!w) return;
    api("host", { slot: w.slot, new: !w.has_save, password: $("host-pass").value });
  };
  $("btn-del-world").onclick = async () => {
    const w = (st.worlds || []).find((x) => x.slot === selSlot);
    if (w && (await confirmBox(t("confirm_delete_world", { name: w.name }), t("btn_delete_world")))) api("world/delete", { slot: w.slot });
  };
  $("btn-play").onclick = $("btn-play2").onclick = launchGame;
  $("btn-pause").onclick = async () => { if (!st) return; const next = !st.paused; const r = await api("pause", { on: next }); if (r && r.result === "ok") { st.paused = next; render(); } };
  $("btn-stop").onclick = async () => { if (await confirmBox(t("confirm_close"), t("btn_stop_world"))) api("stop"); };
  $("btn-leave").onclick = () => api("leave");
  $("btn-refresh").onclick = () => api("refresh");
  $("friends").onclick = (e) => { const b = e.target.closest("[data-inv]"); if (b) api("invite", { id: b.dataset.inv }); };
  $("room-text").oninput = $("room-open").onchange = () => { if (st) renderRooms(); };
  $("rooms").onclick = (e) => { const b = e.target.closest("[data-join]"); if (b) joinRoom(b.dataset.join); };

  window.addEventListener("beforeunload", (e) => { if (st && st.hosting) { e.preventDefault(); e.returnValue = ""; } });
  window.addEventListener("pagehide", () => { fetch("/api/bye", { method: "POST", keepalive: true, headers: { "Content-Type": "application/json", "X-Coop": "1" }, body: "{}" }); });
  document.addEventListener("contextmenu", (e) => { if (!e.target.closest("#log")) e.preventDefault(); });
}

(async function start() {
  S = await (await fetch("/api/strings")).json();
  bind();
  Bg.start($("bg"), new Image());
  poll();
})();
