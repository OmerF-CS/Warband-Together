# -*- coding: utf-8 -*-
# v49. Append only: the order of the scripts must not change.
# The arena: a duel between two players who agree on it there, everybody else looks on from the stand.
# And a world that was made in another language gets the names of the language it is opened in.
from header_common import *
from header_operations import *
from header_parties import *
from header_items import *
from module_constants import *
from module_coop_constants import *
from header_mission_templates import *
from module_coop_tournament import _send

_text = lambda name: "str_coop_v49_" + name
def _tell(player, name):
  return [(str_store_string, s61, _text(name))] + _send(player, coop_ev_btl_s2c_notice, [s61])

_arena = [
  # Scene server. INPUT: agent. OUTPUT: reg0 = 1 he fights in this bout, reg1 = his team. A horse counts as its rider.
  ("coop_ar_fights", [
    (store_script_param_1, ":agent"),
    (assign, ":fights", 0), (assign, ":team", -1),
    (try_begin), (agent_is_active, ":agent"), (neg|agent_is_human, ":agent"), (agent_get_rider, ":agent", ":agent"), (try_end),
    (try_begin),
      (ge, ":agent", 0), (agent_is_active, ":agent"), (agent_get_team, ":team", ":agent"),
      (try_begin),
        (agent_slot_eq, ":agent", slot_agent_coop_arena, 1), (assign, ":fights", 1),
      (else_try),
        (neg|agent_is_non_player, ":agent"), (agent_get_player_id, ":p", ":agent"), (ge, ":p", 0), (player_is_active, ":p"),
        (player_slot_eq, ":p", slot_player_coop_ar_in, 1), (player_slot_eq, ":p", slot_player_coop_ar_out, 0), (assign, ":fights", 1),
      (try_end),
    (try_end),
    (assign, reg0, ":fights"), (assign, reg1, ":team"),
  ]),

  # ti_on_agent_hit during a bout. Who looks on neither strikes nor is struck, comrades of a tournament do not hurt each other,
  # and a duel begins three seconds after both have been put on their places. INPUT: who was hit, who hit him. OUTPUT: reg0 = 1 it counts
  ("coop_ar_blow", [
    (store_script_param, ":hurt", 1), (store_script_param, ":from", 2),
    (call_script, "script_coop_ar_fights", ":hurt"), (assign, ":counts", reg0), (assign, ":team", reg1),
    (try_begin),
      (eq, ":team", -1), (neg|agent_is_human, ":hurt"), (assign, ":counts", 1), # a horse without a rider
    (try_end),
    (try_begin),
      (eq, ":counts", 1), (ge, ":from", 0), (neq, ":from", ":hurt"),
      (call_script, "script_coop_ar_fights", ":from"),
      (try_begin), (eq, reg0, 0), (assign, ":counts", 0),
      (else_try), (eq, "$g_coop_ar_state", 2), (eq, reg1, ":team"), (assign, ":counts", 0), (try_end),
    (try_end),
    (try_begin),
      (eq, "$g_coop_ar_state", coop_ar_state_duel),
      (store_application_time, ":now"), (val_sub, ":now", "$g_coop_ar_t0"), (is_between, ":now", 0, coop_ad_ready_ms), (assign, ":counts", 0),
    (try_end),
    (assign, reg0, ":counts"),
  ]),

  # Somebody leaves the sands, with his horse. INPUT: agent
  ("coop_ar_gone", [
    (store_script_param_1, ":agent"),
    (try_begin),
      (ge, ":agent", 0), (agent_is_active, ":agent"),
      (try_begin), (agent_get_horse, ":horse", ":agent"), (ge, ":horse", 0), (agent_is_active, ":horse"), (agent_fade_out, ":horse"), (try_end),
      (agent_fade_out, ":agent"),
    (try_end),
  ]),
  # The horses whose riders have fallen
  ("coop_ar_strays", [
    (try_for_agents, ":horse"),
      (agent_is_active, ":horse"), (neg|agent_is_human, ":horse"),
      (agent_get_rider, ":rider", ":horse"), (assign, ":ridden", 0),
      (try_begin), (ge, ":rider", 0), (agent_is_active, ":rider"), (agent_is_alive, ":rider"), (assign, ":ridden", 1), (try_end),
      (eq, ":ridden", 0), (agent_fade_out, ":horse"),
    (try_end),
  ]),

  # Where a visitor of the arena stands: on the stand, as in Native (entry 50, the master at 52). OUTPUT: reg0 = entry
  ("coop_ar_stand", [
    (set_fixed_point_multiplier, 100), (assign, ":entry", 50),
    (entry_point_get_position, pos50, 50), (position_get_x, ":x", pos50), (position_get_y, ":y", pos50),
    (try_begin), (eq, ":x", 0), (eq, ":y", 0), (assign, ":entry", 0), (try_end),
    (assign, reg0, ":entry"),
  ]),
  # Once a second: who has fallen, or has no man for another reason, gets up on the stand after three seconds and looks on.
  ("coop_ar_stand_tick", [
    (try_begin),
      (gt, "$g_coop_ar_state", 0),
      (store_application_time, ":now"), (val_max, ":now", 1),
      (try_for_players, ":p", 1), # who looks on is nobody's enemy, or the fighters would run and shoot at the stand
        (player_is_active, ":p"), (this_or_next|neg|player_slot_eq, ":p", slot_player_coop_ar_in, 1), (player_slot_ge, ":p", slot_player_coop_ar_out, 1),
        (player_get_agent_id, ":agent", ":p"), (ge, ":agent", 0), (agent_is_active, ":agent"), (agent_is_alive, ":agent"),
        (agent_get_team, ":team", ":agent"), (neq, ":team", 7),
        (agent_set_team, ":agent", 7), (agent_set_slot, ":agent", slot_agent_coop_side, 7),
      (try_end),
      (try_for_players, ":p", 1),
        (player_is_active, ":p"), (player_slot_eq, ":p", slot_player_coop_btl_spawned, 1), (player_slot_eq, ":p", slot_player_coop_btl_retreated, 0),
        (player_slot_eq, ":p", slot_player_coop_ar_in, 1), (player_slot_ge, ":p", slot_player_coop_ar_out, 1),
        (player_get_agent_id, ":agent", ":p"), (assign, ":up", 0),
        (try_begin), (ge, ":agent", 0), (agent_is_active, ":agent"), (agent_is_alive, ":agent"), (player_slot_eq, ":p", slot_player_coop_ar_out, coop_ar_on_stand), (assign, ":up", 1), (try_end),
        (player_get_slot, ":since", ":p", slot_player_coop_btl_fell_ms),
        (try_begin),
          (eq, ":up", 1), (player_set_slot, ":p", slot_player_coop_btl_fell_ms, 0),
        (else_try),
          (eq, ":since", 0), (player_set_slot, ":p", slot_player_coop_btl_fell_ms, ":now"),
        (else_try),
          (store_sub, ":lies", ":now", ":since"), (neg|is_between, ":lies", 0, coop_ar_lies_ms),
          (player_set_slot, ":p", slot_player_coop_btl_fell_ms, 0), (player_set_slot, ":p", slot_player_coop_ar_out, coop_ar_on_stand),
          (call_script, "script_coop_ar_respawn_player", ":p"),
        (try_end),
      (try_end),
    (try_end),
  ]),

  # The places of a duel in the middle (Native mt_arena_challenge_fight). INPUT: team 0 / 1. OUTPUT: reg0 = entry
  ("coop_ad_place", [
    (store_script_param_1, ":team"),
    (set_fixed_point_multiplier, 100),
    (store_mul, ":entry", ":team", 2), (val_add, ":entry", 56),
    (entry_point_get_position, pos50, ":entry"), (position_get_x, ":x", pos50), (position_get_y, ":y", pos50),
    (try_begin), (eq, ":x", 0), (eq, ":y", 0), (call_script, "script_coop_ar_entry", ":team", 0), (assign, ":entry", reg0), (try_end),
    (assign, reg0, ":entry"),
  ]),

  # He speaks to another player in the arena. INPUT: player, agent
  ("coop_ad_talk", [
    (store_script_param, ":p", 1), (store_script_param, ":agent", 2),
    (try_begin),
      (dict_get_int, ":kind", "$g_coop_btl_dict", "@skind", -1), (eq, ":kind", coop_scene_arena),
      (agent_get_player_id, ":other", ":agent"), (ge, ":other", 0), (neq, ":other", ":p"), (player_is_active, ":other"),
      (player_get_agent_id, ":own", ":p"), (agent_get_position, pos51, ":own"), (agent_get_position, pos52, ":agent"),
      (get_distance_between_positions, ":distance", pos51, pos52), (le, ":distance", coop_npc_use_dist),
      (try_begin),
        (gt, "$g_coop_ar_state", 0), ] + _tell(":p", "ad_wait") + [
      (else_try),
        (player_set_slot, ":p", slot_player_coop_ad_with, ":other"), (player_get_unique_id, ":uid", ":other"), (player_set_slot, ":p", slot_player_coop_ad_uid, ":uid"),
        (call_script, "script_coop_ad_page", ":p", 1),
      (try_end),
    (try_end),
  ]),

  # INPUT: player, 1 = he may challenge the other / 2 = he is challenged. The other: slot_player_coop_ad_with
  ("coop_ad_page", [
    (store_script_param, ":p", 1), (store_script_param, ":page", 2),
    (player_set_slot, ":p", slot_player_coop_ad_page, ":page"),
    (player_get_slot, ":other", ":p", slot_player_coop_ad_with), (player_get_slot, ":face", ":other", slot_player_coop_btl_troop), (val_max, ":face", 0),
    (str_store_player_username, s1, ":other"),
    (assign, ":n", 3), (str_store_string, s51, _text("ad_talk")),
    (try_begin),
      (eq, ":page", 2), (assign, ":n", 2), (str_store_string, s51, _text("ad_asked_arena")),
      (player_slot_eq, ":p", slot_player_coop_ad_kit, coop_ad_kit_own), (str_store_string, s51, _text("ad_asked_own")),
    (try_end),
    ] + _send(":p", coop_ev_btl_s2c_dlg_line, [(":face", coop_bits_troop), (":n", coop_bits_dlg_n), (0, coop_bits_order), (0, coop_bits_talk_bar), s51]) + [
    (try_for_range, ":k", 0, ":n"),
      (try_begin), (eq, ":page", 1), (eq, ":k", 0), (str_store_string, s52, _text("ad_own")),
      (else_try), (eq, ":page", 1), (eq, ":k", 1), (str_store_string, s52, _text("ad_arena")),
      (else_try), (eq, ":page", 1), (str_store_string, s52, _text("ad_not")),
      (else_try), (eq, ":k", 0), (str_store_string, s52, _text("ad_yes")),
      (else_try), (str_store_string, s52, _text("ad_no")), (try_end),
      ] + _send(":p", coop_ev_btl_s2c_dlg_opt, [(":k", coop_bits_dlg_n), (0, coop_bits_order), s52]) + [
    (try_end),
    ] + _send(":p", coop_ev_btl_s2c_dlg_close, [(1, coop_bits_order)]) + [
  ]),

  # INPUT: player. OUTPUT: reg0 = 1 the other one of his page is still the same and stands here
  ("coop_ad_there", [
    (store_script_param_1, ":p"),
    (assign, ":there", 0), (player_get_slot, ":other", ":p", slot_player_coop_ad_with),
    (try_begin),
      (ge, ":other", 0), (player_is_active, ":other"), (player_slot_eq, ":other", slot_player_coop_btl_retreated, 0),
      (player_get_unique_id, ":uid", ":other"), (player_slot_eq, ":p", slot_player_coop_ad_uid, ":uid"),
      (player_get_agent_id, ":agent", ":other"), (ge, ":agent", 0), (agent_is_active, ":agent"), (agent_is_alive, ":agent"),
      (assign, ":there", 1),
    (try_end),
    (assign, reg0, ":there"),
  ]),

  # INPUT: player, option. OUTPUT: reg0 = 1 it was one of these windows
  ("coop_ad_pick", [
    (store_script_param, ":p", 1), (store_script_param, ":idx", 2),
    (assign, ":ours", 0), (player_get_slot, ":page", ":p", slot_player_coop_ad_page),
    (try_begin),
      (gt, ":page", 0), (assign, ":ours", 1),
      (player_set_slot, ":p", slot_player_coop_ad_page, 0),
      ] + _send(":p", coop_ev_btl_s2c_dlg_close, [(0, coop_bits_order)]) + [
      (store_application_time, ":now"),
      (player_get_slot, ":other", ":p", slot_player_coop_ad_with),
      (call_script, "script_coop_ad_there", ":p"), (assign, ":there", reg0),
      (try_begin),
        (eq, ":page", 1),
        (try_begin),
          (neg|is_between, ":idx", 0, 2), # farewell
        (else_try),
          (eq, ":there", 0), ] + _tell(":p", "ad_late") + [
        (else_try),
          (gt, "$g_coop_ar_state", 0), ] + _tell(":p", "ad_wait") + [
        (else_try),
          (player_slot_ge, ":other", slot_player_coop_ad_page, 1), (player_get_slot, ":since", ":other", slot_player_coop_ad_ms), (store_sub, ":since", ":now", ":since"),
          (is_between, ":since", 0, coop_ad_open_ms), (str_store_player_username, s1, ":other"), ] + _tell(":p", "ad_busy") + [
        (else_try),
          (assign, ":kit", coop_ad_kit_own), (try_begin), (eq, ":idx", 1), (store_random_in_range, ":kit", 0, 4), (try_end), # no bow
          (player_set_slot, ":other", slot_player_coop_ad_with, ":p"), (player_get_unique_id, ":uid", ":p"), (player_set_slot, ":other", slot_player_coop_ad_uid, ":uid"),
          (player_set_slot, ":other", slot_player_coop_ad_kit, ":kit"), (player_set_slot, ":other", slot_player_coop_ad_ms, ":now"),
          (call_script, "script_coop_ad_page", ":other", 2),
          (str_store_player_username, s1, ":other"), ] + _tell(":p", "ad_sent") + [
        (try_end),
      (else_try),
        (player_get_slot, ":since", ":p", slot_player_coop_ad_ms), (store_sub, ":since", ":now", ":since"),
        (try_begin),
          (this_or_next|eq, ":there", 0), (neg|is_between, ":since", 0, coop_ad_open_ms), ] + _tell(":p", "ad_late") + [
        (else_try),
          (neq, ":idx", 0), (str_store_player_username, s1, ":p"), ] + _tell(":other", "ad_refused") + [
        (else_try),
          (gt, "$g_coop_ar_state", 0), ] + _tell(":p", "ad_wait") + _tell(":other", "ad_wait") + [
        (else_try),
          (player_get_agent_id, ":agent", ":p"), (ge, ":agent", 0), (agent_is_active, ":agent"), (agent_is_alive, ":agent"),
          (player_get_slot, ":kit", ":p", slot_player_coop_ad_kit),
          (call_script, "script_coop_ad_start", ":other", ":p", ":kit"),
        (try_end),
      (try_end),
    (try_end),
    (assign, reg0, ":ours"),
  ]),

  # INPUT: the two players, what they fight with (0-3 the weapons of the arena, 9 their own)
  ("coop_ad_start", [
    (store_script_param, ":a", 1), (store_script_param, ":b", 2), (store_script_param, ":kit", 3),
    (try_for_range, ":x", 0, 8), (try_for_range, ":y", 0, 8),
      (assign, ":rel", 1), (store_add, ":sum", ":x", ":y"), (try_begin), (eq, ":sum", 1), (assign, ":rel", -1), (try_end),
      (team_set_relation, ":x", ":y", ":rel"),
    (try_end), (try_end),
    (assign, "$g_coop_ar_state", coop_ar_state_duel), (store_application_time, "$g_coop_ar_t0"),
    (assign, "$g_coop_ad_a", ":a"), (assign, "$g_coop_ad_b", ":b"), (assign, "$g_coop_ad_over", 0),
    (player_get_unique_id, "$g_coop_ad_ua", ":a"), (player_get_unique_id, "$g_coop_ad_ub", ":b"),
    (try_for_range, ":team", 0, 2),
      (assign, ":p", ":a"), (try_begin), (eq, ":team", 1), (assign, ":p", ":b"), (try_end),
      (player_set_slot, ":p", slot_player_coop_ad_page, 0),
      (player_set_slot, ":p", slot_player_coop_ar_in, 1), (player_set_slot, ":p", slot_player_coop_ar_out, 0), (player_set_slot, ":p", slot_player_coop_ar_kills, 0),
      (player_set_slot, ":p", slot_player_coop_ar_team, ":team"), (player_set_slot, ":p", slot_player_coop_ar_kit, ":kit"),
      (call_script, "script_coop_ar_respawn_player", ":p"),
    (try_end),
    (str_store_player_username, s1, ":a"), (str_store_player_username, s2, ":b"), (str_store_string, s61, _text("ad_begins")), (call_script, "script_coop_ar_say"),
    (str_store_player_username, s53, ":a"), (str_store_player_username, s54, ":b"), (assign, reg1, ":kit"),
    (str_store_string, s60, "@[COOP-BTL] ARENA DUELLO: {s53} - {s54} silah={reg1}"), (server_add_message_to_log, s60),
  ]),

  # INPUT: player, unique id he had when it began. OUTPUT: reg0 = 1 he still stands
  ("coop_ad_stands", [
    (store_script_param, ":p", 1), (store_script_param, ":uid", 2),
    (assign, ":stands", 0),
    (try_begin),
      (player_is_active, ":p"), (player_get_unique_id, ":now_uid", ":p"), (eq, ":now_uid", ":uid"),
      (player_slot_eq, ":p", slot_player_coop_btl_retreated, 0), (player_slot_eq, ":p", slot_player_coop_ar_out, 0),
      (player_get_agent_id, ":agent", ":p"),
      (try_begin),
        (ge, ":agent", 0), (agent_is_active, ":agent"), (agent_is_alive, ":agent"), (assign, ":stands", 1),
      (else_try), # not born yet
        (store_application_time, ":now"), (val_sub, ":now", "$g_coop_ar_t0"), (is_between, ":now", 0, 15000), (assign, ":stands", 1),
      (try_end),
    (try_end),
    (assign, reg0, ":stands"),
  ]),

  # Once a second in the arena
  ("coop_ad_tick", [
    (try_begin),
      (eq, "$g_coop_ar_state", coop_ar_state_duel),
      (store_application_time, ":now"),
      (try_begin),
        (gt, "$g_coop_ad_over", 0),
        (try_begin), (ge, ":now", "$g_coop_ad_over"), (assign, "$g_coop_ad_over", 0), (call_script, "script_coop_ar_finish_players"), (try_end),
      (else_try),
        (call_script, "script_coop_ad_stands", "$g_coop_ad_a", "$g_coop_ad_ua"), (assign, ":a", reg0),
        (call_script, "script_coop_ad_stands", "$g_coop_ad_b", "$g_coop_ad_ub"), (assign, ":b", reg0),
        (store_sub, ":since", ":now", "$g_coop_ar_t0"),
        (store_add, ":both", ":a", ":b"),
        (this_or_next|lt, ":both", 2), (ge, ":since", coop_ad_most_ms),
        (store_add, "$g_coop_ad_over", ":now", coop_tourn_after_ms),
        (try_begin), (player_is_active, "$g_coop_ad_a"), (str_store_player_username, s1, "$g_coop_ad_a"), (else_try), (str_store_string, s1, "@-"), (try_end),
        (try_begin), (player_is_active, "$g_coop_ad_b"), (str_store_player_username, s2, "$g_coop_ad_b"), (else_try), (str_store_string, s2, "@-"), (try_end),
        (str_store_string, s61, _text("ad_draw")),
        (try_begin),
          (eq, ":both", 1),
          (try_begin), (eq, ":b", 1), (str_store_string_reg, s53, s1), (str_store_string_reg, s1, s2), (str_store_string_reg, s2, s53), (try_end), # s1 = who won
          (str_store_string, s61, _text("ad_won")),
          (this_or_next|str_equals, s1, "@-"), (str_equals, s2, "@-"), (str_store_string, s61, _text("ad_left")),
        (try_end),
        (call_script, "script_coop_ar_say"),
      (try_end),
    (try_end),
  ]),
]

