# -*- coding: utf-8 -*-
# Co-op v60. More than sixteen players in one world: a character without land can wait in the savegame while somebody
# else has his place.
#
# A place is one row of the sixteen: trp_coop_player_NN, p_coop_player_NN, fac_coop_kingdom of that troop and one column in
# every town, lord and quest. What a character is and owns is written, number by number, into the slots of one troop of
# the archive (trp_coop_archive_NN), so the archive lies in the same savegame as the world. Both are always of the same hour.
#
# Python 2.7 (Module System) and Python 3.
from header_common import *
from header_operations import *
from header_parties import *
from header_items import *
from header_troops import *
from header_skills import *
from module_constants import *
from module_coop_constants import *

_log = lambda text: [(str_store_string, s60, text), (call_script, "script_coop_server_log")]
_END = (store_add, ":pl_end", "p_coop_player_00", coop_max_players)
_ARCHIVE = ("trp_coop_archive_00", "trp_coop_archive_end")


# The engine takes 29999 points of experience at once and drops the rest. Empties the variable.
def coop_add_xp(amount, troop):
  return [
    (try_for_range, ":unused_xp", 0, 600),
      (gt, amount, 0),
      (assign, ":xp_part", amount), (val_min, ":xp_part", 29999),
      (add_xp_to_troop, ":xp_part", troop),
      (val_sub, amount, ":xp_part"),
    (try_end)]


# Everybody one can talk to. Between them lie troops that are only rows of numbers (trp_temp_array_a and so on), the events of
# the world stand behind them (trp_log_array_...). Their slots are not to be touched.
_PEOPLE = ("trp_tutorial_maceman", "trp_zendar_chest", "trp_local_merchant", "trp_quick_battle_6_player")
_CENTER_COLUMNS = (slot_party_coop_personal_relation, slot_party_coop_volunteers_used, slot_center_coop_ent_begin, slot_center_coop_ent_const_begin)
# Rows of numbers between two kingdoms: (first slot, True = the row of the player's kingdom)
_KINGDOM_ROWS = tuple((row, mine) for row in (slot_faction_truce_days_with_factions_begin, slot_faction_provocation_days_with_factions_begin, slot_faction_war_damage_inflicted_on_factions_begin) for mine in (True, False))


# ---- the pen and the eye of the archive
def _put(*values):
  ops = []
  for value in values:
    ops += [(troop_set_slot, "$g_coop_ar_troop", "$g_coop_ar_at", value), (val_add, "$g_coop_ar_at", 1)]
  return ops


def _get(*names):
  ops = []
  for name in names:
    ops += [(troop_get_slot, name, "$g_coop_ar_troop", "$g_coop_ar_at"), (val_add, "$g_coop_ar_at", 1)]
  return ops


# Rows of numbers of any length, behind the last one stands -1. What belongs to a row is never -1 in its first number.
def _rows(first, body, end=":row_end"):
  return [(assign, end, coop_archive_most), (try_for_range, ":unused_" + end[1:], 0, end)] + _get(first) + [
    (try_begin), (eq, first, -1), (assign, end, 0), (else_try)] + body + [(try_end), (try_end)]


_SCENE_ROWS = [ # these slots of p_coop_player_NN belong to scene server NN, whoever has the place
  slot_battle_meta_active, slot_battle_meta_id, slot_battle_meta_start_ms, slot_battle_meta_reinf_0, slot_battle_meta_reinf_1,
  slot_battle_meta_num_p, slot_battle_meta_lead_0, slot_battle_meta_lead_1, slot_battle_meta_mode, slot_battle_meta_center,
  slot_battle_meta_skind, slot_battle_meta_wait_pl, slot_battle_meta_generation, slot_battle_meta_saved_bid, slot_battle_meta_peer_wager,
  slot_battle_meta_peer_kind, slot_battle_meta_peer_pending, slot_battle_meta_world_id]
_NOT_KEPT = [ # links to a connection, to a scene or to other players; the join begins them anew
  slot_party_coop_owner_uid, slot_party_coop_player, slot_party_coop_battle, slot_party_coop_battle_side, slot_party_coop_battle_id,
  slot_party_coop_interact_with, slot_party_coop_interact_ms, slot_party_coop_interact_cd, slot_party_coop_pvp_target, slot_party_coop_attacker,
  slot_party_coop_encounter_locked, slot_party_coop_encounter_ai_object, slot_party_coop_encounter_ai_x, slot_party_coop_encounter_ai_y,
  slot_party_coop_inside, slot_party_coop_follow, slot_party_coop_give_to, slot_party_coop_give_ticks, slot_party_coop_shown_with, slot_party_coop_aside,
  slot_party_coop_aside_bid, slot_party_coop_travel_sig, slot_party_coop_ride_told, slot_party_coop_left_ms]


def _numbers(name, values):
  return ("cf_coop_ar_" + name, [(store_script_param_1, ":s")] + [i for one in values for i in ((neq, ":s", one),)] +
          ([(neg|is_between, ":s", slot_battle_meta_parties_begin, slot_battle_meta_parties_begin + coop_battle_max_parties)] if name == "slot_party" else []))


