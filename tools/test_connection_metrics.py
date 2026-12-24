import unittest
from analyze_connection_metrics import analyze


class ConnectionSummaryTests(unittest.TestCase):
    def test_missing_scene_start_never_uses_another_battle(self):
        def obs(stage, bid, stamp, game=1):
            return (f"[COOP-OBS] run=0123456789abcdef attempt=0123456789abcdef role=guest game={game} observed_ms={stamp} "
                    f"stage={stage} conn=2 slot=1 bid={bid} gen=0 kind=0 t_ms={stamp} code=0")
        report = "\n".join([obs(110, 4, 1000), obs(113, 4, 1400), obs(113, 4, 1400),
                            obs(113, 5, 7000), obs(114, 5, 7100), obs(113, 4, 9000, game=2)])
        result = analyze([report])["guest"]
        self.assertEqual({"n": 1, "median_ms": 400, "p95_ms": 400, "max_ms": 400},
                         result["timings"]["scene_battle_connect_to_playable_frame"])
        self.assertNotIn("scene_ready_to_first_input", result["timings"])
        self.assertGreater(result["counts"]["incomplete_scene_measurement"], 0)

    def test_role_and_process_boundaries(self):
        run = "0123456789abcdef"
        def obs(role, game, stage, native, observed):
            return (f"[COOP-OBS] run={run} attempt={run} role={role} game={game} observed_ms={observed} "
                    f"stage={stage} conn=2 slot=1 bid=4 gen=0 kind=0 t_ms={native} code=0")
        lines = ["Role: guest", "== launcher ==", obs("guest", 1, 101, 100, 3000),
                 obs("guest", 1, 102, 102, 3001), obs("guest", 1, 103, 202, 3100),
                 obs("guest", 1, 104, 250, 3200), obs("guest", 1, 110, 1000, 4000),
                 obs("guest", 1, 113, 1400, 4400), obs("guest", 1, 115, 2000, 5000),
                 obs("guest", 1, 101, 2600, 5600), obs("guest", 1, 104, 2700, 5700),
                 obs("guest", 2, 113, 5000, 7000), obs("host", 1, 101, 100, 9000),
                 obs("host", 1, 104, 150, 9100), "== campaign first ==",
                 "[COOP-PERF] stage=1 slot=1 bid=4 gen=7 t_ms=10000",
                 "[COOP-LINK] stage=130 conn=-1 slot=1 bid=4 gen=7 kind=22 t_ms=10010 code=103",
                 "[COOP-PERF] stage=9 slot=1 bid=4 gen=7 t_ms=13000", "== worker first ==",
                 "[COOP-PERF] stage=6 slot=1 bid=4 gen=7 t_ms=50000",
                 "[COOP-LINK] stage=133 conn=-1 slot=1 bid=4 gen=7 kind=1 t_ms=51000 code=1",
                 "== worker restarted ==", "[COOP-PERF] stage=19 slot=1 bid=4 gen=7 t_ms=52000"]
        summary = analyze(["\n".join(lines)])
        guest = summary["guest"]["timings"]
        self.assertEqual(100, guest["hello_to_context"]["median_ms"])
        self.assertEqual(400, guest["scene_battle_connect_to_playable_frame"]["median_ms"])
        self.assertEqual(700, guest["return_to_map_ready"]["median_ms"])
        host = summary["host"]["timings"]
        self.assertEqual(3000, host["start_to_ready_kind22_cold"]["median_ms"])
        self.assertNotIn("worker_load_to_ready_kind22_cold", host)
        self.assertEqual(9100, host["process_to_map_ready_observed"]["median_ms"])


if __name__ == "__main__":
    unittest.main()
