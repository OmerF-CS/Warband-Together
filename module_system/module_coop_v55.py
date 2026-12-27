# -*- coding: utf-8 -*-
# v55. Append only: the order of the scripts must not change.
# Lands on the trading table (module_coop_table.py) and chess in a tavern or a hall. The rules of chess are in
# module_files/lua/main.lua on the scene server. The players only see the board and send their moves.
from header_common import *
from header_operations import *
from header_presentations import *
from header_triggers import *
from module_constants import *
from module_coop_constants import *
from module_coop_v44 import _put, _get, _head
from module_coop_v45 import _alive, _plane, _text
from module_coop_v46 import own_words
from module_coop_table import _rows, _small, GIVE, FIEF

# ---------------------------------------------------------------- lands
_lands = [
  # Campaign server. May he give this place away now? His own, at peace. INPUT: center, character
  ("cf_coop_fief_free", [
    (store_script_param, ":center", 1), (store_script_param, ":owner", 2),
    (is_between, ":center", centers_begin, centers_end), (gt, ":owner", 0),
    (party_slot_eq, ":center", slot_town_lord, ":owner"),
    (store_faction_of_party, ":fac", ":center"), (troop_slot_eq, ":owner", slot_troop_coop_kingdom, ":fac"),
    (neg|faction_slot_eq, ":fac", slot_faction_coop_court_center, ":center"), # the court of his kingdom
    (neg|party_slot_ge, ":center", slot_center_is_besieged_by, 1),
    (party_slot_eq, ":center", slot_party_coop_battle, 0),
    (party_slot_eq, ":center", slot_center_coop_claim, 0),
    (assign, ":free", 1),
    (try_begin),
      (is_between, ":center", villages_begin, villages_end),
      (party_get_slot, ":walls", ":center", slot_village_bound_center),
      (try_begin),
        (this_or_next|neg|party_slot_eq, ":center", slot_village_state, svs_normal),
        (party_slot_ge, ":center", slot_village_infested_by_bandits, 1),
        (assign, ":free", 0),
      (else_try), # the village goes with its castle
        (is_between, ":walls", castles_begin, castles_end), (party_slot_eq, ":walls", slot_town_lord, ":owner"),
        (assign, ":free", 0),
      (try_end),
    (try_end),
    (eq, ":free", 1),
  ]),

  # Two sworn men of one king, or the king and his vassal. INPUT: two characters
  ("cf_coop_fief_pair", [
    (store_script_param, ":a", 1), (store_script_param, ":b", 2),
    (gt, ":a", 0), (gt, ":b", 0), (neq, ":a", ":b"),
    (troop_get_slot, ":fac", ":a", slot_troop_coop_kingdom), (gt, ":fac", 0),
    (troop_slot_eq, ":b", slot_troop_coop_kingdom, ":fac"),
    (this_or_next|troop_slot_eq, ":a", slot_troop_coop_has_homage, 1), (faction_slot_eq, ":fac", slot_faction_leader, ":a"),
    (this_or_next|troop_slot_eq, ":b", slot_troop_coop_has_homage, 1), (faction_slot_eq, ":fac", slot_faction_leader, ":b"),
  ]),

  # INPUT: list, character
  ("coop_fief_rows", [
    (store_script_param, ":list", 1), (store_script_param, ":owner", 2),
    (try_for_range, ":center", centers_begin, centers_end),
      (party_slot_eq, ":center", slot_town_lord, ":owner"),
      (call_script, "script_cf_coop_fief_free", ":center", ":owner"),
      (call_script, "script_coop_table_row", ":list", FIEF, 0, ":center", 0, 1),
    (try_end),
  ]),

  # Every place of the offer changes its lord. Garrison, prisoners, buildings and taxes stay where they are. INPUT: player, from, to
  ("coop_fief_march", [
    (store_script_param, ":player", 1), (store_script_param, ":from", 2), (store_script_param, ":to", 3),
  ] + _rows(":player", GIVE, [
      (eq, ":what", FIEF), (gt, ":amount", 0),
      (try_begin),
        (is_between, ":id", castles_begin, castles_end),
        (try_for_range, ":village", villages_begin, villages_end),
          (party_slot_eq, ":village", slot_village_bound_center, ":id"), (party_slot_eq, ":village", slot_town_lord, ":from"),
          (party_set_slot, ":village", slot_town_lord, stl_unassigned),
        (try_end),
      (try_end),
      (call_script, "script_coop_fief_give", ":id", ":to"),
      (assign, reg1, ":id"), (assign, reg2, ":from"), (assign, reg3, ":to"),
      (str_store_string, s60, "@[COOP] TOPRAK_TAKASI: yer=#{reg1} veren={reg2} alan={reg3}"),
      (call_script, "script_coop_server_log"),
      (troop_get_slot, ":fac", ":to", slot_troop_coop_kingdom),
      (str_store_party_name, s1, ":id"), (str_store_troop_name, s2, ":from"), (str_store_troop_name, s3, ":to"),
      (try_for_players, ":other", 1), # the king and the other vassals
        (player_is_active, ":other"), (player_slot_ge, ":other", slot_player_coop_state, coop_state_hello_ok),
        (player_get_troop_id, ":troop", ":other"), (gt, ":troop", 0), (troop_slot_eq, ":troop", slot_troop_coop_kingdom, ":fac"),
        (str_store_string, s61, "str_coop_v55_land_given"), (call_script, "script_coop_server_notice", ":other"),
      (try_end),
  ]) + []),
]

# ---------------------------------------------------------------- chess, scene server
_slot = lambda who, name, value: (player_set_slot, who, globals()["slot_player_coop_ch_" + name], value)
_read = lambda var, who, name: (player_get_slot, var, who, globals()["slot_player_coop_ch_" + name])

# Is this player in the scene and on his feet? agent = his man
def _here(who, agent):
  return [(ge, who, 0), (player_is_active, who), (player_slot_eq, who, slot_player_coop_btl_retreated, 0), (player_get_agent_id, agent, who)] + _alive(agent)