_tools = [
  # Does this slot of the party go with the character? Fails for the others. INPUT: slot
  _numbers("slot_party", _SCENE_ROWS + _NOT_KEPT),
  # The same for the troop: his kingdom stays with the place.
  _numbers("slot_troop", [slot_troop_coop_own_kingdom_fac, slot_troop_coop_synced_xp]),

  # The engine counts what a book in the bag gives to a skill. INPUT: troop, skill. OUTPUT: reg0 = 0 or 1
  ("coop_ar_bonus", [
    (store_script_param, ":troop", 1), (store_script_param, ":skill", 2),
    (assign, ":book", -1),
    (try_begin), (eq, ":skill", "skl_wound_treatment"), (assign, ":book", "itm_book_wound_treatment_reference"),
    (else_try), (eq, ":skill", "skl_trainer"), (assign, ":book", "itm_book_training_reference"),
    (else_try), (eq, ":skill", "skl_surgery"), (assign, ":book", "itm_book_surgery_reference"), (try_end),
    (assign, ":more", 0),
    (try_begin), (ge, ":book", 0), (call_script, "script_get_troop_item_amount", ":troop", ":book"), (gt, reg0, 0), (assign, ":more", 1), (try_end),
    (assign, reg0, ":more"),
  ]),

  # All the experience of a stack, that of the men who wait for their promotion as well. INPUT: party, stack. OUTPUT: reg0
  ("coop_ar_stack_xp", [
    (store_script_param, ":party", 1), (store_script_param, ":stack", 2),
    (party_stack_get_troop_id, ":man", ":party", ":stack"),
    (call_script, "script_game_get_upgrade_xp", ":man"),
    (party_stack_get_num_upgradeable, ":total", ":party", ":stack"), (val_mul, ":total", reg0),
    (party_stack_get_experience, ":rest", ":party", ":stack"), (val_add, ":total", ":rest"),
    (assign, reg0, ":total"),
  ]),

  # Can the server take experience from a troop? Only the patched one can (golauncher/files.go). OUTPUT: reg0
  ("coop_ar_can", [
    (assign, ":can", 0),
    (add_xp_to_troop, 10, _ARCHIVE[1]),
    (troop_get_xp, ":xp", _ARCHIVE[1]),
    (add_xp_to_troop, coop_xp_wipe, _ARCHIVE[1]),
    (troop_get_xp, ":now", _ARCHIVE[1]),
    (try_begin), (gt, ":xp", 0), (eq, ":now", 0), (assign, ":can", 1), (try_end),
    (assign, reg0, ":can"),
  ]),

  # Does the host want it? OUTPUT: reg0
  ("coop_ar_allowed", [
    (assign, ":on", 1),
    (str_store_module_setting, s60, "@more_players", "@Coop"),
    (try_begin), (str_is_integer, s60), (str_to_num, ":wanted", s60), (eq, ":wanted", 2), (assign, ":on", 0), (try_end), # 1 = yes, 2 = no
    (assign, reg0, ":on"),
  ]),

  # Whose character waits where? INPUT: uid. OUTPUT: reg0 = archive troop or -1, reg1 = one that is free or -1, reg2 = how many wait
  ("coop_ar_find", [
    (store_script_param_1, ":uid"),
    (assign, ":his", -1), (assign, ":free", -1), (assign, ":all", 0),
    (try_for_range, ":ar", _ARCHIVE[0], _ARCHIVE[1]),
      (troop_get_slot, ":owner", ":ar", slot_troop_coop_ar_uid),
      (try_begin),
        (le, ":owner", 0),
        (try_begin), (eq, ":free", -1), (assign, ":free", ":ar"), (try_end),
      (else_try),
        (val_add, ":all", 1),
        (eq, ":owner", ":uid"), (assign, ":his", ":ar"),
      (try_end),
    (try_end),
    (assign, reg0, ":his"), (assign, reg1, ":free"), (assign, reg2, ":all"),
  ]),
]

