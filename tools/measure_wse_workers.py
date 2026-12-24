"""Measure real WSE2 process resources and concurrent scene admission."""
import argparse
from contextlib import closing, ExitStack
from datetime import datetime
import json
from pathlib import Path
import shutil
import sqlite3
import time

from run_coop_runtime import launch, sample_process, stage_runtime, unused_port, verify_module, wait_for
from test_coop_ipc import LuaIPC, ROOT


CASES = {
    "native": ("multiplayer_dm", False, []),
    "scene": ("coop_battle", False, []),
    "reduced": ("coop_battle", True, []),
    "full": ("coop_battle", True, [0, 2, 3, 4, 5]),
}
TARGETS = (0, 30, 60, 100, 150)
SCENE_EXE = "mb_warband_wse2_dedicated_x64.exe"


def slot_state(path):
    if not path.is_file():
        return {}
    with closing(sqlite3.connect(path)) as db:
        try:
            return {row[0]: row[1:] for row in db.execute("SELECT slot,state,idle FROM slots")}
        except sqlite3.OperationalError:
            return {}


def log_contains(path, marker):
    return path.is_file() and marker in path.read_text(encoding="utf-8", errors="replace")


def send_scene(fixture, storage, slot, bid, agents=0, map_id=497, social=False, siege=False):
    generation, = fixture.evaluate(f"return ipc.campaign_reserve({slot},{bid})")
    if generation <= 0:
        raise RuntimeError(f"Could not reserve slot {slot}")
    side0 = agents // 2
    side1 = agents - side0
    groups = [min(side0, 60), min(side1, 60), max(0, side0-60), max(0, side1-60)]
    count = 1 if social else (4 if agents > 120 else 2)
    settings = (f"battle id={bid}\ngeneration={generation}\nmode={int(social)}\nscene id={map_id}\n"
                f"skind={2 if social else 0}\nis siege={int(siege)}\nnum parties={count}\nnpc n=0\n")
    for group, size in enumerate(groups[:count]):
        settings += f"p{group} side={group%2}\np{group} n={int(size > 0)}\n"
        if size:
            settings += f"p{group} s0 t=38\np{group} s0 c={size}\n"
    (storage / f"coop battle {slot}.ini").write_text(settings, encoding="ascii")
    began = time.perf_counter()
    if fixture.evaluate(f"return ipc.campaign_send_start({slot},{bid},{generation})") != (1,):
        raise RuntimeError(f"Could not send START for slot {slot}")
    return generation, began


def cancel_scene(fixture, db_path, slot, bid, generation):
    fixture.evaluate(f"return ipc.campaign_recover({slot},{bid},{generation})")

    def next_crash():
        item = fixture.evaluate("return ipc.campaign_poll()")
        return item if item[:3] == (4, slot, bid) else None

    event = wait_for(next_crash, 10, f"No CRASH cancellation for slot {slot}")
    if fixture.evaluate(f"return ipc.campaign_ack({event[5]},{slot},{bid},{generation})") != (1,):
        raise RuntimeError(f"Cancellation acknowledgement failed for slot {slot}")
    wait_for(lambda: slot_state(db_path).get(slot) == (0, 1), 25, f"Slot {slot} did not become reusable")


def sample_window(procs, duration):
    before = {name: sample_process(process) for name, process in procs.items()}
    clock = time.perf_counter()
    time.sleep(duration)
    elapsed = time.perf_counter() - clock
    after = {name: sample_process(process) for name, process in procs.items()}
    return {"window_seconds": round(elapsed, 3),
            "cpu_ms": {name: round(after[name][0] - before[name][0], 1) for name in procs},
            "working_set_mib": {name: round(stats[1] / (1024**2), 2) for name, stats in after.items()}}


def concurrent_scenes(fixture, storage, db_path):
    maps = [(497, False, False), (103, True, False), (191, False, True),
            (497, False, False), (103, True, False), (497, False, False)]
    requests = {}
    for slot, (map_id, social, siege) in enumerate(maps):
        generation, started = send_scene(fixture, storage, slot, 71000 + slot, map_id=map_id,
                                         social=social, siege=siege)
        requests[slot] = (generation, started)

    ready = {}

    def observe():
        states = slot_state(db_path)
        now = time.perf_counter()
        for slot, (_, started) in requests.items():
            if slot not in ready and states.get(slot, (None,))[0] == 3:
                ready[slot] = round((now - started) * 1000, 1)
        return len(ready) == len(requests)

    wait_for(observe, 30, f"Concurrent allocation only reached READY on {sorted(ready)}")
    still_active = slot_state(db_path)
    if any(still_active.get(slot, (None,))[0] != 3 for slot in requests):
        raise RuntimeError("All six READY slots did not overlap in ACTIVE state")
    return [{"slot": slot, "scene_id": maps[slot][0], "generation": requests[slot][0],
             "start_to_ready_ms": ready[slot]} for slot in sorted(ready)]


