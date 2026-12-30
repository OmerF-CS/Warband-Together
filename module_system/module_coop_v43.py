# -*- coding: utf-8 -*-
# v43. Append only: the order of the scripts must not change.
from header_common import *
from header_operations import *
from header_parties import *
from header_items import *
from header_skills import *
from header_troops import *
from module_constants import *
from module_coop_constants import *
from module_coop_v41 import _OWN_BREAK

_put = lambda value, bits: (multiplayer_message_put_int, coop_msg_reg, value, bits)
_get = lambda name, bits: (multiplayer_cur_message_get_int, name, bits)
_head = [(multiplayer_message_init, coop_msg_reg), _put(0, coop_bits_wse2_pad)]
_scratch = coop_layout_scratch
_open_base = 1500 # nr_inventory_copy (module_coop_scripts.py): item, modifier and amount of every slot when the window opened
_gone, _used = 700, 800 # the opening slot was thrown away / this slot of now is accounted for


# ---- Things thrown away in the inventory window. Until v42 the server kept whatever the layout did not mention.
_discard = [
  # Client, the window was closed. INPUT: own troop, center (0 = on the map)
  ("coop_client_send_discards", [
    (store_script_param, ":troop", 1), (store_script_param, ":center", 2),
    (troop_get_inventory_capacity, ":cap", ":troop"), (val_min, ":cap", coop_inv_full_slots), # v54b: a thing laid behind slot 95 is not thrown away
    (try_for_range, ":i", 0, coop_inv_full_slots),
      (store_add, ":s", _gone, ":i"), (troop_set_slot, _scratch, ":s", 0),
      (store_add, ":s", _used, ":i"), (troop_set_slot, _scratch, ":s", 0),
      (lt, ":i", ":cap"),
      (store_mul, ":key", ":i", 3), (val_add, ":key", _open_base),
      (troop_get_slot, ":item", ":troop", ":key"), (gt, ":item", 0),
      (store_add, ":s", _gone, ":i"), (troop_set_slot, _scratch, ":s", 1),
    (try_end),
    (assign, ":n", 0),
    # First the very same things, then the same thing with another amount: that one was used, not thrown away.
    (try_for_range, ":pass", 0, 2),
      (try_for_range, ":i", 0, ":cap"),
        (store_add, ":gone", _gone, ":i"), (troop_slot_eq, _scratch, ":gone", 1),
        (store_mul, ":key", ":i", 3), (val_add, ":key", _open_base),
        (troop_get_slot, ":item", ":troop", ":key"),
        (val_add, ":key", 1), (troop_get_slot, ":mod", ":troop", ":key"),
        (val_add, ":key", 1), (troop_get_slot, ":amount", ":troop", ":key"),
        (assign, ":end", ":cap"),
        (try_for_range, ":j", 0, ":end"),
          (store_add, ":s", _used, ":j"), (troop_slot_eq, _scratch, ":s", 0),
          (troop_get_inventory_slot, ":now", ":troop", ":j"), (eq, ":now", ":item"),
          (troop_get_inventory_slot_modifier, ":now", ":troop", ":j"), (eq, ":now", ":mod"),
          (troop_inventory_slot_get_item_amount, ":now", ":troop", ":j"), (val_max, ":now", 0),
          (store_sub, ":loose", ":pass", "$g_coop_discard_dry"), # v53: only looking, then nothing but the very same counts
          (this_or_next|eq, ":loose", 1), (eq, ":now", ":amount"),
          (troop_set_slot, _scratch, ":s", 1), (troop_set_slot, _scratch, ":gone", 0),
          (assign, ":end", 0),
        (try_end),
        (eq, ":pass", 1), (troop_slot_eq, _scratch, ":gone", 1),
        (val_add, ":n", 1),
      (try_end),
    (try_end),
    (try_begin),
      (gt, ":n", 0), (eq, "$g_coop_discard_dry", 0),
  ] + _head + [
      _put(":center", coop_bits_troop), _put(":n", coop_bits_inv_n),
      (try_for_range, ":i", 0, ":cap"),
        (store_add, ":gone", _gone, ":i"), (troop_slot_eq, _scratch, ":gone", 1),
        (store_mul, ":key", ":i", 3), (val_add, ":key", _open_base),
        (troop_get_slot, ":item", ":troop", ":key"),
        (val_add, ":key", 1), (troop_get_slot, ":mod", ":troop", ":key"), (val_clamp, ":mod", 0, 256),
        (val_add, ":key", 1), (troop_get_slot, ":amount", ":troop", ":key"), (val_clamp, ":amount", 0, 256),
        _put(":item", coop_bits_item), _put(":mod", coop_bits_imod), _put(":amount", coop_bits_iamount),
      (try_end),
      (multiplayer_send_composite_message_to_server, coop_ev_c2s_discard, coop_msg_reg),
    (try_end),
    (assign, reg0, ":n"),
  ]),

  # May he arrange his things now? The same rules for the layout (103) and for what he throws away (142).
  ("cf_coop_may_arrange", [
    (store_script_param, ":player", 1), (store_script_param, ":center", 2),
    (call_script, "script_cf_coop_player_can_manage", ":player"),
    (player_get_party_id, ":party", ":player"),
    (party_slot_eq, ":party", slot_party_coop_in_post_btl, 0),
    (party_slot_eq, ":party", slot_party_coop_raid_center, 0),
    (assign, ":ok", 0),
    (try_begin),
      (eq, ":center", 0), (assign, ":ok", 1), # v53: on the map, or on his way out of the town
    (else_try),
      (is_between, ":center", centers_begin, centers_end),
      (store_add, ":visited", ":center", 1),
      (player_slot_eq, ":player", slot_player_coop_center, ":visited"), (assign, ":ok", 1),
    (try_end),
    (eq, ":ok", 1),
  ]),

  # Server, 142. Only things he still has can go, one slot for each row. The bag is searched before what he wears.
  ("coop_server_discard", [
    (store_script_param_1, ":player"),
    (call_script, "script_cf_coop_player_owns_party", ":player"),
    (player_get_troop_id, ":troop", ":player"),
    _get(":center", coop_bits_troop), _get(":n", coop_bits_inv_n),
    (is_between, ":n", 1, coop_inv_full_slots + 1),
    (try_for_range, ":i", 0, ":n"),
      (store_mul, ":row", ":i", 4), (val_add, ":row", coop_layout_rows),
      _get(":value", coop_bits_item), (troop_set_slot, _scratch, ":row", ":value"),
      (val_add, ":row", 1), _get(":value", coop_bits_imod), (troop_set_slot, _scratch, ":row", ":value"),
      (val_add, ":row", 1), _get(":value", coop_bits_iamount), (troop_set_slot, _scratch, ":row", ":value"),
      (val_add, ":row", 1), (troop_set_slot, _scratch, ":row", 0),
    (try_end),
    (call_script, "script_cf_coop_may_arrange", ":player", ":center"),
    (troop_get_inventory_capacity, ":cap", ":troop"), (val_min, ":cap", coop_inv_full_slots),
    (assign, ":removed", 0),
    (try_for_range, ":pass", 0, 2),
      (try_for_range, ":i", 0, ":n"),
        (store_mul, ":row", ":i", 4), (val_add, ":row", coop_layout_rows),
        (store_add, ":done", ":row", 3), (troop_slot_eq, _scratch, ":done", 0),
        (troop_get_slot, ":item", _scratch, ":row"), (is_between, ":item", 1, "itm_items_end"),
        (val_add, ":row", 1), (troop_get_slot, ":mod", _scratch, ":row"),
        (val_add, ":row", 1), (troop_get_slot, ":amount", _scratch, ":row"),
        (assign, ":end", ":cap"),
        (try_for_range, ":k", 0, ":end"),
          (store_sub, ":slot", ":cap", ":k"), (val_sub, ":slot", 1),
          (troop_get_inventory_slot, ":now", ":troop", ":slot"), (eq, ":now", ":item"),
          (troop_get_inventory_slot_modifier, ":now", ":troop", ":slot"), (eq, ":now", ":mod"),
          (troop_inventory_slot_get_item_amount, ":now", ":troop", ":slot"), (val_max, ":now", 0),
          (this_or_next|eq, ":pass", 1), (eq, ":now", ":amount"),
          (le, ":now", ":amount"), # v53: men only eat, a fuller stack is another one
          (troop_set_inventory_slot, ":troop", ":slot", -1),
          (troop_set_slot, _scratch, ":done", 1),
          (val_add, ":removed", 1),
          (assign, ":end", 0),
        (try_end),
      (try_end),
    (try_end),
    (gt, ":removed", 0),
    (assign, reg1, ":player"), (assign, reg2, ":removed"), (assign, reg3, ":n"),
    (str_store_string, s60, "@[COOP] ESYA ATILDI: oyuncu={reg1} adet={reg2}/{reg3}"),
    (call_script, "script_coop_server_log"),
    (call_script, "script_coop_server_autosave"),
  ]),
]