_leave = [
  # Can this character wait in the archive? INPUT: party. OUTPUT: reg0 = coop_ar_* (0 = yes)
  ("coop_ar_check", [
    (store_script_param_1, ":party"),
    (store_sub, ":index", ":party", "p_coop_player_00"), (store_add, ":troop", "trp_coop_player_00", ":index"),
    (assign, ":why", coop_ar_ok),
    (try_begin),
      (this_or_next|party_slot_ge, ":party", slot_party_coop_player, 1), (eq, ":party", "$g_coop_host_party"), (assign, ":why", coop_ar_here),
    (else_try), # he may only have lost the connection
      (party_get_slot, ":left", ":party", slot_party_coop_left_ms), (gt, ":left", 0),
      (store_application_time, ":now"), (store_sub, ":since", ":now", ":left"), (is_between, ":since", 0, coop_archive_quiet_ms), (assign, ":why", coop_ar_just_left),
    (else_try),
      (this_or_next|neg|party_slot_eq, ":party", slot_party_coop_battle, 0), (this_or_next|neg|party_slot_eq, ":party", slot_party_coop_in_post_btl, 0),
      (this_or_next|party_slot_ge, ":party", slot_party_coop_captive, 1), (this_or_next|party_slot_ge, ":party", slot_party_coop_siege_center, 1),
      (this_or_next|party_slot_ge, ":party", slot_party_coop_raid_center, 1), (this_or_next|party_slot_ge, ":party", slot_party_coop_encounter_locked, 1),
      (this_or_next|party_slot_ge, ":party", slot_party_coop_wed_center, 1), (party_slot_ge, ":party", slot_party_coop_feast_at, 1),
      (assign, ":why", coop_ar_busy),
    (else_try),
      (party_get_battle_opponent, ":foe", ":party"), (party_get_attached_to, ":host", ":party"), (party_get_num_attached_parties, ":guests", ":party"),
      (this_or_next|ge, ":foe", 0), (this_or_next|ge, ":host", 0), (gt, ":guests", 0), (assign, ":why", coop_ar_busy),
    (else_try), # a house of his own
      (this_or_next|troop_slot_ge, ":troop", slot_troop_spouse, 1), (this_or_next|troop_slot_ge, ":troop", slot_troop_betrothed, 1), (party_slot_ge, ":party", slot_party_coop_wed_with, 1),
      (assign, ":why", coop_ar_family),
    (else_try),
      (troop_get_slot, ":own", ":troop", slot_troop_coop_own_kingdom_fac), (is_between, ":own", coop_kingdoms_begin, coop_kingdoms_end),
      (this_or_next|troop_slot_eq, ":troop", slot_troop_coop_kingdom, ":own"), (this_or_next|faction_slot_eq, ":own", slot_faction_state, sfs_active), (faction_slot_eq, ":own", slot_faction_coop_name_set, 1),
      (assign, ":why", coop_ar_king),
    (try_end),
    (try_begin),
      (eq, ":why", coop_ar_ok),
      (try_for_range, ":center", centers_begin, centers_end),
        (this_or_next|party_slot_eq, ":center", slot_town_lord, ":troop"), (party_slot_eq, ":center", slot_center_coop_claim, ":troop"),
        (assign, ":why", coop_ar_land),
      (try_end),
      (try_for_range, ":fac", kingdoms_begin, kingdoms_end),
        (faction_slot_eq, ":fac", slot_faction_state, sfs_active),
        (this_or_next|faction_slot_eq, ":fac", slot_faction_leader, ":troop"), (faction_slot_eq, ":fac", slot_faction_marshall, ":troop"),
        (assign, ":why", coop_ar_office),
      (try_end),
      (try_begin), (party_slot_ge, ":party", coop_menu_glob_slot("$supported_pretender"), 1), (assign, ":why", coop_ar_office), (try_end), # his war for a throne
      (party_get_num_prisoner_stacks, ":stacks", ":party"),
      (try_for_range, ":i", 0, ":stacks"),
        (party_prisoner_stack_get_troop_id, ":man", ":party", ":i"), (troop_is_hero, ":man"), (assign, ":why", coop_ar_captor),
      (try_end),
      (party_get_slot, ":uid", ":party", slot_party_coop_owner_uid),
      (party_get_num_companion_stacks, ":stacks", ":party"),
      (try_for_range, ":i", 0, ":stacks"), # a lady he brings home, somebody else's friend
        (party_stack_get_troop_id, ":man", ":party", ":i"), (neq, ":man", ":troop"), (troop_is_hero, ":man"),
        (neg|troop_slot_eq, ":man", slot_troop_coop_owner_uid, ":uid"), (assign, ":why", coop_ar_guest),
      (try_end),
      (try_for_range, ":scene", 0, coop_battle_max_slots), # a result that is still on its way
        (store_add, ":meta", "p_coop_player_00", ":scene"),
        (this_or_next|party_slot_eq, ":meta", slot_battle_meta_active, 1), (party_slot_ge, ":meta", slot_battle_meta_peer_pending, 1),
        (party_get_slot, ":count", ":meta", slot_battle_meta_num_p), (val_clamp, ":count", 0, coop_battle_max_parties + 1),
        (try_for_range, ":row", 0, ":count"),
          (store_add, ":field", slot_battle_meta_parties_begin, ":row"), (party_slot_eq, ":meta", ":field", ":party"), (assign, ":why", coop_ar_busy),
        (try_end),
      (try_end),
    (try_end),
    (assign, reg0, ":why"),
  ]),

  # A quest of his that the engine runs becomes one of those that only he knows, as if somebody else had taken it first. INPUT: troop
  ("coop_ar_quests", [
    (store_script_param_1, ":troop"),
    (store_sub, ":base", ":troop", "trp_coop_player_00"), (val_mul, ":base", coop_quest_rec_size), (val_add, ":base", slot_quest_coop_rec_begin),
    (try_for_range, ":q", all_quests_begin, all_quests_end),
      (try_begin),
        (check_quest_active, ":q"), (quest_slot_eq, ":q", slot_quest_coop_owner, ":troop"),
        (assign, ":state", coop_quest_active),
        (try_begin), (check_quest_succeeded, ":q"), (assign, ":state", coop_quest_succeeded),
        (else_try), (check_quest_failed, ":q"), (assign, ":state", coop_quest_failed),
        (else_try), (check_quest_concluded, ":q"), (assign, ":state", coop_quest_concluded), (try_end),
        (try_for_range, ":i", 1, slot_quest_coop_rec_state),
          (quest_get_slot, ":value", ":q", ":i"), (store_add, ":s", ":base", ":i"), (quest_set_slot, ":q", ":s", ":value"),
        (try_end),
        (store_add, ":s", ":base", slot_quest_coop_rec_state), (quest_set_slot, ":q", ":s", ":state"),
        (cancel_quest, ":q"),
        (quest_set_slot, ":q", slot_quest_coop_owner, 0),
      (try_end),
      (try_begin), (quest_slot_eq, ":q", slot_quest_coop_last_owner, ":troop"), (quest_set_slot, ":q", slot_quest_coop_last_owner, 0), (try_end),
    (try_end),
  ]),

  # Writes everything down. The place itself stays as it is. INPUT: party, archive troop. OUTPUT: reg0 = numbers
  ("coop_ar_write", [
    (store_script_param, ":party", 1), (store_script_param, "$g_coop_ar_troop", 2),
    (store_sub, ":index", ":party", "p_coop_player_00"), (store_add, ":troop", "trp_coop_player_00", ":index"),
    (assign, "$g_coop_ar_at", slot_troop_coop_ar_begin),
    (call_script, "script_coop_ar_quests", ":troop"),
    (set_fixed_point_multiplier, 100),
    # his names and his face
    (str_store_troop_name, s52, ":troop"), (troop_set_name, "$g_coop_ar_troop", s52),
    (str_store_troop_name_plural, s52, ":troop"), (troop_set_plural_name, "$g_coop_ar_troop", s52),
    (str_store_troop_face_keys, s52, ":troop"), (troop_set_face_keys, "$g_coop_ar_troop", s52),
    (str_store_troop_face_keys, s52, ":troop", 1), (troop_set_face_keys, "$g_coop_ar_troop", s52, 1),
    # himself
    (troop_get_type, ":type", ":troop"), (troop_get_xp, ":xp", ":troop"), (store_troop_faction, ":fac", ":troop"),
    (store_troop_gold, ":gold", ":troop"), (store_troop_health, ":health", ":troop"),
    (troop_get_attribute_points, ":ap", ":troop"), (troop_get_skill_points, ":sp", ":troop"), (troop_get_proficiency_points, ":wp", ":troop"),
  ] + _put(":index", ":type", ":xp", ":fac", ":gold", ":health", ":ap", ":sp", ":wp") + [
    (try_for_range, ":i", 0, 4), (store_attribute_level, ":value", ":troop", ":i")] + _put(":value") + [(try_end),
    (try_for_range, ":i", 0, coop_skill_count),
      (store_skill_level, ":value", ":i", ":troop"), (call_script, "script_coop_ar_bonus", ":troop", ":i"), (val_sub, ":value", reg0),
  ] + _put(":value") + [(try_end),
    (try_for_range, ":i", 0, 7), (store_proficiency_level, ":value", ":troop", ":i")] + _put(":value") + [(try_end),
    (troop_get_inventory_capacity, ":cap", ":troop"),
    (try_for_range, ":i", 0, ":cap"),
      (troop_get_inventory_slot, ":item", ":troop", ":i"), (ge, ":item", 0),
      (troop_get_inventory_slot_modifier, ":mod", ":troop", ":i"), (troop_inventory_slot_get_item_amount, ":amount", ":troop", ":i"),
  ] + _put(":i", ":item", ":mod", ":amount") + [(try_end)] + _put(-1) + [
    (try_for_range, ":s", 0, coop_archive_slots),
      (troop_get_slot, ":value", ":troop", ":s"), (neq, ":value", 0), (call_script, "script_cf_coop_ar_slot_troop", ":s"),
  ] + _put(":s", ":value") + [(try_end)] + _put(-1) + [
    # his party
    (party_get_position, pos60, ":party"), (position_get_x, ":x", pos60), (position_get_y, ":y", pos60),
    (party_get_morale, ":morale", ":party"), (party_get_banner_icon, ":banner", ":party"),
  ] + _put(":x", ":y", ":morale", ":banner") + [
    (party_get_num_companion_stacks, ":stacks", ":party"),
    (try_for_range, ":i", 0, ":stacks"),
      (party_stack_get_troop_id, ":man", ":party", ":i"), (party_stack_get_size, ":size", ":party", ":i"), (party_stack_get_num_wounded, ":hurt", ":party", ":i"),
      (assign, ":xp", 0),
      (try_begin), (neg|troop_is_hero, ":man"), (call_script, "script_coop_ar_stack_xp", ":party", ":i"), (assign, ":xp", reg0), (try_end),
      (try_begin), (eq, ":man", ":troop"), (assign, ":man", 0), (try_end),
  ] + _put(":man", ":size", ":hurt", ":xp") + [(try_end)] + _put(-1) + [
    (party_get_num_prisoner_stacks, ":stacks", ":party"),
    (try_for_range, ":i", 0, ":stacks"),
      (party_prisoner_stack_get_troop_id, ":man", ":party", ":i"), (party_prisoner_stack_get_size, ":size", ":party", ":i"),
  ] + _put(":man", ":size") + [(try_end)] + _put(-1) + [
    (try_for_range, ":s", 0, coop_archive_slots),
      (party_get_slot, ":value", ":party", ":s"), (neq, ":value", 0), (call_script, "script_cf_coop_ar_slot_party", ":s"),
  ] + _put(":s", ":value") + [(try_end)] + _put(-1) + [
    # his column in the towns, castles and villages
    (try_for_range, ":center", centers_begin, centers_end),
  ] + [i for column in _CENTER_COLUMNS for i in [
      (store_add, ":s", column, ":index"), (party_get_slot, ":value", ":center", ":s"),
      (try_begin), (neq, ":value", 0)] + _put(":center", column, ":value") + [(try_end)]] + [
    (try_end)] + _put(-1) + [
    # his enterprises and what lies in their warehouses
    (store_add, ":other", ":index", 1), (val_mod, ":other", coop_max_players),
    (try_for_range, ":town", towns_begin, towns_end),
      (store_add, ":s", slot_center_coop_ent_begin, ":index"), (party_slot_ge, ":town", ":s", 1),
      (call_script, "script_coop_works_load", ":town", ":other"), (assign, ":master", reg0), (gt, ":master", 0), # his goods go back into the slots
      (store_add, ":s", slot_troop_coop_works_order, ":index"), (troop_get_slot, ":value", ":master", ":s"),
  ] + _put(":town", ":value") + [
      (store_mul, ":first", ":index", coop_works_step), (val_add, ":first", slot_troop_coop_works_begin),
      (try_for_range, ":i", 0, coop_works_step),
        (store_add, ":s", ":first", ":i"), (troop_get_slot, ":value", ":master", ":s"), (neq, ":value", 0),
  ] + _put(":i", ":value") + [
      (try_end)] + _put(-1) + [
    (try_end)] + _put(-1) + [
    # what the lords, ladies and companions think of him
    (try_for_range, ":man", _PEOPLE[0], _PEOPLE[3]), (this_or_next|lt, ":man", _PEOPLE[1]), (ge, ":man", _PEOPLE[2]),
      (store_add, ":s", slot_troop_coop_personal_begin, ":index"),
      (try_for_range, ":i", 0, coop_personal_fields),
        (troop_get_slot, ":value", ":man", ":s"),
        (try_begin), (neq, ":value", 0)] + _put(":man", ":i", ":value") + [(try_end),
        (val_add, ":s", coop_max_players),
      (try_end),
    (try_end)] + _put(-1) + [
    # his quests
    (store_mul, ":rec", ":index", coop_quest_rec_size), (val_add, ":rec", slot_quest_coop_rec_begin),
    (store_mul, ":text", ":index", coop_quest_text_size), (val_add, ":text", slot_quest_coop_text_begin),
    (try_for_range, ":q", all_quests_begin, all_quests_end),
      (try_for_range, ":i", 0, coop_quest_rec_size),
        (store_add, ":s", ":rec", ":i"), (quest_get_slot, ":value", ":q", ":s"), (neq, ":value", 0),
  ] + _put(":q", ":i", ":value") + [
      (try_end),
      (store_add, ":s", ":rec", slot_quest_coop_rec_state), (quest_slot_ge, ":q", ":s", 1), # the words of a quest that is over are not needed
      (try_for_range, ":i", 0, coop_quest_text_size),
        (store_add, ":s", ":text", ":i"), (quest_get_slot, ":value", ":q", ":s"), (neq, ":value", 0), (store_add, ":k", ":i", coop_quest_rec_size),
  ] + _put(":q", ":k", ":value") + [
      (try_end),
    (try_end)] + _put(-1) + [
    # who is at war with him
    (troop_get_slot, ":own", ":troop", slot_troop_coop_own_kingdom_fac),
    (try_begin),
      (is_between, ":own", coop_kingdoms_begin, coop_kingdoms_end),
      (store_sub, ":me", ":own", kingdoms_begin),
      (try_for_range, ":fac", kingdoms_begin, kingdoms_end),
        (neq, ":fac", ":own"),
        (store_relation, ":rel", ":own", ":fac"), (store_sub, ":it", ":fac", kingdoms_begin),
        (assign, ":any", ":rel"),
  ] + [i for k, (row, mine) in enumerate(_KINGDOM_ROWS) for i in [
        (store_add, ":s", row, ":it" if mine else ":me"), (faction_get_slot, ":v%d" % k, ":own" if mine else ":fac", ":s"),
        (try_begin), (neq, ":v%d" % k, 0), (assign, ":any", 1), (try_end)]] + [
        (neq, ":any", 0),
  ] + _put(":fac", ":rel", *[":v%d" % k for k in range(len(_KINGDOM_ROWS))]) + [
      (try_end),
    (try_end)] + _put(-1, coop_archive_end) + [
    (party_get_slot, ":uid", ":party", slot_party_coop_owner_uid),
    (store_current_hours, ":hours"), (store_character_level, ":level", ":troop"), (party_get_num_companions, ":men", ":party"),
    (store_sub, ":count", "$g_coop_ar_at", slot_troop_coop_ar_begin),
    (troop_set_slot, "$g_coop_ar_troop", slot_troop_coop_ar_format, coop_archive_format), (troop_set_slot, "$g_coop_ar_troop", slot_troop_coop_ar_count, ":count"),
    (troop_set_slot, "$g_coop_ar_troop", slot_troop_coop_ar_hours, ":hours"), (troop_set_slot, "$g_coop_ar_troop", slot_troop_coop_ar_level, ":level"),
    (troop_set_slot, "$g_coop_ar_troop", slot_troop_coop_ar_men, ":men"),
    (troop_set_slot, "$g_coop_ar_troop", slot_troop_coop_ar_uid, ":uid"), # last: from now on it counts
    (assign, reg0, ":count"),
  ]),
]

