# -*- coding: utf-8 -*-
# Warband Co-op Campaign - v39, yoldaslar
#
# Native'de yoldasla konusunca ekipmani ve becerileri acilir. Co-op'ta bu iki pencere yoktu: yoldas seviye aliyor, puanlari
# bosta duruyor, esyasi degistirilemiyordu. Kamp menusunden acilir. Esya alisverisi pazar sepetinin yolundan gider (shop
# coop_market_friend, fiyat 0), dukkan yerine yoldasin askeri, merkez alaninda da yoldasin numarasi durur.
from header_common import *
from header_operations import *
from header_game_menus import *
from header_items import *
from module_constants import *
from module_coop_constants import *
from module_coop_v60 import coop_add_xp

_LAYOUT = 4000 # _nr_layout: the arrangement that the player left in the window


def _head(kind):
  return [(multiplayer_message_init, coop_msg_reg), (multiplayer_message_put_int, coop_msg_reg, 0, coop_bits_wse2_pad),
          (multiplayer_message_put_int, coop_msg_reg, kind, 4)]


_SEND = (multiplayer_send_composite_message_to_server, coop_ev_c2s_friend, coop_msg_reg)

coop_friend_scripts = [
  # ---------- server ----------

  # Fails unless this companion rides with the player and the player is free. OUTPUT: reg0 = party, reg1 = troop of the player
  ("cf_coop_friend_of", [
    (store_script_param, ":player", 1),
    (store_script_param, ":friend", 2),
    (call_script, "script_cf_coop_player_can_manage", ":player"),
    (assign, ":actor", reg0),
    (player_get_party_id, ":party", ":player"),
    (is_between, ":friend", companions_begin, companions_end),
    (party_count_members_of_type, ":there", ":party", ":friend"),
    (ge, ":there", 1),
    (assign, reg0, ":party"),
    (assign, reg1, ":actor"),
  ]),

  # May he trade here? INPUT: player, center (or companion), shop. OUTPUT: reg0 = party, reg1 = troop of the player
  ("cf_coop_market_visit", [
    (store_script_param, ":player", 1),
    (store_script_param, ":center", 2),
    (store_script_param, ":shop", 3),
    (assign, ":ok", 0),
    (try_begin),
      (eq, ":shop", coop_market_friend),
      (call_script, "script_cf_coop_friend_of", ":player", ":center"),
      (assign, ":ok", 1),
    (else_try),
      (eq, ":shop", coop_market_caravan), # v59
      (call_script, "script_cf_coop_caravan_visit", ":player", ":center"),
      (assign, ":ok", 1),
    (else_try),
      (neq, ":shop", coop_market_friend), (neq, ":shop", coop_market_caravan),
      (call_script, "script_cf_coop_economy_visit", ":player", ":center"),
      (assign, ":ok", 1),
    (try_end),
    (eq, ":ok", 1),
  ]),

  # 255 kind 2: level, attributes, skills and free points of a companion. INPUT: player, companion
  ("coop_friend_sheet", [
    (store_script_param, ":player", 1),
    (store_script_param, ":friend", 2),
  ] + _head(2) + [
    (multiplayer_message_put_int, coop_msg_reg, ":friend", coop_bits_troop),
    (call_script, "script_coop_hero_put", ":friend", 1),
    (troop_get_attribute_points, ":value", ":friend"), (val_clamp, ":value", 0, 65536),
    (multiplayer_message_put_int, coop_msg_reg, ":value", 16),
    (troop_get_skill_points, ":value", ":friend"), (val_clamp, ":value", 0, 65536),
    (multiplayer_message_put_int, coop_msg_reg, ":value", 16),
    (troop_get_proficiency_points, ":value", ":friend"), (val_clamp, ":value", 0, 65536),
    (multiplayer_message_put_int, coop_msg_reg, ":value", 16),
    (troop_get_xp, ":value", ":friend"), (val_clamp, ":value", 0, 16000000),
    (multiplayer_message_put_int, coop_msg_reg, ":value", 24),
    (multiplayer_send_composite_message_to_player, ":player", coop_ev_s2c_chat, coop_msg_reg),
  ]),

  # 140. INPUT: player
  ("coop_friend_recv", [
    (store_script_param_1, ":player"),
    (multiplayer_cur_message_get_int, ":kind", 4),
    (multiplayer_cur_message_get_int, ":friend", coop_bits_troop),
    (try_begin),
      (eq, ":kind", coop_friend_trade_why),
      (call_script, "script_coop_trade_why", ":player", ":friend"), # the shop stands in place of the companion
    (else_try),
      (eq, ":kind", coop_friend_talk),
      (call_script, "script_coop_talk_asked", ":player", ":friend"),
    (else_try),
      (call_script, "script_cf_coop_friend_of", ":player", ":friend"),
      (try_begin),
        (eq, ":kind", coop_friend_ask),
        (call_script, "script_coop_server_send_inventory", ":player", ":friend"),
        (call_script, "script_coop_friend_sheet", ":player", ":friend"),
      (else_try),
        (eq, ":kind", coop_friend_wear),
        (multiplayer_cur_message_get_int, ":n", coop_bits_inv_n),
        (is_between, ":n", 0, coop_inv_max_slots + 1),
        (call_script, "script_coop_layout_read", ":n"),
        (call_script, "script_coop_layout_apply", ":friend", ":n"), # moves what he owns, never makes anything
        (try_begin), (eq, reg1, 1), (call_script, "script_coop_server_autosave"), (try_end),
        (call_script, "script_coop_server_send_inventory", ":player", ":friend"),
      (else_try),
        (eq, ":kind", coop_friend_point),
        (multiplayer_cur_message_get_int, ":what", 4),
        (multiplayer_cur_message_get_int, ":choice", 8),
        (multiplayer_cur_message_get_int, ":expected", 10),
        (try_begin),
          (call_script, "script_cf_coop_spend_progress_point", ":friend", ":what", ":choice", ":expected"),
        (try_end),
        (call_script, "script_coop_friend_sheet", ":player", ":friend"),
      (else_try),
        (eq, ":kind", coop_friend_leave),
        (call_script, "script_coop_friend_leaves", ":player", ":friend"),
      (try_end),
    (try_end),
  ]),

  # ---------- client ----------

  # The k-th companion of the own party. Fails when there are not so many. OUTPUT: reg0
  ("cf_coop_client_friend_at", [
    (store_script_param_1, ":k"),
    (assign, ":found", -1),
    (try_begin),
      (gt, "$g_coop_my_party", 0),
      (party_is_active, "$g_coop_my_party"),
      (party_get_num_companion_stacks, ":n", "$g_coop_my_party"),
      (try_for_range, ":i", 0, ":n"),
        (party_stack_get_troop_id, ":troop", "$g_coop_my_party", ":i"),
        (is_between, ":troop", companions_begin, companions_end),
        (try_begin), (eq, ":k", 0), (assign, ":found", ":troop"), (try_end),
        (val_sub, ":k", 1),
      (try_end),
    (try_end),
    (gt, ":found", 0),
    (assign, reg0, ":found"),
  ]),

  ("coop_client_friend_ask", [
    (store_script_param_1, ":friend"),
  ] + _head(coop_friend_ask) + [
    (multiplayer_message_put_int, coop_msg_reg, ":friend", coop_bits_troop),
    _SEND,
  ]),

  # INPUT: kind, choice, value that he sees
  ("coop_client_friend_point", [
    (store_script_param, ":what", 1),
    (store_script_param, ":choice", 2),
    (store_script_param, ":expected", 3),
    (try_begin),
      (eq, ":what", coop_progress_refresh),
      (call_script, "script_coop_client_friend_ask", "$g_coop_fr_who"),
    (else_try),
  ] + _head(coop_friend_point) + [
      (multiplayer_message_put_int, coop_msg_reg, "$g_coop_fr_who", coop_bits_troop),
      (multiplayer_message_put_int, coop_msg_reg, ":what", 4),
      (multiplayer_message_put_int, coop_msg_reg, ":choice", 8),
      (multiplayer_message_put_int, coop_msg_reg, ":expected", 10),
      _SEND,
    (try_end),
  ]),

  # What he wears, after the things have changed hands.
  ("coop_client_friend_wear", [
    (assign, ":friend", "$g_coop_fr_layout"),
    (assign, "$g_coop_fr_layout", 0),
    (try_begin),
      (is_between, ":friend", companions_begin, companions_end),
  ] + _head(coop_friend_wear) + [
      (multiplayer_message_put_int, coop_msg_reg, ":friend", coop_bits_troop),
      (assign, ":rows", 0),
      (try_for_range, ":slot", 0, coop_inv_max_slots),
        (store_mul, ":key", ":slot", 3), (val_add, ":key", _LAYOUT),
        (troop_slot_ge, ":friend", ":key", 1),
        (val_add, ":rows", 1),
      (try_end),
      (multiplayer_message_put_int, coop_msg_reg, ":rows", coop_bits_inv_n),
      (try_for_range, ":slot", 0, coop_inv_max_slots),
        (store_mul, ":key", ":slot", 3), (val_add, ":key", _LAYOUT),
        (troop_get_slot, ":item", ":friend", ":key"),
        (gt, ":item", 0),
        (val_add, ":key", 1), (troop_get_slot, ":modifier", ":friend", ":key"),
        (val_add, ":key", 1), (troop_get_slot, ":amount", ":friend", ":key"),
        (val_clamp, ":modifier", 0, 256), (val_clamp, ":amount", 0, 256),
        (multiplayer_message_put_int, coop_msg_reg, ":slot", coop_bits_inv_slot),
        (multiplayer_message_put_int, coop_msg_reg, ":item", coop_bits_item),
        (multiplayer_message_put_int, coop_msg_reg, ":modifier", coop_bits_imod),
        (multiplayer_message_put_int, coop_msg_reg, ":amount", coop_bits_iamount),
      (try_end),
      _SEND,
    (try_end),
  ]),

  # 255 kind 2, the kind is read already
  ("coop_client_friend_sheet", [
    (multiplayer_cur_message_get_int, ":friend", coop_bits_troop),
    (try_begin),
      (is_between, ":friend", companions_begin, companions_end),
      (call_script, "script_coop_client_hero_get", ":friend"),
      (multiplayer_cur_message_get_int, "$g_coop_fr_ap", 16),
      (multiplayer_cur_message_get_int, "$g_coop_fr_sp", 16),
      (multiplayer_cur_message_get_int, "$g_coop_fr_wp", 16),
      (multiplayer_cur_message_get_int, ":xp", 24),
      (troop_get_xp, ":now", ":friend"),
      (val_sub, ":xp", ":now"),
      (try_begin),
        (gt, ":xp", 0),
        (set_show_messages, 0),
        ] + coop_add_xp(":xp", ":friend") + [
        (set_show_messages, 1),
      (try_end),
      (assign, "$g_coop_fr_ready", ":friend"),
      (eq, "$g_coop_fr_who", ":friend"),
      (is_presentation_active, "prsnt_coop_character"),
      (assign, "$g_coop_character_wait", 0),
      (start_presentation, "prsnt_coop_character"),
    (try_end),
  ]),
]