# ---- Weapon points as the engine sells them (mbTroop::computeNewProficiency): one point adds 2 * 70 / (level + 70)
# levels, times 20 / (level - limit + 20) above the limit of weapon master, times 0.65 for every full 50 levels.
# Until v42 a level cost level / 20 + 1 points here, so a part of what the window had shown was gone afterwards.
_prof = [
  # INPUT: level, limit of weapon master. OUTPUT: reg0 = what the next level is worth, in thousandths of a point
  ("coop_prof_worth", [
    (store_script_param, ":level", 1), (store_script_param, ":limit", 2),
    (store_add, ":worth", ":level", 70), (val_mul, ":worth", 50), (val_div, ":worth", 7), # 1000 * (level + 70) / 140
    (try_begin),
      (gt, ":level", ":limit"),
      (store_sub, ":over", ":level", ":limit"), (val_add, ":over", 20),
      (val_mul, ":worth", ":over"), (val_div, ":worth", 20),
    (try_end),
    (store_sub, ":steps", ":level", 1), (val_max, ":steps", 0), (val_div, ":steps", 50),
    (try_for_range, ":unused", 0, ":steps"),
      (val_mul, ":worth", 100), (val_div, ":worth", 65),
    (try_end),
    (assign, reg0, ":worth"),
  ]),

  # INPUT: troop, level. OUTPUT: reg0 = points of one click in the window of the engine, 0 = weapon master forbids it
  ("coop_prof_cost", [
    (store_script_param, ":troop", 1), (store_script_param, ":level", 2),
    (assign, ":cost", 0),
    (store_skill_level, ":limit", "skl_weapon_master", ":troop"), (val_mul, ":limit", 40), (val_add, ":limit", 60),
    (try_begin),
      (le, ":level", ":limit"), (lt, ":level", 1000),
      (call_script, "script_coop_prof_worth", ":level", ":limit"),
      (store_add, ":cost", reg0, 999), (val_div, ":cost", 1000), (val_max, ":cost", 1),
    (try_end),
    (assign, reg0, ":cost"),
  ]),

  # Server, one row of the window. INPUT: troop, weapon, level he had, level he wants, thousandths already spoken for.
  # OUTPUT: reg0 = what the raise is worth, 0 = nothing was raised
  ("coop_prof_raise", [
    (store_script_param, ":troop", 1), (store_script_param, ":weapon", 2), (store_script_param, ":from", 3),
    (store_script_param, ":to", 4), (store_script_param, ":spoken", 5),
    (assign, ":sum", 0),
    (try_begin),
      (is_between, ":weapon", 0, 6), (gt, ":to", ":from"),
      (store_proficiency_level, ":current", ":troop", ":weapon"), (eq, ":current", ":from"),
      (store_skill_level, ":limit", "skl_weapon_master", ":troop"), (val_mul, ":limit", 40), (val_add, ":limit", 60),
      (le, ":from", ":limit"), (store_add, ":top", ":limit", 3), (val_min, ":to", ":top"), # the last click may pass it
      (troop_get_proficiency_points, ":purse", ":troop"), (gt, ":purse", 0),
      (val_mul, ":purse", 1100), (val_add, ":purse", 1000), (val_sub, ":purse", ":spoken"), # fractions are his
      (assign, ":levels", 0), (assign, ":end", ":to"),
      (try_for_range, ":level", ":from", ":end"),
        (call_script, "script_coop_prof_worth", ":level", ":limit"),
        (store_add, ":next", ":sum", reg0),
        (try_begin),
          (gt, ":next", ":purse"), (assign, ":end", 0),
        (else_try),
          (assign, ":sum", ":next"), (val_add, ":levels", 1),
        (try_end),
      (try_end),
      (gt, ":levels", 0),
      (troop_raise_proficiency_linear, ":troop", ":weapon", ":levels"),
    (try_end),
    (assign, reg0, ":sum"),
  ]),

  # Server, after the last row. His own count is taken when it can be true, otherwise the worth of the levels.
  # INPUT: troop, worth in thousandths, weapons raised, points when the window opened and closed (-1 = not told), agility gained
  ("coop_prof_pay", [
    (store_script_param, ":troop", 1), (store_script_param, ":worth", 2), (store_script_param, ":weapons", 3),
    (store_script_param, ":from", 4), (store_script_param, ":to", 5), (store_script_param, ":agility", 6),
    (troop_get_proficiency_points, ":points", ":troop"),
    (store_add, ":cost", ":worth", 999), (val_div, ":cost", 1000),
    (try_begin),
      (ge, ":from", 0),
      (store_mul, ":least", ":worth", 9), (val_div, ":least", 10000), (val_sub, ":least", ":weapons"), (val_max, ":least", 1),
      (store_mul, ":paid", ":agility", coop_agility_weapon_points), (val_add, ":paid", ":from"), (val_sub, ":paid", ":to"),
      (assign, ":cost", ":paid"), (val_max, ":cost", ":least"),
    (try_end),
    (val_min, ":cost", ":points"),
    (val_sub, ":points", ":cost"),
    (troop_set_proficiency_points, ":troop", ":points"),
  ]),
]