_names = [
  # Campaign server, when a world opens. A save keeps the names of its places, lords and parties in the language in which it was
  # made. Opened by a host who plays in another one they would stay as they were.
  ("coop_world_names", [
    (str_store_party_name, s64, "p_castle_1"), (str_store_string, s65, "str_coop_v46_language"),
    (assign, ":on", 0),
    (try_begin), (lua_set_top, 0), (lua_push_str, s64), (lua_push_str, s65), (lua_call, "@coop_text_world", 2), (lua_to_int, ":on", 1), (try_end),
    (lua_set_top, 0),
    (try_begin),
      (eq, ":on", 1), (assign, ":count", 0), (store_add, ":pl_end", "p_coop_player_00", coop_max_players),
      (try_for_parties, ":p"),
        (neg|is_between, ":p", "p_coop_player_00", ":pl_end"),
        (str_store_party_name, s65, ":p"), (assign, ":new", 0),
        (try_begin), (lua_set_top, 0), (lua_push_str, s65), (lua_call, "@coop_text_name", 1), (lua_to_int, ":new", 1), (lua_to_str, s66, 2), (try_end),
        (lua_set_top, 0),
        (eq, ":new", 1), (party_set_name, ":p", s66), (val_add, ":count", 1),
      (try_end),
      (try_for_range, ":troop", active_npcs_begin, kingdom_ladies_end),
        (str_store_troop_name, s65, ":troop"), (assign, ":new", 0),
        (try_begin), (lua_set_top, 0), (lua_push_str, s65), (lua_call, "@coop_text_name", 1), (lua_to_int, ":new", 1), (lua_to_str, s66, 2), (try_end),
        (lua_set_top, 0),
        (eq, ":new", 1), (troop_set_name, ":troop", s66), (val_add, ":count", 1),
      (try_end),
      (try_begin), (lua_set_top, 0), (lua_call, "@coop_text_world_done", 0), (try_end),
      (lua_set_top, 0),
      (assign, reg1, ":count"), (str_store_string, s60, "@[COOP] DIL: dunya baska dilde kurulmus, {reg1} ad cevrildi"), (call_script, "script_coop_server_log"),
    (try_end),
  ]),
]

