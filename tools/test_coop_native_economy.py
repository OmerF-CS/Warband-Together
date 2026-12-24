"""Check Native economy opcodes and save/reload in an isolated WSE2 campaign."""
import argparse
from contextlib import ExitStack
from datetime import datetime
from pathlib import Path

from run_coop_runtime import launch, stage_runtime, stop, unused_port, wait_for
from validate_release import ROOT, build, go_validation, python27


FIXTURE = """
coop_economy_scripts += [
  ("cf_coop_native_economy_fixture", [
    (eq, "$g_coop_ipc_initialized", 1),
    (eq, "$g_coop_economy_fixture_ran", 0),
    (assign, "$g_coop_economy_fixture_ran", 1),
    (assign, ":stage", 10),
    (assign, ":actor", "trp_coop_player_00"),
    (assign, ":merchant", "trp_village_1_elder"),
    (assign, ":party", "p_coop_player_00"),
    (assign, ":center", "p_village_1"),
    (try_begin),
      (eq, "$g_coop_economy_fixture_saved", 0),
      (troop_clear_inventory, ":actor"),
      (troop_clear_inventory, ":merchant"),
      (store_troop_gold, ":gold", ":actor"),
      (troop_remove_gold, ":actor", ":gold"),
      (troop_add_gold, ":actor", 5500),
      (store_troop_gold, ":gold", ":merchant"),
      (troop_remove_gold, ":merchant", ":gold"),
      (troop_set_inventory_slot, ":merchant", 10, "itm_grain"),
      (troop_inventory_slot_set_item_amount, ":merchant", 10, 50),
      (troop_set_inventory_slot, ":merchant", 11, "itm_salt"),
      (call_script, "script_cf_coop_market_stock", ":merchant", 10),
      (eq, reg0, "itm_grain"),
      (eq, reg1, 50),
      (assign, ":stage", 11),
      (call_script, "script_cf_coop_market_stock", ":merchant", 11),
      (eq, reg0, "itm_salt"),
      (eq, reg1, 0),
      (assign, ":stage", 12),
      (store_sub, ":price_slot", "itm_grain", trade_goods_begin),
      (val_add, ":price_slot", slot_town_trade_good_prices_begin),
      (party_set_slot, ":center", ":price_slot", average_price_factor),
      (call_script, "script_coop_market_goods_price", ":party", ":center", coop_market_buy, "itm_grain"),
      (eq, reg0, 34),
      (call_script, "script_cf_coop_market_transfer", ":merchant", ":actor", 10, "itm_grain", 50, reg0),
      (assign, ":stage", 13),
      (party_set_slot, ":center", slot_town_lord, ":actor"),
      (party_set_slot, ":center", slot_village_state, svs_normal),
      (party_set_slot, ":center", slot_village_infested_by_bandits, 0),
      (call_script, "script_cf_coop_start_center_improvement",
       ":center", ":party", ":actor", slot_center_has_watch_tower, 5000, 53),
      (assign, ":stage", 14),
      (party_slot_eq, ":center", slot_center_current_improvement, slot_center_has_watch_tower),
      (party_set_slot, ":party", slot_party_coop_market_applied, 1),
      (assign, "$g_coop_economy_fixture_saved", 1),
      (assign, "$g_coop_economy_fixture_ran", 0),
      (call_script, "script_coop_server_session_checkpoint"),
      (assign, "$g_coop_economy_fixture_ran", 1),
      (eq, reg0, 1),
      (assign, ":stage", 15),
    (else_try),
      (eq, "$g_coop_economy_fixture_saved", 1),
      (assign, ":stage", 20),
      (party_slot_eq, ":party", slot_party_coop_market_applied, 1),
      (store_troop_gold, ":gold", ":actor"),
      (eq, ":gold", 466),
      (store_troop_gold, ":gold", ":merchant"),
      (eq, ":gold", 34),
      (assign, ":stage", 21),
      (call_script, "script_cf_coop_market_stock", ":actor", 10),
      (eq, reg0, "itm_grain"),
      (eq, reg1, 50),
      (troop_get_inventory_slot, ":stock", ":merchant", 10),
      (lt, ":stock", 0),
      (assign, ":stage", 22),
      (party_get_slot, reg1, ":center", slot_center_current_improvement),
      (party_get_slot, reg2, ":center", slot_center_improvement_end_hour),
      (party_get_slot, reg3, ":center", slot_center_has_watch_tower),
      (str_store_string, s60, "@[COOP-ECONOMY] loaded project={reg1} deadline={reg2} built={reg3}"),
      (call_script, "script_coop_server_log"),
      (party_slot_eq, ":center", slot_center_current_improvement, slot_center_has_watch_tower),
      (store_current_hours, ":now"),
      (party_set_slot, ":center", slot_center_improvement_end_hour, ":now"),
      (call_script, "script_coop_complete_center_improvement", ":center"),
      (party_get_slot, reg1, ":center", slot_center_current_improvement),
      (party_get_slot, reg2, ":center", slot_center_improvement_end_hour),
      (party_get_slot, reg3, ":center", slot_center_has_watch_tower),
      (str_store_string, s60, "@[COOP-ECONOMY] finished project={reg1} deadline={reg2} built={reg3}"),
      (call_script, "script_coop_server_log"),
      (party_slot_eq, ":center", slot_center_current_improvement, 0),
      (party_slot_eq, ":center", slot_center_has_watch_tower, 1),
      (assign, ":stage", 23),
    (try_end),
    (assign, reg1, ":stage"),
    (str_store_string, s60, "@[COOP-ECONOMY-FIXTURE] stage={reg1}"),
    (call_script, "script_coop_server_log"),
  ]),
]
"""


