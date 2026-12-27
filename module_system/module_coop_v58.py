# -*- coding: utf-8 -*-
# Co-op v58. A new character may begin as a king, as a lord or beside a friend.
#
# The player keeps his own name, face and skills. He takes the office: throne, fiefs, garrisons, army and purse. The lord of the
# game whose place it was leaves the world. A king of the game rules one of the kingdoms of Native, a player rules one of the
# sixteen kingdoms of the players: everything that belongs to the old kingdom moves to his own, with its name and its colour.
#
# Python 2.7 (Module System) and Python 3.
from header_common import *
from header_operations import *
from header_parties import *
from header_items import *
from header_skills import *
from header_troops import *
from header_factions import *
from header_presentations import *
from header_triggers import *
from ID_meshes import *
from module_constants import *
from module_coop_constants import *
from module_coop_v46 import own_words

_END = (store_add, ":pl_end", "p_coop_player_00", coop_max_players)
_MEN = (store_add, ":men_end", "trp_coop_player_00", coop_max_players)
_REALMS = "fac_coop_kingdom_1" # behind the kingdoms of the game come those of the players
_log = [(call_script, "script_coop_server_log")]


def _head():
  return [(multiplayer_message_init, coop_msg_reg), (multiplayer_message_put_int, coop_msg_reg, 0, coop_bits_wse2_pad)]


def _put(value, bits):
  return (multiplayer_message_put_int, coop_msg_reg, value, bits)


def _get(var, bits):
  return (multiplayer_cur_message_get_int, var, bits)


_check = [
  # May heroes take the place of somebody here? The host decides it for his world. OUTPUT: reg0
  ("coop_start_allowed", [
    (assign, ":on", 1),
    (str_store_module_setting, s60, "@start_roles", "@Coop"),
    (try_begin), (str_is_integer, s60), (str_to_num, ":wanted", s60), (eq, ":wanted", 2), (assign, ":on", 0), (try_end), # 1 = yes, 2 = no
    (assign, reg0, ":on"),
  ]),

  # What a lord holds. INPUT: troop. OUTPUT: reg0 = his best place or -1, reg1 = towns, reg2 = castles, reg3 = villages
  ("coop_start_land", [
    (store_script_param_1, ":lord"),
    (assign, ":best", -1), (assign, ":value", 0), (assign, ":towns", 0), (assign, ":castles", 0), (assign, ":villages", 0),
    (try_for_range, ":center", centers_begin, centers_end),
      (party_slot_eq, ":center", slot_town_lord, ":lord"),
      (try_begin), (is_between, ":center", towns_begin, towns_end), (val_add, ":towns", 1), (assign, ":worth", 30),
      (else_try), (is_between, ":center", castles_begin, castles_end), (val_add, ":castles", 1), (assign, ":worth", 20),
      (else_try), (val_add, ":villages", 1), (assign, ":worth", 10), (try_end),
      (try_begin), # rather one without an enemy before the walls
        (this_or_next|party_slot_eq, ":center", slot_village_state, svs_under_siege), (party_slot_eq, ":center", slot_village_state, svs_being_raided),
        (val_div, ":worth", 9),
      (try_end),
      (gt, ":worth", ":value"), (assign, ":value", ":worth"), (assign, ":best", ":center"),
    (try_end),
    (assign, reg0, ":best"), (assign, reg1, ":towns"), (assign, reg2, ":castles"), (assign, reg3, ":villages"),
  ]),

  # 208: he has no character here. INPUT: player, why he has to choose once more (coop_start_free = he begins)
  ("coop_start_need", [
    (store_script_param, ":player", 1), (store_script_param, ":why", 2),
    (assign, ":may", 0),
    (try_begin), (call_script, "script_coop_start_allowed"), (eq, reg0, 1), (val_add, ":may", coop_start_may_office), (try_end),
    (player_get_party_id, ":mine", ":player"), (assign, ":friends", 0),
    _END,
    (try_for_range, ":pp", "p_coop_player_00", ":pl_end"), (call_script, "script_coop_start_check", coop_start_friend, ":pp", ":mine"), (eq, reg0, coop_start_free), (assign, ":friends", 1), (try_end),
    (try_begin), (eq, ":friends", 1), (val_add, ":may", coop_start_may_friend), (try_end),
  ] + _head() + [_put(":may", 4), _put(":why", 4),
    (multiplayer_send_composite_message_to_player, ":player", coop_ev_s2c_need_char, coop_msg_reg),
  ]),

  # Is this place free? INPUT: kind, whom (friend: his party, king: the kingdom, lord: troop), party of the new one
  # OUTPUT: reg0 = coop_start_free or why not, reg1 = the lord, reg2 = his kingdom
  ("coop_start_check", [
    (store_script_param, ":kind", 1), (store_script_param, ":who", 2), (store_script_param, ":mine", 3),
    (assign, ":why", coop_start_gone), (assign, ":lord", -1), (assign, ":fac", -1),
    (try_begin),
      (eq, ":kind", coop_start_adventurer), (assign, ":why", coop_start_free),
    (else_try),
      (eq, ":kind", coop_start_friend),
      _END, (is_between, ":who", "p_coop_player_00", ":pl_end"), (neq, ":who", ":mine"),
      (party_is_active, ":who"), (party_slot_ge, ":who", slot_party_coop_player, 1), (party_slot_eq, ":who", slot_party_coop_char_created, 1),
      (assign, ":why", coop_start_free),
    (else_try),
      (this_or_next|eq, ":kind", coop_start_king), (eq, ":kind", coop_start_lord),
      (call_script, "script_coop_start_allowed"),
      (try_begin), (eq, reg0, 0), (assign, ":why", coop_start_off), (try_end),
      (eq, ":why", coop_start_gone),
      (try_begin),
        (eq, ":kind", coop_start_king), (is_between, ":who", npc_kingdoms_begin, npc_kingdoms_end),
        (faction_slot_eq, ":who", slot_faction_state, sfs_active), (faction_get_slot, ":lord", ":who", slot_faction_leader),
      (else_try),
        (eq, ":kind", coop_start_lord), (assign, ":lord", ":who"),
      (try_end),
      (is_between, ":lord", active_npcs_begin, active_npcs_end), (neg|is_between, ":lord", companions_begin, companions_end),
      (troop_slot_eq, ":lord", slot_troop_occupation, slto_kingdom_hero),
      (store_troop_faction, ":fac", ":lord"), (is_between, ":fac", npc_kingdoms_begin, kingdoms_end), # a lord of a player too
      (faction_slot_eq, ":fac", slot_faction_state, sfs_active),
      (this_or_next|eq, ":kind", coop_start_king), (neg|faction_slot_eq, ":fac", slot_faction_leader, ":lord"),
      (assign, ":why", coop_start_free),
      (try_begin),
        (troop_slot_ge, ":lord", slot_troop_prisoner_of_party, 0), (assign, ":why", coop_start_captive),
      (else_try),
        (call_script, "script_coop_start_land", ":lord"), (lt, reg0, 0), (assign, ":why", coop_start_landless),
      (else_try),
        (troop_get_slot, ":party", ":lord", slot_troop_leaded_party), (gt, ":party", 0), (party_is_active, ":party"),
        (party_get_battle_opponent, ":foe", ":party"),
        (this_or_next|ge, ":foe", 0), (this_or_next|party_slot_ge, ":party", slot_party_coop_battle, 1), (party_slot_ge, ":party", slot_party_coop_interact_with, 1),
        (assign, ":why", coop_start_fights),
      (else_try), # a player fights for somebody else who wants this throne
        (eq, ":kind", coop_start_king),
        (assign, ":rebels", 0),
        _END,
        (try_for_range, ":pp", "p_coop_player_00", ":pl_end"),
          (party_slot_ge, ":pp", slot_party_coop_owner_uid, 1),
          (party_get_slot, ":claimant", ":pp", coop_menu_glob_slot("$supported_pretender")),
          (is_between, ":claimant", pretenders_begin, pretenders_end), (troop_slot_eq, ":claimant", slot_troop_original_faction, ":fac"),
          (assign, ":rebels", 1),
        (try_end),
        (eq, ":rebels", 1), (assign, ":why", coop_start_claimed),
      (try_end),
    (try_end),
    (assign, reg0, ":why"), (assign, reg1, ":lord"), (assign, reg2, ":fac"),
  ]),
]