_lords = [
  # Does this lord follow a player because he was asked to, or as his marshal? INPUT: party, party of the player (-1 = any). OUTPUT: reg0
  ("coop_lord_called", [
    (store_script_param, ":party", 1), (store_script_param, ":member", 2),
    (assign, ":called", 0), (store_add, ":pl_end", "p_coop_player_00", coop_max_players),
    (try_begin),
      (party_slot_eq, ":party", slot_party_type, spt_kingdom_hero_party), (party_slot_eq, ":party", slot_party_ai_state, spai_accompanying_army),
      (party_get_slot, ":leader", ":party", slot_party_ai_object), (is_between, ":leader", "p_coop_player_00", ":pl_end"),
      (this_or_next|eq, ":member", -1), (eq, ":leader", ":member"),
      (assign, ":called", 1),
    (try_end),
    (assign, reg0, ":called"),
  ]),

  # Native: a lord who changes to the kingdom of the player is inactive until the player accepts him. Here every king who is a player.
  # Fails when he may come in at once: another king, the king himself has just won him over in a talk, or his whole kingdom joins.
  # INPUT: lord, his new kingdom
  ("cf_coop_lord_must_ask", [
    (store_script_param, ":troop", 1), (store_script_param, ":fac", 2),
    (multiplayer_is_campaign), (multiplayer_is_server), (neq, "$g_coop_realm_joins", 1),
    (is_between, ":troop", active_npcs_begin, active_npcs_end), (is_between, ":fac", kingdoms_begin, kingdoms_end),
    (faction_get_slot, ":king", ":fac", slot_faction_leader), (store_add, ":pt_end", "trp_coop_player_00", coop_max_players),
    (is_between, ":king", "trp_coop_player_00", ":pt_end"),
    (assign, ":asked", 0),
    (try_begin), (gt, "$g_coop_dlg_ctx_owner", 0), (eq, "$g_talk_troop", ":troop"), (eq, "$players_kingdom", ":fac"), (assign, ":asked", 1), (try_end),
    (eq, ":asked", 0),
  ]),

  # Where those wait who want to serve him: his court, or the first walled place of his own. INPUT: kingdom. OUTPUT: reg0 = center or -1
  ("coop_lord_hall", [
    (store_script_param_1, ":fac"),
    (faction_get_slot, ":king", ":fac", slot_faction_leader), (faction_get_slot, ":hall", ":fac", slot_faction_coop_court_center),
    (assign, ":good", 0),
    (try_begin),
      (is_between, ":hall", walled_centers_begin, walled_centers_end), (store_faction_of_party, ":its", ":hall"), (eq, ":its", ":fac"), (assign, ":good", 1),
    (try_end),
    (try_for_range, ":round", 0, 2),
      (try_for_range, ":center", walled_centers_begin, walled_centers_end),
        (eq, ":good", 0), (store_faction_of_party, ":its", ":center"), (eq, ":its", ":fac"),
        (this_or_next|eq, ":round", 1), (party_slot_eq, ":center", slot_town_lord, ":king"),
        (assign, ":hall", ":center"), (assign, ":good", 1),
      (try_end),
    (try_end),
    (try_begin), (eq, ":good", 0), (assign, ":hall", -1), (try_end),
    (assign, reg0, ":hall"),
  ]),

  # INPUT: lord, center. OUTPUT: reg0 = 1 he stands in the hall there and waits for the king
  ("coop_lord_waits", [
    (store_script_param, ":lord", 1), (store_script_param, ":center", 2),
    (assign, ":waits", 0), (store_add, ":pt_end", "trp_coop_player_00", coop_max_players),
    (try_begin),
      (is_between, ":lord", active_npcs_begin, active_npcs_end), (troop_slot_eq, ":lord", slot_troop_occupation, slto_inactive),
      (neg|troop_slot_ge, ":lord", slot_troop_prisoner_of_party, 0),
      (store_faction_of_party, ":fac", ":center"), (is_between, ":fac", kingdoms_begin, kingdoms_end),
      (store_troop_faction, ":his", ":lord"), (eq, ":his", ":fac"),
      (faction_get_slot, ":king", ":fac", slot_faction_leader), (is_between, ":king", "trp_coop_player_00", ":pt_end"),
      (neg|faction_slot_eq, ":fac", slot_faction_coop_minister_troop, ":lord"),
      (call_script, "script_coop_lord_hall", ":fac"), (eq, reg0, ":center"),
      (assign, ":waits", 1),
    (try_end),
    (assign, reg0, ":waits"),
  ]),

  # After script_change_troop_faction: he has come to a king who is a player. His men went their own way, the king hears of it.
  # INPUT: lord, his old kingdom, the new one
  ("coop_lord_arrives", [
    (store_script_param, ":lord", 1), (store_script_param, ":old", 2), (store_script_param, ":fac", 3),
    (store_add, ":pt_end", "trp_coop_player_00", coop_max_players),
    (try_begin),
      (neq, ":old", ":fac"), (neq, "$g_coop_realm_joins", 1),
      (is_between, ":lord", active_npcs_begin, active_npcs_end), (troop_slot_eq, ":lord", slot_troop_occupation, slto_inactive),
      (is_between, ":fac", kingdoms_begin, kingdoms_end), (faction_get_slot, ":king", ":fac", slot_faction_leader), (is_between, ":king", "trp_coop_player_00", ":pt_end"),
      (try_begin),
        (troop_get_slot, ":party", ":lord", slot_troop_leaded_party), (gt, ":party", 0), (party_is_active, ":party"),
        (party_slot_eq, ":party", slot_party_type, spt_kingdom_hero_party), (party_slot_eq, ":party", slot_party_coop_battle, 0),
        (party_get_battle_opponent, ":foe", ":party"), (lt, ":foe", 0),
        (remove_party, ":party"), (troop_set_slot, ":lord", slot_troop_leaded_party, -1),
      (try_end),
      (call_script, "script_coop_lord_hall", ":fac"), (assign, ":hall", reg0),
      (try_begin), (ge, ":hall", 0), (troop_set_slot, ":lord", slot_troop_cur_center, ":hall"), (try_end), # COOP v54: place lord in hall for scene speaker check
      (str_store_troop_name, s55, ":lord"), (str_store_string, s61, "str_coop_v49_lord_asks_later"),
      (try_begin), (ge, ":hall", 0), (str_store_party_name, s56, ":hall"), (str_store_string, s61, "str_coop_v49_lord_asks"), (try_end),
      (store_sub, ":pp", ":king", "trp_coop_player_00"), (val_add, ":pp", "p_coop_player_00"),
      (party_get_slot, ":player", ":pp", slot_party_coop_player), (val_sub, ":player", 1),
      (try_begin), (ge, ":player", 0), (player_is_active, ":player"), (call_script, "script_coop_server_notice", ":player"), (try_end),
      (assign, reg1, ":lord"), (assign, reg2, ":fac"), (assign, reg3, ":hall"),
      (str_store_string, s60, "@[COOP] LORD KABUL BEKLIYOR: lord=#{reg1} krallik=#{reg2} salon=#{reg3}"), (call_script, "script_coop_server_log"),
    (try_end),
  ]),
]