_empty = [
  # Native: four points in every attribute, no skill, and some points that the player gives himself. INPUT: troop
  ("coop_troop_begins", [
    (store_script_param_1, ":troop"),
    (try_for_range, ":i", 0, 4), (troop_set_attribute, ":troop", ":i", coop_begin_attribute), (try_end),
    (try_for_range, ":i", 0, coop_skill_count), (troop_set_skill, ":troop", ":i", 0), (try_end),
    (try_for_range, ":i", 0, 7),
      (assign, ":value", coop_begin_weapon), (try_begin), (eq, ":i", wpt_firearm), (assign, ":value", 0), (try_end),
      (troop_set_proficiency, ":troop", ":i", ":value"),
    (try_end),
    (troop_set_attribute_points, ":troop", coop_begin_points[0]), (troop_set_skill_points, ":troop", coop_begin_points[1]), (troop_set_proficiency_points, ":troop", coop_begin_points[2]),
  ]),

  # A place as nobody has ever had it: no goods, no men, no past, no opinions of others. INPUT: party
  ("coop_place_fresh", [
    (store_script_param_1, ":party"),
    (store_sub, ":index", ":party", "p_coop_player_00"), (store_add, ":troop", "trp_coop_player_00", ":index"),
    (add_xp_to_troop, coop_xp_wipe, ":troop"),
    (call_script, "script_coop_troop_begins", ":troop"),
    (store_troop_gold, ":gold", ":troop"), (troop_remove_gold, ":troop", ":gold"),
    (troop_get_inventory_capacity, ":cap", ":troop"),
    (try_for_range, ":i", 0, ":cap"), (troop_set_inventory_slot, ":troop", ":i", -1), (try_end),
    (troop_clear_inventory, ":troop"),
    (troop_set_type, ":troop", tf_male), (troop_set_faction, ":troop", "fac_player_faction"), (troop_set_health, ":troop", 100),
    (str_store_string, s52, "@Player"), (troop_set_name, ":troop", s52), (troop_set_plural_name, ":troop", s52), (party_set_name, ":party", s52),
    (try_for_range, ":s", 0, coop_archive_slots),
      (neg|troop_slot_eq, ":troop", ":s", 0), (call_script, "script_cf_coop_ar_slot_troop", ":s"), (troop_set_slot, ":troop", ":s", 0),
    (try_end),
    (troop_set_slot, ":troop", slot_troop_coop_synced_xp, 0),
    (try_for_range, ":s", 0, coop_archive_slots),
      (neg|party_slot_eq, ":party", ":s", 0), (call_script, "script_cf_coop_ar_slot_party", ":s"), (party_set_slot, ":party", ":s", 0),
    (try_end),
  ] + [(party_set_slot, ":party", slot, 0) for slot in _NOT_KEPT] + [
    # every place has a banner of its own to begin with (coop_server_init_diplomacy)
    (store_mul, ":banner", ":index", 5), (val_add, ":banner", banner_scene_props_begin),
    (troop_set_slot, ":troop", slot_troop_banner_scene_prop, ":banner"), (party_set_slot, ":party", slot_party_coop_banner_prop, ":banner"),
    # the party
    (party_clear, ":party"), (party_add_leader, ":party", ":troop"), (party_set_morale, ":party", 70), (party_set_faction, ":party", "fac_neutral"),
    (party_set_ai_behavior, ":party", ai_bhvr_hold), (disable_party, ":party"),
    # his columns
    (try_for_range, ":center", centers_begin, centers_end),
  ] + [(party_set_slot, ":center", ":c%d" % k, 0) if set_it else (store_add, ":c%d" % k, column, ":index") for k, column in enumerate(_CENTER_COLUMNS) for set_it in (0, 1)] + [
    (try_end),
    (store_add, ":other", ":index", 1), (val_mod, ":other", coop_max_players), (store_add, ":mine", ":index", 1),
    (try_for_range, ":town", towns_begin, towns_end),
      (store_sub, ":master", ":town", towns_begin), (val_add, ":master", "trp_town_1_master_craftsman"),
      (try_begin), (troop_slot_eq, ":master", slot_troop_coop_works_holder, ":mine"), (call_script, "script_coop_works_load", ":town", ":other"), (try_end),
      (store_add, ":s", slot_troop_coop_works_order, ":index"), (troop_set_slot, ":master", ":s", 0),
      (store_mul, ":s", ":index", coop_works_step), (val_add, ":s", slot_troop_coop_works_begin),
      (try_for_range, ":unused", 0, coop_works_step), (try_begin), (neg|troop_slot_eq, ":master", ":s", 0), (troop_set_slot, ":master", ":s", 0), (try_end), (val_add, ":s", 1), (try_end),
    (try_end),
    (try_for_range, ":man", _PEOPLE[0], _PEOPLE[3]), (this_or_next|lt, ":man", _PEOPLE[1]), (ge, ":man", _PEOPLE[2]),
      (store_add, ":s", slot_troop_coop_personal_begin, ":index"),
      (try_for_range, ":unused", 0, coop_personal_fields), (try_begin), (neg|troop_slot_eq, ":man", ":s", 0), (troop_set_slot, ":man", ":s", 0), (try_end), (val_add, ":s", coop_max_players), (try_end),
    (try_end),
    (store_mul, ":rec", ":index", coop_quest_rec_size), (val_add, ":rec", slot_quest_coop_rec_begin), (store_add, ":rec_end", ":rec", coop_quest_rec_size),
    (store_mul, ":text", ":index", coop_quest_text_size), (val_add, ":text", slot_quest_coop_text_begin), (store_add, ":text_end", ":text", coop_quest_text_size),
    (try_for_range, ":q", all_quests_begin, all_quests_end),
      (try_for_range, ":s", ":rec", ":rec_end"), (neg|quest_slot_eq, ":q", ":s", 0), (quest_set_slot, ":q", ":s", 0), (try_end),
      (try_for_range, ":s", ":text", ":text_end"), (neg|quest_slot_eq, ":q", ":s", 0), (quest_set_slot, ":q", ":s", 0), (try_end),
    (try_end),
    # nobody is at war with him
    (troop_get_slot, ":own", ":troop", slot_troop_coop_own_kingdom_fac),
    (try_begin),
      (is_between, ":own", coop_kingdoms_begin, coop_kingdoms_end),
      (store_sub, ":me", ":own", kingdoms_begin),
      (try_for_range, ":fac", kingdoms_begin, kingdoms_end),
        (neq, ":fac", ":own"), (set_relation, ":own", ":fac", 0), (store_sub, ":it", ":fac", kingdoms_begin),
  ] + [i for row, mine in _KINGDOM_ROWS for i in ((store_add, ":s", row, ":it" if mine else ":me"), (faction_set_slot, ":own" if mine else ":fac", ":s", 0))] + [
      (try_end),
    (try_end),
    # who rode behind him
    (store_add, ":mark", ":party", 1),
    _END,
    (try_for_range, ":pp", "p_coop_player_00", ":pl_end"), (party_slot_eq, ":pp", slot_party_coop_follow, ":mark"), (party_set_slot, ":pp", slot_party_coop_follow, 0), (try_end),
  ]),
]