_list = [
  # One line of the list. INPUT: player, kind, number, whom, state, his troop, four numbers. s55 = name of a player
  ("coop_start_tell", [
    (store_script_param, ":player", 1), (store_script_param, ":kind", 2), (store_script_param, ":number", 3), (store_script_param, ":who", 4),
    (store_script_param, ":state", 5), (store_script_param, ":troop", 6), (store_script_param, ":a", 7), (store_script_param, ":b", 8),
    (store_script_param, ":c", 9), (store_script_param, ":d", 10),
    (val_clamp, ":a", 0, 256), (val_clamp, ":b", 0, 256), (val_clamp, ":c", 0, 4096), (val_clamp, ":d", 0, 4096), (val_max, ":troop", 0), (val_max, ":who", 0),
  ] + _head() + [_put(":kind", 4), _put(":number", 8), _put(":who", 16), _put(":state", 4), _put(":troop", 16), _put(":a", 8), _put(":b", 8), _put(":c", 12), _put(":d", 12),
    (multiplayer_message_put_string, coop_msg_reg, s55),
    (multiplayer_send_composite_message_to_player, ":player", coop_ev_s2c_start, coop_msg_reg),
  ]),

  # Server: 148. He looks for somebody to begin with.
  ("coop_start_asked", [
    (store_script_param_1, ":player"),
    _get(":kind", 4), _get(":of", 16),
    (player_get_party_id, ":mine", ":player"),
    (try_begin),
      (ge, ":mine", 0), (player_slot_ge, ":player", slot_player_coop_state, coop_state_hello_ok),
      (party_slot_eq, ":mine", slot_party_coop_char_created, 0),
      (assign, ":number", 0), (str_clear, s55),
      (try_begin),
        (eq, ":kind", coop_start_friend),
        _END,
        (try_for_range, ":pp", "p_coop_player_00", ":pl_end"),
          (call_script, "script_coop_start_check", ":kind", ":pp", ":mine"), (eq, reg0, coop_start_free),
          (store_sub, ":troop", ":pp", "p_coop_player_00"), (val_add, ":troop", "trp_coop_player_00"),
          (str_store_troop_name, s55, ":troop"),
          (party_get_num_companions, ":men", ":pp"), (store_faction_of_party, ":fac", ":pp"),
          (call_script, "script_coop_start_tell", ":player", ":kind", ":number", ":pp", coop_start_free, ":fac", 0, 0, ":men", 0),
          (val_add, ":number", 1),
        (try_end),
      (else_try),
        (this_or_next|eq, ":kind", coop_start_king), (eq, ":kind", coop_start_realm),
        (call_script, "script_coop_server_send_kingdom_names", ":player"),
        (try_for_range, ":fac", npc_kingdoms_begin, kingdoms_end),
          (faction_slot_eq, ":fac", slot_faction_state, sfs_active),
          (this_or_next|eq, ":kind", coop_start_realm), (neg|is_between, ":fac", coop_kingdoms_begin, coop_kingdoms_end),
          (call_script, "script_coop_start_check", coop_start_king, ":fac", ":mine"), (assign, ":state", reg0), (assign, ":king", reg1),
          (neq, ":state", coop_start_off),
          (try_begin), (eq, ":kind", coop_start_realm), (assign, ":state", coop_start_free), (faction_get_slot, ":king", ":fac", slot_faction_leader), (try_end),
          (assign, ":walls", 0), (assign, ":villages", 0), (assign, ":lords", 0),
          (try_for_range, ":center", centers_begin, centers_end),
            (store_faction_of_party, ":its", ":center"), (eq, ":its", ":fac"),
            (try_begin), (is_between, ":center", walled_centers_begin, walled_centers_end), (val_add, ":walls", 1), (else_try), (val_add, ":villages", 1), (try_end),
          (try_end),
          (try_for_range, ":lord", active_npcs_begin, active_npcs_end),
            (troop_slot_eq, ":lord", slot_troop_occupation, slto_kingdom_hero), (store_troop_faction, ":its", ":lord"), (eq, ":its", ":fac"), (val_add, ":lords", 1),
          (try_end),
          (this_or_next|eq, ":kind", coop_start_king), (ge, ":lords", 1),
          (call_script, "script_coop_start_tell", ":player", ":kind", ":number", ":fac", ":state", ":king", ":walls", ":villages", ":lords", 0),
          (val_add, ":number", 1),
        (try_end),
      (else_try),
        (eq, ":kind", coop_start_lord),
        (try_for_range, ":lord", active_npcs_begin, active_npcs_end),
          (troop_slot_eq, ":lord", slot_troop_occupation, slto_kingdom_hero), (store_troop_faction, ":its", ":lord"), (eq, ":its", ":of"),
          (neg|faction_slot_eq, ":its", slot_faction_leader, ":lord"),
          (call_script, "script_coop_start_check", coop_start_lord, ":lord", ":mine"), (assign, ":state", reg0),
          (neq, ":state", coop_start_off), (neq, ":state", coop_start_gone),
          (call_script, "script_coop_start_land", ":lord"), (store_add, ":walls", reg1, reg2), (assign, ":villages", reg3),
          (assign, ":men", 0),
          (troop_get_slot, ":party", ":lord", slot_troop_leaded_party),
          (try_begin), (gt, ":party", 0), (party_is_active, ":party"), (party_get_num_companions, ":men", ":party"), (try_end),
          (troop_get_slot, ":renown", ":lord", slot_troop_renown),
          (call_script, "script_coop_start_tell", ":player", ":kind", ":number", ":lord", ":state", ":lord", ":walls", ":villages", ":men", ":renown"),
          (val_add, ":number", 1),
        (try_end),
      (try_end),
      # the last line says that this is all
      (str_clear, s55),
      (call_script, "script_coop_start_tell", ":player", ":kind", 255, ":number", 0, 0, 0, 0, 0, 0),
    (try_end),
  ]),
]