_siege = [
  # While a place is besieged nobody gets through the gate. Whoever was inside before stays inside.
  # INPUT: party of the player, center. OUTPUT: reg0 = 1 the gate is shut for him
  ("coop_gate_shut", [
    (store_script_param, ":pp", 1), (store_script_param, ":center", 2),
    (assign, ":shut", 0),
    (try_begin),
      (is_between, ":center", walled_centers_begin, walled_centers_end), (gt, ":pp", 0),
      (party_get_slot, ":besieger", ":center", slot_center_is_besieged_by), (gt, ":besieger", 0), (neq, ":besieger", ":pp"), (party_is_active, ":besieger"),
      (store_add, ":place", ":center", 1), (neg|party_slot_eq, ":pp", slot_party_coop_inside, ":place"),
      (assign, ":shut", 1),
    (try_end),
    (assign, reg0, ":shut"),
  ]),

  # Does he come into this siege from inside the walls? INPUT: party, side, number of the battle server. OUTPUT: reg0
  ("coop_from_inside", [
    (store_script_param, ":party", 1), (store_script_param, ":side", 2), (store_script_param, ":slot", 3),
    (assign, ":inside", 0), (store_add, ":pl_end", "p_coop_player_00", coop_max_players), (store_add, ":lock", ":slot", 1),
    (try_begin),
      (eq, ":side", 1), (is_between, ":party", "p_coop_player_00", ":pl_end"),
      (party_get_slot, ":center", ":party", slot_party_coop_inside), (val_sub, ":center", 1),
      (is_between, ":center", walled_centers_begin, walled_centers_end),
      (party_slot_eq, ":center", slot_party_coop_battle, ":lock"), (party_slot_eq, ":center", slot_party_coop_battle_side, 1),
      (assign, ":inside", 1),
    (try_end),
    (assign, reg0, ":inside"),
  ]),
]

def _own_menu(name):
  from module_coop_v41 import _OWN_MENU
  return _OWN_MENU[name]