_back = [
  # The character of the archive takes a place that is fresh. INPUT: archive troop, party. OUTPUT: reg0 = 1 everything is there
  ("coop_ar_read", [
    (store_script_param, "$g_coop_ar_troop", 1), (store_script_param, ":party", 2),
    (store_sub, ":index", ":party", "p_coop_player_00"), (store_add, ":troop", "trp_coop_player_00", ":index"),
    (assign, "$g_coop_ar_at", slot_troop_coop_ar_begin),
    (set_fixed_point_multiplier, 100), (set_show_messages, 0),
    (str_store_troop_name_plural, s52, "$g_coop_ar_troop"), (troop_set_plural_name, ":troop", s52),
    (str_store_troop_name, s52, "$g_coop_ar_troop"), (troop_set_name, ":troop", s52), (party_set_name, ":party", s52),
    (str_store_troop_face_keys, s52, "$g_coop_ar_troop"), (troop_set_face_keys, ":troop", s52),
    (str_store_troop_face_keys, s52, "$g_coop_ar_troop", 1), (troop_set_face_keys, ":troop", s52, 1),
  ] + _get(":was", ":type", ":xp", ":fac", ":gold", ":health", ":ap", ":sp", ":wp") + [
    (store_add, ":old_party", "p_coop_player_00", ":was"), (store_add, ":old_troop", "trp_coop_player_00", ":was"),
    (troop_set_type, ":troop", ":type"), (troop_set_faction, ":troop", ":fac"), (troop_add_gold, ":troop", ":gold")] + coop_add_xp(":xp", ":troop") + [
    (try_for_range, ":i", 0, 4)] + _get(":value") + [(troop_set_attribute, ":troop", ":i", ":value"), (try_end),
    (try_for_range, ":i", 0, coop_skill_count)] + _get(":value") + [(troop_set_skill, ":troop", ":i", ":value"), (try_end),
    (try_for_range, ":i", 0, 7)] + _get(":value") + [(troop_set_proficiency, ":troop", ":i", ":value"), (try_end),
    (troop_set_attribute_points, ":troop", ":ap"), (troop_set_skill_points, ":troop", ":sp"), (troop_set_proficiency_points, ":troop", ":wp"),
  ] + _rows(":i", _get(":item", ":mod", ":amount") + [
      (troop_set_inventory_slot, ":troop", ":i", ":item"), (troop_set_inventory_slot_modifier, ":troop", ":i", ":mod"),
      (troop_inventory_slot_get_item_max_amount, ":most", ":troop", ":i"), (gt, ":most", 0), # an amount of 0 takes a sword away
      (gt, ":amount", 0), (troop_inventory_slot_set_item_amount, ":troop", ":i", ":amount")]) + [
    (assign, ":more", 4), # the engine rounds down each time it is asked
    (try_for_range, ":i", 0, ":more"),
      (store_add, ":value", ":health", ":i"), (val_min, ":value", 100), (troop_set_health, ":troop", ":value"),
      (store_troop_health, ":value", ":troop"), (ge, ":value", ":health"), (assign, ":more", 0),
    (try_end),
  ] + _rows(":s", _get(":value") + [
      (try_begin), (eq, ":s", slot_troop_leaded_party), (eq, ":value", ":old_party"), (assign, ":value", ":party"), (try_end),
      (troop_set_slot, ":troop", ":s", ":value")]) + _get(":x", ":y", ":morale", ":banner") + [
    (init_position, pos60), (position_set_x, pos60, ":x"), (position_set_y, pos60, ":y"), (party_set_position, ":party", pos60),
    (try_begin), (gt, ":banner", 0), (party_set_banner_icon, ":party", ":banner"), (try_end),
    (party_clear, ":party"),
  ] + _rows(":man", _get(":size", ":hurt", ":more") + [
      (try_begin), (eq, ":man", 0), (assign, ":man", ":troop"), (try_end),
      (party_force_add_members, ":party", ":man", ":size"),
      (neg|troop_is_hero, ":man"),
      (try_begin), (gt, ":hurt", 0), (party_wound_members, ":party", ":man", ":hurt"), (try_end),
      (gt, ":more", 0),
      (party_get_num_companion_stacks, ":stacks", ":party"),
      (try_for_range, ":i", 0, ":stacks"),
        (party_stack_get_troop_id, ":here", ":party", ":i"), (eq, ":here", ":man"), (party_add_xp_to_stack, ":party", ":i", ":more"),
      (try_end)]) + _rows(":man", _get(":size") + [(party_force_add_prisoners, ":party", ":man", ":size")]) + [
    (party_set_morale, ":party", ":morale"),
  ] + _rows(":s", _get(":value") + [(party_set_slot, ":party", ":s", ":value")]) + _rows(":center", _get(":column", ":value") + [
      (store_add, ":s", ":column", ":index"), (party_set_slot, ":center", ":s", ":value")]) + [
    (store_add, ":other", ":index", 1), (val_mod, ":other", coop_max_players), (store_add, ":mine", ":index", 1),
  ] + _rows(":town", _get(":order") + [
      (store_sub, ":master", ":town", towns_begin), (val_add, ":master", "trp_town_1_master_craftsman"),
      (try_begin), (troop_slot_eq, ":master", slot_troop_coop_works_holder, ":mine"), (call_script, "script_coop_works_load", ":town", ":other"), (try_end),
      (store_add, ":s", slot_troop_coop_works_order, ":index"), (troop_set_slot, ":master", ":s", ":order"),
      (store_mul, ":first", ":index", coop_works_step), (val_add, ":first", slot_troop_coop_works_begin)] + _rows(":i", _get(":value") + [
        (store_add, ":s", ":first", ":i"), (troop_set_slot, ":master", ":s", ":value")], ":goods_end")) + _rows(":man", _get(":i", ":value") + [
      (store_mul, ":s", ":i", coop_max_players), (val_add, ":s", ":index"), (val_add, ":s", slot_troop_coop_personal_begin), (troop_set_slot, ":man", ":s", ":value")]) + [
    (store_mul, ":rec", ":index", coop_quest_rec_size), (val_add, ":rec", slot_quest_coop_rec_begin),
    (store_mul, ":text", ":index", coop_quest_text_size), (val_add, ":text", slot_quest_coop_text_begin), (val_sub, ":text", coop_quest_rec_size),
  ] + _rows(":q", _get(":i", ":value") + [
      (try_begin), (lt, ":i", coop_quest_rec_size), (store_add, ":s", ":rec", ":i"), (else_try), (store_add, ":s", ":text", ":i"), (try_end),
      (quest_set_slot, ":q", ":s", ":value")]) + [
    (call_script, "script_coop_alloc_player_kingdom", ":troop"), (assign, ":own", reg0),
    (store_sub, ":me", ":own", kingdoms_begin),
  ] + _rows(":fac", _get(":rel", *[":v%d" % k for k in range(len(_KINGDOM_ROWS))]) + [
      (is_between, ":own", coop_kingdoms_begin, coop_kingdoms_end), (neq, ":fac", ":own"), (faction_slot_eq, ":fac", slot_faction_state, sfs_active), # it may be gone by now
      (set_relation, ":own", ":fac", ":rel"), (store_sub, ":it", ":fac", kingdoms_begin)] + [
      i for k, (row, mine) in enumerate(_KINGDOM_ROWS) for i in ((store_add, ":s", row, ":it" if mine else ":me"), (faction_set_slot, ":own" if mine else ":fac", ":s", ":v%d" % k))]) + _get(":last") + [
    (set_show_messages, 1),
    (assign, ":all", 0),
    (try_begin),
      (eq, ":last", coop_archive_end), (store_sub, ":count", "$g_coop_ar_at", slot_troop_coop_ar_begin), (troop_slot_eq, "$g_coop_ar_troop", slot_troop_coop_ar_count, ":count"),
      (assign, ":all", 1),
    (try_end),
    # the kingdom he served may have fallen while he was away
    (party_get_slot, ":lord", ":party", slot_party_coop_vassal_fac),
    (try_begin),
      (is_between, ":lord", kingdoms_begin, kingdoms_end), (neg|faction_slot_eq, ":lord", slot_faction_state, sfs_active),
      (party_set_slot, ":party", slot_party_coop_vassal_fac, 0), (troop_set_slot, ":troop", slot_troop_coop_kingdom, 0), (troop_set_slot, ":troop", slot_troop_coop_has_homage, 0),
      (troop_set_faction, ":troop", "fac_player_faction"),
    (try_end),
    (party_get_slot, ":lord", ":party", slot_party_coop_merc_faction),
    (try_begin),
      (is_between, ":lord", kingdoms_begin, kingdoms_end), (neg|faction_slot_eq, ":lord", slot_faction_state, sfs_active),
      (party_set_slot, ":party", slot_party_coop_merc_faction, 0), (party_set_slot, ":party", slot_party_coop_merc_days, 0),
    (try_end),
    (troop_get_slot, ":uid", "$g_coop_ar_troop", slot_troop_coop_ar_uid), (party_set_slot, ":party", slot_party_coop_owner_uid, ":uid"),
    (assign, reg0, ":all"),
  ]),

  # The paper is needed for the next one. INPUT: archive troop
  ("coop_ar_free", [
    (store_script_param_1, ":ar"),
    (troop_get_slot, ":count", ":ar", slot_troop_coop_ar_count), (store_add, ":end", ":count", slot_troop_coop_ar_begin),
    (try_for_range, ":s", slot_troop_coop_ar_uid, ":end"), (troop_set_slot, ":ar", ":s", 0), (try_end),
    (str_store_string, s52, "@Player"), (troop_set_name, ":ar", s52), (troop_set_plural_name, ":ar", s52),
  ]),
]

