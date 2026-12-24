# -*- coding: utf-8 -*-
# v47: the party and garrison windows keep what was done in them, and the server stops for a save when nobody rides.
from header_common import *
from header_operations import *
from header_parties import *
from module_constants import *
from module_coop_constants import *

_T = "trp_temp_array_a"
_put = lambda value, bits: (multiplayer_message_put_int, coop_msg_reg, value, bits)
_begin = [(multiplayer_message_init, coop_msg_reg), _put(0, coop_bits_wse2_pad)]
_send = (multiplayer_send_composite_message_to_server, coop_ev_c2s_camp_action, coop_msg_reg)

# The parties the engine and Native only count with. The server cleared and filled them during the battles of the lords,
# and each time every player got the same content: a garrison window that was open lost its men and showed bandits.
coop_private_parties = ("p_temp_party", "p_temp_party_2", "p_temp_casualties", "p_temp_casualties_2", "p_temp_casualties_3",
  "p_temp_wounded", "p_temp_killed", "p_main_party_backup", "p_encountered_party_backup", "p_collective_friends_backup",
  "p_player_casualties", "p_enemy_casualties", "p_ally_casualties", "p_collective_enemy", "p_collective_ally",
  "p_collective_friends", "p_total_enemy_casualties", "p_routed_enemies")


def private_parties(parties):
  names = [p[2:] for p in coop_private_parties]
  found = [p[0] for p in parties if p[0] in names]
  assert sorted(found) == sorted(names), found
  return [(p[0], p[1], p[2] | pf_dont_send_to_clients) + tuple(p[3:]) if p[0] in names else p for p in parties]