_fled = [
  # He left a battle with Tab. Does somebody stand before him who will not let him go? INPUT: his party, leader of the other side
  ("coop_fled_set", [
    (store_script_param, ":pp", 1), (store_script_param, ":foe", 2),
    (party_set_slot, ":pp", slot_party_coop_fled, 0), (party_set_slot, ":pp", slot_party_coop_fled_ms, 0),
    (store_add, ":pl_end", "p_coop_player_00", coop_max_players),
    (try_begin),
      (eq, "$g_coop_native_menus", 1),
      (gt, ":foe", 0), (party_is_active, ":foe"),
      (neg|is_between, ":foe", centers_begin, centers_end), # from an assault he goes back to his camp
      (neg|is_between, ":foe", "p_coop_player_00", ":pl_end"),
      (neg|party_slot_eq, ":foe", slot_party_type, spt_bandit_lair), (party_slot_eq, ":foe", slot_party_coop_mnu_gang, 0),
      (party_slot_eq, ":pp", slot_party_coop_captive, 0),
      (store_add, ":mark", ":foe", 1), (party_set_slot, ":pp", slot_party_coop_fled, ":mark"),
    (try_end),
  ]),

  # Every 250 ms on the campaign server. As long as his friends fight he has a menu with two answers. Then the enemy turns to him.
  ("coop_fled_tick", [
    (store_application_time, ":now"), (store_add, ":pl_end", "p_coop_player_00", coop_max_players),
    (try_for_range, ":pp", "p_coop_player_00", ":pl_end"),
      (party_slot_ge, ":pp", slot_party_coop_fled, 1),
      (party_get_slot, ":foe", ":pp", slot_party_coop_fled), (val_sub, ":foe", 1),
      (party_get_slot, ":player", ":pp", slot_party_coop_player), (val_sub, ":player", 1),
      (assign, ":here", 0),
      (try_begin), (ge, ":player", 0), (player_is_active, ":player"), (player_slot_ge, ":player", slot_player_coop_state, coop_state_hello_ok), (assign, ":here", 1), (try_end),
      (try_begin), (eq, ":here", 1), (party_set_slot, ":pp", slot_party_coop_fled_ms, 0),
      (else_try), (party_slot_eq, ":pp", slot_party_coop_fled_ms, 0), (party_set_slot, ":pp", slot_party_coop_fled_ms, ":now"), (try_end),
      (party_get_slot, ":since", ":pp", slot_party_coop_fled_ms), (store_sub, ":away", ":now", ":since"),
      (assign, ":open", 0),
      (try_begin), (party_slot_eq, ":pp", slot_party_coop_mnu_active, _own_menu("coop_fled") + 1), (assign, ":open", 1), (try_end),
      (assign, ":over", 0),
      (try_begin),
        (this_or_next|neg|party_slot_eq, ":pp", slot_party_coop_battle, 0), (neg|party_slot_eq, ":pp", slot_party_coop_captive, 0),
        (assign, ":over", 1), # he fights again or he gave up
      (else_try),
        (eq, ":here", 0), (neg|is_between, ":away", 0, coop_back_wait_ms), (assign, ":over", 1), # he left the game
      (else_try),
        (neg|party_is_active, ":foe"), (assign, ":over", 1),
      (else_try),
        (party_slot_ge, ":foe", slot_party_coop_battle, 1),
        (eq, ":here", 1), (eq, ":open", 0),
        (party_slot_eq, ":pp", slot_party_coop_post_btl_ready, 0), (party_slot_eq, ":pp", slot_party_coop_in_post_btl, 0), # the losses were shown
        (party_slot_eq, ":pp", slot_party_coop_mnu_active, 0), (party_slot_eq, ":pp", slot_party_coop_mnu_pending, 0),
        (party_slot_eq, ":pp", slot_party_coop_interact_with, 0),
        (player_slot_eq, ":player", slot_player_coop_center, 0), (player_slot_eq, ":player", slot_player_coop_wait_slot, 0),
        (call_script, "script_coop_mnu_open", ":player", _own_menu("coop_fled"), ":foe", 0),
      (else_try),
        (party_slot_eq, ":foe", slot_party_coop_battle, 0),
        (assign, ":over", 1),
        (try_begin), (eq, ":open", 1), (eq, ":here", 1), (call_script, "script_coop_mnu_close", ":player"), (assign, ":open", 0), (try_end),
        (party_slot_eq, ":pp", slot_party_coop_inside, 0), # behind the walls nobody reaches him
        (store_distance_to_party_from_party, ":distance", ":pp", ":foe"),
        (try_begin), (is_between, ":distance", 4, coop_fled_reach), (party_relocate_near_party, ":pp", ":foe", 1), (try_end),
        (party_set_slot, ":pp", slot_party_coop_fled_hard, 1),
        (party_set_slot, ":pp", slot_party_coop_back_own, 0), (party_set_slot, ":pp", slot_party_coop_back_foe, 0),
        (party_set_slot, ":pp", slot_party_coop_back_ms, 0),
        (store_add, ":mark", ":foe", 1), (party_set_slot, ":pp", slot_party_coop_back_enemy, ":mark"), # coop_back_tick
      (try_end),
      (eq, ":over", 1),
      (party_set_slot, ":pp", slot_party_coop_fled, 0),
      (eq, ":open", 1), (eq, ":here", 1), (party_slot_eq, ":pp", slot_party_coop_battle, 0), (party_slot_eq, ":pp", slot_party_coop_captive, 0),
      (call_script, "script_coop_mnu_close", ":player"),
    (try_end),
  ]),

  # INPUT: player, his party, enemy, 1 = he surrenders, 0 = he rides back
  ("coop_fled_answer", [
    (store_script_param, ":player", 1), (store_script_param, ":pp", 2), (store_script_param, ":foe", 3), (store_script_param, ":yield", 4),
    (try_begin),
      (gt, ":foe", 0), (party_is_active, ":foe"), (party_slot_ge, ":pp", slot_party_coop_fled, 1),
      (party_slot_eq, ":pp", slot_party_coop_battle, 0), (party_slot_eq, ":pp", slot_party_coop_captive, 0),
      (try_begin),
        (eq, ":yield", 1),
        (call_script, "script_coop_mnu_close", ":player"),
        (party_set_slot, ":pp", slot_party_coop_battle_dead, 0), (party_set_slot, ":pp", slot_party_coop_battle_wounded, 0),
        (store_add, ":meta", "p_coop_player_00", coop_battle_auto_slot), (party_set_slot, ":meta", slot_battle_meta_lead_1, ":foe"),
        (call_script, "script_coop_mnu_defeated", ":pp", ":meta", 1, coop_outcome_defeat),
      (else_try),
        (call_script, "script_coop_def_running", ":player", ":foe", 1), # it may be over by now, then coop_fled_tick goes on
      (try_end),
    (try_end),
  ]),
]

_clock = [
  # v50: one clock for everybody. The engine lets every client count for itself, and it stands still behind windows and battles.
  # Campaign server, called with the poll: once a second each player hears how late it is (100000 = one hour of the campaign).
  ("coop_clock_send", [
    (store_application_time, ":now"), (store_sub, ":since", ":now", "$g_coop_clock_ms"),
    (try_begin),
      (this_or_next|lt, ":since", 0), (ge, ":since", 1000),
      (assign, "$g_coop_clock_ms", ":now"),
      (get_campaign_time, ":time"), (ge, ":time", 0),
      (store_div, ":hours", ":time", 100000), (store_mod, ":rest", ":time", 100000),
      (try_for_players, ":player", 1),
        (player_is_active, ":player"), (player_slot_ge, ":player", slot_player_coop_state, coop_state_hello_ok),
        (multiplayer_message_init, coop_msg_reg), (multiplayer_message_put_int, coop_msg_reg, 0, coop_bits_wse2_pad),
        (multiplayer_message_put_int, coop_msg_reg, 6, 4),
        (multiplayer_message_put_int, coop_msg_reg, ":hours", 20), (multiplayer_message_put_int, coop_msg_reg, ":rest", 17),
        (multiplayer_send_composite_message_to_player, ":player", coop_ev_s2c_chat, coop_msg_reg),
      (try_end),
    (try_end),
  ]),

  # Client. A few minutes of the campaign are the way of the message, everything else is put right.
  ("coop_clock_recv", [
    (multiplayer_cur_message_get_int, ":hours", 20), (multiplayer_cur_message_get_int, ":rest", 17),
    (store_mul, ":time", ":hours", 100000), (val_add, ":time", ":rest"),
    (get_campaign_time, ":mine"), (store_sub, ":off", ":time", ":mine"), (val_abs, ":off"),
    (try_begin), (ge, ":off", coop_clock_slack), (set_campaign_time, ":time"), (try_end),
    (call_script, "script_coop_client_party_ask"), # v51: comes once a second, behind windows too
  ]),
]

