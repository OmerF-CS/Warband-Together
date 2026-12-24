"""Measure latency and CPU for six idle Lua IPC readers at several cadences."""
from contextlib import ExitStack, closing
import json
from pathlib import Path
import random
import sqlite3
import statistics
import tempfile
import time

from test_coop_ipc import LuaIPC


def measure(interval_ms, jobs=90):
    interval = interval_ms / 1000
    randomizer = random.Random(18)
    with tempfile.TemporaryDirectory() as folder, ExitStack() as stack:
        path = Path(folder) / "poll.db"
        workers = []
        for slot in range(6):
            worker = LuaIPC(path)
            stack.callback(worker.close)
            workers.append(worker)
            assert worker.evaluate(f"return ipc.battle_init({slot}),ipc.battle_idle(497)") == (1, 1)
        db = stack.enter_context(closing(sqlite3.connect(path, isolation_level=None)))
        delays = []
        pending = {}
        sent = 0
        started = time.perf_counter()
        cpu_start = time.process_time()
        next_send = started
        next_poll = started
        while len(delays) < jobs and time.perf_counter() - started < 10:
            now = time.perf_counter()
            if len(pending) < 6 and sent < jobs and now >= next_send:
                slot = sent % len(workers)
                if slot not in pending:
                    db.execute("INSERT INTO events(target,slot,cmd) VALUES(?,?,7)", (f"battle_{slot}", slot))
                    pending[slot] = time.perf_counter()
                    sent += 1
                    next_send = now + randomizer.uniform(0.012, 0.037)
            if now >= next_poll:
                for slot, worker in enumerate(workers):
                    if worker.evaluate("return ipc.battle_poll()")[0] == 7:
                        delays.append((time.perf_counter() - pending.pop(slot)) * 1000)
                next_poll += interval
            time.sleep(0.001)
        cpu_ms = (time.process_time() - cpu_start) * 1000
        total_ms = (time.perf_counter() - started) * 1000
    ordered = sorted(delays)
    return {"interval_ms": interval_ms, "received": len(delays), "sent": sent,
            "median_ms": round(statistics.median(delays), 2),
            "p95_ms": round(ordered[(95 * len(delays) + 99) // 100 - 1], 2),
            "max_ms": round(max(delays), 2), "cpu_ms_per_second": round(1000 * cpu_ms / total_ms, 2)}


if __name__ == "__main__":
    print(json.dumps([measure(interval) for interval in (25, 50, 100)], indent=2))