# ---- Talks
_talk = [
  # INPUT: party. OUTPUT: $g_coop_dlg_men = prisoners who are no heroes. No register changes: conditions use them.
  ("coop_regular_prisoners", [
    (store_script_param_1, ":party"),
    (assign, "$g_coop_dlg_men", 0),
    (try_begin),
      (gt, ":party", 0), (party_is_active, ":party"),
      (party_get_num_prisoner_stacks, ":n", ":party"),
      (try_for_range, ":i", 0, ":n"),
        (party_prisoner_stack_get_troop_id, ":troop", ":party", ":i"),
        (neg|troop_is_hero, ":troop"),
        (party_prisoner_stack_get_size, ":size", ":party", ":i"),
        (val_add, "$g_coop_dlg_men", ":size"),
      (try_end),
    (try_end),
  ]),
]


# ---- Spoils
_spoils = [
  # Native party_calculate_loot, first part: the goods of a caravan, the food of farmers and of a bandit lair.
  # INPUT: result, rows, winner, party, share before, share after, all shares. The goods go to trp_temp_troop.
  ("coop_plunder", [
    (store_script_param, ":d", 1), (store_script_param, ":rows", 2), (store_script_param, ":winner", 3),
    (store_script_param, ":party", 4), (store_script_param, ":before", 5), (store_script_param, ":after", 6),
    (store_script_param, ":all", 7),
    (assign, ":r20", reg20), (assign, ":r22", reg22),
    (call_script, "script_coop_party_shares", ":party"), (assign, ":shares", reg0),
    (try_for_range, ":i", 0, ":rows"),
      (assign, reg20, ":i"),
      (str_store_string, s51, "@p{reg20}_side"), (dict_get_int, ":side", ":d", s51, 0), (neq, ":side", ":winner"),
      (str_store_string, s51, "@p{reg20}_id"), (dict_get_int, ":enemy", ":d", s51, -1),
      (gt, ":enemy", 0), (party_is_active, ":enemy"),
      (neg|is_between, ":enemy", centers_begin, centers_end),
      (party_get_slot, ":type", ":enemy", slot_party_type),
      (this_or_next|eq, ":type", spt_kingdom_caravan),
      (this_or_next|eq, ":type", spt_bandit_lair),
      (eq, ":type", spt_village_farmer),
      (assign, ":amount", player_loot_share * 30),
      (try_begin), (gt, "$g_coop_rule_loot", 100), (val_mul, ":amount", "$g_coop_rule_loot"), (val_div, ":amount", 100), (try_end),
      (call_script, "script_coop_reward_share", ":amount", ":before", ":after", ":all"),
      (store_div, ":amount", reg0, ":shares"),
      (assign, ":first", food_begin), (assign, ":last", food_end),
      (try_begin),
        (eq, ":type", spt_kingdom_caravan),
        (reset_item_probabilities, 100),
        (assign, ":first", trade_goods_begin), (assign, ":last", trade_goods_end),
      (else_try),
        (reset_item_probabilities, 1),
        (assign, ":part", 5), (try_begin), (eq, ":type", spt_bandit_lair), (assign, ":part", 2), (try_end),
        (val_div, ":amount", ":part"),
      (try_end),
      (gt, ":amount", 0),
      (try_for_range, ":item", ":first", ":last"),
        (assign, ":price", (maximum_price_factor + average_price_factor) / 3),
        (try_begin),
          (neq, ":type", spt_bandit_lair),
          (store_sub, ":slot", ":item", trade_goods_begin), (val_add, ":slot", slot_town_trade_good_prices_begin),
          (party_get_slot, ":price", ":enemy", ":slot"),
        (try_end),
        (val_max, ":price", 100),
        (store_div, ":chance", 100 * average_price_factor, ":price"),
        (set_item_probability_in_merchandise, ":item", ":chance"),
      (try_end),
      (troop_add_merchandise, "trp_temp_troop", itp_type_goods, ":amount"),
    (try_end),
    (assign, reg20, ":r20"), (assign, reg22, ":r22"),
  ]),
]


