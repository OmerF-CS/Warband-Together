# -*- coding: utf-8 -*-
# Co-op v59. A siege outlives the one who began it, everybody sees who rides with whom, caravans trade.
#
# Python 2.7 (Module System) and Python 3.
from header_common import *
from header_operations import *
from header_parties import *
from header_items import *
from header_game_menus import *
from module_constants import *
from module_coop_constants import *

_END = (store_add, ":pl_end", "p_coop_player_00", coop_max_players)
_log = lambda text: [(str_store_string, s60, text), (call_script, "script_coop_server_log")]
# What the menus of a siege remember. It goes with the camp.
_CAMP = ("$g_player_besiege_town", "$g_siege_method", "$g_siege_method_finish_hours", "$g_siege_force_wait", "$g_siege_sallied_out_once",
         "$g_siege_battle_state", "$g_siege_final_menu", "$g_siege_first_encounter", "$g_castle_left_to_player")

_siege = [
  # Who can go on with this siege? The enemies of the place who are friends of its besieger and stand in the camp.
  # INPUT: center, party that began it. OUTPUT: reg0 = party of a player or -1, reg1 = party of a lord or -1
  ("coop_siege_heir", [
    (store_script_param, ":center", 1), (store_script_param, ":from", 2),
    (store_faction_of_party, ":walls", ":center"), (store_faction_of_party, ":his", ":from"),
    (assign, ":player", -1), (assign, ":lord", -1), (assign, ":most", 0),
    _END,
    (try_for_range, ":pp", "p_coop_player_00", ":pl_end"),
      (neq, ":pp", ":from"), (party_is_active, ":pp"), (party_slot_ge, ":pp", slot_party_coop_player, 1), (party_slot_eq, ":pp", slot_party_coop_char_created, 1),
      (party_slot_eq, ":pp", slot_party_coop_captive, 0), (party_slot_eq, ":pp", slot_party_coop_inside, 0),
      (store_faction_of_party, ":fac", ":pp"), (store_relation, ":rel", ":fac", ":walls"), (lt, ":rel", 0),
      (assign, ":worth", 0),
      (try_begin), (eq, ":fac", ":his"), (assign, ":worth", 100000), (else_try), (store_relation, ":rel", ":fac", ":his"), (ge, ":rel", 0), (assign, ":worth", 1), (try_end),
      (gt, ":worth", 0),
      (store_distance_to_party_from_party, ":far", ":pp", ":center"), (le, ":far", coop_siege_lord_dist),
      (party_get_num_companions, ":men", ":pp"), (val_add, ":worth", ":men"),
      (gt, ":worth", ":most"), (assign, ":most", ":worth"), (assign, ":player", ":pp"),
    (try_end),
    (assign, ":most", 0),
    (try_for_range, ":one", active_npcs_begin, active_npcs_end),
      (troop_slot_eq, ":one", slot_troop_occupation, slto_kingdom_hero), (neg|troop_slot_ge, ":one", slot_troop_prisoner_of_party, 0),
      (troop_get_slot, ":party", ":one", slot_troop_leaded_party), (gt, ":party", 0), (party_is_active, ":party"),
      (party_slot_eq, ":party", slot_party_coop_battle, 0), (party_slot_eq, ":party", slot_party_coop_interact_with, 0),
      (store_faction_of_party, ":fac", ":party"), (eq, ":fac", ":his"), (store_relation, ":rel", ":fac", ":walls"), (lt, ":rel", 0),
      (party_get_attached_to, ":at", ":party"), (lt, ":at", 0),
      (store_distance_to_party_from_party, ":far", ":party", ":center"), (le, ":far", coop_siege_hunt_dist),
      (party_get_num_companions, ":men", ":party"), (gt, ":men", ":most"),
      (assign, ":most", ":men"), (assign, ":lord", ":party"),
    (try_end),
    (assign, reg0, ":player"), (assign, reg1, ":lord"),
  ]),

  # His camp is no longer his. INPUT: party of a player
  ("coop_siege_left", [
    (store_script_param_1, ":pp"),
    (party_set_slot, ":pp", coop_menu_glob_slot("$g_player_besiege_town"), -1),
    (party_set_slot, ":pp", coop_menu_glob_slot("$g_siege_method"), 0), (party_set_slot, ":pp", coop_menu_glob_slot("$g_siege_method_finish_hours"), 0),
    (party_set_slot, ":pp", slot_party_coop_siege_center, 0), (party_set_slot, ":pp", slot_party_coop_siege_ready_h, 0),
  ]),

  # INPUT: center, old besieger, new one (a player or a lord)
  ("coop_siege_hand_over", [
    (store_script_param, ":center", 1), (store_script_param, ":from", 2), (store_script_param, ":to", 3),
    _END,
    (party_set_slot, ":center", slot_center_is_besieged_by, ":to"), (party_set_slot, ":center", slot_party_coop_siege_wait_ms, 0),
    (try_begin),
      (is_between, ":to", "p_coop_player_00", ":pl_end"),
      (try_begin),
        (is_between, ":from", "p_coop_player_00", ":pl_end"),
  ] + [x for name in _CAMP for x in ((party_get_slot, ":value", ":from", coop_menu_glob_slot(name)), (party_set_slot, ":to", coop_menu_glob_slot(name), ":value"))] + [
      (try_end),
      (party_set_slot, ":to", coop_menu_glob_slot("$g_player_besiege_town"), ":center"),
    (else_try), # a lord goes on as in Native
      (party_set_slot, ":center", slot_party_coop_siege_told, 0),
      (call_script, "script_party_set_ai_state", ":to", spai_besieging_center, ":center"),
    (try_end),
    (try_begin), (is_between, ":from", "p_coop_player_00", ":pl_end"), (call_script, "script_coop_siege_left", ":from"), (try_end),
    (str_store_party_name, s55, ":to"), (str_store_party_name, s56, ":center"),
    (str_store_string, s61, "str_coop_v59_siege_heir"),
    (try_for_players, ":all", 1), (player_is_active, ":all"), (player_slot_ge, ":all", slot_player_coop_state, coop_state_hello_ok), (call_script, "script_coop_server_notice", ":all"), (try_end),
    (assign, reg1, ":center"), (assign, reg2, ":from"), (assign, reg3, ":to"),
  ] + _log("@[COOP] KUSATMA_DEVRI: merkez=#{reg1} birakan=#{reg2} devralan=#{reg3}") + [
    (call_script, "script_coop_siege_show"),
  ]),

  # Called every hour of the campaign while a player besieges. INPUT: center, his party
  ("coop_siege_player", [
    (store_script_param, ":center", 1), (store_script_param, ":from", 2),
    (assign, ":here", 0), (assign, ":gone", 0),
    (try_begin), (neg|party_slot_ge, ":from", slot_party_coop_player, 1), (assign, ":gone", 1), (try_end), # his connection
    (try_begin),
      (eq, ":gone", 0), (party_is_active, ":from"),
      (store_distance_to_party_from_party, ":far", ":from", ":center"), (le, ":far", coop_siege_lord_dist),
      (assign, ":here", 1),
    (try_end),
    (try_begin),
      (eq, ":here", 1), (party_set_slot, ":center", slot_party_coop_siege_wait_ms, 0),
    (else_try),
      (call_script, "script_coop_siege_heir", ":center", ":from"), (assign, ":player", reg0), (assign, ":lord", reg1),
      (try_begin), # a friend in the camp goes on at once
        (ge, ":player", 0), (call_script, "script_coop_siege_hand_over", ":center", ":from", ":player"),
      (else_try),
        (assign, ":wait", 0),
        (try_begin),
          (eq, ":gone", 1),
          (store_application_time, ":now"), (val_max, ":now", 1),
          (party_get_slot, ":since", ":center", slot_party_coop_siege_wait_ms),
          (try_begin),
            (this_or_next|eq, ":since", 0), (gt, ":since", ":now"), # it begins, or the server was started again
            (party_set_slot, ":center", slot_party_coop_siege_wait_ms, ":now"), (assign, ":since", ":now"),
            (str_store_party_name, s55, ":from"), (str_store_party_name, s56, ":center"), (str_store_string, s61, "str_coop_v59_siege_waits"),
            (try_for_players, ":all", 1), (player_is_active, ":all"), (player_slot_ge, ":all", slot_player_coop_state, coop_state_hello_ok), (call_script, "script_coop_server_notice", ":all"), (try_end),
            (assign, reg1, ":center"), (assign, reg2, ":from"),
  ] + _log("@[COOP] KUSATMA_BEKLIYOR: merkez=#{reg1} kusatan=#{reg2} baglantisi koptu") + [
          (try_end),
          (val_sub, ":now", ":since"), (lt, ":now", coop_siege_wait_ms), (assign, ":wait", 1),
        (try_end),
        (eq, ":wait", 0),
        (try_begin),
          (ge, ":lord", 0), (call_script, "script_coop_siege_hand_over", ":center", ":from", ":lord"),
        (else_try),
          (party_set_slot, ":center", slot_party_coop_siege_wait_ms, 0),
          (call_script, "script_coop_siege_lift", ":center", 0),
          (call_script, "script_coop_siege_left", ":from"),
        (try_end),
      (try_end),
    (try_end),
  ]),
]

