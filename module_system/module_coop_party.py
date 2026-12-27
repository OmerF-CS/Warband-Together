# -*- coding: utf-8 -*-
# The exchange window of a garrison, as in Native. The engine lets a player promote his own men in it, moves prisoners
# as well and stops at the limits of a party with pf_limit_members (client exe, mbParty::getStackForTroop). Player
# parties do not carry that flag: until v41f the window let a full party take 271 men and the server sent them back.
from header_common import *
from header_operations import *
from header_parties import *
from module_constants import *
from module_coop_constants import *

_T = "trp_temp_array_a"
_put = lambda value, bits: (multiplayer_message_put_int, coop_msg_reg, value, bits)


def _slot(name, base, unit):
  return (store_add, name, base, unit)


# v53: every message has a number, so none is carried out twice. done = 1: his window with a lord is closed.
def _head(first, done=0):
  return [(val_add, "$g_coop_gar_serial", 1),
          (try_begin), (neg|is_between, "$g_coop_gar_serial", 1, 1 << coop_bits_count), (assign, "$g_coop_gar_serial", 1), (try_end),
          (multiplayer_message_init, coop_msg_reg), _put(0, coop_bits_wse2_pad), _put("$g_coop_gar_center", coop_bits_troop),
          _put("$g_coop_gar_serial", coop_bits_count), _put(done, 1), _put(first, coop_bits_stacks)]


_ROWS = 63


# Rows of one message: into the garrison from slots `into`, then out of it from slots `out`, so there is room first.
# What is written down is taken off the list, the next message goes on behind it.
def _soldiers(into, out):
  body = lambda act: [i for way, base in ((0, into), (1, out)) if base for i in [
    (try_for_range, ":unit", soldiers_begin, soldiers_end),
      (lt, ":n", _ROWS), (store_add, ":s", base, ":unit"), (troop_get_slot, ":count", _T, ":s"), (gt, ":count", 0),
      (val_add, ":n", 1)] + act(way) + [(try_end,)]]
  return ([(assign, ":n", 0)] + body(lambda way: []),
          _head(":n") + [(assign, ":n", 0)] + body(lambda way: [
            (troop_set_slot, _T, ":s", 0), (val_min, ":count", 1023), _put(":unit", coop_bits_troop), _put(way, 1), _put(":count", coop_bits_count)]))


_MOVED, _LATER = _soldiers(coop_gar_in, coop_gar_out), _soldiers(coop_gar_later, 0)