# Check the v1 record without touching a live party. Each list ends with -1
# in its first column, even when empty. Goods are nested inside enterprises.
def _archive_list(width, nested=False, inner=False):
  limit = ":goods_left" if inner else ":rows_left"
  ops = [
    (assign, limit, coop_archive_most),
    (try_for_range, ":goods_i" if inner else ":row_i", 0, limit),
      (try_begin),
        (this_or_next|lt, ":cursor", slot_troop_coop_ar_begin),
        (ge, ":cursor", ":last_slot"), (assign, limit, 0), (assign, ":cursor", -1),
      (else_try),
        (troop_slot_eq, ":ar", ":cursor", -1), (val_add, ":cursor", 1), (assign, limit, 0),
      (else_try),
        (val_add, ":cursor", width),
  ] + (_archive_list(2, inner=True) + [
        (try_begin),
          (this_or_next|neq, ":goods_left", 0), (le, ":cursor", 0),
          (assign, ":cursor", -1), (assign, limit, 0),
        (try_end),
  ] if nested else []) + [
      (try_end),
    (try_end),
  ]
  if not inner:
    ops += [(eq, limit, 0), (gt, ":cursor", 0)]
  return ops


def _archive_layout():
  fixed = 9 + 4 + coop_skill_count + 7
  return [
    (troop_slot_eq, ":ar", slot_troop_coop_ar_format, coop_archive_format),
    (troop_get_slot, ":size", ":ar", slot_troop_coop_ar_count),
    (is_between, ":size", fixed + 4 + 10 + 1, 1 << 24),
    (store_add, ":last_slot", ":size", slot_troop_coop_ar_begin - 1),
    (troop_slot_eq, ":ar", ":last_slot", coop_archive_end),
    (troop_get_slot, ":old_index", ":ar", slot_troop_coop_ar_begin),
    (is_between, ":old_index", 0, coop_max_players),
    (assign, ":cursor", slot_troop_coop_ar_begin + fixed),
  ] + _archive_list(4) + _archive_list(2) + [
    (val_add, ":cursor", 4), # map position, morale, banner
  ] + _archive_list(4) + _archive_list(2) + _archive_list(2) + _archive_list(3) + _archive_list(2, nested=True) + _archive_list(3) + _archive_list(3) + _archive_list(2 + len(_KINGDOM_ROWS)) + [
    (eq, ":cursor", ":last_slot"),
  ]