_ride = [
  # Campaign server, with coop_travel_tick: who follows whom, for everybody. 0 = nobody, else the number of his friend + 1
  ("coop_ride_tell", [
    (assign, ":sig", 1), (assign, ":any", 0),
    _END,
    (try_for_range, ":pp", "p_coop_player_00", ":pl_end"),
      (party_get_slot, ":with", ":pp", slot_party_coop_follow),
      (try_begin), (gt, ":with", 0), (val_sub, ":with", "p_coop_player_00"), (assign, ":any", 1), (try_end),
      (val_mul, ":sig", 31), (val_add, ":sig", ":with"), (val_mod, ":sig", 1000003),
    (try_end),
    (assign, ":tell", 0),
    (try_begin), (neq, ":sig", "$g_coop_ride_sig"), (assign, "$g_coop_ride_sig", ":sig"), (assign, ":tell", 1), (try_end),
    (try_begin), (eq, ":any", 1), (eq, "$g_coop_travel_i", 0), (assign, ":tell", 1), (try_end), # for those who came later
    (eq, ":tell", 1),
    (try_for_players, ":player", 1),
      (player_is_active, ":player"), (player_slot_ge, ":player", slot_player_coop_state, coop_state_hello_ok),
      (multiplayer_message_init, coop_msg_reg), (multiplayer_message_put_int, coop_msg_reg, 0, coop_bits_wse2_pad),
      (try_for_range, ":pp", "p_coop_player_00", ":pl_end"),
        (party_get_slot, ":with", ":pp", slot_party_coop_follow),
        (try_begin), (gt, ":with", 0), (val_sub, ":with", "p_coop_player_00"), (try_end),
        (try_begin), (party_slot_ge, ":pp", slot_party_coop_battle, 1), (assign, ":with", 0), (try_end), # there it says something else
        (val_clamp, ":with", 0, 32), (multiplayer_message_put_int, coop_msg_reg, ":with", 5),
      (try_end),
      (multiplayer_send_composite_message_to_player, ":player", coop_ev_s2c_ride, coop_msg_reg),
    (try_end),
  ]),

  # Client: 150. Under the name of the party, in his own language
  ("coop_client_ride", [
    _END,
    (try_for_range, ":pp", "p_coop_player_00", ":pl_end"),
      (multiplayer_cur_message_get_int, ":with", 5),
      (party_is_active, ":pp"),
      (try_begin),
        (gt, ":with", 0), (store_add, ":friend", ":with", "p_coop_player_00"), (val_sub, ":friend", 1), (is_between, ":friend", "p_coop_player_00", ":pl_end"),
        (str_store_party_name, s1, ":friend"), (party_set_extra_text, ":pp", "str_coop_v59_rides"), (party_set_slot, ":pp", slot_party_coop_ride_told, 1),
      (else_try),
        (party_slot_eq, ":pp", slot_party_coop_ride_told, 1), (party_set_slot, ":pp", slot_party_coop_ride_told, 0), (party_set_extra_text, ":pp", "str_empty_string"),
      (try_end),
    (try_end),
  ]),
]