_take = [
  # Beside a friend. In a battle or in a dungeon nobody can join him: then before the nearest town. INPUT: party, friend. OUTPUT: reg0 = beside what
  ("coop_start_beside", [
    (store_script_param, ":party", 1), (store_script_param, ":friend", 2),
    (assign, ":near", ":friend"),
    (try_begin),
      (this_or_next|party_slot_ge, ":friend", slot_party_coop_battle, 1), (party_slot_ge, ":friend", slot_party_coop_captive, 1),
      (assign, ":best", 999999),
      (try_for_range, ":town", towns_begin, towns_end),
        (store_distance_to_party_from_party, ":far", ":town", ":friend"), (lt, ":far", ":best"),
        (assign, ":best", ":far"), (assign, ":near", ":town"),
      (try_end),
    (try_end),
    (party_relocate_near_party, ":party", ":near", 1),
    (assign, reg0, ":near"),
  ]),

  # His men follow the new one as far as he can lead them, the others go behind the walls. INPUT: party of the lord, party of the player, walls or -1
  ("coop_start_army", [
    (store_script_param, ":from", 1), (store_script_param, ":to", 2), (store_script_param, ":walls", 3),
    (store_sub, ":actor", ":to", "p_coop_player_00"), (val_add, ":actor", "trp_coop_player_00"),
    (call_script, "script_coop_native_party_limit", ":actor"), (assign, ":room", reg0),
    (party_get_num_companions, ":have", ":to"), (val_sub, ":room", ":have"), (val_max, ":room", 0),
    (assign, ":taken", 0), (assign, ":left", 0),
    (try_for_range_backwards, ":level", 0, 64), # the best ones first
      (party_get_num_companion_stacks, ":stacks", ":from"),
      (try_for_range_backwards, ":i", 0, ":stacks"),
        (party_stack_get_troop_id, ":troop", ":from", ":i"), (neg|troop_is_hero, ":troop"),
        (store_character_level, ":its", ":troop"), (eq, ":its", ":level"),
        (party_stack_get_size, ":size", ":from", ":i"), (party_stack_get_num_wounded, ":wounded", ":from", ":i"),
        (assign, ":go", ":size"), (val_min, ":go", ":room"),
        (store_sub, ":stay", ":size", ":go"), (store_sub, ":fit", ":size", ":wounded"),
        (store_sub, ":hurt", ":go", ":fit"), (val_max, ":hurt", 0), # those who can walk come with him
        (party_remove_members, ":from", ":troop", ":size"),
        (try_begin),
          (gt, ":go", 0), (party_add_members, ":to", ":troop", ":go"), (val_sub, ":room", ":go"), (val_add, ":taken", ":go"),
          (gt, ":hurt", 0), (party_wound_members, ":to", ":troop", ":hurt"),
        (try_end),
        (try_begin),
          (gt, ":stay", 0), (ge, ":walls", 0), (party_add_members, ":walls", ":troop", ":stay"), (val_add, ":left", ":stay"),
          (store_sub, ":hurt", ":wounded", ":hurt"), (val_min, ":hurt", ":stay"), (gt, ":hurt", 0), (party_wound_members, ":walls", ":troop", ":hurt"),
        (try_end),
      (try_end),
    (try_end),
    (party_get_num_prisoner_stacks, ":stacks", ":from"),
    (try_for_range_backwards, ":i", 0, ":stacks"),
      (party_prisoner_stack_get_troop_id, ":troop", ":from", ":i"), (party_prisoner_stack_get_size, ":size", ":from", ":i"),
      (party_remove_prisoners, ":from", ":troop", ":size"),
      (try_begin),
        (ge, ":walls", 0), (party_add_prisoners, ":walls", ":troop", ":size"),
        (troop_is_hero, ":troop"), (troop_set_slot, ":troop", slot_troop_prisoner_of_party, ":walls"),
      (else_try),
        (troop_is_hero, ":troop"), (call_script, "script_remove_troop_from_prison", ":troop"),
      (try_end),
    (try_end),
    (assign, reg0, ":taken"), (assign, reg1, ":left"),
  ]),

  # Quests of the players that had to do with him end without a word against them. INPUT: troop
  ("coop_start_quests", [
    (store_script_param_1, ":lord"),
    _MEN,
    (assign, ":old", "$g_coop_dlg_pt"),
    (try_for_range, ":pt", "trp_coop_player_00", ":men_end"),
      (try_for_range, ":q", all_quests_begin, all_quests_end),
        (call_script, "script_coop_quest_state", ":q", ":pt"), (neq, "$g_coop_q_state", coop_quest_none),
        (assign, "$g_coop_dlg_pt", ":pt"),
        (assign, ":his", 0),
  ] + [x for slot in (slot_quest_giver_troop, slot_quest_target_troop, slot_quest_object_troop) for x in (
        (call_script, "script_coop_quest_locate", ":q", slot),
        (try_begin), (quest_slot_eq, ":q", "$g_coop_q_slot", ":lord"), (assign, ":his", 1), (try_end))] + [
        (eq, ":his", 1),
        (try_begin), (call_script, "script_cf_coop_quest_op", ":q", 5), (try_end),
      (try_end),
    (try_end),
    (assign, "$g_coop_dlg_pt", ":old"),
  ]),

  # The lord of the game leaves the world. His places have a new master already. INPUT: troop
  ("coop_lord_leaves", [
    (store_script_param_1, ":lord"),
    (store_troop_faction, ":fac", ":lord"),
    (call_script, "script_coop_start_quests", ":lord"),
    # his war ends
    (troop_get_slot, ":party", ":lord", slot_troop_leaded_party),
    (try_begin),
      (gt, ":party", 0), (party_is_active, ":party"),
      (try_for_range, ":center", centers_begin, centers_end),
        (try_begin),
          (is_between, ":center", walled_centers_begin, walled_centers_end), (party_slot_eq, ":center", slot_center_is_besieged_by, ":party"),
          (call_script, "script_lift_siege", ":center", 0),
        (else_try),
          (is_between, ":center", villages_begin, villages_end), (party_slot_eq, ":center", slot_village_raided_by, ":party"),
          (party_set_slot, ":center", slot_village_raided_by, -1),
          (party_slot_eq, ":center", slot_village_state, svs_being_raided), (call_script, "script_village_set_state", ":center", svs_normal),
        (try_end),
      (try_end),
      (try_begin), (party_get_attached_to, ":at", ":party"), (ge, ":at", 0), (party_detach, ":party"), (try_end),
      (remove_party, ":party"),
    (try_end),
    (troop_set_slot, ":lord", slot_troop_leaded_party, -1),
    # his house
    (try_for_range, ":lady", kingdom_ladies_begin, kingdom_ladies_end),
      (assign, ":alone", 0),
      (try_begin), (troop_slot_eq, ":lady", slot_troop_spouse, ":lord"), (troop_set_slot, ":lady", slot_troop_spouse, -1), (assign, ":alone", 1), (try_end),
      (try_begin), (troop_slot_eq, ":lady", slot_troop_betrothed, ":lord"), (troop_set_slot, ":lady", slot_troop_betrothed, -1), (try_end),
      (try_begin), (troop_slot_eq, ":lady", slot_troop_father, ":lord"), (troop_set_slot, ":lady", slot_troop_father, -1), (assign, ":alone", 1), (try_end),
      (try_begin), (troop_slot_eq, ":lady", slot_troop_guardian, ":lord"), (assign, ":alone", 1), (try_end),
      (eq, ":alone", 1),
      (assign, ":guard", -1), (assign, ":rank", -1), # a son or brother of his, else the greatest lord of the realm
      (try_for_range, ":man", active_npcs_begin, active_npcs_end),
        (neq, ":man", ":lord"), (troop_slot_eq, ":man", slot_troop_occupation, slto_kingdom_hero), (troop_get_type, ":woman", ":man"), (neq, ":woman", 1),
        (store_troop_faction, ":its", ":man"), (eq, ":its", ":fac"),
        (troop_get_slot, ":worth", ":man", slot_troop_renown), (val_max, ":worth", 0),
        (try_begin),
          (troop_get_slot, ":father", ":lord", slot_troop_father),
          (this_or_next|troop_slot_eq, ":man", slot_troop_father, ":lord"), (this_or_next|eq, ":man", ":father"),
          (troop_slot_eq, ":man", slot_troop_guardian, ":lord"),
          (val_add, ":worth", 100000),
        (try_end),
        (gt, ":worth", ":rank"), (assign, ":rank", ":worth"), (assign, ":guard", ":man"),
      (try_end),
      (troop_set_slot, ":lady", slot_troop_guardian, ":guard"),
    (try_end),
    (troop_set_slot, ":lord", slot_troop_spouse, -1), (troop_set_slot, ":lord", slot_troop_betrothed, -1),
    # his offices
    (try_begin),
      (faction_slot_eq, ":fac", slot_faction_marshall, ":lord"), (faction_set_slot, ":fac", slot_faction_marshall, -1),
      (faction_slot_eq, ":fac", slot_faction_political_issue, 0), # Native: they talk about the next marshal
      (faction_set_slot, ":fac", slot_faction_political_issue, 1), (store_current_hours, ":now"), (val_max, ":now", 0), (faction_set_slot, ":fac", slot_faction_political_issue_time, ":now"),
      (try_for_range, ":man", active_npcs_begin, active_npcs_end), (store_troop_faction, ":its", ":man"), (eq, ":its", ":fac"), (troop_set_slot, ":man", slot_troop_stance_on_faction_issue, -1), (try_end),
    (try_end),
    (try_for_range, ":man", active_npcs_begin, active_npcs_end), (troop_slot_eq, ":man", slot_troop_stance_on_faction_issue, ":lord"), (troop_set_slot, ":man", slot_troop_stance_on_faction_issue, -1), (try_end),
    (troop_set_slot, ":lord", slot_troop_stance_on_faction_issue, -1),
    (troop_set_slot, ":lord", slot_troop_occupation, slto_coop_gone),
    (troop_set_slot, ":lord", slot_troop_prisoner_of_party, -1), (troop_set_slot, ":lord", slot_troop_cur_center, 0), (troop_set_slot, ":lord", slot_troop_wealth, 0),
    (troop_set_slot, ":lord", slot_troop_promised_fief, 0), (troop_set_slot, ":lord", slot_troop_change_to_faction, 0),
    (troop_set_faction, ":lord", "fac_commoners"),
    (troop_set_note_available, ":lord", 0),
    (assign, "$g_recalculate_ais", 1),
  ]),

  # Everything of a kingdom of the game goes to the kingdom of a player. INPUT: player's troop, his party, old, his own. Its king is still there
  ("coop_throne_moves", [
    (store_script_param, ":actor", 1), (store_script_param, ":party", 2), (store_script_param, ":old", 3), (store_script_param, ":own", 4),
    (faction_get_slot, ":king", ":old", slot_faction_leader),
    # troops, culture and customs
    (try_for_range, ":slot", 0, 101), (faction_get_slot, ":value", ":old", ":slot"), (faction_set_slot, ":own", ":slot", ":value"), (try_end),
    (faction_set_slot, ":own", slot_faction_state, sfs_inactive), # coop_kingdom_found wakes it
    (faction_set_slot, ":own", slot_faction_leader, ":actor"), (faction_set_slot, ":own", slot_faction_marshall, ":actor"),
    (faction_set_slot, ":own", slot_faction_ai_state, sfai_default), (faction_set_slot, ":own", slot_faction_ai_object, -1),
    (faction_set_slot, ":own", slot_faction_has_rebellion_chance, 0), (faction_set_slot, ":own", slot_faction_political_issue, 0),
    # its wars, its friends and what they remember of it
    (try_for_range, ":other", 1, "fac_town_realms_end"),
      (neq, ":other", ":old"), (neq, ":other", ":own"),
      (store_relation, ":value", ":old", ":other"), (set_relation, ":own", ":other", ":value"), (set_relation, ":other", ":own", ":value"),
    (try_end),
    (set_relation, ":own", ":own", 100),
    (store_sub, ":old_place", ":old", kingdoms_begin), (store_sub, ":own_place", ":own", kingdoms_begin),
    (try_for_range, ":other", kingdoms_begin, kingdoms_end),
      (neq, ":other", ":old"), (neq, ":other", ":own"), (store_sub, ":place", ":other", kingdoms_begin),
  ] + [x for base in (slot_faction_truce_days_with_factions_begin, slot_faction_provocation_days_with_factions_begin, slot_faction_war_damage_inflicted_on_factions_begin) for x in (
      (store_add, ":slot", ":place", base), (faction_get_slot, ":value", ":old", ":slot"), (faction_set_slot, ":own", ":slot", ":value"),
      (store_add, ":slot", ":old_place", base), (faction_get_slot, ":value", ":other", ":slot"),
      (faction_set_slot, ":other", ":slot", 0),
      (store_add, ":slot", ":own_place", base), (faction_set_slot, ":other", ":slot", ":value"))] + [
    (try_end),
    # name and colour
    (str_store_faction_name, s55, ":old"), (faction_set_name, ":own", s55), (faction_set_slot, ":own", slot_faction_coop_name_set, 1),
    (faction_get_color, ":color", ":old"), (try_begin), (gt, ":color", 0), (faction_set_color, ":own", ":color"), (faction_set_slot, ":own", slot_faction_coop_color, ":color"), (try_end),
    # the lords and their ladies
    (try_for_range, ":man", active_npcs_begin, active_npcs_end),
      (troop_slot_eq, ":man", slot_troop_original_faction, ":old"), (neg|is_between, ":man", pretenders_begin, pretenders_end), (neg|is_between, ":man", companions_begin, companions_end),
      (troop_set_slot, ":man", slot_troop_original_faction, ":own"),
    (try_end),
    (try_for_range, ":man", active_npcs_begin, active_npcs_end),
      (neq, ":man", ":king"), (store_troop_faction, ":its", ":man"), (eq, ":its", ":old"),
      (troop_set_faction, ":man", ":own"),
      (troop_slot_eq, ":man", slot_troop_occupation, slto_kingdom_hero),
      (troop_get_slot, ":his", ":man", slot_troop_leaded_party),
      (try_begin), (gt, ":his", 0), (party_is_active, ":his"), (party_set_faction, ":his", ":own"), (try_end),
      (call_script, "script_troop_set_title_according_to_faction", ":man", ":own"),
    (try_end),
    (try_for_range, ":lady", kingdom_ladies_begin, kingdom_ladies_end),
      (store_troop_faction, ":its", ":lady"), (eq, ":its", ":old"), (troop_set_faction, ":lady", ":own"),
    (try_end),
    # places, caravans, patrols, farmers
    _END,
    (try_for_parties, ":one"),
      (neg|is_between, ":one", "p_coop_player_00", ":pl_end"),
      (store_faction_of_party, ":its", ":one"), (eq, ":its", ":old"), (party_set_faction, ":one", ":own"),
    (try_end),
    (try_for_range, ":center", centers_begin, centers_end),
  ] + [(try_begin), (party_slot_eq, ":center", slot_center_original_faction, ":old"), (party_set_slot, ":center", slot_center_original_faction, ":own"), (try_end),
       (try_begin), (party_slot_eq, ":center", slot_center_ex_faction, ":old"), (party_set_slot, ":center", slot_center_ex_faction, ":own"), (try_end)] + [
    (try_end),
    # players who serve this crown stay with it
    (try_for_range, ":index", 0, coop_max_players),
      (store_add, ":troop", "trp_coop_player_00", ":index"), (store_add, ":pp", "p_coop_player_00", ":index"),
      (neq, ":troop", ":actor"), (party_slot_ge, ":pp", slot_party_coop_owner_uid, 1), (troop_slot_eq, ":troop", slot_troop_coop_kingdom, ":old"),
      (troop_set_slot, ":troop", slot_troop_coop_kingdom, ":own"), (troop_set_faction, ":troop", ":own"),
      (try_begin), (party_slot_eq, ":pp", slot_party_coop_vassal_fac, ":old"), (party_set_slot, ":pp", slot_party_coop_vassal_fac, ":own"), (try_end),
      (try_begin), (party_slot_eq, ":pp", slot_party_coop_merc_faction, ":old"), (party_set_slot, ":pp", slot_party_coop_merc_faction, ":own"), (try_end),
      (call_script, "script_coop_party_home_faction", ":pp"),
      (party_get_slot, ":player", ":pp", slot_party_coop_player), (val_sub, ":player", 1),
      (ge, ":player", 0), (player_is_active, ":player"), (call_script, "script_coop_server_send_ctx_delta", ":player", ":troop", coop_ctx_mask_all),
    (try_end),
    # whoever wanted this throne has nobody to fight any more
    (try_for_range, ":claimant", pretenders_begin, pretenders_end),
      (troop_slot_eq, ":claimant", slot_troop_original_faction, ":old"), (neg|troop_slot_eq, ":claimant", slot_troop_occupation, slto_kingdom_hero),
      (troop_set_slot, ":claimant", slot_troop_cur_center, 0),
    (try_end),
    (faction_set_slot, ":old", slot_faction_state, sfs_inactive), (faction_set_slot, ":old", slot_faction_leader, -1), (faction_set_slot, ":old", slot_faction_marshall, -1),
    (faction_set_slot, ":old", slot_faction_ai_state, sfai_default), (faction_set_slot, ":old", slot_faction_ai_object, -1),
    (faction_set_note_available, ":old", 0),
    (troop_set_faction, ":king", ":own"), # he leaves in a moment, from here
    # Native: the player's kingdom
    (troop_set_slot, ":actor", slot_troop_coop_kingdom, ":own"), (troop_set_slot, ":actor", slot_troop_coop_has_homage, 0), (troop_set_slot, ":actor", slot_troop_coop_merc_end_day, 0),
    (party_set_slot, ":party", slot_party_coop_vassal_fac, 0), (party_set_slot, ":party", slot_party_coop_merc_faction, 0), (party_set_slot, ":party", slot_party_coop_merc_days, 0),
    (troop_set_faction, ":actor", ":own"),
    (call_script, "script_coop_kingdom_found", ":actor", ":party", ":own"),
    (call_script, "script_coop_party_home_faction", ":party"),
  ]),

  # He swears to the king of this lord, as in Native. INPUT: player's troop, his party, kingdom, player or -1. OUTPUT: reg0 = 1 done
  ("coop_start_homage", [
    (store_script_param, ":actor", 1), (store_script_param, ":party", 2), (store_script_param, ":fac", 3), (store_script_param, ":player", 4),
    (assign, ":done", 0),
    (faction_get_slot, ":king", ":fac", slot_faction_leader), (val_max, ":king", 0),
    (try_begin),
      (call_script, "script_coop_ctx_load", ":actor"), (eq, reg0, 1),
  ] + [instruction for slot, value, saved in (
      (slot_troop_coop_dlg_pparty, ":party", ":old_party"), (slot_troop_coop_dlg_troop, ":king", ":old_troop"),
      (slot_troop_coop_dlg_tparty, ":party", ":old_target"), (slot_troop_coop_dlg_ctx, tc_party_encounter, ":old_ctx"),
      (slot_troop_coop_dlg_center, 0, ":old_center")) for instruction in (
      (troop_get_slot, saved, ":actor", slot), (troop_set_slot, ":actor", slot, value))] + [
      (call_script, "script_coop_dlg_ctx_enter", ":actor", 1),
      (try_begin), (call_script, "script_coop_dx_player_join_faction", ":fac"), (try_end),
      (try_begin),
        (eq, "$players_kingdom", ":fac"), (assign, ":done", 1),
        (assign, "$player_has_homage", 1), (assign, "$mercenary_service_next_renew_day", 0),
        (party_set_slot, ":party", slot_party_coop_vassal_fac, ":fac"), (troop_set_faction, ":actor", ":fac"),
      (try_end),
      (call_script, "script_coop_dlg_ctx_leave", ":actor"),
      (call_script, "script_coop_ctx_save_and_diff", ":actor", ":player"),
  ] + [(troop_set_slot, ":actor", slot, saved) for slot, saved in (
      (slot_troop_coop_dlg_pparty, ":old_party"), (slot_troop_coop_dlg_troop, ":old_troop"),
      (slot_troop_coop_dlg_tparty, ":old_target"), (slot_troop_coop_dlg_ctx, ":old_ctx"), (slot_troop_coop_dlg_center, ":old_center"))] + [
    (try_end),
    (assign, reg0, ":done"),
  ]),

  # The new character takes his office. INPUT: player's troop, his party, kind, lord, kingdom, player or -1. OUTPUT: reg0 = the place where he begins
  ("coop_start_take", [
    (store_script_param, ":actor", 1), (store_script_param, ":party", 2), (store_script_param, ":kind", 3), (store_script_param, ":lord", 4), (store_script_param, ":fac", 5), (store_script_param, ":player", 6),
    (call_script, "script_coop_start_land", ":lord"), (assign, ":home", reg0),
    # what is said of him, his purse, and what the others think of his house
    (troop_get_slot, ":renown", ":lord", slot_troop_renown), (call_script, "script_coop_read_renown", ":actor"), (val_max, ":renown", reg0),
    (troop_set_slot, ":actor", slot_troop_renown, ":renown"), (troop_set_slot, ":actor", slot_troop_coop_renown, ":renown"),
    (troop_get_slot, ":gold", ":lord", slot_troop_wealth), (val_clamp, ":gold", 2000, 20001), (troop_add_gold, ":actor", ":gold"),
    (store_sub, ":index", ":actor", "trp_coop_player_00"), (store_add, ":personal", slot_troop_coop_personal_begin, ":index"),
    (try_for_range, ":man", active_npcs_begin, active_npcs_end),
      (neq, ":man", ":lord"), (troop_slot_eq, ":man", slot_troop_occupation, slto_kingdom_hero),
      (call_script, "script_troop_get_relation_with_troop", ":man", ":lord"), (val_clamp, reg0, -100, 101), (troop_set_slot, ":man", ":personal", reg0),
    (try_end),
    # the crown, or the oath to it
    (try_begin),
      (eq, ":kind", coop_start_king),
      (call_script, "script_coop_alloc_player_kingdom", ":actor"), (assign, ":own", reg0), (is_between, ":own", coop_kingdoms_begin, coop_kingdoms_end),
      (call_script, "script_coop_throne_moves", ":actor", ":party", ":fac", ":own"),
      (faction_set_slot, ":own", slot_faction_coop_court_center, ":home"),
      (troop_set_slot, ":actor", slot_troop_coop_rtr, coop_start_king_right),
      (assign, ":fac", ":own"),
      (try_begin), (ge, ":player", 0), (player_is_active, ":player"), (call_script, "script_coop_server_send_ctx_delta", ":player", ":actor", coop_ctx_mask_all), (try_end),
    (else_try),
      (eq, ":kind", coop_start_lord),
      (call_script, "script_coop_start_homage", ":actor", ":party", ":fac", ":player"),
      (troop_set_slot, ":actor", slot_troop_coop_rtr, coop_start_lord_right),
    (try_end),
    # his places
    (troop_get_slot, ":banner", ":actor", slot_troop_banner_scene_prop),
    (try_for_range, ":center", centers_begin, centers_end),
      (party_slot_eq, ":center", slot_town_lord, ":lord"),
      (party_set_slot, ":center", slot_town_lord, ":actor"),
      (is_between, ":center", walled_centers_begin, walled_centers_end),
      (is_between, ":banner", banner_scene_props_begin, banner_scene_props_end_minus_one),
      (store_sub, ":icon", ":banner", banner_scene_props_begin), (val_add, ":icon", banner_map_icons_begin), (party_set_banner_icon, ":center", ":icon"),
    (try_end),
    # his army
    (assign, ":walls", ":home"),
    (try_begin),
      (neg|is_between, ":walls", walled_centers_begin, walled_centers_end),
      (call_script, "script_get_closest_walled_center_of_faction", ":home", ":fac"), (assign, ":walls", reg0),
      (try_begin), (neg|is_between, ":walls", walled_centers_begin, walled_centers_end), (assign, ":walls", -1), (try_end),
    (try_end),
    (assign, ":taken", 0), (assign, ":left", 0),
    (troop_get_slot, ":his", ":lord", slot_troop_leaded_party),
    (try_begin),
      (gt, ":his", 0), (party_is_active, ":his"),
      (call_script, "script_coop_start_army", ":his", ":party", ":walls"), (assign, ":taken", reg0), (assign, ":left", reg1),
    (try_end),
    (try_for_range, ":unused", 0, 3), (troop_add_item, ":actor", "itm_bread"), (troop_add_item, ":actor", "itm_dried_meat"), (try_end), # they want to eat
    (call_script, "script_coop_lord_leaves", ":lord"),
    (party_relocate_near_party, ":party", ":home", 1),
    # what is written about them
    (call_script, "script_update_faction_notes", ":fac"),
    (try_for_range, ":center", centers_begin, centers_end), (call_script, "script_update_center_notes", ":center"), (try_end),
    (assign, "$g_coop_fief_sig", 1), # everybody hears of the new map
    (assign, reg1, ":actor"), (assign, reg2, ":kind"), (assign, reg3, ":lord"), (assign, reg4, ":fac"), (assign, reg5, ":taken"), (assign, reg6, ":left"), (assign, reg7, ":home"), (assign, reg8, ":gold"), (assign, reg9, ":renown"),
    (str_store_string, s60, "@[COOP] BASLANGIC: asker=#{reg1} tur={reg2} yerine gectigi=#{reg3} krallik=#{reg4} ordu={reg5} garnizona={reg6} merkez=#{reg7} altin={reg8} nam={reg9}"),
  ] + _log + [
    (assign, reg0, ":home"),
  ]),
]