_doors = [
  # Somebody has to make room. INPUT: uid of the one who comes. OUTPUT: reg0 = a fresh place or -1
  ("coop_ar_make_room", [
    (store_script_param_1, ":uid"),
    (assign, ":place", -1), (assign, ":best", -1),
    _END,
    (try_begin),
      (call_script, "script_coop_ar_allowed"), (eq, reg0, 1),
      (call_script, "script_coop_ar_can"), (eq, reg0, 1),
      # somebody who never made a character
      (try_for_range, ":pp", "p_coop_player_00", ":pl_end"),
        (eq, ":place", -1), (party_slot_eq, ":pp", slot_party_coop_char_created, 0), (party_slot_eq, ":pp", slot_party_coop_player, 0), (neq, ":pp", "$g_coop_host_party"),
        (call_script, "script_coop_ar_check", ":pp"), (eq, reg0, coop_ar_ok), (assign, ":place", ":pp"),
      (try_end),
      (try_begin),
        (ge, ":place", 0), (call_script, "script_coop_place_fresh", ":place"),
      (else_try), # else the one who has been away for the longest time
        (call_script, "script_coop_ar_find", ":uid"), (assign, ":ar", reg1), (gt, ":ar", 0),
        (this_or_next|gt, reg0, 0), (lt, reg2, coop_archive_count), # the last sheet is there for one who comes back
        (assign, ":first", 0), (assign, ":low", 0),
        (try_for_range, ":pp", "p_coop_player_00", ":pl_end"),
          (call_script, "script_coop_ar_check", ":pp"), (eq, reg0, coop_ar_ok),
          (party_get_slot, ":when", ":pp", slot_party_coop_left_no),
          (store_sub, ":troop", ":pp", "p_coop_player_00"), (val_add, ":troop", "trp_coop_player_00"), (store_character_level, ":level", ":troop"),
          (assign, ":better", 0),
          (try_begin), (eq, ":best", -1), (assign, ":better", 1),
          (else_try), (lt, ":when", ":first"), (assign, ":better", 1),
          (else_try), (eq, ":when", ":first"), (lt, ":level", ":low"), (assign, ":better", 1), (try_end),
          (eq, ":better", 1), (assign, ":best", ":pp"), (assign, ":first", ":when"), (assign, ":low", ":level"),
        (try_end),
        (ge, ":best", 0),
        (troop_slot_eq, ":ar", slot_troop_coop_ar_uid, 0), # never over somebody else
        (call_script, "script_coop_ar_write", ":best", ":ar"), (assign, ":count", reg0),
        (party_get_slot, reg1, ":best", slot_party_coop_owner_uid), (troop_slot_eq, ":ar", slot_troop_coop_ar_uid, reg1),
        (store_sub, reg2, ":best", "p_coop_player_00"), (store_sub, reg3, ":ar", _ARCHIVE[0]), (assign, reg4, ":count"), (str_store_troop_name, s52, ":ar"),
  ] + _log("@[COOP] ARSIV: {s52} (uid={reg1}) yer {reg2} -> arsiv {reg3}, {reg4} sayi") + [
        (call_script, "script_coop_place_fresh", ":best"), (assign, ":place", ":best"), (assign, "$g_coop_ar_moved", 1),
      (try_end),
    (try_end),
    (assign, reg0, ":place"),
  ]),

  # No place has his number. INPUT: uid. OUTPUT: reg0 = his place or -1, reg1 = 1 he has never been here, reg2 = why not
  ("coop_ar_enter", [
    (store_script_param_1, ":uid"),
    (assign, ":place", -1), (assign, ":new", 1), (assign, ":reason", coop_kick_server_full),
    (call_script, "script_coop_ar_find", ":uid"), (assign, ":ar", reg0),
    (try_begin), (gt, ":ar", 0), (assign, ":new", 0), (assign, ":reason", coop_kick_waiting), (try_end),
    (assign, ":ready", 0),
    (try_begin),
      (le, ":ar", 0), (assign, ":ready", 1),
    (else_try),
    ] + _archive_layout() + [
      (call_script, "script_coop_ar_can"), (eq, reg0, 1), (assign, ":ready", 1),
    (else_try),
      (assign, reg1, ":uid"), (assign, reg2, ":ar"),
    ] + _log("@[COOP] ARSIV RED: uid={reg1} arsiv={reg2} kayit korunuyor") + [
    (try_end),
    (try_begin),
      (eq, ":ready", 1),
      _END,
      (try_for_range, ":pp", "p_coop_player_00", ":pl_end"),
        (eq, ":place", -1),
        (party_slot_eq, ":pp", slot_party_coop_owner_uid, 0), (party_slot_eq, ":pp", slot_party_coop_player, 0),
        (party_slot_eq, ":pp", slot_party_coop_char_created, 0), (party_slot_eq, ":pp", slot_party_coop_gold_given, 0),
        (assign, ":place", ":pp"),
      (try_end),
      (try_begin),
        (eq, ":place", -1), (call_script, "script_coop_ar_make_room", ":uid"), (assign, ":place", reg0),
      (else_try),
        (gt, ":ar", 0), (call_script, "script_coop_place_fresh", ":place"),
      (try_end),
      (try_begin),
        (ge, ":place", 0), (gt, ":ar", 0),
        (call_script, "script_coop_ar_read", ":ar", ":place"), (assign, reg5, reg0),
        (troop_get_slot, reg4, ":ar", slot_troop_coop_ar_count), (assign, reg1, ":uid"),
        (store_sub, reg2, ":place", "p_coop_player_00"), (store_sub, reg3, ":ar", _ARCHIVE[0]), (str_store_troop_name, s52, ":ar"),
    ] + _log("@[COOP] ARSIVDEN: {s52} (uid={reg1}) arsiv {reg3} -> yer {reg2}, {reg4} sayi, tamam={reg5}") + [
        (try_begin),
          (eq, reg5, 1), (party_slot_eq, ":place", slot_party_coop_owner_uid, ":uid"),
          (call_script, "script_coop_ar_free", ":ar"), (assign, "$g_coop_ar_moved", 1),
          (call_script, "script_coop_player_named", ":place"),
        (else_try),
          (call_script, "script_coop_place_fresh", ":place"), (assign, ":place", -1),
        (try_end),
      (try_end),
      (try_begin), (ge, ":place", 0), (party_set_slot, ":place", slot_party_coop_owner_uid, ":uid"), (try_end),
    (try_end),
    (assign, reg0, ":place"), (assign, reg1, ":new"), (assign, reg2, ":reason"),
  ]),

  # He goes: from now on he is the last one who has to make room. INPUT: party
  ("coop_ar_left", [
    (store_script_param_1, ":party"),
    (val_add, "$g_coop_left_no", 1), (party_set_slot, ":party", slot_party_coop_left_no, "$g_coop_left_no"),
    (store_application_time, ":now"), (val_max, ":now", 1), (party_set_slot, ":party", slot_party_coop_left_ms, ":now"),
  ]),

  # A new start of the server: nobody has just lost his connection.
  ("coop_ar_loaded", [
    _END,
    (assign, ":waiting", 0),
    (try_for_range, ":pp", "p_coop_player_00", ":pl_end"), (party_set_slot, ":pp", slot_party_coop_left_ms, 0), (try_end),
    (try_for_range, ":ar", _ARCHIVE[0], _ARCHIVE[1]), (troop_slot_ge, ":ar", slot_troop_coop_ar_uid, 1), (val_add, ":waiting", 1), (try_end),
    (try_begin), (gt, ":waiting", 0), (assign, reg1, ":waiting")] + _log("@[COOP] ARSIV: {reg1} karakter bekliyor") + [(try_end),
  ]),
]

coop_v60_strings = [
  ("coop_v60_waiting", "All sixteen places of this world are taken. Your character is safe and waits for you, try again later."),
]

coop_v60_scripts = _tools + _leave + _empty + _back + _doors