# ---- Fights that a menu starts. Native gives him these alone: until v42 his whole army came with him.

def _dress(ops):
  """What one player wears: (slot, item) rows for the file of the battle, -1 empties a slot."""
  return [i for slot, item in ops for i in (
    (assign, reg23, slot),
    (str_store_string, s51, "@pl_{reg22}_eq{reg23}"), (dict_set_int, ":d", s51, item),
    (str_store_string, s51, "@h1_{reg22}_md{reg23}"), (dict_set_int, ":d", s51, 0))]


_all = lambda given: [(k, given.get(k, -1)) for k in range(9)]
_kit_save = 900 # coop_layout_scratch is free on a battle server

_fights = [
  # INPUT: party, kind of the fight, menu after a victory, place
  ("coop_menu_fight_rules", [
    (store_script_param, ":party", 1), (store_script_param, ":act", 2), (store_script_param, ":after", 3), (store_script_param, ":place", 4),
    (assign, ":kit", coop_kit_none), (assign, ":men", 0),
    (try_begin),
      (eq, ":act", coop_menu_act_revolt),
      (assign, ":kit", coop_kit_staves), (assign, ":men", 4), # and three men
    (else_try),
      (eq, ":act", coop_menu_act_train),
      (assign, ":men", 1),
      (try_begin),
        (is_between, ":place", training_grounds_begin, training_grounds_end), (assign, ":kit", coop_kit_spar),
      (else_try),
        (eq, ":after", "mnu_train_peasants_against_bandits_training_result"), (assign, ":kit", coop_kit_village),
      (try_end),
    (else_try),
      (eq, ":after", "mnu_town_bandits_succeeded"), # mt_bandits_at_night
      (assign, ":men", 1),
    (else_try),
      (eq, ":after", "mnu_sneak_into_town_caught_dispersed_guards"),
      (assign, ":men", 1), (assign, ":kit", coop_kit_pilgrim),
    (else_try),
      (eq, ":after", _OWN_BREAK), # the guards of the prison
      (assign, ":men", 1),
    (try_end),
    (party_set_slot, ":party", slot_party_coop_mnu_kit, ":kit"),
    (party_set_slot, ":party", slot_party_coop_mnu_men, ":men"),
  ]),

  # Campaign, after his own things were written down. INPUT: file, player id, kit, side, 1 = alone
  ("coop_kit_pack", [
    (store_script_param, ":d", 1), (store_script_param, ":uid", 2), (store_script_param, ":kit", 3), (store_script_param, ":side", 4),
    (store_script_param, ":alone", 5), # 1 = without his army: Native never lets him ride there
    (assign, ":r22", reg22), (assign, ":r23", reg23),
    (try_begin),
      (eq, ":alone", 1),
      (assign, reg22, ":uid"),
  ] + _dress([(ek_horse, -1)]) + [
    (try_end),
    (try_begin),
      (gt, ":kit", coop_kit_none),
      (dict_set_int, ":d", "@kit", ":kit"), (dict_set_int, ":d", "@kit_side", ":side"),
      (assign, reg22, ":uid"),
      (try_begin),
        (eq, ":kit", coop_kit_village),
  ] + _dress(_all({ek_item_0: "itm_practice_staff", ek_foot: "itm_practice_boots"})) + [
      (else_try),
        (eq, ":kit", coop_kit_spar),
  ] + _dress(_all({ek_item_0: "itm_practice_staff"})) + [
      (else_try),
        (eq, ":kit", coop_kit_pilgrim),
  ] + _dress(_all({ek_item_0: "itm_practice_staff", ek_item_1: "itm_throwing_daggers", ek_head: "itm_pilgrim_hood",
                   ek_body: "itm_pilgrim_disguise"})) + [
      (else_try),
  ] + _dress([(ek_item_0, "itm_quarter_staff"), (ek_item_1, -1), (ek_item_2, -1), (ek_item_3, -1), (ek_head, -1), (ek_horse, -1)]) + [
      (try_end),
    (try_end),
    (assign, reg22, ":r22"), (assign, reg23, ":r23"),
  ]),

  # Battle server: his men take the things of the kit for as long as they are being born. OUTPUT: reg0 = 1 -> undress him again
  ("coop_kit_on", [
    (store_script_param, ":troop", 1), (store_script_param, ":side", 2),
    (assign, ":done", 0),
    (try_begin),
      (gt, "$g_coop_btl_kit", coop_kit_none), (gt, ":troop", 0),
      (neq, "$g_coop_btl_kit", coop_kit_pilgrim),
      (this_or_next|lt, "$g_coop_btl_kit", coop_kit_staves), (eq, ":side", "$g_coop_btl_kit_side"),
      (troop_get_inventory_capacity, ":cap", ":troop"),
      (try_for_range, ":k", 0, ":cap"),
        (troop_get_inventory_slot, ":item", ":troop", ":k"),
        (assign, ":mod", 0), (try_begin), (gt, ":item", 0), (troop_get_inventory_slot_modifier, ":mod", ":troop", ":k"), (try_end),
        (store_mul, ":s", ":k", 2), (val_add, ":s", _kit_save), (troop_set_slot, coop_layout_scratch, ":s", ":item"),
        (val_add, ":s", 1), (troop_set_slot, coop_layout_scratch, ":s", ":mod"),
        (assign, ":drop", 1),
        (try_begin),
          (eq, "$g_coop_btl_kit", coop_kit_staves), (gt, ":item", 0), # clothes stay, weapons, helmet and horse go
          (item_get_type, ":type", ":item"),
          (this_or_next|eq, ":type", itp_type_body_armor), (this_or_next|eq, ":type", itp_type_foot_armor), (eq, ":type", itp_type_hand_armor),
          (assign, ":drop", 0),
        (try_end),
        (eq, ":drop", 1),
        (troop_set_inventory_slot, ":troop", ":k", -1),
      (try_end),
      (try_begin),
        (eq, "$g_coop_btl_kit", coop_kit_staves), (troop_set_inventory_slot, ":troop", ek_item_0, "itm_quarter_staff"),
      (else_try),
        (troop_set_inventory_slot, ":troop", ek_item_0, "itm_practice_staff"),
        (eq, "$g_coop_btl_kit", coop_kit_village), (troop_set_inventory_slot, ":troop", ek_foot, "itm_practice_boots"),
      (try_end),
      (assign, ":done", 1),
    (try_end),
    (assign, reg0, ":done"),
  ]),
  ("coop_kit_off", [
    (store_script_param_1, ":troop"),
    (troop_get_inventory_capacity, ":cap", ":troop"),
    (try_for_range, ":k", 0, ":cap"),
      (store_mul, ":s", ":k", 2), (val_add, ":s", _kit_save), (troop_get_slot, ":item", coop_layout_scratch, ":s"),
      (val_add, ":s", 1), (troop_get_slot, ":mod", coop_layout_scratch, ":s"),
      (troop_set_inventory_slot, ":troop", ":k", ":item"),
      (gt, ":item", 0), (troop_set_inventory_slot_modifier, ":troop", ":k", ":mod"),
    (try_end),
  ]),
]