_T = "trp_temp_array_a"
_ROWS, _WIDE = 33000, 10 # who, state, troop, a, b, c, d
_client = [
  # INPUT: kind, of which kingdom
  ("coop_client_start_ask", [
    (store_script_param, "$g_coop_st_kind", 1), (store_script_param, "$g_coop_st_of", 2),
    (assign, "$g_coop_st_n", 0), (assign, "$g_coop_st_all", 0), (assign, "$g_coop_st_top", 0), (assign, "$g_coop_st_dirty", 1),
  ] + _head() + [_put("$g_coop_st_kind", 4), _put("$g_coop_st_of", 16),
    (multiplayer_send_composite_message_to_server, coop_ev_c2s_start, coop_msg_reg),
  ]),

  # 149
  ("coop_client_start_line", [
    _get(":kind", 4), _get(":number", 8), _get(":who", 16), _get(":state", 4), _get(":troop", 16), _get(":a", 8), _get(":b", 8), _get(":c", 12), _get(":d", 12),
    (multiplayer_cur_message_get_string, s55),
    (try_begin),
      (eq, ":kind", "$g_coop_st_kind"),
      (assign, "$g_coop_st_dirty", 1),
      (try_begin),
        (eq, ":number", 255), (assign, "$g_coop_st_all", 1),
      (else_try),
        (store_mul, ":row", ":number", _WIDE), (val_add, ":row", _ROWS),
  ] + [x for k, v in enumerate((":who", ":state", ":troop", ":a", ":b", ":c", ":d")) for x in ((store_add, ":slot", ":row", k), (troop_set_slot, _T, ":slot", v))] + [
        (store_add, ":count", ":number", 1), (val_max, "$g_coop_st_n", ":count"),
        (eq, ":kind", coop_start_friend), _END, (is_between, ":who", "p_coop_player_00", ":pl_end"),
        (store_sub, ":man", ":who", "p_coop_player_00"), (val_add, ":man", "trp_coop_player_00"), (troop_set_name, ":man", s55), (party_set_name, ":who", s55),
      (try_end),
    (try_end),
  ]),

  # What stands in a line. INPUT: number. OUTPUT: s1 = who, s2 = what he has, reg0 = 1 he can be chosen
  ("coop_client_start_words", [
    (store_script_param_1, ":number"),
    (store_mul, ":row", ":number", _WIDE), (val_add, ":row", _ROWS),
  ] + [x for k, v in enumerate((":who", ":state", ":troop", ":a", ":b", ":c", ":d")) for x in ((store_add, ":slot", ":row", k), (troop_get_slot, v, _T, ":slot"))] + [
    (assign, reg1, ":a"), (assign, reg2, ":b"), (assign, reg3, ":c"), (assign, reg4, ":d"),
    (try_begin),
      (eq, "$g_coop_st_kind", coop_start_friend), (str_store_party_name, s1, ":who"), (str_store_faction_name, s3, ":troop"), (str_store_string, s2, "str_coop_v58_friend"),
    (else_try),
      (eq, "$g_coop_st_kind", coop_start_king), (str_store_troop_name, s3, ":troop"), (str_store_faction_name, s4, ":who"), (str_store_string, s1, "str_coop_v58_king"), (str_store_string, s2, "str_coop_v58_realm"),
    (else_try),
      (eq, "$g_coop_st_kind", coop_start_realm), (str_store_faction_name, s1, ":who"), (str_store_string, s2, "str_coop_v58_realm"),
    (else_try),
      (str_store_troop_name, s1, ":who"), (str_store_string, s2, "str_coop_v58_lord"),
    (try_end),
    (assign, ":free", 1),
    (try_begin),
      (neq, ":state", coop_start_free), (assign, ":free", 0),
      (try_begin), (eq, ":state", coop_start_captive), (str_store_string, s2, "str_coop_v58_captive"),
      (else_try), (eq, ":state", coop_start_landless), (str_store_string, s2, "str_coop_v58_landless"),
      (else_try), (eq, ":state", coop_start_fights), (str_store_string, s2, "str_coop_v58_fights"),
      (else_try), (eq, ":state", coop_start_claimed), (str_store_string, s2, "str_coop_v58_claimed"),
      (else_try), (str_store_string, s2, "str_coop_v58_gone"), (try_end),
    (try_end),
    (assign, reg0, ":free"),
  ]),

  # He clicked on a line. INPUT: number. OUTPUT: reg0 = 1 the choice is made
  ("coop_client_start_pick", [
    (store_script_param_1, ":number"),
    (assign, ":made", 0),
    (try_begin),
      (is_between, ":number", 0, "$g_coop_st_n"),
      (call_script, "script_coop_client_start_words", ":number"), (eq, reg0, 1),
      (store_mul, ":slot", ":number", _WIDE), (val_add, ":slot", _ROWS), (troop_get_slot, ":who", _T, ":slot"),
      (try_begin),
        (eq, "$g_coop_st_kind", coop_start_realm), (call_script, "script_coop_client_start_ask", coop_start_lord, ":who"),
      (else_try),
        (assign, "$g_coop_start_kind", "$g_coop_st_kind"), (assign, "$g_coop_start_who", ":who"),
        (assign, "$current_town", coop_start_town), (assign, "$g_starting_town", coop_start_town),
        (assign, ":made", 1),
      (try_end),
    (try_end),
    (assign, reg0, ":made"),
  ]),
]