def prepare(scratch):
    scripts = scratch / "module_simple_triggers.py"
    marker = b'(call_script, "script_coop_server_realtime_tick"),'
    source = scripts.read_bytes()
    if source.count(marker) != 1:
        raise RuntimeError("Campaign fixture hook moved.")
    scripts.write_bytes(source.replace(marker, marker + b'\n    (call_script, "script_cf_coop_native_economy_fixture"),'))
    scripts = scratch / "module_coop_scripts.py"
    scripts.write_bytes(scripts.read_bytes() + FIXTURE.encode("ascii"))


def verify_indexes(output, baseline):
    for name in ("ID_parties.py", "ID_troops.py", "ID_factions.py", "ID_quests.py",
                 "ID_menus.py", "ID_scripts.py", "variables.txt"):
        if name.startswith("ID_"):
            old_path, new_path = baseline.parent / "module_system" / name, output.parent / "module_system" / name
        else:
            old_path, new_path = baseline / name, output / name
        old = old_path.read_bytes().rstrip().splitlines()
        new = new_path.read_bytes().rstrip().splitlines()
        expected = new[:len(old)] if name in ("ID_menus.py", "ID_scripts.py", "variables.txt") else new
        if old != expected:
            raise RuntimeError(f"Existing indexes changed in {name}.")


def main(baseline):
    stage = ROOT / "build" / ("native-economy-" + datetime.now().strftime("%Y%m%d-%H%M%S-%f"))
    stage.mkdir(parents=True)
    output, _ = build(stage, python27(), prepare=prepare)
    go_validation(output)
    if baseline:
        verify_indexes(output, baseline)
    runtime = stage / "runtime"
    module_name, module, _ = stage_runtime(output, runtime)
    port = unused_port(42000)

    def wait_stage(log_name, expected):
        def marker():
            log = runtime / "Logs" / log_name
            if log.is_file():
                for line in log.read_text(encoding="utf-8", errors="replace").splitlines():
                    if "[COOP-ECONOMY-FIXTURE]" in line:
                        return int(line.rsplit("stage=", 1)[1])
            return None

        observed = wait_for(marker, 35, f"No Native economy fixture marker in {log_name}.")
        if observed != expected:
            raise RuntimeError(f"Expected Native economy stage {expected}, got {observed} in {log_name}.")

    with ExitStack() as stack:
        exe = "mb_warband_wse2_dedicated_campaign_x64.exe"
        initial = launch(stack, runtime, module_name, module / "server", exe, port)
        wait_stage("campaign.txt.log", 15)
        stop(initial)
        launch(stack, runtime, module_name, module / "server", exe, port, load_save=True)
        wait_stage("campaign.txt.restored.log", 23)
    print(f"Native economy save/reload passed. Logs and isolated build: {stage}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", type=Path, help="previous staged module for ID comparison")
    main(parser.parse_args().baseline)
