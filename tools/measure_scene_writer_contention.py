"""Compare scene mission IPC callbacks while a separate SQLite writer holds WAL."""
import argparse
from contextlib import closing
import json
import math
from pathlib import Path
import sqlite3
from statistics import median
import tempfile
import threading
import time

from test_coop_ipc import LuaIPC, SOURCE


def compare(source, samples, hold_ms):
    durations = {"idle": [], "contended_dialogue": []}
    deferred = 0
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "ipc.db"
        with closing(LuaIPC(path, source)) as scene:
            assert scene.evaluate("return ipc.battle_init(0),ipc.battle_idle(7)") == (1, 1)
            for _ in range(samples):
                before = time.perf_counter()
                assert scene.evaluate("return ipc.battle_poll()")[0] == 0
                durations["idle"].append((time.perf_counter() - before) * 1000)

            for _ in range(samples):
                assert scene.evaluate('ipc.dlg_clear(); ipc.dlg_add_line("Probe"); return ipc.campaign_send_dlg(0,42,0,0)') == (1,)
                locked, begin_hold = threading.Event(), threading.Event()

                def hold_writer():
                    with closing(sqlite3.connect(path)) as writer:
                        writer.execute("BEGIN IMMEDIATE")
                        locked.set()
                        if begin_hold.wait(2):
                            time.sleep(hold_ms / 1000)
                        writer.commit()

                holder = threading.Thread(target=hold_writer)
                holder.start()
                try:
                    if not locked.wait(2):
                        raise RuntimeError("SQLite writer did not obtain the lock")
                    before = time.perf_counter()
                    begin_hold.set()
                    event = scene.evaluate("return ipc.battle_poll()")
                    durations["contended_dialogue"].append((time.perf_counter() - before) * 1000)
                finally:
                    holder.join()
                if event[0] == 0:
                    deferred += 1
                    event = scene.evaluate("return ipc.battle_poll()")
                assert event == (8, 42, 0, 0, 0, 0)
                assert scene.evaluate("return ipc.battle_dlg_text(0)") == ("Probe",)
    return {
        "source": str(source),
        "deferred_then_delivered": deferred,
        "callback_ms": {
            name: {"n": len(values), "median": median(values),
                   "p95": sorted(values)[math.ceil(len(values) * .95) - 1], "max": max(values)}
            for name, values in durations.items()
        },
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--samples", default=16, type=int, choices=range(5, 33), metavar="5..32")
    parser.add_argument("--hold-ms", default=200, type=int, choices=range(50, 501), metavar="50..500")
    args = parser.parse_args()
    result = {"writer_hold_ms": args.hold_ms,
              "baseline": compare(args.baseline, args.samples, args.hold_ms),
              "candidate": compare(SOURCE, args.samples, args.hold_ms)}
    report = json.dumps(result, indent=2)
    args.output.write_text(report + "\n", encoding="utf-8")
    print(report)


if __name__ == "__main__":
    main()
