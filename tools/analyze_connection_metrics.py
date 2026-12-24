"""Summarize two Yayin4b launcher reports without subtracting different process clocks."""
import argparse
from collections import Counter, defaultdict
import json
import math
from pathlib import Path
import re
import statistics

MARKER = re.compile(r"\[COOP-(CONN|ROUTE|OBS|LINK|PERF)\]\s+(.*)")
FIELD = re.compile(r"\b([a-z_]+)=(-?\d+|[a-z_]+|[0-9a-f]{16})(?=\s|$)")


def fields(line):
    match = MARKER.search(line.replace("t ms=", "t_ms="))
    if not match:
        return None, {}
    return match[1], dict(FIELD.findall(match[2]))


def distribution(values):
    ordered = sorted(values)
    return {"n": len(ordered), "median_ms": statistics.median(ordered),
            "p95_ms": ordered[math.ceil(len(ordered) * .95) - 1], "max_ms": ordered[-1]}


def analyze(reports):
    samples = defaultdict(list)
    failures = Counter()
    counts = Counter()

    def add(role, label, value):
        if value >= 0:
            samples[(role, label)].append(value)

    def delta(role, label, later, earlier):
        if earlier is not None and later >= earlier:
            add(role, label, later - earlier)

    for report in reports:
        role = "unknown"
        section = "launcher"
        clients, servers = {}, {}
        scene_types, temperatures = {}, {}
        events = []
        # Classify by battle identity inside each report. Ambiguous reused IDs stay unclassified.
        for line in report.splitlines():
            if line.startswith("Role: "):
                role = line.split(": ", 1)[1]
            if line.startswith("== "):
                section = line
            marker, data = fields(line)
            if not data:
                continue
            events.append((section, marker, data))
            if marker == "LINK" and data.get("stage") in ("130", "133"):
                key = tuple(data.get(k) for k in ("slot", "bid", "gen"))
                table = scene_types if data["stage"] == "130" else temperatures
                value = data["kind"] if data["stage"] == "130" else ("cold" if data["code"] == "1" else "warm")
                table[key] = value if key not in table or table[key] == value else "mixed"
        active_role = role
        seen = set()
        for section, marker, data in events:
            record = (section, marker, tuple(sorted(data.items())))
            if record in seen:
                counts[(data.get("role", role), "duplicate_measurement")] += 1
                continue
            seen.add(record)
            try:
                if marker == "CONN":
                    active_role = data["role"]
                    event, code = data["event"], int(data["code"])
                    if event in ("lobby_create", "lobby_join", "lobby_join_attempt", "campaign_process_start", "campaign_ready", "campaign_recovery_ready"):
                        success = code == (1 if event.startswith("lobby_") else 0)
                        if success:
                            add(active_role, event, int(data["duration_ms"]))
                        else:
                            failures[(active_role, event, code)] += 1
                    if event == "steam_session_failed" or event.startswith("err_"):
                        failures[(active_role, event, code)] += 1
                    if event in ("session_start", "world_down", "world_up", "campaign_recovery_started"):
                        counts[(active_role, event)] += 1
                elif marker == "ROUTE":
                    event, code = data["event"], int(data["code"])
                    counts[(active_role, event)] += 1
                    if code:
                        failures[(active_role, event, code)] += 1
                    if event == "initial" and code == 0:
                        for key in ("elapsed_ms", "route_ms", "reply_ms", "auth_ms"):
                            add(active_role, "steam_" + key, int(data[key]))
                        reply, auth = int(data["reply_ms"]), int(data["auth_ms"])
                        if reply >= 0:
                            delta(active_role, "auth_after_first_reply", auth, reply)
                    elif event in ("authorized", "restored", "reauth_ok"):
                        add(active_role, event, int(data["elapsed_ms"]))
                elif marker == "OBS":
                    player_role = data["role"]
                    instance = (player_role, data["run"], data["attempt"], data["game"])
                    state = clients.setdefault(instance, {})
                    stamp, observed, stage = int(data["t_ms"]), int(data["observed_ms"]), int(data["stage"])
                    if stage == 101:
                        origin = state.get("return")
                        if origin is None and "entered" not in state:
                            add(player_role, "process_to_welcome_observed", observed)
                        else:
                            delta(player_role, "return_to_welcome", stamp, origin)
                        state["welcome"] = stamp
                    elif stage == 102:
                        state["hello"] = stamp
                    elif stage == 103:
                        delta(player_role, "hello_to_context", stamp, state.get("hello"))
                        state["context"] = stamp
                    elif stage == 104:
                        delta(player_role, "welcome_to_map_ready", stamp, state.get("welcome"))
                        if "return" in state:
                            delta(player_role, "return_to_map_ready", stamp, state.pop("return"))
                        elif "entered" not in state:
                            add(player_role, "process_to_map_ready_observed", observed)
                        state["entered"] = True
                        state["map_ready"] = stamp
                    elif stage == 105:
                        delta(player_role, "map_ready_to_first_click", stamp, state.get("map_ready"))
                    elif stage == 106:
                        failures[(player_role, "campaign_kick_or_timeout", int(data["code"]))] += 1
                        state.clear()
                    elif stage == 110:
                        key = tuple(data.get(k) for k in ("slot", "bid", "gen"))
                        if state.get("scene_key") is not None and "scene_ready" not in state:
                            counts[(player_role, "incomplete_scene_measurement")] += 1
                        state.update(scene_key=key, scene=stamp, scene_stages=set(),
                                     scene_kind="shared" if data["kind"] == "1" else "battle")
                        state.pop("scene_ready", None)
                        state.pop("return", None)
                    elif stage in (111, 112, 113, 114):
                        key = tuple(data.get(k) for k in ("slot", "bid", "gen"))
                        if state.get("scene_key") != key or "scene" not in state:
                            counts[(player_role, "incomplete_scene_measurement")] += 1
                            # A missing START for a new battle invalidates the previous transition.
                            state.pop("scene_key", None)
                            state.pop("scene", None)
                            state.pop("scene_ready", None)
                            continue
                        if stage in state["scene_stages"]:
                            counts[(player_role, "duplicate_measurement")] += 1
                            continue
                        state["scene_stages"].add(stage)
                        if stage == 114:
                            ready = state.get("scene_ready")
                            if ready is None:
                                counts[(player_role, "incomplete_scene_measurement")] += 1
                            else:
                                delta(player_role, "scene_ready_to_first_input", stamp, ready)
                        else:
                            name = {111: "mission", 112: "hud", 113: "playable_frame"}[stage]
                            delta(player_role, "scene_" + state["scene_kind"] + "_connect_to_" + name,
                                  stamp, state["scene"])
                            if stage == 113:
                                state["scene_ready"] = stamp
                    elif stage == 115:
                        state["return"] = stamp
                        state.pop("scene_key", None)
                        state.pop("scene", None)
                        state.pop("scene_ready", None)
                        for field in ("welcome", "hello", "context", "map_ready"):
                            state.pop(field, None)
                elif marker in ("LINK", "PERF") and section != "launcher" and "client" not in section.lower() and "rgl_log" not in section.lower():
                    stamp = int(data["t_ms"])
                    stage = int(data["stage"])
                    key = tuple(data.get(k) for k in ("slot", "bid", "gen"))
                    conn = data.get("conn", "-1")
                    # Never pair distinct worker or campaign log files, even with matching IDs.
                    battle = servers.setdefault((section, key), {})
                    participant = servers.setdefault((section, key, conn), {})
                    suffix = "_kind" + scene_types.get(key, "unknown") + "_" + temperatures.get(key, "unknown")
                    if marker == "PERF":
                        if stage in (1, 6):
                            battle[stage] = stamp
                        elif stage == 9:
                            delta("host", "start_to_ready" + suffix, stamp, battle.pop(1, None))
                        elif stage == 19:
                            delta("host", "worker_load_to_ready" + suffix, stamp, battle.pop(6, None))
                    elif stage == 121:
                        participant[121] = stamp
                    elif stage == 122:
                        delta("host", "server_join_to_hello", stamp, participant.get(121))
                        participant[122] = stamp
                    elif stage == 123:
                        delta("host", "server_hello_to_unlocked_map", stamp, participant.get(122))
                    elif stage == 127:
                        participant[127] = stamp
                    elif stage == 128:
                        delta("host", "first_move_order_to_displacement", stamp, participant.get(127))
                    elif stage == 131:
                        participant[131] = stamp
                    elif stage == 132:
                        delta("host", "worker_admission_to_spawn" + suffix, stamp, participant.pop(131, None))
                    elif stage in (125, 135):
                        failures[("host", "kick" if stage == 125 else "scene_abort", int(data["code"]))] += 1
            except (KeyError, ValueError):
                # Truncated or historical log records can be missing fields.
                continue
    roles = sorted({r for r, _ in samples} | {r for r, _, _ in failures} | {r for r, _ in counts})
    return {role: {"timings": {name: distribution(v) for (r, name), v in sorted(samples.items()) if r == role},
                   "counts": {event: n for (r, event), n in sorted(counts.items()) if r == role},
                   "failures": [{"event": event, "code": code, "n": n} for (r, event, code), n in sorted(failures.items()) if r == role]}
            for role in roles}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reports", type=Path, nargs="+")
    args = parser.parse_args()
    print(json.dumps(analyze([p.read_text(encoding="utf-8-sig", errors="replace") for p in args.reports]), indent=2))
