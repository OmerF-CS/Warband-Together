# -*- coding: utf-8 -*-
# Warband Co-op Campaign - v41, saray: ziyafete giris, oyuncunun kurdugu ziyafet, kiler, kale kapisinda gorusme.
from header_common import *
from header_operations import *
from header_parties import *
from module_constants import *
from module_coop_constants import *

_END = (store_add, ":pl_end", "p_coop_player_00", coop_max_players)

def coop_court_scripts():
 from module_coop_dialogs import _analyze
 message, start = _analyze()["msg_sreg"], _analyze()["states"]["start"]
 return [
  # ---- the door of the hall during a feast (Native town_castle / castle_castle)
  # INPUT: party, troop, center. OUTPUT: reg0 = 1 he is not on the list
  ("coop_feast_door", [
    (store_script_param, ":party", 1), (store_script_param, ":troop", 2), (store_script_param, ":center", 3),
    (assign, ":out", 0),
    (try_begin),
      (store_faction_of_party, ":fac", ":center"), (store_faction_of_party, ":own", ":party"),
      (faction_slot_eq, ":fac", slot_faction_ai_state, sfai_feast), (faction_slot_eq, ":fac", slot_faction_ai_object, ":center"),
      (this_or_next|neq, ":fac", ":own"), (neg|troop_slot_ge, ":troop", slot_troop_renown, 50),
      (neg|troop_slot_ge, ":troop", slot_troop_renown, 125),
      (neg|party_slot_eq, ":party", slot_party_coop_feast_ok, ":center"), # he went far in the tournament
      (neg|troop_slot_ge, ":troop", slot_troop_spouse, active_npcs_begin), (neg|troop_slot_ge, ":troop", slot_troop_betrothed, active_npcs_begin),
      (neg|party_slot_eq, ":center", slot_town_lord, ":troop"), (neg|faction_slot_eq, ":fac", slot_faction_leader, ":troop"),
      (assign, ":out", 1),
    (try_end),
    (assign, reg0, ":out"),
  ]),

  # ---- a feast of his own
  # In the context of one player, once an hour: where does he want to hold it, and is her wedding near?
  # Native decide_faction_ai asks for a feast that a player prepares. INPUT: kingdom. OUTPUT: reg0 = place. Fails without one
  ("cf_coop_feast_wish", [
    (store_script_param_1, ":fac"),
    (assign, ":place", -1),
    _END,
    (try_for_range, ":party", "p_coop_player_00", ":pl_end"),
      (eq, ":place", -1),
      (party_slot_ge, ":party", slot_party_coop_player, 1), (party_slot_eq, ":party", slot_party_coop_captive, 0),
      (store_faction_of_party, ":own", ":party"),
      (try_begin),
        (eq, ":own", ":fac"), (party_get_slot, ":center", ":party", slot_party_coop_feast_at), (val_sub, ":center", 1),
        (is_between, ":center", walled_centers_begin, walled_centers_end), (party_slot_eq, ":center", slot_center_is_besieged_by, -1),
        (store_faction_of_party, ":owner", ":center"), (eq, ":owner", ":fac"),
        (assign, ":place", ":center"),
      (else_try), # Native: a lady who marries gets her feast at the place of the groom, or of his king
        (party_get_slot, ":groom", ":party", slot_party_coop_wed_with), (gt, ":groom", 0),
        (troop_slot_eq, ":groom", slot_troop_prisoner_of_party, -1), (store_faction_of_troop, ":his", ":groom"), (eq, ":his", ":fac"),
        (faction_get_slot, ":leader", ":fac", slot_faction_leader),
        (try_for_range, ":step", 0, 2),
          (try_begin), (eq, ":step", 1), (assign, ":groom", ":leader"), (try_end),
          (try_for_range, ":center", walled_centers_begin, walled_centers_end),
            (eq, ":place", -1), (gt, ":groom", 0), (party_slot_eq, ":center", slot_town_lord, ":groom"), (party_slot_eq, ":center", slot_center_is_besieged_by, -1),
            (assign, ":place", ":center"),
          (try_end),
        (try_end),
      (try_end),
    (try_end),
    (assign, reg0, ":place"),
    (ge, ":place", 0),
  ]),

  # The feast in a place is over. INPUT: place. OUTPUT: reg0 = player who gave it or -1, reg1 = how good it was
  ("coop_feast_over", [
    (store_script_param_1, ":venue"),
    (assign, ":host", -1), (assign, ":quality", 0), (store_add, ":mark", ":venue", 1),
    (try_begin),
      (multiplayer_is_campaign),
      _END,
      (try_for_range, ":party", "p_coop_player_00", ":pl_end"),
        (try_begin), (party_slot_eq, ":party", slot_party_coop_feast_ok, ":venue"), (party_set_slot, ":party", slot_party_coop_feast_ok, 0), (try_end),
        (eq, ":host", -1), (party_slot_eq, ":party", slot_party_coop_feast_at, ":mark"),
        (assign, "$g_coop_v_side", 0), (assign, "$g_coop_v_pct", 0), (assign, "$g_coop_v_center", ":venue"),
        (call_script, "script_coop_life_event", ":party", 3), # in his context: the quest ends, the larder is emptied
        (party_set_slot, ":party", slot_party_coop_feast_at, 0),
        (eq, "$g_coop_v_side", 1),
        (store_sub, ":host", ":party", "p_coop_player_00"), (val_add, ":host", "trp_coop_player_00"), (assign, ":quality", "$g_coop_v_pct"),
      (try_end),
    (try_end),
    (assign, reg0, ":host"), (assign, reg1, ":quality"),
  ]),

  # Native keeps the food of the household with one troop, the player's. Here it lies in the chest of the place where he gives
  # his feasts, he fills it from the menu of that place. INPUT: householder. OUTPUT: reg0 = householder, reg1 = place or -1
  ("coop_larder", [
    (store_script_param_1, ":holder"),
    (assign, ":place", -1),
    (try_begin),
      (eq, ":holder", "trp_household_possessions"), (multiplayer_is_campaign), (gt, "$g_coop_dlg_ctx_owner", 0),
      (assign, ":actor", "$g_coop_dlg_ctx_owner"),
      (store_sub, ":party", ":actor", "trp_coop_player_00"), (val_add, ":party", "p_coop_player_00"),
      (party_get_slot, ":wish", ":party", slot_party_coop_feast_at), (val_sub, ":wish", 1),
      (try_for_range, ":step", 0, 4), # where the feast will be, his court, where he is, any place of his
        (eq, ":place", -1),
        (assign, ":center", -1),
        (try_begin), (eq, ":step", 0), (assign, ":center", ":wish"), (else_try), (eq, ":step", 1), (assign, ":center", "$g_player_court"),
        (else_try), (eq, ":step", 2), (assign, ":center", "$g_encountered_party"),
        (else_try),
          (try_for_range_backwards, ":other", walled_centers_begin, walled_centers_end), (party_slot_eq, ":other", slot_town_lord, ":actor"), (assign, ":center", ":other"), (try_end),
        (try_end),
        (is_between, ":center", walled_centers_begin, walled_centers_end), (party_slot_eq, ":center", slot_town_lord, ":actor"),
        (assign, ":place", ":center"),
      (try_end),
      (ge, ":place", 0),
      (call_script, "script_coop_store_troop", ":place"), (gt, reg0, 0), (assign, ":holder", reg0),
    (try_end),
    (assign, reg0, ":holder"), (assign, reg1, ":place"),
  ]),

  # Where the larder is, said in the talk with the spouse.
  ("coop_larder_said", [
    (call_script, "script_coop_larder", "trp_household_possessions"),
    (try_begin), (ge, reg1, 0), (str_store_party_name, s61, reg1), (str_store_string, message, "str_coop_court_larder"),
    (else_try), (str_store_string, message, "str_coop_court_no_larder"), (try_end),
    (call_script, "script_coop_dlg_msg"),
  ]),

  # ---- the gate of a castle (Native castle_meeting)
  # The lord number k inside. INPUT: center, k. OUTPUT: reg0 = troop or -1
  ("coop_gate_lord", [
    (store_script_param, ":center", 1), (store_script_param, ":k", 2),
    (assign, ":found", -1), (assign, ":n", 0),
    (party_get_num_attached_parties, ":guests", ":center"),
    (try_for_range, ":rank", 0, ":guests"),
      (eq, ":found", -1), (party_get_attached_party_with_rank, ":guest", ":center", ":rank"),
      (party_get_num_companion_stacks, ":stacks", ":guest"), (gt, ":stacks", 0), (party_stack_get_troop_id, ":troop", ":guest", 0),
      (is_between, ":troop", active_npcs_begin, active_npcs_end), (troop_slot_eq, ":troop", slot_troop_occupation, slto_kingdom_hero),
      (try_begin), (eq, ":n", ":k"), (assign, ":found", ":troop"), (try_end),
      (val_add, ":n", 1),
    (try_end),
    (assign, reg0, ":found"),
  ]),

  # Native castle_inspect: the prison guard and men of the garrison. INPUT: dict of the scene, center. OUTPUT: reg0 = people
  ("coop_yard_people", [
    (store_script_param, ":d", 1), (store_script_param, ":center", 2),
    (assign, ":n", 0),
    (call_script, "script_coop_prison_guard", ":center"), (assign, ":troop", reg0),
    (try_begin),
      (gt, ":troop", 0), (assign, reg20, ":n"), (str_store_string, s51, "@npc_{reg20}_t"), (dict_set_int, ":d", s51, ":troop"),
      (str_store_string, s51, "@npc_{reg20}_ep"), (dict_set_int, ":d", s51, 24), (val_add, ":n", 1),
    (try_end),
    (assign, ":entry", 40), (party_get_num_companion_stacks, ":stacks", ":center"),
    (try_for_range, ":stack", 0, ":stacks"),
      (lt, ":entry", 47), (party_stack_get_troop_id, ":troop", ":center", ":stack"), (neg|troop_is_hero, ":troop"),
      (party_stack_get_size, ":size", ":center", ":stack"), (party_stack_get_num_wounded, ":hurt", ":center", ":stack"), (val_sub, ":size", ":hurt"), (gt, ":size", 0),
      (assign, reg20, ":n"), (str_store_string, s51, "@npc_{reg20}_t"), (dict_set_int, ":d", s51, ":troop"),
      (str_store_string, s51, "@npc_{reg20}_ep"), (dict_set_int, ":d", s51, ":entry"), (val_add, ":n", 1), (val_add, ":entry", 1),
    (try_end),
    (assign, reg0, ":n"),
  ]),

  # He comes to the gate. INPUT: player, party, center
  ("coop_gate_talk", [
    (store_script_param, ":player", 1), (store_script_param, ":party", 2), (store_script_param, ":center", 3),
    (party_get_slot, ":troop", ":party", slot_party_coop_gate_troop), (party_set_slot, ":party", slot_party_coop_gate_troop, 0),
    (try_begin),
      (gt, ":troop", 0),
      (store_add, ":mark", ":center", 1), (party_set_slot, ":party", slot_party_coop_talk_back, ":mark"),
      (call_script, "script_coop_talk_open", ":player", ":troop", tc_castle_gate, start, ":center"),
    (try_end),
  ]),
]


coop_court_strings = [
  ("coop_court_larder", "Our larder is the chest of {s61}. Whatever food lies there will be on the table: 'Open the chest.' in the menu of the place."),
  ("coop_court_no_larder", "We have no hall of our own yet, and so no larder."),
]
