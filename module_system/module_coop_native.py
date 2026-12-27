# -*- coding: utf-8 -*-
# Warband Co-op Campaign - v39d: Native'in co-op'ta eksik kalan ekonomi ve gelisim kurallari
# (v39c'nin ustune: dinlenme indirimi, yetenek puani, savas morali, Native ganimet/altin, kitapci, ticaret kurtarma).
from header_common import *
from header_operations import *

from header_item_modifiers import *
from header_parties import player_loot_share, hero_loot_share
from module_constants import *
from module_coop_constants import *


def _worth(plus):
  # Native: (level + plus) squared, a tenth of it
  return [(val_add, ":worth", plus), (val_mul, ":worth", ":worth"), (val_div, ":worth", 10)]


_WHY = (":active", ":waiting", ":merchant", ":known", ":place", ":town", ":siege")

coop_native_scripts = [
  # Experience for a player or a companion, with the points of every new level. The engine gives them itself in a single player
  # game, here only what is missing is added. INPUT: troop, amount
  ("coop_give_xp", [
    (store_script_param, ":troop", 1),
    (store_script_param, ":amount", 2),
    (try_begin),
      (gt, ":amount", 0),
      (call_script, "script_nr_server_grant_cheat_xp", ":troop", ":amount"),
    (try_end),
  ]),

  # Six hours, every player party: Native "Checking if the troops are resting at a half payment point".
  ("coop_rest_days", [
    (store_current_day, ":day"),
    (try_for_range, ":k", 0, coop_max_players),
      (store_add, ":party", "p_coop_player_00", ":k"),
      (party_slot_ge, ":party", slot_party_coop_owner_uid, 1),
      (try_begin),
        (neg|party_slot_eq, ":party", slot_party_coop_rest_day, ":day"),
        (party_set_slot, ":party", slot_party_coop_rest_day, ":day"),
        (try_begin),
          (party_slot_eq, ":party", slot_party_coop_rest_all, 1),
          (party_get_slot, ":days", ":party", slot_party_coop_rest_days),
          (val_add, ":days", 1),
          (party_set_slot, ":party", slot_party_coop_rest_days, ":days"),
        (try_end),
        (party_set_slot, ":party", slot_party_coop_rest_all, 1),
      (try_end),
      (assign, ":resting", 0),
      (try_begin),
        (party_slot_ge, ":party", slot_party_coop_player, 1), # nobody rests while he is away
        (call_script, "script_coop_rest_place", ":party"),
        (gt, reg0, 0),
        (store_sub, ":center", reg0, 1),
        (this_or_next|party_slot_eq, ":center", slot_center_has_manor, 1),
        (is_between, ":center", walled_centers_begin, walled_centers_end),
        (assign, ":resting", 1),
      (try_end),
      (eq, ":resting", 0),
      (party_set_slot, ":party", slot_party_coop_rest_all, 0),
    (try_end),
  ]),

  # Pay day: wages of the men in the field, less for the days in a town or castle. INPUT: party. OUTPUT: reg0
  ("coop_field_wages", [
    (store_script_param_1, ":party"),
    (call_script, "script_coop_party_native_wages", ":party"),
    (assign, ":wages", reg0),
    (party_get_slot, ":days", ":party", slot_party_coop_rest_days),
    (val_clamp, ":days", 0, 8),
    (party_set_slot, ":party", slot_party_coop_rest_days, 0),
    (store_sub, ":ratio", 14, ":days"),
    (val_mul, ":wages", ":ratio"),
    (val_div, ":wages", 14),
    (assign, reg0, ":wages"),
  ]),

  # Shares of a party, Native calculate_main_party_shares. INPUT: party. OUTPUT: reg0
  ("coop_party_shares", [
    (store_script_param_1, ":party"),
    (assign, ":shares", player_loot_share),
    (party_get_num_companion_stacks, ":n", ":party"),
    (try_for_range, ":i", 1, ":n"),
      (party_stack_get_troop_id, ":troop", ":party", ":i"),
      (try_begin),
        (troop_is_hero, ":troop"),
        (val_add, ":shares", hero_loot_share),
      (else_try),
        (party_stack_get_size, ":size", ":party", ":i"),
        (val_add, ":shares", ":size"),
      (try_end),
    (try_end),
    (assign, reg0, ":shares"),
  ]),

  # Native count_casualties_and_adjust_morale for the men of one player.
  # INPUT: result, number of rows, party, side, share of the battle in percent. Keeps reg20..reg22.
  ("coop_battle_morale", [
    (store_script_param, ":d", 1),
    (store_script_param, ":rows", 2),
    (store_script_param, ":party", 3),
    (store_script_param, ":side", 4),
    (store_script_param, ":pct", 5),
    (assign, ":r20", reg20), (assign, ":r21", reg21), (assign, ":r22", reg22),
    (assign, ":ours", 0), (assign, ":theirs", 0), (assign, ":place", 0),
    (try_for_range, ":i", 0, ":rows"),
      (assign, reg20, ":i"),
      (str_store_string, s51, "@p{reg20}_side"),
      (dict_get_int, ":its", ":d", s51, 0),
      (try_begin),
        (neq, ":its", ":side"),
        (str_store_string, s51, "@p{reg20}_id"),
        (dict_get_int, ":id", ":d", s51, -1),
        (is_between, ":id", centers_begin, centers_end),
        (assign, ":place", 1),
      (try_end),
      (str_store_string, s51, "@p{reg20}_n"),
      (dict_get_int, ":stacks", ":d", s51, 0),
      (try_for_range, ":j", 0, ":stacks"),
        (assign, reg21, ":j"),
        (str_store_string, s51, "@p{reg20}_s{reg21}_t"),
        (dict_get_int, ":troop", ":d", s51, -1),
        (gt, ":troop", 0),
        (str_store_string, s51, "@p{reg20}_s{reg21}_dead"),
        (dict_get_int, ":dead", ":d", s51, 0),
        (str_store_string, s51, "@p{reg20}_s{reg21}_wnd"),
        (dict_get_int, ":hurt", ":d", s51, 0),
        (store_add, ":fell", ":dead", ":hurt"),
        (gt, ":fell", 0),
        (store_character_level, ":worth", ":troop"),
  ] + _worth(3) + [
        (try_begin),
          (troop_is_hero, ":troop"),
          (val_mul, ":worth", ":fell"),
        (else_try),
          (store_mul, ":weight", ":dead", 2), (val_add, ":weight", ":hurt"), # a wounded man counts half
          (val_mul, ":worth", ":weight"), (val_div, ":worth", 2),
        (try_end),
        (try_begin), (eq, ":its", ":side"), (val_add, ":ours", ":worth"), (else_try), (val_add, ":theirs", ":worth"), (try_end),
      (try_end),
    (try_end),
    (try_begin),
      (gt, ":theirs", 0),
      (store_mul, ":ratio", ":ours", 100), (val_div, ":ratio", ":theirs"),
      (assign, ":gain", 60),
      (try_begin), (eq, ":place", 1), (assign, ":gain", 100), (try_end),
      (val_sub, ":gain", ":ratio"),
      (try_begin), (lt, ":gain", 0), (val_div, ":gain", 2), (try_end),
      (val_max, ":gain", -60),
      (val_mul, ":gain", ":theirs"), (val_div, ":gain", 100),
      (val_mul, ":gain", ":pct"), (val_div, ":gain", 100),
      (call_script, "script_coop_party_shares", ":party"),
      (val_div, ":gain", reg0),
      (neq, ":gain", 0),
      (party_get_morale, ":morale", ":party"),
      (val_add, ":morale", ":gain"),
      (val_clamp, ":morale", 0, 100),
      (party_set_morale, ":party", ":morale"),
      (party_set_slot, ":party", slot_party_coop_morale, ":morale"),
    (try_end),
    (assign, reg20, ":r20"), (assign, reg21, ":r21"), (assign, reg22, ":r22"),
  ]),

  # Native party_give_xp_and_gold, the money. INPUT: worth of the beaten, party, share before, share after, all. OUTPUT: reg0
  ("coop_battle_gold", [
    (store_script_param, ":worth", 1),
    (store_script_param, ":party", 2),
    (store_script_param, ":before", 3),
    (store_script_param, ":after", 4),
    (store_script_param, ":all", 5),
    (call_script, "script_coop_reward_share", ":worth", ":before", ":after", ":all"),
    (assign, ":gold", reg0),
    (val_mul, ":gold", player_loot_share),
    (val_min, ":gold", 60000),
    (store_random_in_range, ":r", 50, 100),
    (val_mul, ":gold", ":r"), (val_div, ":gold", 100),
    (call_script, "script_coop_party_shares", ":party"),
    (val_div, ":gold", reg0),
    (assign, reg0, ":gold"),
  ]),

  # Native: chance of an item from one fallen enemy. INPUT: party. OUTPUT: reg0
  ("coop_loot_chance", [
    (store_script_param_1, ":party"),
    (party_get_skill_level, ":chance", ":party", "skl_looting"),
    (val_add, ":chance", 10),
    (val_mul, ":chance", player_loot_share * 3 * 10),
    (call_script, "script_coop_party_shares", ":party"),
    (val_div, ":chance", reg0),
    # No upper limit, as in Native: the engine divides it by the price of the thing (troop_loot_troop). Until v42 it
    # stopped at 100, a small party got a third of what is its due.
    (try_begin), (gt, "$g_coop_rule_loot", 100), (val_mul, ":chance", "$g_coop_rule_loot"), (val_div, ":chance", 100), (try_end),
    (val_max, ":chance", 1),
    (assign, reg0, ":chance"),
  ]),

  # Client: nothing of an old trade may stand in the way of a new one.
  ("coop_client_trade_reset", [
    (call_script, "script_coop_client_check_trade"), # an open window is settled first
    (try_begin),
      (eq, "$g_coop_board_active", 0),
      (assign, "$g_coop_board_waiting", 0),
      (assign, "$g_coop_board_loading", 0),
      (assign, "$nr_draft", 0),
    (try_end),
  ]),

  # Client: no trade window opens. The reason goes to the server log. INPUT: shop
  ("coop_client_trade_why", [
    (store_script_param_1, ":shop"),
    (multiplayer_message_init, coop_msg_reg), (multiplayer_message_put_int, coop_msg_reg, 0, coop_bits_wse2_pad),
    (multiplayer_message_put_int, coop_msg_reg, coop_friend_trade_why, 4),
    (multiplayer_message_put_int, coop_msg_reg, ":shop", coop_bits_troop),
    (party_get_slot, ":siege", "$current_town", slot_center_is_besieged_by),
    (assign, ":merchant", "$nr_merchant"),
    (assign, ":place", "$g_coop_in_center"), (assign, ":town", "$current_town"),
    (assign, ":active", "$g_coop_board_active"), (assign, ":waiting", "$g_coop_board_waiting"), (assign, ":known", "$g_coop_inv_known"),
    (val_add, ":siege", 1),
  ] + sum([[(val_clamp, v, 0, 65536), (multiplayer_message_put_int, coop_msg_reg, v, 16)] for v in _WHY], []) + [
    (multiplayer_send_composite_message_to_server, coop_ev_c2s_friend, coop_msg_reg),
    (display_message, "str_coop_v39_trade_wait"),
  ]),

  # Server: writes it down and sends the things of the player again. INPUT: player, shop
  ("coop_trade_why", [
    (store_script_param, reg1, 1),
    (store_script_param, reg2, 2),
    (assign, ":player", reg1),
  ] + [(multiplayer_cur_message_get_int, v, 16) for v in _WHY] + [
    (assign, reg3, ":active"), (assign, reg4, ":waiting"), (assign, reg5, ":merchant"), (assign, reg6, ":known"),
    (assign, reg7, ":place"), (assign, reg8, ":town"), (assign, reg9, ":siege"),
    (str_store_string, s60, "@[COOP] TICARET ACILMADI: oyuncu={reg1} dukkan={reg2} acik={reg3} bekleyen={reg4} satici={reg5} canta={reg6} yer={reg7} sehir={reg8} kusatan={reg9}"),
    (try_begin), (eq, ":active", 2), (str_store_string, s60, "@[COOP] CANTA ISTENDI: oyuncu={reg1}"), (try_end), # v56b: coop_client_party_ask
    (call_script, "script_coop_server_log"),
    (try_begin),
      (player_get_troop_id, ":troop", ":player"),
      (gt, ":troop", 0),
      (call_script, "script_coop_server_send_inventory", ":player", ":troop"),
    (try_end),
  ]),
]

coop_native_strings = [
  ("coop_v39_trade_wait", "The window could not be opened yet, your things are still on the way. Click once more."),
  ("coop_v39_friend_camp", "Choose Camp on the map, then 'See to your companions.' There you change equipment and skills."),
]