# ---- Nobody only looks on. The scene server has his body, the message about it did not reach his game.
_body = [
  # Client, once a second.
  ("coop_client_body_watch", [
    (try_begin),
      (eq, "$g_coop_btl_returning", 0),
      (multiplayer_get_my_player, ":me"), (ge, ":me", 0), (player_is_active, ":me"),
      (assign, ":there", 0),
      (try_begin),
        (player_get_agent_id, ":agent", ":me"), (ge, ":agent", 0), (agent_is_active, ":agent"),
        (assign, ":there", 1), # also when he fell: then it is right that he looks on
      (try_end),
      (try_begin),
        (eq, ":there", 1), (assign, "$g_coop_body_miss", 0),
      (else_try),
        (val_add, "$g_coop_body_miss", 1),
        (ge, "$g_coop_body_miss", coop_body_miss_sec),
        (assign, "$g_coop_body_miss", 0),
  ] + _head + [
        (multiplayer_send_composite_message_to_server, coop_ev_btl_c2s_no_body, coop_msg_reg),
      (try_end),
    (try_end),
  ]),

  # Scene server. He is born again only if he is alive here, so nobody comes back from the dead with it.
  ("coop_btl_no_body", [
    (store_script_param_1, ":player"),
    (try_begin),
      (eq, "$g_coop_btl_state", 1),
      (player_slot_eq, ":player", slot_player_coop_btl_spawned, 1),
      (player_slot_eq, ":player", slot_player_coop_btl_retreated, 0),
      (player_get_agent_id, ":agent", ":player"), (ge, ":agent", 0), (agent_is_active, ":agent"), (agent_is_alive, ":agent"),
      (agent_slot_eq, ":agent", slot_agent_coop_is_player, 1), # v48: who leads one of his soldiers has fallen already
      (player_get_slot, ":times", ":player", slot_player_coop_btl_body), (lt, ":times", coop_body_max),
      (store_application_time, ":now"), (player_get_slot, ":last", ":player", slot_player_coop_btl_body_ms),
      (store_sub, ":spent", ":now", ":last"), (this_or_next|eq, ":last", 0), (ge, ":spent", 4000),
      (val_add, ":times", 1), (player_set_slot, ":player", slot_player_coop_btl_body, ":times"),
      (player_set_slot, ":player", slot_player_coop_btl_body_ms, ":now"),
      (try_begin), (agent_get_horse, ":horse", ":agent"), (ge, ":horse", 0), (agent_fade_out, ":horse"), (try_end),
      (call_script, "script_coop_ar_respawn_player", ":player"), # the next tick gives him a new one
      (assign, reg1, "$g_coop_btl_slot"), (assign, reg2, ":player"), (assign, reg3, ":times"),
      (str_store_string, s60, "@[COOP-BTL] KARAKTERSIZ OYUNCU: slot={reg1} oyuncu={reg2} deneme={reg3}, yeniden doguruluyor"),
      (server_add_message_to_log, s60),
    (try_end),
  ]),
]