_v51 = [
  # Battle server. The engine keeps for every player number what his men were told last, also when he said nothing in this battle:
  # some stood, some charged. Who said nothing charges, as in Native. INPUT: player
  ("coop_btl_first_order", [
    (store_script_param_1, ":player"),
    (assign, ":told", 0), (assign, ":before", -1),
    (try_begin),
      (call_script, "script_cf_coop_order_owner", ":player"),
      (try_for_range, ":class", 0, 9),
        (store_add, ":slot", slot_player_coop_btl_said, ":class"), (player_slot_eq, ":player", ":slot", 0),
        (store_add, ":slot", slot_player_coop_btl_div_ord_begin, ":class"), (player_slot_eq, ":player", ":slot", coop_btl_order_charge),
        (team_get_movement_order, ":order", ":player", ":class"), (neq, ":order", mordr_charge),
        (set_show_messages, 0), (team_give_order, ":player", ":class", mordr_charge), (set_show_messages, 1),
        (val_add, ":told", 1), (assign, ":before", ":order"),
      (try_end),
      (gt, ":told", 0),
      (assign, reg1, ":player"), (assign, reg2, ":told"), (assign, reg3, ":before"),
      (str_store_string, s60, "@[COOP] ILK_EMIR: oyuncu={reg1} hucuma gecirilen sinif={reg2} motordaki eski emir={reg3}"),
      (call_script, "script_coop_server_log"),
    (try_end),
  ]),

  # Battle server, one line for every battle that ends. INPUT: winner, men on the field and in reserve of both sides, players
  ("coop_btl_end_trace", [
    (store_script_param, ":winner", 1), (store_script_param, ":a0", 2), (store_script_param, ":r0", 3),
    (store_script_param, ":a1", 4), (store_script_param, ":r1", 5), (store_script_param, ":humans", 6),
    (try_begin),
      (eq, "$g_coop_btl_mode", 0),
      (dict_get_int, reg7, "$g_coop_btl_res_dict", "@no_contest", 0),
      (store_application_time, reg8), (val_sub, reg8, "$g_coop_btl_start_ms"),
      (assign, reg1, "$g_coop_btl_id"), (assign, reg2, ":winner"), (assign, reg3, ":a0"), (assign, reg4, ":r0"),
      (assign, reg5, ":a1"), (assign, reg6, ":r1"), (assign, reg9, ":humans"),
      (str_store_string, s60, "@[COOP] SAVAS_SONU: id=#{reg1} kazanan={reg2} taraf0={reg3}+{reg4} taraf1={reg5}+{reg6} oyuncu={reg9} sonucsuz={reg7} sure={reg8}ms"),
      (call_script, "script_coop_server_log"),
    (try_end),
  ]),

  # Campaign server. Does this party stand still for a player who left a battle and still loads the map? INPUT: party. OUTPUT: reg0
  ("coop_back_awaits", [
    (store_script_param_1, ":party"),
    (store_add, ":mark", ":party", 1), (assign, ":awaits", 0),
    (store_add, ":pl_end", "p_coop_player_00", coop_max_players),
    (try_for_range, ":pp", "p_coop_player_00", ":pl_end"),
      (party_slot_eq, ":pp", slot_party_coop_back_enemy, ":mark"), (assign, ":awaits", 1),
    (try_end),
    (assign, reg0, ":awaits"),
  ]),

  # He ran with Tab. While he comes back his party drifts away a little: that is no escape. INPUT: his party, the enemy
  ("coop_back_near", [
    (store_script_param, ":pp", 1), (store_script_param, ":enemy", 2),
    (try_begin),
      (party_slot_eq, ":pp", slot_party_coop_fled_hard, 1),
      (gt, ":enemy", 0), (party_is_active, ":enemy"), (party_slot_eq, ":enemy", slot_party_coop_battle, 0),
      (party_slot_eq, ":pp", slot_party_coop_battle, 0), (party_slot_eq, ":pp", slot_party_coop_captive, 0),
      (store_distance_to_party_from_party, ":distance", ":pp", ":enemy"),
      (is_between, ":distance", 4, coop_fled_reach), # v66: 13, players were torn away to somebody they no longer saw
      (party_relocate_near_party, ":pp", ":enemy", 1),
    (try_end),
  ]),

  # Who ran and gets no menu: write down why. INPUT: his party, enemy, waited ms, 1 = the enemy still stood before him
  ("coop_back_lost", [
    (store_script_param, reg1, 1), (store_script_param, reg2, 2), (store_script_param, reg3, 3), (store_script_param, reg4, 4),
    (assign, reg5, -1),
    (try_begin), (gt, reg2, 0), (party_is_active, reg2), (store_distance_to_party_from_party, reg5, reg1, reg2), (try_end),
    (str_store_string, s60, "@[COOP] SAVASTAN_DONUS yok: parti=#{reg1} dusman=#{reg2} beklenen={reg3}ms karsisinda={reg4} mesafe={reg5}"),
    (call_script, "script_coop_server_log"),
  ]),
]