coop_v58_scripts = _check + _list + _take + _client


# ---- The window with the list
_LINES = 9
def _words(var, text, x, y, size, color, flags=0):
  return [(create_text_overlay, var, text, flags), (overlay_set_color, var, color), (position_set_x, pos1, size), (position_set_y, pos1, size), (overlay_set_size, var, pos1),
          (position_set_x, pos1, x), (position_set_y, pos1, y), (overlay_set_position, var, pos1)]


def _button(var, text, x, y):
  return [(create_game_button_overlay, var, text), (position_set_x, pos1, x), (position_set_y, pos1, y), (overlay_set_position, var, pos1)]


coop_v58_presentations = [
  ("coop_start_pick", prsntf_manual_end_only, mesh_load_window, [
    (ti_on_presentation_load, [
      (set_fixed_point_multiplier, 1000),
      (assign, "$g_coop_st_dirty", 0),
  ] + [(assign, "$g_coop_st_o%d" % k, -1) for k in range(_LINES)] + [
      (assign, "$g_coop_st_up", -1), (assign, "$g_coop_st_down", -1),
      (try_begin), (eq, "$g_coop_st_kind", coop_start_friend), (str_store_string, s5, "str_coop_v58_ask_friend"),
      (else_try), (eq, "$g_coop_st_kind", coop_start_king), (str_store_string, s5, "str_coop_v58_ask_king"),
      (else_try), (eq, "$g_coop_st_kind", coop_start_realm), (str_store_string, s5, "str_coop_v58_ask_realm"),
      (else_try), (str_store_string, s5, "str_coop_v58_ask_lord"), (try_end),
  ] + _words(":title", s5, 500, 670, 1500, 0xFF000000, tf_center_justify) + [
      (try_begin),
        (eq, "$g_coop_st_n", 0),
        (try_begin), (eq, "$g_coop_st_all", 0), (str_store_string, s5, "str_coop_v58_wait"), (else_try), (str_store_string, s5, "str_coop_v58_nobody"), (try_end),
  ] + _words(":none", s5, 500, 400, 1000, 0xFF202020, tf_center_justify) + [
      (try_end),
      (val_clamp, "$g_coop_st_top", 0, 256),
  ] + [x for k in range(_LINES) for x in [
      (try_begin),
        (store_add, ":number", "$g_coop_st_top", k), (lt, ":number", "$g_coop_st_n"),
        (call_script, "script_coop_client_start_words", ":number"), (assign, ":free", reg0),
        (assign, ":color", 0xFF000000), (try_begin), (eq, ":free", 0), (assign, ":color", 0xFF706858), (try_end),
        (try_begin),
          (eq, ":free", 1), (create_button_overlay, "$g_coop_st_o%d" % k, s1), (overlay_set_color, "$g_coop_st_o%d" % k, ":color"),
          (position_set_x, pos1, 1000), (position_set_y, pos1, 1000), (overlay_set_size, "$g_coop_st_o%d" % k, pos1),
          (position_set_x, pos1, 220), (position_set_y, pos1, 600 - 50 * k), (overlay_set_position, "$g_coop_st_o%d" % k, pos1),
        (else_try),
  ] + _words(":o", s1, 220, 600 - 50 * k, 1000, 0xFF706858) + [
        (try_end),
  ] + _words(":o", s2, 230, 581 - 50 * k, 750, 0xFF403828) + [
      (try_end)]] + [
      (try_begin), (gt, "$g_coop_st_top", 0),
  ] + _button("$g_coop_st_up", "str_coop_v58_up", 330, 120) + [
      (try_end),
      (try_begin), (store_add, ":next", "$g_coop_st_top", _LINES), (lt, ":next", "$g_coop_st_n"),
  ] + _button("$g_coop_st_down", "str_coop_v58_down", 670, 120) + [
      (try_end),
  ] + _button("$g_coop_st_back", "str_coop_v58_back", 500, 70) + [
      (presentation_set_duration, 999999),
    ]),
    (ti_on_presentation_event_state_change, [
      (store_trigger_param_1, ":object"),
      (try_begin),
        (eq, ":object", "$g_coop_st_back"),
        (try_begin), (eq, "$g_coop_st_kind", coop_start_lord), (call_script, "script_coop_client_start_ask", coop_start_realm, 0),
        (else_try), (presentation_set_duration, 0), (try_end),
      (else_try),
        (eq, ":object", "$g_coop_st_up"), (val_sub, "$g_coop_st_top", _LINES), (assign, "$g_coop_st_dirty", 1),
      (else_try),
        (eq, ":object", "$g_coop_st_down"), (val_add, "$g_coop_st_top", _LINES), (assign, "$g_coop_st_dirty", 1),
  ] + [x for k in range(_LINES) for x in (
      (else_try),
        (eq, ":object", "$g_coop_st_o%d" % k), (ge, "$g_coop_st_o%d" % k, 0),
        (store_add, ":number", "$g_coop_st_top", k), (call_script, "script_coop_client_start_pick", ":number"),
        (eq, reg0, 1),
        # v61b: a window opened out of this one is seen but gets no clicks. The menu below opens the window for the name.
        (assign, "$g_coop_st_go", 1), (presentation_set_duration, 0), (jump_to_menu, "mnu_start_phase_2"))] + [
      (try_end),
    ]),
    (ti_on_presentation_run, [
      (try_begin),
        (key_clicked, key_escape), (presentation_set_duration, 0),
      (else_try),
        (eq, "$g_coop_st_dirty", 1), (assign, "$g_coop_st_dirty", 0), (start_presentation, "prsnt_coop_start_pick"),
      (try_end),
    ]),
  ]),
]