_chess = [
  ("coop_btl_chess_name", [ # OUTPUT: s51. INPUT: unique id
    (store_script_param_1, reg22),
    (str_store_string, s52, "@pl_{reg22}_name"), (str_store_string, s51, "@?"),
    (try_begin), (gt, "$g_coop_btl_dict", 0), (dict_get_str, s51, "$g_coop_btl_dict", s52, s51), (try_end),
  ]),

  # The nearest other player. INPUT: player, agent. OUTPUT: reg0 = player or -1
  ("coop_btl_chess_partner", [
    (store_script_param, ":player", 1), (store_script_param, ":agent", 2),
    (set_fixed_point_multiplier, 100),
    (assign, ":who", -1), (assign, ":near", coop_ch_near_cm),
    (agent_get_position, pos50, ":agent"),
    (try_for_players, ":other", 1),
      (neq, ":other", ":player"),
  ] + _here(":other", ":his") + [
      (neg|agent_slot_eq, ":his", slot_agent_coop_act, coop_act_role),
      (agent_get_position, pos51, ":his"), (get_distance_between_positions, ":far", pos50, pos51), (lt, ":far", ":near"),
      (assign, ":near", ":far"), (assign, ":who", ":other"),
    (try_end),
    (assign, reg0, ":who"),
  ]),

  # 144 with coop_act_chess. INPUT: player, what
  ("coop_btl_chess_recv", [
    (store_script_param, ":player", 1), (store_script_param, ":what", 2),
    _get(":from", 6), _get(":to", 6), _get(":promo", 3),
    (try_begin),
      (eq, "$g_coop_btl_mode", 1), (eq, "$g_coop_btl_state", 1), (gt, "$g_coop_btl_dict", 0),
      (dict_get_int, ":kind", "$g_coop_btl_dict", "@skind", -1), (ge, ":kind", 0), (neq, ":kind", coop_scene_arena), (neq, ":kind", coop_scene_dungeon),
  ] + _here(":player", ":agent") + [
      (neg|agent_slot_eq, ":agent", slot_agent_coop_act, coop_act_role), (agent_slot_eq, ":agent", slot_agent_coop_con_kind, 0),
      (store_application_time, ":now"),
      (try_begin),
        (player_slot_ge, ":player", slot_player_coop_ch_table, 1),
        _read(":side", ":player", "side"),
        (try_begin),
          (eq, ":what", 3),
          (try_begin), (eq, ":side", 2), _slot(":player", "table", 0),
          (else_try), (call_script, "script_coop_btl_chess_end", ":player", 1, 1), (try_end),
        (else_try), # his window was lost
          (eq, ":what", 0), (is_between, ":side", 0, 2),
          (player_get_slot, ":table", ":player", slot_player_coop_ch_table),
          (lua_set_top, 0), (lua_push_int, ":table"), (lua_call, "@coop_chess_info", 1), (lua_to_int, ":state", 2), (lua_set_top, 0),
          (call_script, "script_coop_btl_chess_show", ":player", ":state", 0),
        (else_try),
          (eq, ":what", 2), (is_between, ":side", 0, 2),
          (player_get_slot, ":table", ":player", slot_player_coop_ch_table),
          (lua_set_top, 0), (lua_push_int, ":table"), (lua_call, "@coop_chess_info", 1), (lua_to_int, ":turn", 1), (lua_set_top, 0),
          (eq, ":turn", ":side"),
          (lua_push_int, ":table"), (lua_push_int, ":from"), (lua_push_int, ":to"), (lua_push_int, ":promo"),
          (lua_call, "@coop_chess_move", 4), (lua_to_int, ":done", 1), (lua_set_top, 0),
          (eq, ":done", 1),
          _read(":other", ":player", "with"),
          (store_add, ":until", ":now", coop_ch_move_ms), _slot(":player", "until", ":until"), _slot(":other", "until", ":until"),
          (lua_push_int, ":table"), (lua_call, "@coop_chess_info", 1), (lua_to_int, ":state", 2), (lua_set_top, 0),
          (try_begin),
            (lt, ":state", 2), (call_script, "script_coop_btl_chess_show", ":player", ":state", 0),
          (else_try), # he who moved last has won, or nobody
            (eq, ":state", 2), (call_script, "script_coop_btl_chess_end", ":player", 0, 0),
          (else_try),
            (call_script, "script_coop_btl_chess_end", ":player", 2, ":state"),
          (try_end),
        (try_end),
      (else_try),
        (eq, ":what", 0),
        (assign, ":yes", 0),
        (try_begin), # he says yes
          _read(":who", ":player", "ask"), (gt, ":who", 0), (val_sub, ":who", 1), _slot(":player", "ask", 0),
          (player_slot_ge, ":player", slot_player_coop_ch_ask_till, ":now"),
  ] + _here(":who", ":his") + [
          (player_get_unique_id, ":uid", ":who"), (player_slot_eq, ":player", slot_player_coop_ch_ask_uid, ":uid"),
          (player_slot_eq, ":who", slot_player_coop_ch_table, 0), (agent_slot_eq, ":his", slot_agent_coop_con_kind, 0),
          (set_fixed_point_multiplier, 100),
          (agent_get_position, pos50, ":agent"), (agent_get_position, pos51, ":his"), (get_distance_between_positions, ":far", pos50, pos51), (le, ":far", coop_ch_near_cm + 100),
          (assign, ":yes", 1),
          _read(":stake", ":player", "ask_stake"),
          (call_script, "script_coop_btl_chess_start", ":who", ":player", ":stake"),
        (try_end),
        (eq, ":yes", 0),
        (call_script, "script_coop_btl_chess_partner", ":player", ":agent"), (assign, ":who", reg0),
        (try_begin),
          (lt, ":who", 0), (str_store_string, s61, "str_coop_v55_nobody"), (call_script, "script_coop_btl_tell", ":player"),
        (else_try), # they play already: he looks on
          _read(":table", ":who", "table"), (gt, ":table", 0),
          _slot(":player", "table", ":table"), _slot(":player", "side", 2),
          (store_sub, ":white", ":table", 1),
          (lua_set_top, 0), (lua_push_int, ":table"), (lua_call, "@coop_chess_info", 1), (lua_to_int, ":state", 2), (lua_set_top, 0),
          (call_script, "script_coop_btl_chess_show", ":white", ":state", 0),
        (else_try),
          (player_get_unique_id, ":uid", ":who"), (call_script, "script_coop_btl_chess_name", ":uid"), (str_store_string_reg, s53, s51),
  ] + _head + [
          _put(6, 4), _put(1, 4), (multiplayer_message_put_string, coop_msg_reg, s53),
          (multiplayer_send_composite_message_to_player, ":player", coop_ev_btl_s2c_act, coop_msg_reg),
        (try_end),
      (else_try),
        (eq, ":what", 1), (is_between, ":from", 0, len(coop_ch_stakes)),
        (assign, ":stake", 0),
  ] + [i for k, stake in enumerate(coop_ch_stakes) for i in ((try_begin), (eq, ":from", k), (assign, ":stake", stake), (try_end))] + [
        (call_script, "script_coop_btl_chess_partner", ":player", ":agent"), (assign, ":who", reg0),
        (try_begin),
          (lt, ":who", 0), (str_store_string, s61, "str_coop_v55_nobody"), (call_script, "script_coop_btl_tell", ":player"),
        (else_try),
          (player_get_unique_id, ":uid", ":who"), (player_get_unique_id, ":mine", ":player"),
          (call_script, "script_coop_btl_chess_name", ":uid"), (str_store_string_reg, s1, s51),
          (player_get_agent_id, ":his", ":who"),
          (this_or_next|player_slot_ge, ":who", slot_player_coop_ch_table, 1), (agent_slot_ge, ":his", slot_agent_coop_con_kind, 1),
          (str_store_string, s61, "str_coop_v55_busy"), (call_script, "script_coop_btl_tell", ":player"),
        (else_try),
          (assign, ":poor", 0),
          (try_for_range, ":k", 0, 2),
            (assign, reg22, ":uid"), (try_begin), (eq, ":k", 1), (assign, reg22, ":mine"), (try_end),
            (str_store_string, s51, "@pl_{reg22}_gold"), (dict_get_int, ":gold", "$g_coop_btl_dict", s51, 0), (lt, ":gold", ":stake"), (assign, ":poor", 1),
          (try_end),
          (eq, ":poor", 1),
          (str_store_string, s61, "str_coop_v55_poor"), (call_script, "script_coop_btl_tell", ":player"),
        (else_try),
          (store_add, ":mark", ":player", 1), _slot(":who", "ask", ":mark"), _slot(":who", "ask_uid", ":mine"), _slot(":who", "ask_stake", ":stake"),
          (store_add, ":till", ":now", 30000), _slot(":who", "ask_till", ":till"),
          (str_store_string, s61, "str_coop_v55_asked"), (call_script, "script_coop_btl_tell", ":player"),
          (call_script, "script_coop_btl_chess_name", ":mine"), (str_store_string_reg, s1, s51), (assign, reg1, ":stake"),
          (str_store_string, s61, "str_coop_v55_ask_free"),
          (try_begin), (gt, ":stake", 0), (str_store_string, s61, "str_coop_v55_ask"), (try_end),
          (call_script, "script_coop_btl_tell", ":who"),
        (try_end),
      (try_end),
    (try_end),
  ]),

  # INPUT: two players, stake
  ("coop_btl_chess_start", [
    (store_script_param, ":a", 1), (store_script_param, ":b", 2), (store_script_param, ":stake", 3),
    (store_random_in_range, ":luck", 0, 2),
    (try_begin), (eq, ":luck", 1), (assign, ":c", ":a"), (assign, ":a", ":b"), (assign, ":b", ":c"), (try_end), # a plays white
    (store_add, ":table", ":a", 1),
    (store_application_time, ":until"), (val_add, ":until", coop_ch_move_ms),
    (try_for_range, ":side", 0, 2),
      (assign, ":one", ":a"), (assign, ":other", ":b"), (try_begin), (eq, ":side", 1), (assign, ":one", ":b"), (assign, ":other", ":a"), (try_end),
      (player_get_unique_id, ":uid", ":other"),
      _slot(":one", "table", ":table"), _slot(":one", "side", ":side"), _slot(":one", "with", ":other"), _slot(":one", "uid", ":uid"),
      _slot(":one", "stake", ":stake"), _slot(":one", "until", ":until"), _slot(":one", "ask", 0),
    (try_end),
    (lua_set_top, 0), (lua_push_int, ":table"), (lua_call, "@coop_chess_new", 1), (lua_set_top, 0),
    (call_script, "script_coop_btl_chess_set_up", ":a", ":b"), # v56b
    (call_script, "script_coop_btl_chess_show", ":a", 0, 0),
  ]),

  # The board for both and for those who look on. INPUT: one of the two, 0 goes on, 1 check, 2 white won, 3 black won, 4 draw, why it ended
  ("coop_btl_chess_show", [
    (store_script_param, ":player", 1), (store_script_param, ":status", 2), (store_script_param, ":why", 3),
    _read(":table", ":player", "table"), _read(":side", ":player", "side"), _read(":other", ":player", "with"), _read(":uid", ":player", "uid"),
    _read(":stake", ":player", "stake"), _read(":until", ":player", "until"),
    (store_application_time, ":now"), (val_sub, ":until", ":now"), (val_div, ":until", 1000), (val_clamp, ":until", 0, 256),
    (call_script, "script_coop_btl_chess_men", ":player", ":table"), # v56b
    (player_get_unique_id, ":mine", ":player"),
    (call_script, "script_coop_btl_chess_name", ":mine"), (str_store_string_reg, s53, s51),
    (call_script, "script_coop_btl_chess_name", ":uid"), (str_store_string_reg, s54, s51),
    (try_begin), (eq, ":side", 1), (str_store_string_reg, s55, s53), (str_store_string_reg, s53, s54), (str_store_string_reg, s54, s55), (try_end), # white first
    (lua_set_top, 0), (lua_push_int, ":table"), (lua_call, "@coop_chess_info", 1),
    (lua_to_int, ":turn", 1), (lua_to_int, ":last_from", 3), (lua_to_int, ":last_to", 4), (lua_to_int, ":moves", 5), (lua_set_top, 0),
    (val_clamp, ":moves", 0, 219), (try_begin), (ge, ":status", 2), (assign, ":moves", 0), (try_end),
    (try_for_players, ":to", 1),
      (player_is_active, ":to"), (player_slot_eq, ":to", slot_player_coop_ch_table, ":table"),
      _read(":you", ":to", "side"), (player_get_unique_id, ":his", ":to"),
      (this_or_next|eq, ":you", 2), (this_or_next|eq, ":to", ":player"), (eq, ":to", ":other"),
      (this_or_next|neq, ":to", ":other"), (eq, ":his", ":uid"),
  ] + _head + [
      _put(6, 4), _put(2, 4), _put(":you", 2), _put(":turn", 2), _put(":status", 4), _put(":why", 4), _put(":last_from", 7), _put(":last_to", 7),
      _put(":until", 8), _put(":stake", 12),
      (try_for_range, ":k", 0, 11),
        (lua_push_int, ":table"), (lua_push_int, ":k"), (lua_call, "@coop_chess_word", 2), (lua_to_int, ":v", 1), (lua_set_top, 0), _put(":v", 24),
      (try_end),
      (assign, ":n", 0), (try_begin), (eq, ":you", ":turn"), (assign, ":n", ":moves"), (try_end),
      _put(":n", 8),
      (try_for_range, ":k", 0, ":n"),
        (lua_push_int, ":table"), (lua_push_int, ":k"), (lua_call, "@coop_chess_choice", 2), (lua_to_int, ":v", 1), (lua_set_top, 0), _put(":v", 12),
      (try_end),
      (multiplayer_message_put_string, coop_msg_reg, s53), (multiplayer_message_put_string, coop_msg_reg, s54),
      (multiplayer_send_composite_message_to_player, ":to", coop_ev_btl_s2c_act, coop_msg_reg),
    (try_end),
  ]),

  # INPUT: one of the two, 0 he won, 1 he lost, 2 nobody, why (0 mate, 1 gave up or left, 2 time, 3..6 draws)
  ("coop_btl_chess_end", [
    (store_script_param, ":player", 1), (store_script_param, ":result", 2), (store_script_param, ":why", 3),
    _read(":table", ":player", "table"), _read(":side", ":player", "side"), _read(":uid", ":player", "uid"), _read(":stake", ":player", "stake"),
    (player_get_unique_id, ":mine", ":player"),
    (assign, ":status", 4),
    (try_begin), (lt, ":result", 2), (store_add, ":status", ":side", ":result"), (val_mod, ":status", 2), (val_add, ":status", 2), (try_end),
    (call_script, "script_coop_btl_chess_show", ":player", ":status", ":why"),
    (call_script, "script_coop_btl_chess_over", ":player"), # v56b
    (try_for_players, ":one", 1), (player_slot_eq, ":one", slot_player_coop_ch_table, ":table"), _slot(":one", "table", 0), (try_end),
    (lua_set_top, 0), (lua_push_int, ":table"), (lua_call, "@coop_chess_free", 1), (lua_set_top, 0),
    (assign, ":winner", ":mine"), (assign, ":loser", ":uid"),
    (try_begin), (eq, ":result", 1), (assign, ":winner", ":uid"), (assign, ":loser", ":mine"), (try_end),
    (call_script, "script_coop_btl_chess_name", ":winner"), (str_store_string_reg, s1, s51),
    (call_script, "script_coop_btl_chess_name", ":loser"), (str_store_string_reg, s2, s51),
    (assign, reg1, ":stake"),
    (try_begin), (eq, ":result", 2), (str_store_string, s61, "str_coop_v55_draw"),
    (else_try), (gt, ":stake", 0), (str_store_string, s61, "str_coop_v55_won_stake"),
    (else_try), (str_store_string, s61, "str_coop_v55_won"), (try_end),
    (try_for_players, ":one", 1), (player_is_active, ":one"), (call_script, "script_coop_btl_tell", ":one"), (try_end),
    (assign, reg1, ":winner"), (assign, reg2, ":loser"), (assign, reg3, ":result"), (assign, reg4, ":why"), (assign, reg5, ":stake"),
    (str_store_string, s60, "@[COOP] SATRANC: kazanan={reg1} kaybeden={reg2} sonuc={reg3} neden={reg4} bahis={reg5}"),
    (call_script, "script_coop_server_log"),
    (try_begin), # the purses are in the campaign
      (lt, ":result", 2), (gt, ":stake", 0),
      (store_mul, ":packed", coop_center_act_chess, 65536), (val_add, ":packed", ":stake"),
      (lua_set_top, 0), (lua_push_int, ":winner"), (lua_push_int, ":packed"), (lua_push_int, ":loser"),
      (lua_call, "@coop_ipc_battle_send_social", 3), (lua_set_top, 0),
    (try_end),
  ]),

  # Twice a second: who left has lost, who thinks too long as well.
  ("coop_btl_chess_tick", [
    (try_begin),
      (multiplayer_is_server), (neg|multiplayer_is_campaign),
      (eq, "$g_coop_btl_mode", 1), (eq, "$g_coop_btl_state", 1), (gt, "$g_coop_btl_dict", 0),
      (call_script, "script_coop_btl_chess_boards"), # v56b
      (store_application_time, ":now"),
      (try_for_players, ":player", 1),
        (player_is_active, ":player"), _read(":table", ":player", "table"), (gt, ":table", 0),
        _read(":side", ":player", "side"),
        (try_begin),
          (eq, ":side", 2),
          (store_sub, ":white", ":table", 1),
          (try_begin), (player_is_active, ":white"), (player_slot_eq, ":white", slot_player_coop_ch_table, ":table"), (else_try), _slot(":player", "table", 0), (try_end),
        (else_try),
          (assign, ":there", 0),
          (try_begin),
  ] + _here(":player", ":agent") + [
            (assign, ":there", 1),
            _read(":other", ":player", "with"),
  ] + _here(":other", ":his") + [
            (player_get_unique_id, ":uid", ":other"), (player_slot_eq, ":player", slot_player_coop_ch_uid, ":uid"),
            (player_slot_eq, ":other", slot_player_coop_ch_table, ":table"),
            (assign, ":there", 2),
          (try_end),
          (try_begin),
            (eq, ":there", 0), (call_script, "script_coop_btl_chess_end", ":player", 1, 1),
          (else_try),
            (eq, ":there", 1), (call_script, "script_coop_btl_chess_end", ":player", 0, 1),
          (else_try),
            _read(":until", ":player", "until"), (gt, ":now", ":until"),
            (lua_set_top, 0), (lua_push_int, ":table"), (lua_call, "@coop_chess_info", 1), (lua_to_int, ":turn", 1), (lua_set_top, 0),
            (eq, ":turn", ":side"),
            (call_script, "script_coop_btl_chess_end", ":player", 1, 2),
          (try_end),
        (try_end),
      (try_end),
    (try_end),
  ]),

  # Campaign server: the stake. He pays what he has. INPUT: scene, party of the winner, stake, unique id of the loser. OUTPUT: reg0, reg1 = paid
  ("coop_chess_paid", [
    (store_script_param, ":slot", 1), (store_script_param, ":party", 2), (store_script_param, ":stake", 3), (store_script_param, ":uid", 4),
    (assign, ":ok", 0), (assign, ":paid", 0), (assign, ":loser", -1),
    (try_for_range, ":k", 0, coop_max_players),
      (store_add, ":p", "p_coop_player_00", ":k"), (gt, ":uid", 0), (party_slot_eq, ":p", slot_party_coop_owner_uid, ":uid"), (assign, ":loser", ":p"),
    (try_end),
    (store_add, ":mark", ":slot", 1),
    (try_begin),
      (ge, ":loser", 0), (neq, ":loser", ":party"), (party_slot_eq, ":party", slot_party_coop_battle, ":mark"),
      (is_between, ":stake", 1, max(coop_ch_stakes) + 1),
      (store_sub, ":rich", ":party", "p_coop_player_00"), (val_add, ":rich", "trp_coop_player_00"),
      (store_sub, ":poor", ":loser", "p_coop_player_00"), (val_add, ":poor", "trp_coop_player_00"),
      (store_troop_gold, ":paid", ":poor"), (val_min, ":paid", ":stake"), (val_max, ":paid", 0),
      (assign, ":ok", 1),
      (gt, ":paid", 0),
      (troop_remove_gold, ":poor", ":paid"), (troop_add_gold, ":rich", ":paid"),
      (try_for_players, ":player", 1), # who is back on the map already
        (player_is_active, ":player"), (player_slot_ge, ":player", slot_player_coop_state, coop_state_hello_ok), (player_get_party_id, ":his", ":player"),
        (try_begin), (eq, ":his", ":loser"), (call_script, "script_coop_server_send_inventory", ":player", ":poor"),
        (else_try), (eq, ":his", ":party"), (call_script, "script_coop_server_send_inventory", ":player", ":rich"), (try_end),
      (try_end),
    (try_end),
    (assign, reg1, ":party"), (assign, reg2, ":loser"), (assign, reg3, ":stake"), (assign, reg4, ":paid"),
    (str_store_string, s60, "@[COOP] SATRANC_BAHSI: kazanan={reg1} kaybeden={reg2} bahis={reg3} odenen={reg4}"),
    (call_script, "script_coop_server_log"),
    (assign, reg0, ":ok"), (assign, reg1, ":paid"),
  ]),
]