# Client. The window is closed: what moved, and whom he promoted in it. One message with the exchange, then the
# promotions, then the men he promoted first and put into the garrison afterwards.
coop_garrison_sync = ("coop_client_send_garrison_sync", [
    (call_script, "script_coop_client_gar_limit", 0),
    (try_begin),
      (multiplayer_is_campaign), (neg|multiplayer_is_server),
      (gt, "$g_coop_gar_center", 0),
      (multiplayer_get_my_player, ":me"), (player_get_troop_id, ":actor", ":me"), (gt, ":actor", 0),
      (assign, ":lost", 0),
      (try_begin), (eq, "$g_coop_gar_own", 1), (call_script, "script_coop_client_garrison_lost", ":actor"), (assign, ":lost", reg0), (try_end),
      (try_begin),
        (eq, ":lost", 1), (assign, "$g_coop_gar_own", 0),
        (display_message, "@Garrison transfer rejected because the roster changed. Open the garrison again."),
      (try_end),
      (eq, ":lost", 0),
      (assign, ":changed", 0), (assign, ":moves", 0), (assign, ":cheat", 0), (assign, ":own_known", 0),
      (try_for_range, ":unit", soldiers_begin, soldiers_end),
        _slot(":s", coop_gar_base, ":unit"), (troop_get_slot, ":was", _T, ":s"),
        (party_count_members_of_type, ":now", "p_temp_party", ":unit"),
        (troop_set_slot, _T, ":s", ":now"), # told once
        (store_sub, ":in", ":now", ":was"), (store_sub, ":out", ":was", ":now"),
        (val_max, ":in", 0), (val_max, ":out", 0),
        (assign, ":later", 0),
        (try_begin),
          (eq, "$g_coop_gar_own", 1),
          (store_add, ":own_slot", 2100, ":unit"), (troop_get_slot, ":own", ":actor", ":own_slot"),
          (try_begin), (gt, ":in", ":own"), (store_sub, ":later", ":in", ":own"), (try_end),
          (val_add, ":own", ":out"), (val_sub, ":own", ":in"), (troop_set_slot, ":actor", ":own_slot", ":own"),
          (gt, ":out", 0),
          _slot(":s", coop_gar_ready, ":unit"), (troop_get_slot, ":ready", _T, ":s"), (val_min, ":ready", ":out"),
          (store_mul, ":s", ":unit", 3), (val_add, ":s", 6000),
          (troop_get_slot, ":count", ":actor", ":s"), (val_add, ":count", ":ready"), (troop_set_slot, ":actor", ":s", ":count"),
          (val_add, ":s", 2), (troop_get_slot, ":count", ":actor", ":s"), (val_add, ":count", ":ready"), (troop_set_slot, ":actor", ":s", ":count"), # v53
        (try_end),
        _slot(":s", coop_gar_in, ":unit"), (troop_set_slot, _T, ":s", ":in"),
        _slot(":s", coop_gar_out, ":unit"), (troop_set_slot, _T, ":s", ":out"),
        _slot(":s", coop_gar_later, ":unit"), (troop_set_slot, _T, ":s", ":later"),
        (val_add, ":changed", ":in"), (val_add, ":changed", ":out"),
      (try_end),
      (try_begin),
        (eq, "$g_coop_gar_own", 1),
        (assign, "$nr_party", "$g_coop_my_party"),
        (call_script, "script_coop_roster_fit", ":actor"),
        (try_begin),
          (eq, reg0, 1), (assign, ":moves", reg1),
        (else_try),
          (eq, "$cheat_mode", 1), (assign, ":cheat", 1), # v47: Ctrl+X in the window
        (else_try),
          (display_message, "@Party changes could not be matched to a single Native upgrade path. Upgrade or dismiss separately."),
        (try_end),
        (assign, "$g_coop_gar_own", 0), (assign, ":own_known", 1),
      (try_end),
      # Without promotions there is nothing to wait for.
      (assign, ":waiting", 0),
      (try_for_range, ":unit", soldiers_begin, soldiers_end),
        _slot(":s", coop_gar_later, ":unit"),
        (try_begin), (eq, ":moves", 0), (eq, ":cheat", 0), (troop_set_slot, _T, ":s", 0), (try_end),
        (troop_get_slot, ":later", _T, ":s"), (gt, ":later", 0),
        (val_add, ":waiting", ":later"),
        _slot(":s", coop_gar_in, ":unit"), (troop_get_slot, ":in", _T, ":s"), (val_sub, ":in", ":later"), (troop_set_slot, _T, ":s", ":in"),
      (try_end),
      # Prisoners. The slot of each one now holds the difference.
      (try_for_range, ":unit", soldiers_begin, active_npcs_end),
        _slot(":s", coop_gar_cells, ":unit"), (troop_get_slot, ":was", _T, ":s"),
        (party_count_prisoners_of_type, ":now", "p_temp_party", ":unit"),
        (store_sub, ":count", ":now", ":was"),
        (troop_set_slot, _T, ":s", ":count"),
      (try_end),
      (try_for_range, ":unused_message", 0, 3), # v53: 63 kinds go into one message, the others into the next
  ] + _MOVED[0] + [
        (assign, ":np", 0),
        (try_for_range, ":unit", soldiers_begin, active_npcs_end),
          (lt, ":np", _ROWS), _slot(":s", coop_gar_cells, ":unit"), (neg|troop_slot_eq, _T, ":s", 0), (val_add, ":np", 1),
        (try_end),
        (this_or_next|gt, ":n", 0), (gt, ":np", 0),
  ] + _MOVED[1] + [
        _put(":np", 6),
        (assign, ":np", 0),
        (try_for_range, ":unit", soldiers_begin, active_npcs_end),
          (lt, ":np", _ROWS),
          _slot(":s", coop_gar_cells, ":unit"), (troop_get_slot, ":count", _T, ":s"), (neq, ":count", 0),
          (val_add, ":np", 1), (troop_set_slot, _T, ":s", 0),
          (assign, ":way", 0),
          (try_begin), (lt, ":count", 0), (assign, ":way", 1), (val_mul, ":count", -1), (try_end),
          (val_min, ":count", 1023),
          _put(":unit", coop_bits_troop), _put(":way", 1), _put(":count", coop_bits_count),
        (try_end),
        (multiplayer_send_composite_message_to_server, coop_ev_c2s_garrison_sync, coop_msg_reg),
      (try_end),
      (try_for_range, ":unit", soldiers_begin, active_npcs_end), # told once as well
        (party_count_prisoners_of_type, ":now", "p_temp_party", ":unit"),
        _slot(":s", coop_gar_cells, ":unit"), (troop_set_slot, _T, ":s", ":now"),
      (try_end),
      (try_for_range, ":move", 0, ":moves"),
        (store_mul, ":s", ":move", 4), (val_add, ":s", 6500), # _nr_roster_moves
        (troop_get_slot, ":unit", ":actor", ":s"),
        (val_add, ":s", 1), (troop_get_slot, ":branch", ":actor", ":s"),
        (val_add, ":s", 1), (troop_get_slot, ":gain", ":actor", ":s"),
        (val_add, ":s", 1), (troop_get_slot, ":old", ":actor", ":s"),
        _slot(":s", coop_gar_later, ":unit"), (troop_get_slot, ":later", _T, ":s"), (val_add, ":old", ":later"),
        (store_add, ":batches", ":gain", 254), (val_div, ":batches", 255),
        (try_for_range, ":unused", 0, ":batches"),
          (assign, ":count", ":gain"), (val_min, ":count", 255),
          (call_script, "script_nr_promote_count", ":unit", ":branch", ":old", ":count"),
          (val_sub, ":old", ":count"), (val_sub, ":gain", ":count"),
        (try_end),
      (try_end),
      (try_begin), (eq, ":cheat", 1), (call_script, "script_coop_client_cheat_roster", 1), (try_end),
      (try_for_range, ":unused_message", 0, 2),
        (gt, ":waiting", 0),
  ] + _LATER[0] + [
        (gt, ":n", 0),
  ] + _LATER[1] + [
        _put(0, 6),
        (multiplayer_send_composite_message_to_server, coop_ev_c2s_garrison_sync, coop_msg_reg),
      (try_end),
      # v47: both lists stand as he arranged them.
      (try_begin), (eq, ":own_known", 1), (call_script, "script_coop_client_send_order", ":actor"), (try_end),
      (call_script, "script_coop_client_garrison_order", 1),
      (try_begin), # v53: the talk with the lord is over, also when nobody went over
        (neg|is_between, "$g_coop_gar_center", centers_begin, centers_end),
  ] + _head(0, 1) + [
        _put(0, 6),
        (multiplayer_send_composite_message_to_server, coop_ev_c2s_garrison_sync, coop_msg_reg),
        (assign, "$g_coop_gar_center", 0),
      (try_end),
      (try_begin),
        (this_or_next|eq, ":own_known", 1), (gt, ":changed", 0),
        (call_script, "script_coop_client_party_request"), # v53: older pictures of the party do not count
      (try_end),
    (try_end),
  ])