coop_v47_scripts = [
  # Server, new and loaded worlds: a saved world keeps the flags it was made with.
  ("coop_server_private_parties", [(party_set_flags, party, pf_dont_send_to_clients, 1) for party in coop_private_parties]),

  # Client. The order of the own party after a window. The server takes it only if it names exactly the men he has.
  ("coop_client_send_order", [
    (store_script_param_1, ":actor"),
    (party_get_num_companion_stacks, ":stacks", "$nr_party"),
    (try_begin),
      (is_between, ":stacks", 1, 64),
      (assign, ":changed", 0),
      (try_begin), (neq, ":stacks", "$nr_stacks"), (assign, ":changed", 1), (try_end),
      (try_for_range, ":i", 0, ":stacks"),
        (party_stack_get_troop_id, ":unit", "$nr_party", ":i"),
        (store_add, ":slot", 2001, ":i"),
        (neg|troop_slot_eq, ":actor", ":slot", ":unit"),
        (assign, ":changed", 1),
      (try_end),
      (eq, ":changed", 1),
  ] + _begin + [
      _put(7, coop_bits_order), _put(":stacks", coop_bits_troop),
      (try_for_range, ":i", 0, ":stacks"),
        (party_stack_get_troop_id, ":unit", "$nr_party", ":i"),
        (party_stack_get_size, ":size", "$nr_party", ":i"),
        (val_clamp, ":size", 0, 1024),
        _put(":unit", coop_bits_troop), _put(":size", coop_bits_count),
      (try_end),
      _send,
    (try_end),
  ]),

  # Client. The order of the garrison: remembered when the window opens, told when it was changed.
  ("coop_client_garrison_order", [
    (store_script_param_1, ":tell"),
    (party_get_num_companion_stacks, ":stacks", "p_temp_party"), (val_min, ":stacks", 63),
    (assign, ":changed", 0),
    (try_for_range, ":i", 0, ":stacks"),
      (party_stack_get_troop_id, ":unit", "p_temp_party", ":i"),
      (store_add, ":slot", coop_gar_order, ":i"),
      (try_begin), (neg|troop_slot_eq, _T, ":slot", ":unit"), (assign, ":changed", 1), (troop_set_slot, _T, ":slot", ":unit"), (try_end),
    (try_end),
    (try_begin),
      (eq, ":tell", 1), (eq, ":changed", 1), (gt, ":stacks", 1),
      (is_between, "$g_coop_gar_center", centers_begin, centers_end),
  ] + _begin + [
      _put(9, coop_bits_order), _put("$g_coop_gar_center", coop_bits_troop), _put(":stacks", 6),
      (try_for_range, ":i", 0, ":stacks"),
        (party_stack_get_troop_id, ":unit", "p_temp_party", ":i"), _put(":unit", coop_bits_troop),
      (try_end),
      _send,
    (try_end),
  ]),
  # Server. INPUT: player, center. The rows are in the message.
  ("coop_server_garrison_order", [
    (store_script_param, ":player", 1), (store_script_param, ":center", 2),
    (multiplayer_cur_message_get_int, ":rows", 6),
    (try_for_range, ":i", 0, ":rows"),
      (multiplayer_cur_message_get_int, ":unit", coop_bits_troop),
      (store_add, ":slot", coop_gar_rows, ":i"), (troop_set_slot, _T, ":slot", ":unit"),
    (try_end),
    (try_begin),
      (is_between, ":center", centers_begin, centers_end),
      (call_script, "script_coop_garrison_check", ":player", ":center"), (eq, reg0, coop_gar_ok),
      (party_get_num_companion_stacks, ":stacks", ":center"),
      (assign, ":place", 0),
      (try_for_range, ":i", 0, ":rows"),
        (store_add, ":slot", coop_gar_rows, ":i"), (troop_get_slot, ":unit", _T, ":slot"),
        (assign, ":at", -1),
        (try_for_range, ":j", ":place", ":stacks"),
          (eq, ":at", -1), (party_stack_get_troop_id, ":actual", ":center", ":j"), (eq, ":actual", ":unit"), (assign, ":at", ":j"),
        (try_end),
        (ge, ":at", 0),
        (try_begin), (neq, ":at", ":place"), (party_switch_stacks, ":center", ":place", ":at"), (try_end),
        (val_add, ":place", 1),
      (try_end),
    (try_end),
  ]),

  # Client, test world with cheats: Ctrl+X in the window gives experience the server knows nothing of, so its result is
  # told as a whole. INPUT: 1 = count the men he put into the garrison after promoting them as well
  ("coop_client_cheat_roster", [
    (store_script_param_1, ":later"),
    (assign, ":rows", 0),
  ] + [i for step in (0, 1) for i in (_begin + [_put(8, coop_bits_order), _put(":rows", coop_bits_troop), (assign, ":rows", 0)] if step else []) + [
    (try_for_range, ":unit", soldiers_begin, soldiers_end),
      (party_count_members_of_type, ":count", "$g_coop_my_party", ":unit"),
      (try_begin),
        (eq, ":later", 1),
        (store_add, ":slot", coop_gar_later, ":unit"), (troop_get_slot, ":more", _T, ":slot"), (val_add, ":count", ":more"),
      (try_end),
      (gt, ":count", 0), (lt, ":rows", 63),
      (val_add, ":rows", 1),
  ] + ([(val_min, ":count", 1023), _put(":unit", coop_bits_troop), _put(":count", coop_bits_count)] if step else []) + [
    (try_end)]] + [
    _send,
  ]),
  # Server. INPUT: player, party, character, rows. Only the test world takes this.
  ("coop_server_cheat_roster", [
    (store_script_param, ":player", 1), (store_script_param, ":party", 2), (store_script_param, ":actor", 3), (store_script_param, ":rows", 4),
    (val_clamp, ":rows", 0, 64),
    (try_for_range, ":unit", soldiers_begin, soldiers_end),
      (store_add, ":slot", coop_gar_wanted, ":unit"), (troop_set_slot, _T, ":slot", 0),
    (try_end),
    (try_for_range, ":unused", 0, ":rows"),
      (multiplayer_cur_message_get_int, ":unit", coop_bits_troop), (multiplayer_cur_message_get_int, ":count", coop_bits_count),
      (is_between, ":unit", soldiers_begin, soldiers_end), (neg|troop_is_hero, ":unit"),
      (store_add, ":slot", coop_gar_wanted, ":unit"), (troop_set_slot, _T, ":slot", ":count"),
    (try_end),
    (call_script, "script_coop_native_party_limit", ":actor"), (assign, ":limit", reg0),
    (try_for_range, ":pass", 0, 2), # first those who left or were promoted
      (try_for_range, ":unit", soldiers_begin, soldiers_end),
        (neg|troop_is_hero, ":unit"),
        (store_add, ":slot", coop_gar_wanted, ":unit"), (troop_get_slot, ":count", _T, ":slot"),
        (party_count_members_of_type, ":have", ":party", ":unit"),
        (val_sub, ":count", ":have"),
        (try_begin),
          (eq, ":pass", 0), (lt, ":count", 0),
          (val_mul, ":count", -1), (party_remove_members, ":party", ":unit", ":count"),
        (else_try),
          (eq, ":pass", 1), (gt, ":count", 0),
          (party_get_num_companions, ":size", ":party"), (store_sub, ":room", ":limit", ":size"), (val_min, ":count", ":room"),
          (gt, ":count", 0), (party_add_members, ":party", ":unit", ":count"),
        (try_end),
      (try_end),
    (try_end),
    (call_script, "script_coop_server_send_party_sync", ":player"),
  ]),

  # Client. OUTPUT: reg0 = 1 -> the garrison in the window is gone and nobody of it came to him: not his doing
  ("coop_client_garrison_lost", [
    (store_script_param_1, ":actor"),
    (assign, ":base", 0), (assign, ":left", 0), (assign, ":gain", 0),
    (try_for_range, ":unit", soldiers_begin, soldiers_end),
      (store_add, ":slot", coop_gar_base, ":unit"), (troop_get_slot, ":count", _T, ":slot"), (val_add, ":base", ":count"),
      (party_count_members_of_type, ":count", "p_temp_party", ":unit"), (val_add, ":left", ":count"),
      (party_count_members_of_type, ":count", "$g_coop_my_party", ":unit"), (val_add, ":gain", ":count"),
      (store_add, ":slot", 2100, ":unit"), (troop_get_slot, ":count", ":actor", ":slot"), (val_sub, ":gain", ":count"),
    (try_end),
    (assign, reg0, 0),
    (try_begin), (gt, ":base", 0), (eq, ":left", 0), (le, ":gain", 0), (assign, reg0, 1), (try_end),
  ]),

  # Server. The save stops the world for 0.1 to 0.6 seconds. It waits until nobody rides, at most coop_save_latest_ms
  # after the last one. OUTPUT: reg0 = 1 -> now nobody sees it
  ("coop_save_quiet", [
    (assign, ":quiet", 1),
    (try_for_players, ":player", 1),
      (eq, ":quiet", 1),
      (player_is_active, ":player"), (player_slot_ge, ":player", slot_player_coop_state, coop_state_hello_ok),
      (player_slot_eq, ":player", slot_player_coop_center, 0),
      (player_get_party_id, ":pp", ":player"), (ge, ":pp", 0), (party_is_active, ":pp"),
      (party_slot_eq, ":pp", slot_party_coop_battle, 0), (party_slot_eq, ":pp", slot_party_coop_mnu_active, 0),
      (party_slot_eq, ":pp", slot_party_coop_interact_with, 0), (party_slot_eq, ":pp", slot_party_coop_in_post_btl, 0),
      (get_party_ai_behavior, ":way", ":pp"),
      (neq, ":way", ai_bhvr_hold),
      (assign, ":quiet", 0),
    (try_end),
    (try_for_range, ":scene", 0, coop_battle_max_slots), # the result of a battle waits for the save
      (store_add, ":meta", "p_coop_player_00", ":scene"),
      (party_slot_eq, ":meta", slot_battle_meta_active, 0), (party_slot_eq, ":meta", slot_battle_meta_peer_pending, 1),
      (assign, ":quiet", 1),
    (try_end),
    (assign, reg0, ":quiet"),
  ]),

  # Server, every turn of the game loop: how long the last one took. The log then tells what made the map stand still.
  ("coop_server_stall_look", [
    (store_application_time, ":now"),
    (try_begin),
      (gt, "$g_coop_loop_ms", 0),
      (store_sub, ":gap", ":now", "$g_coop_loop_ms"),
      (is_between, ":gap", coop_stall_ms, 60000),
      (assign, ":save", 0),
      (try_begin), (ge, "$g_coop_save_last_ms", "$g_coop_loop_ms"), (assign, ":save", 1), (try_end),
      (val_add, "$g_coop_stalls", 1),
      (store_sub, ":since", ":now", "$g_coop_stall_told"),
      (neg|is_between, ":since", 0, 5000),
      (assign, "$g_coop_stall_told", ":now"),
      (store_current_hours, ":hour"),
      (assign, reg1, ":gap"), (assign, reg2, ":save"), (assign, reg3, ":hour"), (assign, reg4, "$g_coop_stalls"),
      (str_store_string, s60, "@[COOP] DURAKLAMA: sure={reg1}ms kayit={reg2} kampanya_saati={reg3} toplam={reg4}"),
      (call_script, "script_coop_server_log"),
    (try_end),
    (assign, "$g_coop_loop_ms", ":now"),
  ]),

  # Client, every frame of the map: a picture that stood still, into his own connection log.
  ("coop_client_stall_look", [
    (store_application_time, ":now"),
    (try_begin),
      (gt, "$g_coop_loop_ms", 0),
      (store_sub, ":gap", ":now", "$g_coop_loop_ms"),
      (is_between, ":gap", coop_stall_ms, 3000), # longer: another window was open
      (eq, "$g_coop_stall_window", 0),
      (store_sub, ":since", ":now", "$g_coop_stall_told"),
      (neg|is_between, ":since", 0, 2000),
      (assign, "$g_coop_stall_told", ":now"),
      (call_script, "script_coop_link_client_log", 140, ":gap"),
    (try_end),
    (assign, "$g_coop_stall_window", 0),
    (assign, "$g_coop_loop_ms", ":now"),
  ]),
]