# ---------------------------------------------------------------- chess, the player
_T = "trp_temp_array_a"
_CELL, _MOVES = coop_ch_cells, 30100      # what stands on a square; his moves: from + 64 * to
_WHITE, _BLACK = "trp_temp_troop", "trp_temp_array_c" # their names only
def _pick(var, names):
  """names: value -> string"""
  out = []
  for k, (value, name) in enumerate(names):
    out += [(else_try) if k else (try_begin), (eq, var, value), (str_store_string, s57, name)]
  return out + [(try_end)]


_client = [
  # INPUT: what, from, to, becomes
  ("coop_client_chess_send", [
    (store_script_param, ":what", 1), (store_script_param, ":from", 2), (store_script_param, ":to", 3), (store_script_param, ":promo", 4),
  ] + _head + [
    _put(coop_act_chess, 4), _put(":what", 4), _put(":from", 6), _put(":to", 6), _put(":promo", 3),
    (multiplayer_send_composite_message_to_server, coop_ev_btl_c2s_act, coop_msg_reg),
  ]),

  ("coop_client_chess_recv", [
    _get(":what", 4),
    (try_begin),
      (eq, ":what", 1),
      (multiplayer_cur_message_get_string, s53), (troop_set_name, _WHITE, s53),
      (assign, "$g_coop_ch_window", 1),
    (else_try),
      (eq, ":what", 2),
      _get("$g_coop_ch_you", 2), _get("$g_coop_ch_turn", 2), _get("$g_coop_ch_status", 4), _get("$g_coop_ch_why", 4),
      _get("$g_coop_ch_last_from", 7), _get("$g_coop_ch_last_to", 7), _get(":secs", 8), _get("$g_coop_ch_stake", 12),
      (store_application_time, "$g_coop_ch_until"), (val_mul, ":secs", 1000), (val_add, "$g_coop_ch_until", ":secs"),
      (try_for_range, ":k", 0, 11),
        _get(":v", 24),
        (try_for_range, ":j", 0, 6),
          (store_mul, ":sq", ":k", 6), (val_add, ":sq", ":j"),
          (store_mod, ":man", ":v", 16), (val_div, ":v", 16),
          (lt, ":sq", 64), (val_add, ":sq", _CELL), (troop_set_slot, _T, ":sq", ":man"),
        (try_end),
      (try_end),
      _get("$g_coop_ch_moves", 8),
      (try_for_range, ":k", 0, "$g_coop_ch_moves"), _get(":v", 12), (store_add, ":s", _MOVES, ":k"), (troop_set_slot, _T, ":s", ":v"), (try_end),
      (multiplayer_cur_message_get_string, s53), (multiplayer_cur_message_get_string, s54),
      (troop_set_name, _WHITE, s53), (troop_set_name, _BLACK, s54),
      (assign, "$g_coop_ch_window", 2), (assign, "$g_coop_ch_from", -1), (assign, "$g_coop_ch_promo", -1), (assign, "$g_coop_ch_sure", 0),
    (try_end),
    (assign, "$g_coop_ch_dirty", 1),
    (try_begin),
      (neg|is_presentation_active, "prsnt_coop_chess"), (assign, "$g_coop_ch_cam", 0), (start_presentation, "prsnt_coop_chess"),
    (try_end),
  ]),

  # May he go there? INPUT: from, to. OUTPUT: reg0
  ("coop_client_chess_may", [
    (store_script_param, ":from", 1), (store_script_param, ":to", 2),
    (store_mul, ":move", ":to", 64), (val_add, ":move", ":from"), (assign, ":may", 0),
    (try_for_range, ":k", 0, "$g_coop_ch_moves"), (store_add, ":s", _MOVES, ":k"), (troop_slot_eq, _T, ":s", ":move"), (assign, ":may", 1), (try_end),
    (assign, reg0, ":may"),
  ]),

  ("coop_client_chess_place", [(assign, reg0, 0)]), # v56b: not used any more, the order of the scripts stays

  # INPUT: left, bottom, width, height, colour, alpha
  ("coop_client_chess_box", [
    (store_script_param, ":x", 1), (store_script_param, ":y", 2), (store_script_param, ":w", 3), (store_script_param, ":h", 4),
    (store_script_param, ":colour", 5), (store_script_param, ":alpha", 6),
    (create_mesh_overlay, ":box", "mesh_white_plane"), (overlay_set_color, ":box", ":colour"), (overlay_set_alpha, ":box", ":alpha"),
    (val_mul, ":w", 50), (val_mul, ":h", 50),
    (position_set_x, pos1, ":w"), (position_set_y, pos1, ":h"), (overlay_set_size, ":box", pos1),
    (position_set_x, pos1, ":x"), (position_set_y, pos1, ":y"), (overlay_set_position, ":box", pos1),
  ]),

  ("coop_client_chess_man", [(assign, reg0, 0)]), # v56b: not used any more

  # He clicked on the board. INPUT: square
  ("coop_client_chess_click", [
    (store_script_param_1, ":sq"),
    (try_begin),
      (lt, "$g_coop_ch_status", 2), (eq, "$g_coop_ch_you", "$g_coop_ch_turn"), (gt, "$g_coop_ch_moves", 0),
      (assign, "$g_coop_ch_dirty", 1), (assign, "$g_coop_ch_promo", -1), (assign, "$g_coop_ch_sure", 0),
      (assign, ":may", 0),
      (try_begin), (ge, "$g_coop_ch_from", 0), (call_script, "script_coop_client_chess_may", "$g_coop_ch_from", ":sq"), (assign, ":may", reg0), (try_end),
      (try_begin),
        (eq, ":may", 1),
        (store_add, ":s", _CELL, "$g_coop_ch_from"), (troop_get_slot, ":man", _T, ":s"), (store_mod, ":man", ":man", 6),
        (try_begin), # a pawn at the end of the board
          (eq, ":man", 1), (neg|is_between, ":sq", 8, 56), (assign, "$g_coop_ch_promo", ":sq"),
        (else_try),
          (call_script, "script_coop_client_chess_send", 2, "$g_coop_ch_from", ":sq", 0),
          (assign, "$g_coop_ch_moves", 0), (assign, "$g_coop_ch_from", -1),
        (try_end),
      (else_try),
        (store_add, ":s", _CELL, ":sq"), (troop_get_slot, ":man", _T, ":s"), (gt, ":man", 0),
        (val_sub, ":man", 1), (val_div, ":man", 6), (eq, ":man", "$g_coop_ch_you"), (neq, ":sq", "$g_coop_ch_from"),
        (assign, "$g_coop_ch_from", ":sq"),
      (else_try),
        (assign, "$g_coop_ch_from", -1),
      (try_end),
    (try_end),
  ]),

  # Esc and the button on the right. Who still plays has to say it twice.
  ("coop_client_chess_leave", [
    (try_begin),
      (eq, "$g_coop_ch_window", 2), (lt, "$g_coop_ch_status", 2), (neq, "$g_coop_ch_you", 2),
      (try_begin),
        (eq, "$g_coop_ch_sure", 0), (assign, "$g_coop_ch_sure", 1), (assign, "$g_coop_ch_dirty", 1),
      (else_try),
        (call_script, "script_coop_client_chess_send", 3, 0, 0, 0), # the server answers with the end of the game
      (try_end),
    (else_try),
      (try_begin), (eq, "$g_coop_ch_window", 2), (lt, "$g_coop_ch_status", 2), (call_script, "script_coop_client_chess_send", 3, 0, 0, 0), (try_end),
      (assign, "$g_coop_ch_window", 0),
    (try_end),
  ]),
]