# ---- The map. The engine runs its triggers only while the map is the window on top (mbMapWindow::frameMove), and map_free
# is true only in them: in a script that a message started it always fails. C, P and I were never seen to close until v42,
# so everything that waits for "no window" waited for ever: the talk with a companion, a menu that got lost, Enter for chat.
_map = [
  # Client, every frame of the map.
  ("coop_client_map_top", [
    # v53: three frames were not enough, a slow computer draws more of them before the window comes. While a window is open the
    # map stands still: it is closed when the map runs again after that.
    (store_application_time, ":now"),
    (try_begin),
      (gt, "$nr_window", 0),
      (val_add, "$g_coop_map_frames", 1),
      (store_sub, ":gap", ":now", "$g_coop_map_last_ms"),
      (try_begin),
        (neg|is_between, ":gap", 0, coop_window_gap_ms),
        (assign, "$g_coop_map_gap", 1), (assign, "$g_coop_map_frames", 1), (assign, "$g_coop_map_open_ms", ":now"),
      (try_end),
      (assign, ":wait", coop_window_none_ms),
      (try_begin), (eq, "$g_coop_map_gap", 1), (assign, ":wait", coop_window_back_ms), (try_end),
      (ge, "$g_coop_map_frames", 3),
      (store_sub, ":spent", ":now", "$g_coop_map_open_ms"), (neg|is_between, ":spent", 0, ":wait"),
      (assign, "$g_coop_map_frames", 0),
      (assign, ":closed", "$nr_window"),
      (call_script, "script_nr_personal_finish"),
      (assign, "$nr_window", 0),
      (try_begin), (eq, ":closed", window_party), (call_script, "script_coop_client_party_watch"), (try_end), # v51
      (try_begin), (eq, ":closed", window_inventory), (call_script, "script_coop_client_inv_watch"), (try_end),
    (try_end),
    (assign, "$g_coop_map_last_ms", ":now"),
    (store_sub, ":spent", ":now", "$g_coop_map_top_ms"),
    (try_begin),
      (neg|is_between, ":spent", 0, 250),
      (assign, "$g_coop_map_top_ms", ":now"),
      (try_begin), (neq, "$g_coop_music", -3), (call_script, "script_coop_client_music", -3, 0), (call_script, "script_coop_close_grounds"), (try_end), # v44: the music of the map again
      (call_script, "script_coop_client_talk_tick"),
      (call_script, "script_coop_client_party_late"), # v51
      (call_script, "script_coop_client_inv_late"), # v53
      (call_script, "script_coop_client_give_tick"), # v46
      (call_script, "script_coop_client_caravan_tick"), # v59
      (call_script, "script_coop_client_nm_poll"), # a menu that is open on the server and nowhere here comes back
      # This runs on the free map. Never start another trade, or leave a newly opened menu.
      (try_begin),
        (gt, "$g_coop_in_center", 0),
        (troop_slot_eq, "trp_player", coop_pending_leave_center, "$g_coop_in_center"),
        (eq, "$g_coop_nm_active", 0), (eq, "$g_coop_gar_wait", 0),
        (eq, "$nr_merchant", 0), (eq, "$nr_window", 0),
        (eq, "$g_coop_defer_scene_center", 0),
        (neg|is_presentation_active, "prsnt_coop_loading"),
        (neg|is_presentation_active, "prsnt_coop_dialog"),
        (neg|is_presentation_active, "prsnt_coop_center_menu"),
        (call_script, "script_nr_expire_market"),
        (eq, "$g_coop_board_active", 0),
        (call_script, "script_coop_client_send_center_leave"),
      (try_end),
      # COOP v54: fallback timeout for a tavern/hall scene deferred while waiting on trade/inventory ack
      (try_begin),
        (gt, "$g_coop_defer_scene_center", 0),
        (store_sub, ":dspent", ":now", "$g_coop_defer_scene_ms"),
        (neg|is_between, ":dspent", 0, 1500),
        (assign, ":dc", "$g_coop_defer_scene_center"),
        (assign, ":dk", "$g_coop_defer_scene_kind"),
        (assign, "$g_coop_defer_scene_center", 0),
        (call_script, "script_coop_client_req_scene", ":dc", ":dk"),
      (try_end),
      # COOP v54: every second, detach any AI party that the WSE2 client engine mis-attached to a player, villager, caravan, or hostile center
      (store_sub, ":gspent", ":now", "$g_coop_ghost_ms"),
      (try_begin),
        (neg|is_between, ":gspent", 0, 1000),
        (assign, "$g_coop_ghost_ms", ":now"),
        (store_add, ":pl_end", "p_coop_player_00", coop_max_players),
        (try_for_parties, ":gp"),
          (ge, ":gp", ":pl_end"),
          (party_is_active, ":gp"),
          (party_get_attached_to, ":gh", ":gp"),
          (ge, ":gh", 0),
          # v66: what the server has said counts. A lord whom it keeps inside a town (war came while he was there) was taken out here
          # again and again: he stood beside the town, and the engine refused every click on him.
          (assign, ":sure", 0),
          (try_begin),
            (gt, ":gh", 0), (neg|is_between, ":gh", "p_coop_player_00", ":pl_end"), (party_is_active, ":gh"),
            (store_add, ":told", ":gh", 2), (party_slot_eq, ":gp", slot_party_coop_told_host, ":told"),
            (party_get_slot, ":told_ms", ":gp", slot_party_coop_told_ms), (store_sub, ":age", ":now", ":told_ms"),
            (is_between, ":age", 0, coop_told_host_ms),
            (assign, ":sure", 1),
          (try_end),
          (eq, ":sure", 0),
          (assign, ":bad", 0),
          (try_begin),
            (this_or_next|eq, ":gh", 0),
            (this_or_next|is_between, ":gh", "p_coop_player_00", ":pl_end"),
            (neg|party_is_active, ":gh"),
            (assign, ":bad", 1),
          (else_try),
            (this_or_next|party_slot_eq, ":gh", slot_party_type, spt_village_farmer),
            (party_slot_eq, ":gh", slot_party_type, spt_kingdom_caravan),
            (party_get_battle_opponent, ":gf", ":gh"), (lt, ":gf", 0),
            (assign, ":bad", 1),
          (else_try),
            (party_slot_eq, ":gp", slot_party_type, spt_kingdom_hero_party),
            (is_between, ":gh", centers_begin, centers_end),
            (store_faction_of_party, ":pfac", ":gp"),
            (store_faction_of_party, ":hfac", ":gh"),
            (neq, ":pfac", ":hfac"),
            (store_relation, ":rel", ":pfac", ":hfac"),
            (lt, ":rel", 0),
            (assign, ":bad", 1),
          (else_try),
            (party_slot_eq, ":gp", slot_party_type, spt_kingdom_hero_party),
            (party_slot_eq, ":gh", slot_party_type, spt_kingdom_hero_party),
            (party_get_battle_opponent, ":gf1", ":gp"), (lt, ":gf1", 0),
            (party_get_battle_opponent, ":gf2", ":gh"), (lt, ":gf2", 0),
            (assign, ":bad", 1),
          (try_end),
          (eq, ":bad", 1),
          (party_detach, ":gp"),
        (try_end),
      (try_end),
    (try_end),
  ]),
]

coop_v43_scripts = _discard + _prof + _talk + _spoils + _fights + _body + _map