# Client menus. No server menu is open meanwhile. s30..s45: one name for every line, all lines are written before any is shown.
coop_friend_menus = [
  ("coop_friends", 0, "Which of your companions do you want to see?", "none", [
    (assign, "$g_coop_fr_who", 0),
    (assign, "$g_coop_fr_part", 0),
  ], [
    ("coop_fr_%d" % k, [
      (call_script, "script_cf_coop_client_friend_at", k),
      (str_store_troop_name, s30 + k, reg0),
    ], "{s%d}" % (30 + k), [
      (try_begin),
        (call_script, "script_cf_coop_client_friend_at", k),
        (assign, "$g_coop_fr_troop", reg0),
        (assign, "$g_coop_fr_ready", 0),
        (call_script, "script_coop_client_friend_ask", reg0),
        (jump_to_menu, "mnu_coop_friend"),
      (try_end),
    ]) for k in range(16)
  ] + [("coop_fr_leave", [], "Resume travelling.", [(change_screen_return)])]),

  ("coop_friend", 0, "{s30}^^Level: {reg1}^Health: {reg2}%", "none", [
    (call_script, "script_coop_client_check_trade"), # his window is closed
    (assign, "$g_coop_fr_who", 0),
    (str_store_troop_name, s30, "$g_coop_fr_troop"),
    (store_character_level, reg1, "$g_coop_fr_troop"),
    (store_troop_health, reg2, "$g_coop_fr_troop"),
  ], [
    ("coop_fr_gear", [], "Let me see your equipment.", [
      (try_begin),
        (eq, "$g_coop_fr_ready", "$g_coop_fr_troop"),
        (call_script, "script_cf_coop_client_open_market", coop_market_friend),
      (else_try),
        (neq, "$g_coop_fr_ready", "$g_coop_fr_troop"),
        (call_script, "script_coop_client_friend_ask", "$g_coop_fr_troop"),
        (display_message, "str_coop_v39_friend_wait"),
      (try_end),
    ]),
    ("coop_fr_skills", [], "What can you tell me about your skills?", [
      (try_begin),
        (eq, "$g_coop_fr_ready", "$g_coop_fr_troop"),
        (assign, "$g_coop_fr_who", "$g_coop_fr_troop"),
        (assign, "$g_coop_character_wait", 0),
        (start_presentation, "prsnt_coop_character"),
      (else_try),
        (call_script, "script_coop_client_friend_ask", "$g_coop_fr_troop"),
        (display_message, "str_coop_v39_friend_wait"),
      (try_end),
    ]),
    ("coop_fr_part", [], "We need to separate for a while.", [
      (try_begin),
        (eq, "$g_coop_fr_part", "$g_coop_fr_troop"),
        (assign, "$g_coop_fr_part", 0),
        (call_script, "script_coop_client_friend_leave", "$g_coop_fr_troop"),
        (jump_to_menu, "mnu_coop_friends"),
      (else_try),
        (assign, "$g_coop_fr_part", "$g_coop_fr_troop"),
        (display_message, "str_coop_v40_part_sure"),
      (try_end),
    ]),
    ("coop_fr_back", [], "Go back.", [(jump_to_menu, "mnu_coop_friends")]),
    ("coop_fr_go", [], "Resume travelling.", [(change_screen_return)]),
  ]),
]

coop_friend_strings = [
  ("coop_v39_friends", "See to your companions."),
  ("coop_v39_friend_wait", "One moment..."),
]