coop_v55_scripts = _lands + _chess + _client

_X = 825 # the middle of the right side
_button = lambda var, text, y: [(create_game_button_overlay, var, text), (position_set_x, pos1, _X), (position_set_y, pos1, y), (overlay_set_position, var, pos1)]
_box = lambda x, y, w, h, colour, alpha: (call_script, "script_coop_client_chess_box", x, y, w, h, colour, alpha)

coop_v55_presentations = [
  ("coop_chess", prsntf_manual_end_only, 0, [
    (ti_on_presentation_load, [
      (set_fixed_point_multiplier, 1000),
      (presentation_set_duration, 999999),
      (assign, "$g_coop_ch_dirty", 0),
  ] + [(assign, "$g_coop_ch_" + n, -1) for n in ("b0", "b1", "b2", "b3", "p2", "p3", "p4", "p5", "out", "clock")] + [
      (str_store_troop_name, s1, _WHITE),
      (try_begin),
        (eq, "$g_coop_ch_window", 1),
        _box(300, 220, 400, 330, 0x0E0B08, 0xE8),
  ] + _text(reg0, "str_coop_v55_title", 500, 505, 1300, 0xFFDA91) + _text(reg0, "str_coop_v55_stake_ask", 500, 470, 900, 0xE8DCC0)
    + [i for k, stake in enumerate(coop_ch_stakes) for i in [(assign, reg1, stake), (create_game_button_overlay, "$g_coop_ch_b%d" % k, "str_coop_v55_stake" if stake else "str_coop_v55_friendly"),
        (position_set_x, pos1, 410 + 180 * (k % 2)), (position_set_y, pos1, 400 - 60 * (k // 2)), (overlay_set_position, "$g_coop_ch_b%d" % k, pos1)]] + [
        (create_game_button_overlay, "$g_coop_ch_out", "str_coop_tb_close"), (position_set_x, pos1, 500), (position_set_y, pos1, 250), (overlay_set_position, "$g_coop_ch_out", pos1),
      (else_try),
        (eq, "$g_coop_ch_window", 2),
        (call_script, "script_coop_client_chess_eyes"), (call_script, "script_coop_client_chess_marks", 0), # v56b: the board itself stands in the scene
        (set_fixed_point_multiplier, 1000),
        _box(_X - 165, 40, 330, 670, 0x0E0B08, 0xA0),
        (str_store_troop_name, s1, _WHITE), (str_store_troop_name, s2, _BLACK), (assign, reg1, "$g_coop_ch_stake"),
  ] + _text(reg0, "str_coop_v55_white", _X, 680, 1050, 0xF7EFDC) + _text(reg0, "str_coop_v55_black", _X, 650, 1050, 0xB8A98A) + [
        (try_begin), (gt, "$g_coop_ch_stake", 0),
  ] + _text(reg0, "str_coop_v55_stake", _X, 615, 900, 0xFFE680) + [
        (else_try),
  ] + _text(reg0, "str_coop_v55_friendly", _X, 615, 900, 0xFFE680) + [
        (try_end),
        (try_begin), # how it stands
          (ge, "$g_coop_ch_status", 2),
          (try_begin), (eq, "$g_coop_ch_status", 4), (str_store_string, s57, "str_coop_v55_is_draw"),
          (else_try), (eq, "$g_coop_ch_you", 2), (try_begin), (eq, "$g_coop_ch_status", 3), (str_store_string_reg, s1, s2), (try_end), (str_store_string, s57, "str_coop_v55_he_won"),
          (else_try), (store_sub, ":won", "$g_coop_ch_status", 2), (eq, ":won", "$g_coop_ch_you"), (str_store_string, s57, "str_coop_v55_you_won"),
          (else_try), (str_store_string, s57, "str_coop_v55_you_lost"), (try_end),
  ] + _text(reg0, s57, _X, 520, 1500, 0xFFDA91) + _pick("$g_coop_ch_why", [(k, "str_coop_v55_why_%d" % k) for k in range(7)]) + _text(reg0, s57, _X, 485, 900, 0xE8DCC0) + [
        (else_try),
          (try_begin), (eq, "$g_coop_ch_turn", 1), (str_store_string_reg, s1, s2), (try_end),
          (str_store_string, s57, "str_coop_v55_thinks"), (try_begin), (eq, "$g_coop_ch_you", "$g_coop_ch_turn"), (str_store_string, s57, "str_coop_v55_your_move"), (try_end),
  ] + _text(reg0, s57, _X, 530, 1200, 0xFFDA91) + [
          (try_begin), (eq, "$g_coop_ch_status", 1),
  ] + _text(reg0, "str_coop_v55_check", _X, 495, 1300, 0xFF6040) + [
          (try_end),
          (assign, reg1, 0),
  ] + _text("$g_coop_ch_clock", "str_coop_v55_clock", _X, 460, 900, 0xE8DCC0) + [
          (try_begin),
            (ge, "$g_coop_ch_promo", 0),
  ] + _text(reg0, "str_coop_v55_becomes", _X, 400, 1000, 0xFFE680)
    + [i for k, (piece, name) in enumerate(((5, "queen"), (4, "rook"), (3, "bishop"), (2, "knight"))) for i in _small("$g_coop_ch_p%d" % piece, "str_coop_v55_" + name, 705 + 80 * k, 365)] + [
          (else_try),
            (eq, "$g_coop_ch_you", "$g_coop_ch_turn"),
  ] + _text(reg0, "str_coop_v55_help", _X, 400, 800, 0xB8A98A) + [
          (else_try),
            (eq, "$g_coop_ch_you", 2),
  ] + _text(reg0, "str_coop_v55_looks_on", _X, 400, 800, 0xB8A98A) + [
          (try_end),
        (try_end),
        (str_store_string, s57, "str_coop_v55_give_up"),
        (try_begin), (this_or_next|ge, "$g_coop_ch_status", 2), (eq, "$g_coop_ch_you", 2), (str_store_string, s57, "str_coop_tb_close"),
        (else_try), (eq, "$g_coop_ch_sure", 1),
  ] + _text(reg0, "str_coop_v55_sure", _X, 150, 800, 0xFF9070) + [
        (try_end),
  ] + _button("$g_coop_ch_out", s57, 90) + [
      (try_end),
    ]),
    (ti_on_presentation_event_state_change, [
      (store_trigger_param_1, ":object"),
      (try_begin),
        (eq, ":object", "$g_coop_ch_out"), (call_script, "script_coop_client_chess_leave"),
  ] + [i for k in range(len(coop_ch_stakes)) for i in ((else_try), (eq, ":object", "$g_coop_ch_b%d" % k),
        (call_script, "script_coop_client_chess_send", 1, k, 0, 0), (assign, "$g_coop_ch_window", 0))]
    + [i for piece in (2, 3, 4, 5) for i in ((else_try), (eq, ":object", "$g_coop_ch_p%d" % piece), (ge, "$g_coop_ch_promo", 0), (ge, "$g_coop_ch_from", 0),
        (call_script, "script_coop_client_chess_send", 2, "$g_coop_ch_from", "$g_coop_ch_promo", piece),
        (assign, "$g_coop_ch_moves", 0), (assign, "$g_coop_ch_promo", -1), (assign, "$g_coop_ch_from", -1), (assign, "$g_coop_ch_dirty", 1))] + [
      (try_end),
    ]),
    (ti_on_presentation_run, [
      (set_fixed_point_multiplier, 1000),
      (try_begin),
        (this_or_next|eq, "$g_coop_ch_window", 0), (eq, "$g_coop_btl_returning", 1),
        (assign, "$g_coop_ch_window", 0), (call_script, "script_coop_client_chess_eyes_off"), (presentation_set_duration, 0),
      (else_try),
        (eq, "$g_coop_ch_dirty", 1), (assign, "$g_coop_ch_dirty", 0), (start_presentation, "prsnt_coop_chess"),
      (else_try),
        (key_clicked, key_escape), (call_script, "script_coop_client_chess_leave"),
      (else_try),
        (eq, "$g_coop_ch_window", 2),
        (try_begin),
          (ge, "$g_coop_ch_clock", 0),
          (store_application_time, ":now"), (store_sub, reg1, "$g_coop_ch_until", ":now"), (val_add, reg1, 999), (val_div, reg1, 1000), (val_max, reg1, 0),
          (neq, reg1, "$g_coop_ch_shown"), (assign, "$g_coop_ch_shown", reg1),
          (overlay_set_text, "$g_coop_ch_clock", "str_coop_v55_clock"),
        (try_end),
        (try_begin), # the board may come a moment after the news of it
          (this_or_next|lt, "$g_coop_ch_board", 0), (eq, "$g_coop_ch_cam", 0),
          (call_script, "script_coop_client_chess_eyes"), (call_script, "script_coop_client_chess_marks", 0), (set_fixed_point_multiplier, 1000),
        (try_end),
        (key_clicked, key_left_mouse_button),
        (mouse_get_position, pos1), (position_get_x, ":x", pos1), (position_get_y, ":y", pos1), (lt, ":x", _X - 165),
        (call_script, "script_coop_client_chess_hit", ":x", ":y"), (assign, ":y", reg0), (ge, ":y", 0),
        (call_script, "script_coop_client_chess_click", ":y"),
      (try_end),
    ]),
  ]),
]

coop_v55_strings = [
  ("coop_v55_lands", "Lands"),
  ("coop_v55_town", "{s1} (town)"),
  ("coop_v55_castle", "{s1} (castle with its village)"),
  ("coop_v55_village", "{s1} (village)"),
  ("coop_v55_lands_why", "Two sworn men of the same kingdom can trade lands. Not during a siege or a raid. The court of a king stays."),
  ("coop_v55_land_given", "{s2} gave {s1} to {s3} in a trade."),
  ("coop_v55_nobody", "Nobody is close enough to play chess. Walk up to another player."),
  ("coop_v55_busy", "{s1} is busy."),
  ("coop_v55_poor", "One of you does not have that much money."),
  ("coop_v55_asked", "You ask {s1} to play chess. Waiting for an answer."),
  ("coop_v55_ask", "{s1} asks you to play chess for {reg1} denars. Press F10 to accept."),
  ("coop_v55_ask_free", "{s1} asks you to play chess. Press F10 to accept."),
  ("coop_v55_won", "{s1} beats {s2} at chess!"),
  ("coop_v55_won_stake", "{s1} beats {s2} at chess and wins the stake of {reg1} denars!"),
  ("coop_v55_draw", "The game of chess between {s1} and {s2} ends in a draw."),
  ("coop_v55_title", "Chess with {s1}"),
  ("coop_v55_stake_ask", "What do you play for?"),
  ("coop_v55_friendly", "Friendly game"),
  ("coop_v55_stake", "{reg1} denars"),
  ("coop_v55_white", "White: {s1}"),
  ("coop_v55_black", "Black: {s2}"),
  ("coop_v55_your_move", "Your move"),
  ("coop_v55_thinks", "{s1} is thinking"),
  ("coop_v55_check", "Check!"),
  ("coop_v55_clock", "Time for this move: {reg1}"),
  ("coop_v55_help", "Click your piece, then the square."),
  ("coop_v55_looks_on", "You are looking on."),
  ("coop_v55_becomes", "Your pawn becomes:"),
  ("coop_v55_queen", "Queen"),
  ("coop_v55_rook", "Rook"),
  ("coop_v55_bishop", "Bishop"),
  ("coop_v55_knight", "Knight"),
  ("coop_v55_give_up", "Give up"),
  ("coop_v55_sure", "You lose the game if you leave. Press again."),
  ("coop_v55_you_won", "You won!"),
  ("coop_v55_you_lost", "You lost."),
  ("coop_v55_he_won", "{s1} won!"),
  ("coop_v55_is_draw", "A draw"),
  ("coop_v55_why_0", "Checkmate."),
  ("coop_v55_why_1", "One side gave up or left."),
  ("coop_v55_why_2", "The time was over."),
  ("coop_v55_why_3", "Stalemate."),
  ("coop_v55_why_4", "The same position came three times."),
  ("coop_v55_why_5", "Fifty moves without a capture or a pawn."),
  ("coop_v55_why_6", "Nobody can win any more."),
]