def run_case(case, runtime, module_name, module, storage, port):
    mission, has_campaign, idle_slots = CASES[case]
    label = f"capacity-{case}"
    log = runtime / "Logs" / (label + ".log")
    db_path = storage / "coop_battle_ipc.db"
    with ExitStack() as stack:
        campaign = None
        if has_campaign:
            campaign = launch(stack, runtime, module_name, module / "server",
                              "mb_warband_wse2_dedicated_campaign_x64.exe", port,
                              fixture_tag=label + "-campaign")
            campaign_log = runtime / "Logs" / (label + "-campaign.log")
            wait_for(lambda: log_contains(campaign_log, "WAL) baslatildi: ok=1"), 35, "Campaign IPC failed")
        scenes = {}
        for slot in [1, *idle_slots]:
            port = unused_port(port + 1)
            scenes[slot] = launch(stack, runtime, module_name, module / "server", SCENE_EXE, port, slot,
                                  mission=mission if slot == 1 else None,
                                  fixture_tag=label if slot == 1 else f"{label}-idle{slot}")
        procs = {"active": scenes[1], **{f"idle{slot}": scenes[slot] for slot in idle_slots}}
        if campaign:
            procs["campaign"] = campaign
        if mission == "multiplayer_dm":
            wait_for(lambda: log_contains(log, "Starting map multi_scene_7"), 35, "Native DM did not start")
            time.sleep(4)
            return {"samples": [{"configured_troops": 0, **sample_window(procs, 4)}]}

        def all_idle():
            states = slot_state(db_path)
            return all(states.get(slot) == (0, 1) for slot in scenes)

        wait_for(all_idle,
                 35, f"{case} scene workers did not reach idle")
        fixture = stack.enter_context(closing(LuaIPC(db_path)))
        fixture.evaluate("return ipc.campaign_init()")
        rows = []
        for number, agents in enumerate(TARGETS):
            bid, slot = 70001 + number, 1
            generation, started = send_scene(fixture, storage, slot, bid, agents)
            wait_for(lambda: slot_state(db_path).get(slot, (None,))[0] == 3,
                     20, f"{case} did not reach READY for {agents} configured troops")
            ready_ms = round((time.perf_counter() - started) * 1000, 1)
            # Give the production spawner time for its 2-second reinforcement waves.
            wait = 4 + 2 * max(0, (agents - 32 + 15) // 16)
            time.sleep(wait)
            rows.append({"configured_troops": agents, "start_to_ready_ms": ready_ms,
                         "settle_seconds": wait, **sample_window(procs, 4)})
            cancel_scene(fixture, db_path, slot, bid, generation)
        result = {"samples": rows}
        if idle_slots:
            result["simultaneously_active"] = concurrent_scenes(fixture, storage, db_path)
        return result


def measure(output, cases):
    output = verify_module(output)
    stage = ROOT / "build" / datetime.now().strftime("wse-workers-%Y%m%d-%H%M%S-%f")
    stage.mkdir(parents=True)
    runtime = stage / "runtime"
    _, base_module, _ = stage_runtime(output, runtime)
    results = {"scope": "Real WSE2 processes, same multi_scene_7, synthetic campaign snapshots, no clients",
               "load": "Requested troop roster sizes; actual live agent counts and frame time unavailable",
               "module": str(output), "cases": {}, "errors": {}}
    for number, case in enumerate(dict.fromkeys(cases)):
        module_name = f"{base_module.name}{number}"
        module, storage = runtime / "Modules" / module_name, runtime / "WSE" / module_name
        shutil.copytree(base_module, module)
        storage.mkdir()
        try:
            results["cases"][case] = run_case(case, runtime, module_name, module, storage, unused_port(38000 + 20*number))
        except RuntimeError as error:
            results["errors"][case] = str(error)
        (stage / "wse-worker-benchmark.json").write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
    print(stage / "wse-worker-benchmark.json", flush=True)
    if results["errors"]:
        raise SystemExit(str(results["errors"]))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("module_dir", type=Path)
    parser.add_argument("--cases", nargs="+", choices=CASES, default=list(CASES))
    opts = parser.parse_args()
    measure(opts.module_dir, opts.cases)