_promote = [
  # Client. The party window is closed, or the map only believes so: on a slow computer it still draws some frames after the
  # window was reported. Remember how the party looks now.
  ("coop_client_party_watch", [
    (assign, "$g_coop_party_watch", 0),
    (try_begin),
      (multiplayer_is_campaign), (neg|multiplayer_is_server),
      (gt, "$g_coop_my_party", 0), (party_is_active, "$g_coop_my_party"),
      (multiplayer_get_my_player, ":me"), (ge, ":me", 0), (player_get_troop_id, ":actor", ":me"), (gt, ":actor", 0),
      (assign, ":open", "$nr_window"), # the inventory may be open while the party changes
      (call_script, "script_nr_personal_begin", ":actor", window_party),
      (assign, "$nr_window", ":open"),
      (assign, "$g_coop_party_watch", 1),
    (try_end),
  ]),

  # Client. Promotions that no window has reported. Men who are missing as well were sent home in the same window. Missing men
  # alone are not reported: they may have gone another way. OUTPUT: reg0 = 1 sent
  ("coop_client_party_late", [
    (assign, ":sent", 0),
    (try_begin),
      (eq, "$g_coop_party_watch", 1), (eq, "$nr_window", 0), (eq, "$g_coop_gar_wait", 0), (eq, "$g_coop_gar_own", 0),
      (eq, "$nr_party", "$g_coop_my_party"), (party_is_active, "$nr_party"),
      (multiplayer_get_my_player, ":me"), (ge, ":me", 0), (player_get_troop_id, ":actor", ":me"), (eq, ":actor", "$nr_owner"),
      (call_script, "script_coop_roster_fit", ":actor"),
      (assign, ":valid", reg0), (assign, ":moves", reg1),
      (call_script, "script_coop_roster_undo", ":actor", ":moves"),
      (eq, ":valid", 1), (gt, ":moves", 0),
      (assign, "$nr_window", window_party),
      (call_script, "script_nr_personal_finish"),
      (call_script, "script_coop_client_party_watch"),
      (assign, ":sent", 1),
    (try_end),
    (assign, reg0, ":sent"),
  ]),

  # Client. Ask for the party. The answer carries this number, every other party is an older one.
  ("coop_client_party_request", [
    (val_add, "$g_coop_party_token", 1),
    (try_begin), (neg|is_between, "$g_coop_party_token", 1, 1 << coop_bits_count), (assign, "$g_coop_party_token", 1), (try_end),
    (assign, "$g_coop_party_due", "$g_coop_party_token"),
    (store_application_time, "$g_coop_party_sent_ms"),
    (call_script, "script_nr_promote_count", 0, 0, "$g_coop_party_token", 0),
  ]),

  # Client, once a second. No answer (he went into a battle, or joined again): ask once more.
  ("coop_client_party_ask", [
    (try_begin),
      (gt, "$g_coop_party_due", 0),
      (store_application_time, ":since"), (val_sub, ":since", "$g_coop_party_sent_ms"),
      (neg|is_between, ":since", 0, coop_party_reply_ms),
      (call_script, "script_coop_client_party_request"),
    (try_end),
    # v56b: without his things no window of his counts (P, I). Ask for them until they come.
    (try_begin),
      (multiplayer_is_campaign), (neg|multiplayer_is_server), (eq, "$g_coop_inv_known", 0), (gt, "$g_coop_my_party", 0),
      (store_application_time, ":now"), (store_sub, ":since", ":now", "$g_coop_inv_sent_ms"),
      (neg|is_between, ":since", 0, coop_party_reply_ms),
      (assign, "$g_coop_inv_sent_ms", ":now"),
      (multiplayer_message_init, coop_msg_reg), (multiplayer_message_put_int, coop_msg_reg, 0, coop_bits_wse2_pad),
      (multiplayer_message_put_int, coop_msg_reg, coop_friend_trade_why, 4),
      (multiplayer_message_put_int, coop_msg_reg, 0, coop_bits_troop),
    ] + [(multiplayer_message_put_int, coop_msg_reg, 2, 16)] + [(multiplayer_message_put_int, coop_msg_reg, 0, 16)] * 6 + [
      (multiplayer_send_composite_message_to_server, coop_ev_c2s_friend, coop_msg_reg),
    (try_end),
  ]),

  # Client. The solver used up the men who are ready, put back what was ready when the window opened. INPUT: actor, moves
  ("coop_roster_undo", [
    (store_script_param, ":actor", 1),
    (try_for_range, ":unit", soldiers_begin, soldiers_end),
      (store_mul, ":slot", ":unit", 3), (val_add, ":slot", 6002), (troop_get_slot, ":room", ":actor", ":slot"),
      (val_sub, ":slot", 2), (troop_set_slot, ":actor", ":slot", ":room"),
    (try_end),
  ]),

  # Client. What the moves cost. INPUT: actor, moves. OUTPUT: reg0
  ("coop_roster_cost", [
    (store_script_param, ":actor", 1), (store_script_param, ":moves", 2),
    (assign, ":total", 0),
    (try_for_range, ":move", 0, ":moves"),
      (store_mul, ":slot", ":move", 4), (val_add, ":slot", 6500),
      (troop_get_slot, ":unit", ":actor", ":slot"),
      (val_add, ":slot", 2), (troop_get_slot, ":gain", ":actor", ":slot"),
      (call_script, "script_game_get_upgrade_cost", ":unit"),
      (assign, ":each", reg0), (val_max, ":each", 1), (val_mul, ":each", ":gain"), (val_add, ":total", ":each"),
    (try_end),
    (assign, reg0, ":total"),
  ]),

  # Client. Two kinds of soldiers can become the same one. When one was promoted and the other sent home, only the money tells
  # which. INPUT: actor. OUTPUT: like coop_roster_solve
  ("coop_roster_fit", [
    (store_script_param_1, ":actor"),
    (assign, "$g_coop_solve_last", 0),
    (call_script, "script_coop_roster_solve", ":actor"),
    (assign, ":valid", reg0), (assign, ":moves", reg1), (assign, ":left", reg2),
    (try_begin), # v53: two steps up in one window
      (eq, ":valid", 0), (eq, "$cheat_mode", 0),
      (call_script, "script_coop_roster_undo", ":actor", ":moves"),
      (assign, "$g_coop_solve_loose", 1),
      (call_script, "script_coop_roster_solve", ":actor"),
      (assign, "$g_coop_solve_loose", 0),
      (assign, ":valid", reg0), (assign, ":moves", reg1), (assign, ":left", reg2),
    (else_try),
      (eq, ":valid", 1), (eq, ":left", 1), (gt, ":moves", 0),
      (troop_get_slot, ":spent", ":actor", 5999), (store_troop_gold, ":gold", ":actor"), (val_sub, ":spent", ":gold"),
      (call_script, "script_coop_roster_cost", ":actor", ":moves"),
      (neq, reg0, ":spent"),
      (call_script, "script_coop_roster_undo", ":actor", ":moves"),
      (assign, "$g_coop_solve_last", 1),
      (call_script, "script_coop_roster_solve", ":actor"),
      (assign, "$g_coop_solve_last", 0),
      (assign, ":valid", reg0), (assign, ":moves", reg1), (assign, ":left", reg2),
      (call_script, "script_coop_roster_cost", ":actor", ":moves"),
      (this_or_next|neq, reg0, ":spent"), (eq, ":valid", 0),
      (call_script, "script_coop_roster_undo", ":actor", ":moves"),
      (call_script, "script_coop_roster_solve", ":actor"),
      (assign, ":valid", reg0), (assign, ":moves", reg1), (assign, ":left", reg2),
    (try_end),
    (assign, reg0, ":valid"), (assign, reg1, ":moves"), (assign, reg2, ":left"),
  ]),

  # Client. How his things lie, without the money. OUTPUT: reg0 = signature, reg1 = things
  ("coop_client_inv_look", [
    (store_script_param_1, ":actor"),
    (call_script, "script_coop_client_inv_sig", ":actor"),
    (store_troop_gold, ":gold", ":actor"), (store_sub, ":sig", reg0, ":gold"),
    (assign, ":n", 0),
    (troop_get_inventory_capacity, ":cap", ":actor"), (val_min, ":cap", coop_inv_full_slots),
    (try_for_range, ":i", 0, ":cap"), (troop_get_inventory_slot, ":item", ":actor", ":i"), (gt, ":item", 0), (val_add, ":n", 1), (try_end),
    (assign, reg0, ":sig"), (assign, reg1, ":n"),
  ]),

  # Client. The inventory is closed, or the map only believes so. Remember how it looks.
  ("coop_client_inv_watch", [
    (assign, "$g_coop_inv_watch", 0),
    (try_begin),
      (multiplayer_is_campaign), (neg|multiplayer_is_server), (eq, "$g_coop_inv_known", 1),
      (eq, "$nr_window", 0), (eq, "$nr_merchant", 0),
      (multiplayer_get_my_player, ":me"), (ge, ":me", 0), (player_get_troop_id, ":actor", ":me"), (gt, ":actor", 0),
      (call_script, "script_nr_inventory_copy", ":actor", 0),
      (call_script, "script_coop_client_inv_look", ":actor"),
      (assign, "$g_coop_inv_watch_sig", reg0), (assign, "$g_coop_inv_watch_n", reg1),
      (assign, "$g_coop_inv_watch", 1), (assign, "$nr_owner", ":actor"),
    (try_end),
  ]),

  # Client. He dressed in a window that no one reported. Only when the very same things lie in another order: what is missing
  # may have gone another way and is never thrown away here. OUTPUT: reg0 = 1 sent
  ("coop_client_inv_late", [
    (assign, ":sent", 0),
    (try_begin),
      (eq, "$nr_draft", 0), (eq, "$g_coop_board_waiting", 0),
      (eq, "$g_coop_inv_watch", 1), (eq, "$nr_window", 0), (eq, "$nr_merchant", 0), (eq, "$g_coop_inv_known", 1),
      (multiplayer_get_my_player, ":me"), (ge, ":me", 0), (player_get_troop_id, ":actor", ":me"), (eq, ":actor", "$nr_owner"),
      (call_script, "script_coop_client_inv_look", ":actor"),
      (neq, reg0, "$g_coop_inv_watch_sig"),
      (assign, "$g_coop_inv_watch", 0),
      (eq, reg1, "$g_coop_inv_watch_n"),
      (assign, "$g_coop_discard_dry", 1),
      (call_script, "script_coop_client_send_discards", ":actor", 0), (assign, ":missing", reg0),
      (assign, "$g_coop_discard_dry", 0),
      (eq, ":missing", 0),
      (assign, "$nr_window", window_inventory),
      (call_script, "script_nr_personal_finish"),
      (assign, ":sent", 1),
    (try_end),
    (try_begin), (eq, ":sent", 1), (call_script, "script_coop_client_inv_watch"), (try_end),
    (assign, reg0, ":sent"),
  ]),

  # Client. He goes somewhere: what he did in a personal window has to be on its way first.
  ("coop_client_window_flush", [
    (try_begin), (gt, "$nr_window", 0), (call_script, "script_nr_personal_finish"), (assign, "$nr_window", 0), (try_end),
    (call_script, "script_coop_client_party_late"),
    (call_script, "script_coop_client_inv_late"),
  ]),

  # Campaign server, four times a second. He promised a lord some men in a hall, that window needs the campaign. INPUT: player
  ("coop_give_tick", [
    (store_script_param_1, ":player"),
    (try_begin),
      (player_get_party_id, ":party", ":player"), (ge, ":party", 0),
      (party_get_slot, ":with", ":party", slot_party_coop_give_to), (gt, ":with", 0), (val_sub, ":with", 1),
      (party_slot_eq, ":party", slot_party_coop_battle, 0),
      (player_slot_eq, ":player", slot_player_coop_table, 0),
      (party_get_slot, ":ticks", ":party", slot_party_coop_give_ticks), (val_add, ":ticks", 1),
      (party_set_slot, ":party", slot_party_coop_give_ticks, ":ticks"),
      (ge, ":ticks", 8), # his menu comes first
      (party_set_slot, ":party", slot_party_coop_give_to, 0),
      (party_is_active, ":with"),
      (call_script, "script_coop_give_open", ":player", ":with"),
    (try_end),
  ]),
]