_SHOPS = ("trp_coop_caravan_00", "trp_coop_caravan_15")
_each_shop = [(store_add, ":shops_end", _SHOPS[1], 1)]
_shops = lambda var: (try_for_range, var, _SHOPS[0], ":shops_end")

_caravan = [
  # Who sells for this caravan? Server and client. INPUT: party. OUTPUT: reg0 = troop or -1
  ("coop_caravan_troop", [
    (store_script_param_1, ":caravan"),
    (assign, ":found", -1), (store_add, ":mark", ":caravan", 1),
  ] + _each_shop + [
    _shops(":shop"), (troop_slot_eq, ":shop", slot_troop_coop_shop_of, ":mark"), (assign, ":found", ":shop"), (try_end),
    (assign, reg0, ":found"),
  ]),

  # Its prices are those of the place it comes from. INPUT: party. OUTPUT: reg0 = place
  ("coop_caravan_home", [
    (store_script_param_1, ":caravan"),
    (call_script, "script_coop_caravan_troop", ":caravan"), (assign, ":home", -1),
    (try_begin), (ge, reg0, 0), (troop_get_slot, ":home", reg0, slot_troop_coop_shop_home), (try_end),
    (try_begin), (neg|is_between, ":home", centers_begin, centers_end), (assign, ":home", towns_begin), (try_end),
    (assign, reg0, ":home"),
  ]),

  # Campaign server. Each caravan that somebody traded with keeps its goods and its money until it has been in the next town.
  # INPUT: party. OUTPUT: reg0 = troop, reg1 = the place it comes from
  ("coop_caravan_shop", [
    (store_script_param_1, ":caravan"),
    (party_get_slot, ":home", ":caravan", slot_party_last_traded_center),
    (try_begin), (neg|is_between, ":home", centers_begin, centers_end), (party_get_slot, ":home", ":caravan", slot_party_home_center), (try_end),
    (try_begin),
      (neg|is_between, ":home", centers_begin, centers_end), (assign, ":best", 999999),
      (try_for_range, ":town", towns_begin, towns_end), (store_distance_to_party_from_party, ":far", ":town", ":caravan"), (lt, ":far", ":best"), (assign, ":best", ":far"), (assign, ":home", ":town"), (try_end),
    (try_end),
    (store_current_hours, ":now"), (val_max, ":now", 1), (store_application_time, ":ms"),
    (call_script, "script_coop_caravan_troop", ":caravan"), (assign, ":shop", reg0), (assign, ":fresh", 0),
    (try_begin),
      (lt, ":shop", 0), (assign, ":fresh", 1), (assign, ":oldest", 1 << 30), # the one nobody asked for longest
  ] + _each_shop + [
      _shops(":one"),
        (troop_get_slot, ":his", ":one", slot_troop_coop_shop_of), (troop_get_slot, ":at", ":one", slot_troop_coop_shop_hours), (assign, ":busy", 0),
        (try_begin),
          (gt, ":his", 0),
          (try_for_players, ":player", 1),
            (player_is_active, ":player"), (player_slot_eq, ":player", slot_player_coop_caravan, ":his"), (player_slot_ge, ":player", slot_player_coop_caravan_ms, ":ms"), (assign, ":busy", 1),
          (try_end),
          (store_sub, ":party", ":his", 1), (neg|party_is_active, ":party"), (assign, ":at", 0),
        (try_end),
        (eq, ":busy", 0), (lt, ":at", ":oldest"), (assign, ":oldest", ":at"), (assign, ":shop", ":one"),
      (try_end),
    (else_try),
      (troop_get_slot, ":at", ":shop", slot_troop_coop_shop_hours), (store_sub, ":since", ":now", ":at"),
      (this_or_next|neg|troop_slot_eq, ":shop", slot_troop_coop_shop_home, ":home"), (neg|is_between, ":since", 0, coop_caravan_hours),
      (assign, ":fresh", 1),
    (try_end),
    (try_begin),
      (ge, ":shop", 0), (eq, ":fresh", 1),
      (store_add, ":mark", ":caravan", 1),
      (troop_set_slot, ":shop", slot_troop_coop_shop_of, ":mark"), (troop_set_slot, ":shop", slot_troop_coop_shop_home, ":home"), (troop_set_slot, ":shop", slot_troop_coop_shop_hours, ":now"),
      (troop_clear_inventory, ":shop"),
      (store_random_in_range, ":rows", 9, 15),
      (try_for_range, ":unused", 0, ":rows"), # of three goods the one that is cheapest there: that is what they carry away
        (assign, ":good", -1), (assign, ":low", 1 << 30),
        (try_for_range, ":unused_2", 0, 3),
          (store_random_in_range, ":item", trade_goods_begin, trade_goods_end),
          (store_sub, ":slot", ":item", trade_goods_begin), (val_add, ":slot", slot_town_trade_good_prices_begin), (party_get_slot, ":price", ":home", ":slot"),
          (try_begin), (le, ":price", 0), (assign, ":price", average_price_factor), (try_end),
          (lt, ":price", ":low"), (assign, ":low", ":price"), (assign, ":good", ":item"),
        (try_end),
        (gt, ":good", 0), (troop_add_item, ":shop", ":good"),
      (try_end),
      (troop_sort_inventory, ":shop"),
      (store_troop_gold, ":gold", ":shop"), (troop_remove_gold, ":shop", ":gold"),
      (store_random_in_range, ":gold", 1200, 3001), (troop_add_gold, ":shop", ":gold"),
      (str_store_party_name, s55, ":caravan"), (troop_set_name, ":shop", s55),
      (assign, reg1, ":caravan"), (assign, reg2, ":shop"), (assign, reg3, ":home"), (assign, reg4, ":rows"), (assign, reg5, ":gold"),
  ] + _log("@[COOP] KERVAN_MALI: kervan=#{reg1} satici=#{reg2} geldigi=#{reg3} satir={reg4} para={reg5}") + [
    (try_end),
    (assign, reg0, ":shop"), (assign, reg1, ":home"),
  ]),

  # May he trade with them? They need not stand still for it. INPUT: player, caravan. OUTPUT: reg0 = his party, reg1 = his troop
  ("cf_coop_caravan_visit", [
    (store_script_param, ":player", 1), (store_script_param, ":caravan", 2),
    (call_script, "script_cf_coop_player_owns_party", ":player"),
    (player_slot_ge, ":player", slot_player_coop_state, coop_state_hello_ok),
    (gt, ":caravan", 0), (party_is_active, ":caravan"), (party_slot_eq, ":caravan", slot_party_type, spt_kingdom_caravan),
    (party_slot_eq, ":caravan", slot_party_coop_battle, 0), # v66: a friend may have attacked them while the window was open
    (player_get_party_id, ":party", ":player"),
    (store_faction_of_party, ":mine", ":party"), (store_faction_of_party, ":its", ":caravan"), (store_relation, ":rel", ":mine", ":its"), (ge, ":rel", 0),
    (store_add, ":mark", ":caravan", 1), (player_slot_eq, ":player", slot_player_coop_caravan, ":mark"),
    (store_application_time, ":now"), (player_slot_ge, ":player", slot_player_coop_caravan_ms, ":now"),
    (call_script, "script_coop_caravan_troop", ":caravan"), (ge, reg0, 0),
    (player_get_party_id, ":party", ":player"), (player_get_troop_id, ":actor", ":player"),
    (party_slot_eq, ":party", slot_party_coop_char_created, 1), (party_slot_eq, ":party", slot_party_coop_battle, 0), (party_slot_eq, ":party", slot_party_coop_captive, 0),
    (assign, reg0, ":party"), (assign, reg1, ":actor"),
  ]),

  # He asked for their goods. INPUT: player, caravan
  ("coop_caravan_open", [
    (store_script_param, ":player", 1), (store_script_param, ":caravan", 2),
    (assign, ":ok", 0),
    (try_begin),
      (call_script, "script_cf_coop_player_owns_party", ":player"), (player_get_party_id, ":party", ":player"),
      (gt, ":caravan", 0), (party_is_active, ":caravan"), (party_slot_eq, ":caravan", slot_party_type, spt_kingdom_caravan), (party_slot_eq, ":caravan", slot_party_coop_battle, 0),
      (store_distance_to_party_from_party, ":far", ":party", ":caravan"), (le, ":far", 1), # v66: he has just spoken with them
      (store_faction_of_party, ":mine", ":party"), (store_faction_of_party, ":its", ":caravan"), (store_relation, ":rel", ":mine", ":its"), (ge, ":rel", 0),
      (call_script, "script_coop_caravan_shop", ":caravan"), (assign, ":shop", reg0), (assign, ":home", reg1), (ge, ":shop", 0),
      (store_add, ":mark", ":caravan", 1), (player_set_slot, ":player", slot_player_coop_caravan, ":mark"),
      (store_application_time, ":until"), (val_add, ":until", coop_caravan_ms), (player_set_slot, ":player", slot_player_coop_caravan_ms, ":until"),
      (call_script, "script_coop_server_send_center_prices", ":player", ":home"),
      (call_script, "script_coop_server_send_inventory", ":player", ":shop"),
      (multiplayer_message_init, coop_msg_reg), (multiplayer_message_put_int, coop_msg_reg, 0, coop_bits_wse2_pad),
      (multiplayer_message_put_int, coop_msg_reg, ":caravan", 16), (multiplayer_message_put_int, coop_msg_reg, ":shop", 16), (multiplayer_message_put_int, coop_msg_reg, ":home", 16),
      (multiplayer_send_composite_message_to_player, ":player", coop_ev_s2c_caravan_trade, coop_msg_reg),
      (assign, ":ok", 1),
    (try_end),
    (try_begin), (eq, ":ok", 0), (str_store_string, s61, "str_coop_v59_no_trade"), (call_script, "script_coop_server_notice", ":player"), (try_end),
  ]),

  # In the talk with their leader (Native merchant_talk). INPUT: the state in which the talk is over
  ("coop_caravan_offer", [
    (store_script_param_1, ":over"),
    (try_begin),
      (eq, "$talk_context", tc_party_encounter), (gt, "$g_encountered_party", 0), (party_is_active, "$g_encountered_party"),
      (party_slot_eq, "$g_encountered_party", slot_party_type, spt_kingdom_caravan), (ge, "$g_encountered_party_relation", 0),
      (assign, "$g_coop_dlg_rep", -1),
      (call_script, "script_coop_caravan_words"),
      (call_script, "script_coop_dlg_add_opt", coop_talk_trade_base + coop_talk_pick_caravan, ":over"),
    (try_end),
  ]),

  # Client: 225
  ("coop_client_caravan", [
    (multiplayer_cur_message_get_int, ":caravan", 16), (multiplayer_cur_message_get_int, ":shop", 16), (multiplayer_cur_message_get_int, ":home", 16),
  ] + _each_shop + [
    (try_begin),
      (is_between, ":shop", _SHOPS[0], ":shops_end"), (is_between, ":home", centers_begin, centers_end), (party_is_active, ":caravan"),
      (store_add, ":mark", ":caravan", 1),
      _shops(":one"), (troop_slot_eq, ":one", slot_troop_coop_shop_of, ":mark"), (troop_set_slot, ":one", slot_troop_coop_shop_of, 0), (try_end),
      (troop_set_slot, ":shop", slot_troop_coop_shop_of, ":mark"), (troop_set_slot, ":shop", slot_troop_coop_shop_home, ":home"),
      (str_store_party_name, s55, ":caravan"), (troop_set_name, ":shop", s55),
      (assign, "$g_coop_cv_party", ":caravan"), (assign, "$g_coop_cv_open", 1),
    (try_end),
  ]),

  # Client, from the frames of the map: the window needs a menu behind it, as that of a companion.
  ("coop_client_caravan_tick", [
    (try_begin),
      (eq, "$g_coop_cv_open", 1),
      (map_free),
      (eq, "$g_coop_nm_active", 0), (eq, "$nr_window", 0), (eq, "$g_coop_in_center", 0),
      (neg|is_presentation_active, "prsnt_coop_dialog"), (neg|is_presentation_active, "prsnt_coop_loading"),
      (neg|is_presentation_active, "prsnt_coop_battle_join"), (neg|is_presentation_active, "prsnt_coop_chat"),
      (neg|is_presentation_active, "prsnt_coop_character"),
      (jump_to_menu, "mnu_coop_caravan"),
    (try_end),
  ]),
  ("coop_client_caravan_entry", [
    (try_begin),
      (eq, "$g_coop_cv_open", 1), (assign, "$g_coop_cv_open", 2),
      (call_script, "script_cf_coop_client_open_market", coop_market_caravan),
    (else_try), # the window is closed
      (assign, "$g_coop_cv_open", 0),
      (call_script, "script_coop_client_check_trade"),
      (change_screen_return),
    (try_end),
  ]),
]


def coop_v59_words():
  """The answer in the talk, in the string register the talks use."""
  from module_coop_dialogs import _analyze
  return [("coop_caravan_words", [(str_store_string, _analyze()["out_sreg"], "str_coop_v59_goods")])]


coop_v59_scripts = _siege + _ride + _caravan

coop_v59_menus = [
  ("coop_caravan", 0, "{!}.", "none", [(call_script, "script_coop_client_caravan_entry")], [("coop_caravan_go", [], "{!}.", [(change_screen_return)])]),
]

coop_v59_strings = [
  ("coop_v59_siege_waits", "{s55} has lost the connection. The siege of {s56} goes on for two minutes."),
  ("coop_v59_siege_heir", "{s55} leads the siege of {s56} now."),
  ("coop_v59_rides", "(rides with {s1})"),
  ("coop_v59_goods", "Let me see your goods."),
  ("coop_v59_no_trade", "The caravan does not trade with you now."),
]