coop_party_scripts = [
  # The character whose limits count: the one of this game, on the server the one whose menu or talk runs.
  ("coop_own_troop", [
    (assign, ":troop", "trp_player"),
    (try_begin),
      (multiplayer_is_campaign),
      (assign, ":own", -1),
      (try_begin),
        (multiplayer_is_server), (assign, ":own", "$g_coop_dlg_pt"),
      (else_try),
        (multiplayer_get_my_player, ":me"), (ge, ":me", 0), (player_get_troop_id, ":own", ":me"),
      (try_end),
      (store_add, ":end", "trp_coop_player_00", coop_max_players),
      (is_between, ":own", "trp_coop_player_00", ":end"),
      (assign, ":troop", ":own"),
    (try_end),
    (assign, reg0, ":troop"),
  ]),

  # Client. Only while the window is open: with the flag the engine would refuse men the server has already given.
  ("coop_client_gar_limit", [
    (store_script_param_1, ":on"),
    (try_begin),
      (gt, "$g_coop_my_party", 0), (party_is_active, "$g_coop_my_party"),
      (party_set_flags, "$g_coop_my_party", pf_limit_members, ":on"),
    (try_end),
  ]),

  # Client. The window is about to open: remember both sides.
  ("coop_client_gar_begin", [
    (try_for_range, ":unit", soldiers_begin, soldiers_end),
      (party_count_members_of_type, ":count", "p_temp_party", ":unit"),
      _slot(":s", coop_gar_base, ":unit"), (troop_set_slot, _T, ":s", ":count"),
      _slot(":s", coop_gar_ready, ":unit"), (troop_set_slot, _T, ":s", 0),
    (try_end),
    (party_get_num_companion_stacks, ":n", "p_temp_party"),
    (try_for_range, ":i", 0, ":n"),
      (party_stack_get_troop_id, ":unit", "p_temp_party", ":i"),
      (is_between, ":unit", soldiers_begin, soldiers_end),
      (party_stack_get_num_upgradeable, ":count", "p_temp_party", ":i"),
      _slot(":s", coop_gar_ready, ":unit"), (troop_set_slot, _T, ":s", ":count"),
    (try_end),
    (try_for_range, ":unit", soldiers_begin, active_npcs_end),
      (party_count_prisoners_of_type, ":count", "p_temp_party", ":unit"),
      _slot(":s", coop_gar_cells, ":unit"), (troop_set_slot, _T, ":s", ":count"),
    (try_end),
    (assign, "$g_coop_gar_own", 0),
    (try_begin),
      (gt, "$g_coop_my_party", 0), (party_is_active, "$g_coop_my_party"),
      (multiplayer_get_my_player, ":me"), (player_get_troop_id, ":actor", ":me"), (gt, ":actor", 0),
      (call_script, "script_nr_personal_begin", ":actor", window_party),
      (assign, "$nr_window", 0), # only its picture of the own party is wanted
      (assign, "$g_coop_party_watch", 0), # v51: from here on men go to the garrison
      (assign, "$g_coop_gar_own", 1),
    (try_end),
  ]),

  # Server. The prisoners of an exchange, rows in trp_temp_array_a. INPUT: party, garrison, rows, character
  # OUTPUT: reg0 = moved, reg1 = his limit if it stopped somebody, else 0
  ("coop_garrison_cells", [
    (store_script_param, ":party", 1), (store_script_param, ":center", 2), (store_script_param, ":rows", 3), (store_script_param, ":actor", 4),
    (assign, ":moved", 0), (assign, ":full", 0),
    (store_skill_level, ":limit", "skl_prisoner_management", ":actor"), (val_mul, ":limit", 5),
    (try_for_range, ":pass", 0, 2), # 0 = into the dungeon: first make room
      (this_or_next|eq, ":pass", 0), (is_between, ":center", centers_begin, centers_end),
      (try_for_range, ":i", 0, ":rows"),
        (store_mul, ":row", ":i", 3), (val_add, ":row", coop_gar_cell_rows),
        (troop_get_slot, ":unit", _T, ":row"),
        (val_add, ":row", 1), (troop_slot_eq, _T, ":row", ":pass"),
        (val_add, ":row", 1), (troop_get_slot, ":count", _T, ":row"),
        (is_between, ":unit", soldiers_begin, active_npcs_end),
        (assign, ":from", ":party"), (assign, ":to", ":center"),
        (try_begin),
          (eq, ":pass", 1),
          (assign, ":from", ":center"), (assign, ":to", ":party"),
          (party_get_num_prisoners, ":now", ":party"), (store_sub, ":room", ":limit", ":now"),
          (try_begin), (gt, ":count", ":room"), (assign, ":full", ":limit"), (val_max, ":full", 1), (try_end),
          (val_min, ":count", ":room"),
        (try_end),
        (party_count_prisoners_of_type, ":have", ":from", ":unit"), (val_min, ":count", ":have"),
        (gt, ":count", 0),
        (party_remove_prisoners, ":from", ":unit", ":count"), (assign, ":gone", reg0),
        (gt, ":gone", 0),
        (party_add_prisoners, ":to", ":unit", ":gone"),
        (val_add, ":moved", ":gone"),
        (troop_is_hero, ":unit"),
        (troop_set_slot, ":unit", slot_troop_prisoner_of_party, ":to"),
      (try_end),
    (try_end),
    (assign, reg0, ":moved"), (assign, reg1, ":full"),
  ]),

  # INPUT: player, soldier, number, stack size he saw, 0 = done, 1 stack, 2 experience, 3 gold, 4 engine
  ("coop_upgrade_refused", [
    (store_script_param, ":player", 1), (store_script_param, ":unit", 2), (store_script_param, ":count", 3),
    (store_script_param, ":size", 4), (store_script_param, ":why", 5),
    (try_begin),
      (gt, ":why", 0),
      (assign, reg1, ":player"), (assign, reg2, ":unit"), (assign, reg3, ":count"), (assign, reg4, ":size"), (assign, reg5, ":why"),
      (str_store_string, s60, "@[COOP] TERFI RED: oyuncu={reg1} asker={reg2} sayi={reg3} gordugu={reg4} neden={reg5} (1 birlik degismis, 2 tecrube, 3 para, 4 motor, 5 savasta veya esir)"),
      (call_script, "script_coop_server_log"),
      (try_begin),
        (eq, ":why", 3), (str_store_string, s61, "@You do not have enough money to promote these soldiers."),
      (else_try),
        (str_store_string, s61, "@These soldiers were not promoted because your party has changed. Try again."),
      (try_end),
      (call_script, "script_coop_server_notice", ":player"),
    (else_try),
      (gt, ":count", 0), # v51: the log says as well what was done
      (assign, reg1, ":player"), (assign, reg2, ":unit"), (assign, reg3, ":count"),
      (str_store_string, s60, "@[COOP] TERFI: oyuncu={reg1} asker={reg2} sayi={reg3}"),
      (call_script, "script_coop_server_log"),
    (try_end),
  ]),
]