_v54d = [
  # Scene server, once for every body of a player in a battle: as healthy as on the map, outside the walls if he came late,
  # his baggage behind him. Until v54c this ran before the body was there and did nothing. INPUT: player, agent
  ("coop_btl_player_born", [
    (store_script_param, ":player", 1), (store_script_param, ":agent", 2),
    (agent_set_slot, ":agent", slot_agent_coop_born, 1),
    (player_set_slot, ":player", slot_player_coop_btl_bodies, 1), # v66
    # v66: the engine keeps for his number whether the men of the last battle held their fire (see coop_btl_first_order).
    (set_show_messages, 0),
    (team_give_order, ":player", grc_everyone, mordr_fire_at_will), (team_give_order, ":player", grc_everyone, mordr_use_any_weapon),
    (try_for_range, ":class", 0, 9), # what he has said in this battle before he had a body
      (store_add, ":slot", slot_player_coop_btl_div_fire_begin, ":class"),
      (try_begin), (player_slot_eq, ":player", ":slot", 1), (team_give_order, ":player", ":class", mordr_hold_fire), (try_end),
      (store_add, ":slot", slot_player_coop_btl_div_weap_begin, ":class"),
      (try_begin), (player_slot_eq, ":player", ":slot", 1), (team_give_order, ":player", ":class", mordr_use_blunt_weapons), (try_end),
    (try_end),
    (set_show_messages, 1),
    (player_get_unique_id, ":uid", ":player"),
    (assign, ":outside", 0),
    (try_begin),
      (gt, "$g_coop_btl_dict", 0), (gt, ":uid", 0),
      (this_or_next|eq, "$g_coop_ar_state", 0), (player_slot_eq, ":player", slot_player_coop_ar_in, 0),
      (call_script, "script_coop_hero_born", "$g_coop_btl_dict", 1, ":uid", ":agent"),
      (player_get_slot, ":row", ":player", slot_player_coop_btl_pidx), (ge, ":row", 0),
      (call_script, "script_coop_btl_outside", ":row", 2), (assign, ":outside", reg0),
      (eq, ":outside", 1),
      (player_get_slot, ":side", ":player", slot_player_coop_battle_side),
      (player_get_slot, ":place", ":player", slot_player_coop_btl_troop), (val_sub, ":place", "trp_coop_player_00"),
      (call_script, "script_coop_btl_outer_place", ":side", ":place"),
      (try_begin), (agent_get_horse, ":horse", ":agent"), (ge, ":horse", 0), (agent_set_position, ":horse", pos50), (try_end),
      (agent_set_position, ":agent", pos50),
      (agent_set_slot, ":agent", slot_agent_coop_outside, 1),
    (try_end),
    (call_script, "script_coop_btl_dress_player", ":player", ":agent"), # v57: what he wears on the map and did not come with his body
    (player_set_slot, ":player", slot_player_coop_btl_retell, coop_btl_retell_times),
    (call_script, "script_coop_btl_bag_place", ":player"),
    (store_agent_hit_points, reg2, ":agent", 0), (assign, reg1, ":uid"),
    (agent_get_item_slot, reg3, ":agent", ek_head), (agent_get_item_slot, reg4, ":agent", ek_body),
    (agent_get_item_slot, reg5, ":agent", ek_foot), (agent_get_item_slot, reg6, ":agent", ek_gloves),
    (assign, reg7, ":outside"),
    (str_store_string, s60, "@[COOP] DOGUS: uid={reg1} can={reg2} bas={reg3} govde={reg4} ayak={reg5} el={reg6} disarida={reg7}"),
    (call_script, "script_coop_server_log"),
  ]),
]

coop_v49_scripts = _arena + _names + _lords + _siege + _fled + _clock + _v51 + _promote + _v54d

coop_v49_strings = [
  ("coop_v49_ad_talk", "{s1} stands beside you in the arena."),
  ("coop_v49_ad_own", "I challenge you to a duel, with our own weapons."),
  ("coop_v49_ad_arena", "I challenge you to a duel, with the weapons of the arena."),
  ("coop_v49_ad_not", "Nothing for now. Farewell."),
  ("coop_v49_ad_asked_own", "{s1} challenges you to a duel. Each of you fights with his own weapons, everybody else looks on. Do you accept?"),
  ("coop_v49_ad_asked_arena", "{s1} challenges you to a duel. You both get the same weapons of the arena, everybody else looks on. Do you accept?"),
  ("coop_v49_ad_yes", "I accept. To the sands!"),
  ("coop_v49_ad_no", "Not now."),
  ("coop_v49_ad_sent", "You have challenged {s1}. Waiting for an answer."),
  ("coop_v49_ad_refused", "{s1} does not want to fight a duel now."),
  ("coop_v49_ad_busy", "{s1} has not answered another challenge yet."),
  ("coop_v49_ad_late", "The challenge is no longer open."),
  ("coop_v49_ad_wait", "Another bout is under way in the arena. Wait until it is over."),
  ("coop_v49_ad_begins", "DUEL: {s1} against {s2}! It begins in three seconds."),
  ("coop_v49_ad_won", "DUEL: {s1} has beaten {s2}!"),
  ("coop_v49_ad_draw", "DUEL: neither {s1} nor {s2} has won. It is a draw."),
  ("coop_v49_ad_left", "DUEL: one of the two has left the arena. The duel is over."),
  ("coop_v49_lord_asks", "{s55} has left his king and asks to serve you. He waits in the hall of {s56}: speak to him to accept or refuse him."),
  ("coop_v49_lord_asks_later", "{s55} has left his king and asks to serve you. As soon as you own a castle or a town he waits in its hall."),
  ("coop_v49_gate_shut", "The place is besieged and its gates are shut, nobody gets in now. When the assault begins you can join the fight from outside."),
  ("coop_v49_arena_keys", "Walk up to another player and press F to challenge him to a duel. The tournament master arranges the other bouts."),
  ("coop_v50_worn", "{s1} (worn)"),
]