# Menu: "..., you ..." of Native goes on with these
_may = lambda bit: [(multiplayer_is_campaign), (neg|multiplayer_is_server), (store_and, ":bit", "$g_coop_start_may", bit), (neq, ":bit", 0)]
_open = lambda kind: [(call_script, "script_coop_client_start_ask", kind, 0), (start_presentation, "prsnt_coop_start_pick")]
coop_v58_start_options = [
  ("coop_start_friend", _may(coop_start_may_friend), "begin beside a friend who is here already.", _open(coop_start_friend)),
  ("coop_start_lord", _may(coop_start_may_office), "take the place of a lord, with his fiefs and his army.", _open(coop_start_realm)),
  ("coop_start_king", _may(coop_start_may_office), "take the throne of a kingdom.", _open(coop_start_king)),
]

coop_v58_strings = [
  ("coop_v58_ask_friend", "Beside whom do you begin?"),
  ("coop_v58_ask_king", "Whose throne do you take?"),
  ("coop_v58_ask_realm", "In which kingdom are you a lord?"),
  ("coop_v58_ask_lord", "Whose place do you take?"),
  ("coop_v58_friend", "{s3}   Men: {reg3}"),
  ("coop_v58_king", "{s3}, {s4}"),
  ("coop_v58_realm", "Towns and castles: {reg1}   Villages: {reg2}   Lords: {reg3}"),
  ("coop_v58_lord", "Towns and castles: {reg1}   Villages: {reg2}   Men: {reg3}   Renown: {reg4}"),
  ("coop_v58_captive", "He is a prisoner."),
  ("coop_v58_landless", "He has no land."),
  ("coop_v58_fights", "He is in a battle just now."),
  ("coop_v58_claimed", "Rebels fight for this throne."),
  ("coop_v58_gone", "This place is taken."),
  ("coop_v58_wait", "One moment..."),
  ("coop_v58_nobody", "There is nobody to choose."),
  ("coop_v58_up", "Previous"),
  ("coop_v58_down", "Next"),
  ("coop_v58_back", "Back"),
  ("coop_v58_again", "This place is no longer free. Choose again."),
  ("coop_v58_beside", "{s1}, your adventure begins beside {s3}!"),
  ("coop_v58_crowned", "{s1} sits on the throne. {s3} has a new ruler."),
  ("coop_v58_sworn", "{s1} takes the place of {s2}. {s3} has a new lord."),
]
