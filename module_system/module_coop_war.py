# -*- coding: utf-8 -*-
# Warband Co-op Campaign - v32, Paket S1: savas
#
# Kampanya : bagli lordlar, baslarken ve surerken katilan lordlar, sehirde duran oyuncu, haritadaki yaralilar.
# Savas    : toplu dogma (Native add_reinforcements_to_entry), taktik (battle_tactic_*), moral ve kacma.
# Istemci  : dost isaretleri, olum yazilari.
#
# Native moral betikleri "oyuncunun tarafi mi" diye sorar (agent_is_ally). Savas sunucusunda oyuncu yok, bu yuzden
# coop_war_scripts() ayni betikleri taraf numarasiyla cevirir. Govde Native'dekidir.
#
# Python 2.7 (Module System) ve Python 3 ile uyumlu.
from header_common import *
from header_operations import *
from header_parties import *
from header_troops import *
from header_triggers import *
from header_mission_templates import *
from header_presentations import *
from module_constants import *
from module_coop_constants import *
from module_coop_v60 import coop_add_xp

_T = coop_btl_agent_table
_PLAYERS_END = [(store_add, ":pl_end", "p_coop_player_00", coop_max_players)]


def _tell_all():
  return [(try_for_players, ":all", 1), (player_is_active, ":all"),
          (call_script, "script_coop_server_notice", ":all"), (try_end)]


def _key(text, i=":i", j=":j"):
  return [(assign, reg20, i), (assign, reg21, j), (str_store_string, s51, text)]


def _row(dest, base):
  """Takes the next place of a formation. dest = place before this man."""
  return [(troop_get_slot, dest, _T, base), (store_add, ":next_x", dest, 1), (troop_set_slot, _T, base, ":next_x")]


# A battle slot can be reused while a helper is still on his way. Both
# original sides must still belong to this encounter, including a siege.
_live_leads = [
    (gt, ":bid", 0),
    (party_get_slot, ":anchor", ":meta", slot_battle_meta_lead_0),
    (party_get_slot, ":opponent", ":meta", slot_battle_meta_lead_1),
    (neq, ":anchor", ":opponent"),
] + [row for side, party in enumerate((":anchor", ":opponent")) for row in (
    (gt, party, 0), (party_is_active, party),
    (party_slot_eq, party, slot_party_coop_battle, ":lock"),
    (party_slot_eq, party, slot_party_coop_battle_id, ":bid"),
    (party_slot_eq, party, slot_party_coop_battle_side, side),
    (neg|party_slot_eq, party, slot_party_coop_beaten_party, 1))]


_campaign = [
  # A party that fights stands on its own. INPUT: party
  ("coop_war_unhook", [
    (store_script_param_1, ":party"),
    (try_begin),
      (gt, ":party", 0),
      (party_is_active, ":party"),
      (party_get_attached_to, ":host", ":party"),
      (ge, ":host", 0),
      (neg|is_between, ":host", centers_begin, centers_end),
      (party_detach, ":party"),
    (try_end),
  ]),

  # Native party_collect_attachments_to_party: who rides with a fighter fights with him, as his own party.
  # INPUT: dict, slot, battle, parties so far. OUTPUT: reg0 = parties
  ("coop_war_guests", [
    (store_script_param, ":d", 1),
    (store_script_param, ":slot", 2),
    (store_script_param, ":bid", 3),
    (store_script_param, ":num", 4),
    (store_add, ":meta", "p_coop_player_00", ":slot"),
    (try_for_range, ":row", 0, coop_battle_max_parties),
      (lt, ":row", ":num"),
      (store_add, ":field", slot_battle_meta_parties_begin, ":row"),
      (party_get_slot, ":host", ":meta", ":field"),
      (gt, ":host", 0),
      (party_is_active, ":host"),
      (neg|is_between, ":host", centers_begin, centers_end),
      (party_get_slot, ":side", ":host", slot_party_coop_battle_side),
      (party_get_num_attached_parties, ":guests", ":host"),
      (try_for_range_backwards, ":rank", 0, ":guests"),
        (party_get_attached_party_with_rank, ":guest", ":host", ":rank"),
        (gt, ":guest", 0),
        (party_is_active, ":guest"),
        (party_detach, ":guest"),
        (try_begin),
          (lt, ":num", coop_siege_max_start_parties),
          (party_slot_eq, ":guest", slot_party_type, spt_kingdom_hero_party),
          (party_slot_eq, ":guest", slot_party_coop_battle, 0),
          (party_slot_eq, ":guest", slot_party_coop_interact_with, 0),
          (party_get_num_companions, ":men", ":guest"),
          (gt, ":men", 0),
          (party_set_slot, ":guest", slot_party_coop_help, -1),
          (call_script, "script_coop_server_battle_pack_party", ":d", ":slot", ":bid", ":num", ":guest", ":side"),
  ] + _key("@p{reg20}_late", ":row", 0) + [
          (dict_get_int, ":late", ":d", s51, 0), # he stands where his host stands
  ] + _key("@p{reg20}_late", ":num", 0) + [
          (dict_set_int, ":d", s51, ":late"),
          (val_add, ":num", 1),
        (else_try),
          (call_script, "script_coop_party_wake", ":guest"),
        (try_end),
      (try_end),
    (try_end),
    (assign, reg0, ":num"),
  ]),

  # Native let_nearby_parties_join_current_battle: 5 by day, 3 by night.
  # INPUT: dict, slot, battle, parties so far, player party, enemy, field. OUTPUT: reg0 = parties
  ("coop_war_nearby", [
    (store_script_param, ":d", 1),
    (store_script_param, ":slot", 2),
    (store_script_param, ":bid", 3),
    (store_script_param, ":num", 4),
    (store_script_param, ":pp", 5),
    (store_script_param, ":enemy", 6),
    (store_script_param, ":field", 7),
  ] + _PLAYERS_END + [
    (assign, ":open", 1),
    (try_begin),
      # Practice fights, village gangs and hideouts are nobody else's business. A duel is no war.
      (this_or_next|eq, ":field", coop_field_lair),
      (party_slot_eq, ":enemy", slot_party_coop_mnu_gang, 1),
      (assign, ":open", 0),
    (else_try),
      (is_between, ":enemy", "p_coop_player_00", ":pl_end"),
      (store_faction_of_party, ":fac", ":pp"),
      (store_faction_of_party, ":foe", ":enemy"),
      (store_relation, ":relation", ":fac", ":foe"),
      (ge, ":relation", 0),
      (assign, ":open", 0),
    (try_end),
    (assign, reg0, ":num"),
    (try_begin),
      (eq, ":open", 1),
      (call_script, "script_coop_def_pack_nearby", ":d", ":slot", ":bid", ":num", ":pp"),
    (try_end),
  ]),

  # A lord on the map whom nothing keeps. INPUT: party
  ("cf_coop_war_free", [
    (store_script_param_1, ":party"),
    (party_is_active, ":party"),
    (party_slot_eq, ":party", slot_party_type, spt_kingdom_hero_party),
    (party_slot_eq, ":party", slot_party_coop_battle, 0),
    (party_slot_eq, ":party", slot_party_coop_interact_with, 0),
    (party_get_attached_to, ":host", ":party"),
    (lt, ":host", 0),
    (party_get_battle_opponent, ":foe", ":party"),
    (lt, ":foe", 0),
    (get_party_ai_behavior, ":behavior", ":party"),
    (neq, ":behavior", ai_bhvr_in_town),
    (neq, ":behavior", ai_bhvr_avoid_party),
    (party_get_num_companions, ":men", ":party"),
    (gt, ":men", 0),
  ]),

  # He sees the battle close by. Who besieges, raids or runs home has other worries. INPUT: party, side, battle record
  ("cf_coop_war_would_ride", [
    (store_script_param, ":party", 1),
    (store_script_param, ":side", 2),
    (store_script_param, ":meta", 3),
    (party_slot_eq, ":party", slot_party_coop_hunt_target, 0),
    (neg|party_slot_eq, ":party", slot_party_ai_state, spai_besieging_center),
    (neg|party_slot_eq, ":party", slot_party_ai_state, spai_raiding_around_center),
    (neg|party_slot_eq, ":party", slot_party_ai_state, spai_retreating_to_center),
    (call_script, "script_party_count_fit_for_battle", ":party"),
    (ge, reg0, coop_war_min_men),
    (assign, ":own", 0), (assign, ":other", 0),
    (party_get_slot, ":n", ":meta", slot_battle_meta_num_p),
    (val_clamp, ":n", 0, coop_battle_max_parties + 1),
    (try_for_range, ":k", 0, ":n"),
      (store_add, ":field", slot_battle_meta_parties_begin, ":k"),
      (party_get_slot, ":member", ":meta", ":field"),
      (gt, ":member", 0),
      (party_is_active, ":member"),
      (party_get_slot, ":at", ":member", slot_party_coop_battle_side),
      (call_script, "script_party_calculate_strength", ":member", 0),
      (try_begin), (eq, ":at", ":side"), (val_add, ":own", reg0), (else_try), (val_add, ":other", reg0), (try_end),
    (try_end),
    (call_script, "script_party_calculate_strength", ":party", 0),
    (val_add, ":own", reg0),
    (val_mul, ":own", 10),
    (val_mul, ":other", 7),
    (ge, ":own", ":other"), # a lost cause helps nobody
  ]),

  # The battle is over or out of sight: back to his own business. INPUT: party
  ("coop_war_ride_end", [
    (store_script_param_1, ":party"),
    (party_set_slot, ":party", slot_party_coop_help, 0),
    (party_set_slot, ":party", slot_party_coop_help_bid, 0),
    (party_set_slot, ":party", slot_party_coop_help_eta, 0),
    (call_script, "script_coop_party_wake", ":party"),
  ]),

  # INPUT: slot, lord, side. OUTPUT: reg0 = 1 when he is in
  ("coop_war_join", [
    (store_script_param, ":slot", 1),
    (store_script_param, ":lord", 2),
    (store_script_param, ":side", 3),
    (call_script, "script_coop_server_battle_reinforce", ":slot", ":lord", ":side", -1),
    (assign, ":ok", reg0),
    (try_begin),
      (eq, ":ok", 1),
      (party_set_slot, ":lord", slot_party_coop_help, -1),
      (store_add, ":meta", "p_coop_player_00", ":slot"),
      (party_get_slot, ":bid", ":meta", slot_battle_meta_id),
      (store_add, ":lock", ":slot", 1),
      # His companions come in with the next looks around.
      (party_get_num_attached_parties, ":guests", ":lord"),
      (try_for_range_backwards, ":rank", 0, ":guests"),
        (party_get_attached_party_with_rank, ":guest", ":lord", ":rank"),
        (gt, ":guest", 0),
        (party_detach, ":guest"),
        (party_set_slot, ":guest", slot_party_coop_help, ":lock"),
        (party_set_slot, ":guest", slot_party_coop_help_bid, ":bid"),
      (try_end),
      (str_store_party_name, s55, ":lord"),
      (str_store_string, s61, "@[BATTLE] {s55} has joined the battle!"),
      (call_script, "script_coop_news_near", ":lord"),
    (try_end),
    (assign, reg0, ":ok"),
  ]),

  # Who rides to the battle of this slot? INPUT: slot
  ("coop_war_battle_look", [
    (store_script_param_1, ":slot"),
    (store_application_time, ":now"),
    (store_add, ":meta", "p_coop_player_00", ":slot"),
    (store_add, ":lock", ":slot", 1),
    (party_get_slot, ":bid", ":meta", slot_battle_meta_id),
    (party_get_slot, ":start", ":meta", slot_battle_meta_start_ms),
    (store_sub, ":open", ":now", ":start"),
    (party_get_slot, ":n", ":meta", slot_battle_meta_num_p),
    (val_clamp, ":n", 0, coop_battle_max_parties + 1),
    (try_begin),
  ] + _live_leads + [
      (party_slot_eq, ":meta", slot_battle_meta_peer_kind, 0),
      (ge, ":open", coop_join_first_ms),
      (store_mul, ":window", "$g_coop_join_window", 1000),
      (gt, ":window", 0),
      (store_add, ":closed", ":window", coop_war_ride_max_ms), # who set out in time may still arrive
      (lt, ":open", ":closed"),
      (party_get_slot, ":count_0", ":meta", slot_battle_meta_reinf_0),
      (party_get_slot, ":count_1", ":meta", slot_battle_meta_reinf_1),
      # v66: as in Native only who is near sees the battle. Nobody is put beside it from afar, called or not.
      (assign, ":reach", coop_war_near_day),
      (try_begin), (is_currently_night), (assign, ":reach", coop_war_near_night), (try_end),
      (try_for_parties, ":party"), # those on their way keep their place in the count
        (party_slot_eq, ":party", slot_party_coop_help, ":lock"),
        (call_script, "script_coop_battle_side_for", ":party", ":anchor"),
        (try_begin), (eq, reg0, 0), (val_add, ":count_0", 1), (else_try), (eq, reg0, 1), (val_add, ":count_1", 1), (try_end),
      (try_end),
      (try_for_parties, ":party"),
        (party_slot_eq, ":party", slot_party_type, spt_kingdom_hero_party),
        (party_get_slot, ":help", ":party", slot_party_coop_help),
        (this_or_next|eq, ":help", 0),
        (eq, ":help", ":lock"),
        (store_distance_to_party_from_party, ":distance", ":party", ":anchor"),
        (le, ":distance", coop_war_lose_dist),
        (assign, ":going", 0),
        (try_begin),
          (lt, ":distance", ":reach"),
          (call_script, "script_cf_coop_war_free", ":party"),
          (call_script, "script_coop_battle_side_for", ":party", ":anchor"),
          (assign, ":side", reg0),
          (ge, ":side", 0),
          (try_begin),
            (eq, ":help", ":lock"),
            (assign, ":going", 1),
          (else_try),
            (lt, ":open", ":window"),
            (assign, ":count", ":count_0"),
            (try_begin), (eq, ":side", 1), (assign, ":count", ":count_1"), (try_end),
            (call_script, "script_coop_lord_called", ":party", -1), # v49
            (this_or_next|eq, reg0, 1),
            (lt, ":count", "$g_coop_join_cap"),
            (call_script, "script_cf_coop_war_would_ride", ":party", ":side", ":meta"),
            (call_script, "script_cf_coop_lord_allowed", ":party", ":side", ":slot", ":n"),
            (assign, ":going", 1),
            (try_begin), (eq, ":side", 1), (val_add, ":count_1", 1), (else_try), (val_add, ":count_0", 1), (try_end),
            (party_set_slot, ":party", slot_party_coop_help, ":lock"),
            (party_set_slot, ":party", slot_party_coop_help_bid, ":bid"),
            # The world stands still while every player fights, the battle does not: he arrives by the clock.
            (store_mul, ":ride", ":distance", coop_war_ride_unit_ms),
            (val_clamp, ":ride", coop_war_ride_min_ms, coop_war_ride_max_ms + 1),
            (store_add, ":eta", ":now", ":ride"),
            (party_set_slot, ":party", slot_party_coop_help_eta, ":eta"),
            (assign, reg1, ":party"), (assign, reg2, ":bid"), (assign, reg3, ":side"), (assign, reg4, ":distance"),
            (assign, reg5, ":ride"),
            (str_store_string, s60, "@[COOP] LORD_SAVASA_GIDIYOR: lord=#{reg1} id=#{reg2} taraf={reg3} uzaklik={reg4} varis={reg5} ms"),
            (call_script, "script_coop_server_log"),
          (try_end),
        (try_end),
        (try_begin),
          (eq, ":going", 1),
          (party_get_slot, ":eta", ":party", slot_party_coop_help_eta),
          (store_sub, ":left", ":eta", ":now"),
          (assign, ":here", 0),
          (try_begin),
            (le, ":distance", coop_war_arrive_dist),
            (assign, ":here", 1),
          (else_try), # near, and the world stood still long enough for the rest of his way
            (gt, ":eta", 0),
            (neg|is_between, ":left", 1, coop_war_ride_max_ms + 1),
            (assign, ":here", 1),
          (try_end),
          (try_begin),
            (eq, ":here", 1),
            (call_script, "script_coop_war_join", ":slot", ":party", ":side"),
            (try_begin), # the last place was taken before he came
              (eq, reg0, 0),
              (store_add, ":count_slot", slot_battle_meta_reinf_0, ":side"),
              (party_slot_ge, ":meta", ":count_slot", "$g_coop_join_cap"),
              (call_script, "script_coop_war_ride_end", ":party"),
            (try_end),
          (else_try),
            (set_fixed_point_multiplier, 100),
            (party_get_position, pos60, ":anchor"),
            (party_set_ai_behavior, ":party", ai_bhvr_travel_to_point),
            (party_set_ai_target_position, ":party", pos60),
          (try_end),
        (else_try),
          (eq, ":help", ":lock"),
          (call_script, "script_coop_war_ride_end", ":party"),
        (try_end),
      (try_end),
    (try_end),
  ]),

  # Riders whose battle is over, closed or too far away.
  ("coop_war_riders", [
    (store_application_time, ":now"),
    (try_for_parties, ":party"),
      (party_slot_ge, ":party", slot_party_coop_help, 1),
      (party_slot_eq, ":party", slot_party_type, spt_kingdom_hero_party),
      (party_get_slot, ":lock", ":party", slot_party_coop_help),
      (party_get_slot, ":bid", ":party", slot_party_coop_help_bid),
      (assign, ":keep", 0),
      (try_begin),
        (store_add, ":meta", "p_coop_player_00", ":lock"),
        (val_sub, ":meta", 1),
        (le, ":lock", coop_battle_max_slots),
        (party_slot_eq, ":meta", slot_battle_meta_active, 1),
        (party_slot_eq, ":meta", slot_battle_meta_mode, 0),
        (party_slot_eq, ":meta", slot_battle_meta_id, ":bid"),
        (party_get_slot, ":start", ":meta", slot_battle_meta_start_ms),
        (store_sub, ":open", ":now", ":start"),
        (store_mul, ":closed", "$g_coop_join_window", 1000),
        (val_add, ":closed", coop_war_ride_max_ms),
        (is_between, ":open", 0, ":closed"),
  ] + _live_leads + [
        (store_distance_to_party_from_party, ":distance", ":party", ":anchor"),
        (le, ":distance", coop_war_lose_dist),
        (assign, ":keep", 1),
      (try_end),
      (eq, ":keep", 0),
      (call_script, "script_coop_war_ride_end", ":party"),
    (try_end),
  ]),

  # After the battle a helper goes his own way. INPUT: party
  ("coop_war_released", [
    (store_script_param_1, ":party"),
    (try_begin),
      (party_is_active, ":party"), # beaten robbers are gone by now
      (party_slot_eq, ":party", slot_party_type, spt_kingdom_hero_party),
      (neg|party_slot_eq, ":party", slot_party_coop_help, 0),
      (call_script, "script_coop_war_ride_end", ":party"),
    (try_end),
  ]),

  # The share of a lord on the winning side: experience for his men, loot for his purse.
  # INPUT: party, beaten enemies, parties in the battle
  ("coop_war_lord_spoils", [
    (store_script_param, ":party", 1),
    (store_script_param, ":beaten", 2),
    (store_script_param, ":parties", 3),
    (try_begin),
      (party_slot_eq, ":party", slot_party_type, spt_kingdom_hero_party),
      (party_get_num_companion_stacks, ":n", ":party"),
      (gt, ":n", 0),
      (gt, ":beaten", 0),
      (val_max, ":parties", 2),
      (store_mul, ":xp", ":beaten", 44),
      (val_div, ":xp", ":parties"),
      (party_add_xp, ":party", ":xp"),
      (party_stack_get_troop_id, ":lord", ":party", 0),
      (is_between, ":lord", active_npcs_begin, active_npcs_end),
      (troop_get_slot, ":gold", ":lord", slot_troop_wealth),
      (val_add, ":gold", ":xp"),
      (troop_set_slot, ":lord", slot_troop_wealth, ":gold"),
    (try_end),
  ]),

  # Is this player inside a town, castle or village? INPUT: player, party. OUTPUT: reg0 = center + 1 or 0
  ("coop_war_place", [
    (store_script_param, ":player", 1),
    (store_script_param, ":pp", 2),
    (player_get_slot, ":place", ":player", slot_player_coop_center),
    (try_begin),
      (le, ":place", 0),
      (party_slot_eq, ":pp", slot_party_coop_mnu_rest_on, 1),
      (call_script, "script_coop_rest_place", ":pp"), # he stays until his client says that he clicked
      (assign, ":place", reg0),
    (try_end),
    (store_sub, ":center", ":place", 1),
    (try_begin),
      (assign, ":inside", 0),
      (is_between, ":center", centers_begin, centers_end),
      (party_slot_eq, ":pp", slot_party_coop_captive, 0),
      (neg|party_slot_eq, ":center", slot_center_is_besieged_by, ":pp"), # his camp is outside
      (neg|party_slot_eq, ":center", slot_village_raided_by, ":pp"),
      (store_faction_of_party, ":fac", ":center"),
      (store_faction_of_party, ":own", ":pp"),
      (store_relation, ":relation", ":fac", ":own"),
      (this_or_next|ge, ":relation", 0), # an enemy stands before the closed gate
      (this_or_next|eq, ":fac", ":own"),
      (is_between, ":center", villages_begin, villages_end),
      (call_script, "script_coop_gate_shut", ":pp", ":center"), (eq, reg0, 0), # v49
      (assign, ":inside", 1),
    (try_end),
    (try_begin), (eq, ":inside", 0), (assign, ":place", 0), (try_end),
    (assign, reg0, ":place"),
  ]),

  # Native puts the player into the place he visits: his party is attached to it, so nobody sees an icon and the place
  # counts his men. While it is besieged or raided he only stands there, or the battles of the computer would take his
  # men. He comes out at the gate. INPUT: player, party
  ("coop_war_inside", [
    (store_script_param, ":player", 1),
    (store_script_param, ":pp", 2),
    (call_script, "script_coop_war_place", ":player", ":pp"),
    (assign, ":place", reg0),
    (party_get_slot, ":was", ":pp", slot_party_coop_inside),
    (set_fixed_point_multiplier, 100),
    (try_begin),
      (gt, ":place", 0),
      (try_begin), # straight from one place into another one
        (gt, ":was", 0), (neq, ":was", ":place"),
        (call_script, "script_coop_place_leave", ":pp"),
        (assign, ":was", 0),
      (try_end),
      (try_begin),
        (eq, ":was", 0),
        (party_get_position, pos61, ":pp"),
        (position_get_x, ":x", pos61), (position_get_y, ":y", pos61),
        (party_set_slot, ":pp", slot_party_coop_gate_x, ":x"),
        (party_set_slot, ":pp", slot_party_coop_gate_y, ":y"),
      (try_end),
      (party_set_slot, ":pp", slot_party_coop_inside, ":place"),
      (store_sub, ":center", ":place", 1),
      (party_get_position, pos61, ":center"),
      (position_get_x, ":x", pos61), (position_get_y, ":y", pos61),
      (party_set_slot, ":pp", slot_party_coop_lock_x, ":x"), # every lock of the menus holds him here
      (party_set_slot, ":pp", slot_party_coop_lock_y, ":y"),
      (assign, ":attach", 1),
      (try_begin),
        (this_or_next|party_slot_ge, ":center", slot_center_is_besieged_by, 1),
        (this_or_next|party_slot_ge, ":center", slot_party_coop_battle, 1),
        (party_slot_eq, ":center", slot_village_state, svs_being_raided),
        (assign, ":attach", 0),
      (try_end),
      (party_get_attached_to, ":host", ":pp"),
      (try_begin),
        (ge, ":host", 0),
        (this_or_next|eq, ":attach", 0),
        (neq, ":host", ":center"),
        (party_detach, ":pp"),
        (assign, ":host", -1),
      (try_end),
      (try_begin),
        (eq, ":attach", 1),
        (try_begin),
          (lt, ":host", 0),
          (party_set_position, ":pp", pos61),
          (party_attach_to_party, ":pp", ":center"),
        (try_end),
      (else_try),
        (party_get_position, pos62, ":pp"),
        (position_get_x, ":cx", pos62), (position_get_y, ":cy", pos62),
        (this_or_next|neq, ":x", ":cx"),
        (neq, ":y", ":cy"),
        (party_set_position, ":pp", pos61),
      (try_end),
    (else_try),
      (gt, ":was", 0),
      (call_script, "script_coop_place_leave", ":pp"),
    (try_end),
  ]),

  # Out of the place, whatever ended the stay: menu, battle, lost connection, loaded game. An attached party does not
  # move, so this runs everywhere. INPUT: player party
  ("coop_place_leave", [
    (store_script_param_1, ":pp"),
    (try_begin),
      (gt, ":pp", 0),
      (party_is_active, ":pp"),
      (party_get_attached_to, ":host", ":pp"),
      (try_begin), (ge, ":host", 0), (party_detach, ":pp"), (try_end),
      (party_get_slot, ":was", ":pp", slot_party_coop_inside),
      (gt, ":was", 0),
      (party_set_slot, ":pp", slot_party_coop_inside, 0),
      (party_slot_eq, ":pp", slot_party_coop_captive, 0),
      (set_fixed_point_multiplier, 100),
      # The gate he came in by. Who was already standing in the middle (freed there, back from a battle there) has none.
      (call_script, "script_coop_gate_find", ":pp", ":was"),
      (party_get_slot, ":x", ":pp", slot_party_coop_gate_x),
      (party_get_slot, ":y", ":pp", slot_party_coop_gate_y),
      (store_sub, ":center", ":was", 1),
      (try_begin), # right at its side, in the direction he came from
        (is_between, ":center", centers_begin, centers_end),
        (party_get_position, pos62, ":center"),
        (position_get_x, ":cx", pos62), (position_get_y, ":cy", pos62),
        (init_position, pos62), (position_set_x, pos62, ":cx"), (position_set_y, pos62, ":cy"),
        (init_position, pos61), (position_set_x, pos61, ":x"), (position_set_y, pos61, ":y"),
        (get_distance_between_positions, ":length", pos61, pos62),
        (gt, ":length", coop_gate_out),
        (val_sub, ":x", ":cx"), (val_mul, ":x", coop_gate_out), (val_div, ":x", ":length"), (val_add, ":x", ":cx"),
        (val_sub, ":y", ":cy"), (val_mul, ":y", coop_gate_out), (val_div, ":y", ":length"), (val_add, ":y", ":cy"),
      (try_end),
      (store_application_time, ":quiet"), (val_add, ":quiet", coop_bump_leave_ms),
      (try_begin), # who stands at the gate does not stop him at once
        (neg|party_slot_ge, ":pp", slot_party_coop_interact_cd, ":quiet"), (party_set_slot, ":pp", slot_party_coop_interact_cd, ":quiet"),
      (try_end),
      (party_set_slot, ":pp", slot_party_coop_lock_x, ":x"),
      (party_set_slot, ":pp", slot_party_coop_lock_y, ":y"),
      (init_position, pos61),
      (position_set_x, pos61, ":x"), (position_set_y, pos61, ":y"),
      (party_set_position, ":pp", pos61),
    (try_end),
  ]),

  # 248: wounded men of the parties a player sees, and whether they still ride with another lord.
  ("coop_war_wound_tick", _PLAYERS_END + [
    (store_application_time, ":now"),
    (try_begin),
      (store_sub, ":since", ":now", "$g_coop_wound_ms"),
      (this_or_next|lt, ":since", 0),
      (ge, ":since", coop_wound_tick_ms),
      (assign, "$g_coop_wound_ms", ":now"),
      (store_sub, "$g_coop_wound_near", 1, "$g_coop_wound_near"), # the parties close by and those far away take turns
      (val_clamp, "$g_coop_wound_near", 0, 2),
      (try_for_players, ":player", 1),
        (player_is_active, ":player"),
        (player_slot_ge, ":player", slot_player_coop_state, coop_state_hello_ok),
        (player_get_party_id, ":pp", ":player"),
        (gt, ":pp", 0),
        (party_is_active, ":pp"),
        (assign, ":rows", 0), (assign, ":far_next", 0), (assign, ":far_last", 0),
        (assign, ":cursor_slot", slot_player_coop_wound_cursor), # v54b: one for each player
        (try_begin), (eq, "$g_coop_wound_near", 1), (assign, ":cursor_slot", slot_player_coop_wound_close), (try_end),
        (player_get_slot, ":cursor", ":player", ":cursor_slot"),
        # COOP v54: rolling cursor, so no lord stays stuck on a client. v66: the near ones too, a crowd has more than one message.
        (try_for_parties, ":party"), # first the number of rows, the message starts with it
          (gt, ":party", ":cursor"),
          (lt, ":rows", coop_wound_rows),
          (call_script, "script_cf_coop_war_seen", ":party", ":pp"),
          (troop_set_slot, "trp_temp_array_a", ":rows", ":party"),
          (val_add, ":rows", 1),
          (try_begin), (gt, ":party", ":far_next"), (assign, ":far_next", ":party"), (try_end),
        (try_end),
        (try_begin),
          (lt, ":rows", coop_wound_rows),
          (assign, ":far_next", 0),
          (gt, ":cursor", 0),
          (try_for_parties, ":party"),
            (le, ":party", ":cursor"),
            (lt, ":rows", coop_wound_rows),
            (call_script, "script_cf_coop_war_seen", ":party", ":pp"),
            (troop_set_slot, "trp_temp_array_a", ":rows", ":party"),
            (val_add, ":rows", 1),
          (try_end),
        (try_end),
        # v66: a row says how many are hurt in all, so a party whose stacks have no room waits for the next message.
        (assign, ":budget", coop_wound_budget), (assign, ":fits", 0), (assign, ":full", 0),
        (try_for_range, ":row", 0, ":rows"),
          (eq, ":full", 0),
          (troop_get_slot, ":party", "trp_temp_array_a", ":row"),
          (party_get_num_companion_stacks, ":n", ":party"),
          (assign, ":hurt", 0),
          (try_for_range, ":i", 0, ":n"),
            (lt, ":hurt", coop_wound_stacks),
            (party_stack_get_num_wounded, ":wounded", ":party", ":i"),
            (gt, ":wounded", 0),
            (party_stack_get_troop_id, ":troop", ":party", ":i"),
            (neg|troop_is_hero, ":troop"),
            (val_add, ":hurt", 1),
          (try_end),
          (try_begin),
            (le, ":hurt", ":budget"),
            (val_sub, ":budget", ":hurt"), (val_add, ":fits", 1), (assign, ":far_last", ":party"),
          (else_try),
            (assign, ":full", 1), (assign, ":far_next", ":far_last"),
          (try_end),
        (try_end),
        (assign, ":rows", ":fits"),
        (player_set_slot, ":player", ":cursor_slot", ":far_next"),
        (gt, ":rows", 0),
        (multiplayer_message_init, coop_msg_reg), (multiplayer_message_put_int, coop_msg_reg, 0, coop_bits_wse2_pad),
        (multiplayer_message_put_int, coop_msg_reg, ":rows", 8),
        (assign, ":budget", coop_wound_budget),
        (try_for_range, ":row", 0, ":rows"),
          (troop_get_slot, ":party", "trp_temp_array_a", ":row"),
          (call_script, "script_coop_war_loosen", ":party"),
          (party_get_attached_to, ":host", ":party"),
          (val_add, ":host", 1), (val_max, ":host", 0), # host + 1, 0 = rides alone
          (try_begin),
            # A captured player rides inside his captor. Only the clients attach him: here he keeps a party of his own,
            # or his men would fight and die in the battles of the captor.
            (eq, ":host", 0),
            (is_between, ":party", "p_coop_player_00", ":pl_end"),
            (party_get_slot, ":captor", ":party", slot_party_coop_captive),
            (gt, ":captor", 1),
            (store_add, ":host", ":captor", coop_wound_captive), # captor + 1 as well
          (else_try), # v54d
            (is_between, ":party", "p_coop_player_00", ":pl_end"),
            (party_slot_eq, ":party", slot_party_coop_player, 0), (party_slot_eq, ":party", slot_party_coop_battle, 0),
            (val_add, ":host", coop_wound_away),
          (try_end),
          (party_get_num_companion_stacks, ":n", ":party"),
          (assign, ":hurt", 0),
          (try_for_range, ":i", 0, ":n"),
            (lt, ":hurt", coop_wound_stacks),
            (lt, ":hurt", ":budget"),
            (party_stack_get_num_wounded, ":wounded", ":party", ":i"),
            (gt, ":wounded", 0),
            (party_stack_get_troop_id, ":troop", ":party", ":i"),
            (neg|troop_is_hero, ":troop"),
            (val_add, ":hurt", 1),
          (try_end),
          (val_sub, ":budget", ":hurt"),
          (multiplayer_message_put_int, coop_msg_reg, ":party", 16),
          (multiplayer_message_put_int, coop_msg_reg, ":host", 16),
          (multiplayer_message_put_int, coop_msg_reg, ":hurt", coop_wound_bits),
          (try_for_range, ":i", 0, ":n"),
            (gt, ":hurt", 0),
            (party_stack_get_num_wounded, ":wounded", ":party", ":i"),
            (gt, ":wounded", 0),
            (party_stack_get_troop_id, ":troop", ":party", ":i"),
            (neg|troop_is_hero, ":troop"),
            (val_sub, ":hurt", 1),
            (val_min, ":wounded", 1023),
            (multiplayer_message_put_int, coop_msg_reg, ":troop", coop_bits_troop),
            (multiplayer_message_put_int, coop_msg_reg, ":wounded", coop_bits_count),
          (try_end),
        (try_end),
        (multiplayer_send_composite_message_to_player, ":player", coop_ev_s2c_wounded, coop_msg_reg),
      (try_end),
    (try_end),
  ]),

  # INPUT: party, player party
  ("cf_coop_war_seen", [
    (store_script_param, ":party", 1),
    (store_script_param, ":pp", 2),
    (gt, ":party", 0),
    (neg|is_between, ":party", centers_begin, centers_end),
    (store_distance_to_party_from_party, ":distance", ":party", ":pp"),
    (assign, ":from", 0), (assign, ":to", coop_wound_see_dist + 1),
    (try_begin), (eq, "$g_coop_wound_near", 0), (assign, ":from", coop_wound_see_dist + 1), (assign, ":to", coop_wound_far_dist), (try_end),
    (is_between, ":distance", ":from", ":to"),
  ] + _PLAYERS_END + [
    (assign, ":tell", 0),
    (try_begin),
      (this_or_next|is_between, ":party", "p_coop_player_00", ":pl_end"),
      (party_slot_eq, ":party", slot_party_type, spt_kingdom_hero_party),
      (assign, ":tell", 1),
    (else_try),
      (ge, ":party", ":pl_end"),
      (try_begin), (party_get_attached_to, ":host", ":party"), (ge, ":host", 0), (assign, ":tell", 1), (try_end), # v66: nobody can click him
      (party_get_num_companion_stacks, ":n", ":party"),
      (try_for_range, ":i", 0, ":n"),
        (party_stack_get_num_wounded, ":wounded", ":party", ":i"),
        (gt, ":wounded", 0),
        (assign, ":tell", 1),
      (try_end),
    (try_end),
    (eq, ":tell", 1),
  ]),
]

# ---------------------------------------------------------------- characters, both servers
# h1_<uid>_* = a player, h0_<troop>_* = a companion or a lord. All skills travel in one loop, also those added later.
def _hk(name, k=None):
  """Key of one value of a hero. ":kind", ":id" and the index say which."""
  out = [(assign, reg24, ":kind"), (assign, reg22, ":id")]
  if k is not None:
    out.append((assign, reg23, k))
  return out + [(str_store_string, s51, "@h{reg24}_{reg22}_" + name + ("{reg23}" if k is not None else ""))]


_HERO_ROWS = (("at", 4), ("sk", coop_skill_count), ("wp", 6), ("eq", 9), ("md", 9))
_HERO_ID = [(store_script_param, ":d", 1), (store_script_param, ":kind", 2), (store_script_param, ":id", 3)]


def _raise(read, change):
  """Brings a value of a troop to the wanted one."""
  return [
    (store_script_param, ":troop", 1),
    (store_script_param, ":k", 2),
    (store_script_param, ":want", 3),
    (try_begin),
      (gt, ":troop", 0),
      (ge, ":want", 0),
      read,
      (store_sub, ":more", ":want", ":have"),
      (neq, ":more", 0),
      (change, ":troop", ":k", ":more"),
    (try_end),
  ]


_heroes = [
  ("coop_hero_attribute", _raise((store_attribute_level, ":have", ":troop", ":k"), troop_raise_attribute)),
  ("coop_hero_skill", _raise((store_skill_level, ":have", ":k", ":troop"), troop_raise_skill)),
  ("coop_hero_proficiency", _raise((store_proficiency_level, ":have", ":troop", ":k"), troop_raise_proficiency_linear)),

  # INPUT: troop, level
  ("coop_hero_level", [
    (store_script_param, ":troop", 1),
    (store_script_param, ":want", 2),
    (try_begin),
      (gt, ":troop", 0),
      (store_character_level, ":have", ":troop"),
      (gt, ":want", ":have"),
      (get_level_boundary, ":goal", ":want"),
      (troop_get_xp, ":xp", ":troop"),
      (store_sub, ":more", ":goal", ":xp"),
      (gt, ":more", 0),
      (set_show_messages, 0), # nobody has gained a level here
      ] + coop_add_xp(":more", ":troop") + [
      (set_show_messages, 1),
    (try_end),
  ]),

  # Campaign: writes a character into the battle file. INPUT: dict, kind, id, troop
  ("coop_hero_pack", _HERO_ID + [
    (store_script_param, ":troop", 4),
    (store_character_level, ":value", ":troop"),
  ] + _hk("lv") + [(dict_set_int, ":d", s51, ":value"),
    (store_troop_health, ":value", ":troop"),
    (val_clamp, ":value", 1, 101),
  ] + _hk("hp") + [(dict_set_int, ":d", s51, ":value"),
    (try_for_range, ":k", 0, 4),
      (store_attribute_level, ":value", ":troop", ":k"),
  ] + _hk("at", ":k") + [(dict_set_int, ":d", s51, ":value"),
    (try_end),
    (try_for_range, ":k", 0, coop_skill_count),
      (store_skill_level, ":value", ":k", ":troop"),
  ] + _hk("sk", ":k") + [(dict_set_int, ":d", s51, ":value"),
    (try_end),
    (try_for_range, ":k", 0, 6),
      (store_proficiency_level, ":value", ":troop", ":k"),
  ] + _hk("wp", ":k") + [(dict_set_int, ":d", s51, ":value"),
    (try_end),
    (try_for_range, ":k", 0, 9),
      (troop_get_inventory_slot, ":value", ":troop", ":k"),
  ] + _hk("eq", ":k") + [(dict_set_int, ":d", s51, ":value"),
      (assign, ":modifier", 0),
      (try_begin), (gt, ":value", 0), (troop_get_inventory_slot_modifier, ":modifier", ":troop", ":k"), (try_end),
  ] + _hk("md", ":k") + [(dict_set_int, ":d", s51, ":modifier"),
    (try_end),
  ]),

  # Battle server: a party came later, take its character over from the new file. INPUT: from, to, kind, id
  ("coop_hero_copy", [
    (store_script_param, ":from", 1), (store_script_param, ":d", 2),
    (store_script_param, ":kind", 3), (store_script_param, ":id", 4),
  ] + [op for name in ("lv", "hp") for op in _hk(name) + [
    (dict_get_int, ":value", ":from", s51, -1), (dict_set_int, ":d", s51, ":value")]]
    + [op for name, n in _HERO_ROWS for op in [(try_for_range, ":k", 0, n)] + _hk(name, ":k") + [
      (dict_get_int, ":value", ":from", s51, -1), (dict_set_int, ":d", s51, ":value"),
    (try_end)]]),

  # Battle server: makes a troop the character of the file. INPUT: dict, kind, id, troop
  ("coop_hero_apply", _HERO_ID + [
    (store_script_param, ":troop", 4),
  ] + _hk("lv") + [
    (dict_get_int, ":level", ":d", s51, -1),
    (try_begin),
      (ge, ":level", 0),
      (call_script, "script_coop_hero_level", ":troop", ":level"),
      (try_for_range, ":k", 0, 4),
  ] + _hk("at", ":k") + [(dict_get_int, ":want", ":d", s51, -1),
        (call_script, "script_coop_hero_attribute", ":troop", ":k", ":want"),
      (try_end),
      (try_for_range, ":k", 0, coop_skill_count),
  ] + _hk("sk", ":k") + [(dict_get_int, ":want", ":d", s51, -1),
        (call_script, "script_coop_hero_skill", ":troop", ":k", ":want"),
      (try_end),
      (try_for_range, ":k", 0, 6),
  ] + _hk("wp", ":k") + [(dict_get_int, ":want", ":d", s51, -1),
        (call_script, "script_coop_hero_proficiency", ":troop", ":k", ":want"),
      (try_end),
      (eq, ":kind", 0), # a player gets his things when he is born
      (try_for_range, ":k", 0, 9),
  ] + _hk("eq", ":k") + [(dict_get_int, ":item", ":d", s51, -1),
        (try_begin), (le, ":item", 0), (assign, ":item", -1), (try_end),
        (troop_set_inventory_slot, ":troop", ":k", ":item"),
        (gt, ":item", 0),
  ] + _hk("md", ":k") + [(dict_get_int, ":modifier", ":d", s51, 0),
        (val_max, ":modifier", 0),
        (troop_set_inventory_slot_modifier, ":troop", ":k", ":modifier"),
      (try_end),
    (try_end),
  ]),

  # Battle server: health on the map and the quality of the things in hand. INPUT: dict, kind, id, agent
  ("coop_hero_born", _HERO_ID + [
    (store_script_param, ":agent", 4),
  ] + _hk("hp") + [
    (dict_get_int, ":health", ":d", s51, -1),
    (try_begin),
      (is_between, ":health", 1, 101),
      (agent_set_hit_points, ":agent", ":health", 0),
    (try_end),
    (try_begin),
      (eq, ":kind", 1),
      (try_for_range, ":k", 0, 8),
  ] + _hk("md", ":k") + [
        (dict_get_int, ":modifier", ":d", s51, 0),
        (gt, ":modifier", 0),
        (agent_get_item_slot, ":item", ":agent", ":k"),
        (gt, ":item", 0),
        (agent_set_item_slot_modifier, ":agent", ":k", ":modifier"),
      (try_end),
    (try_end),
  ]),

  # All heroes of a party. INPUT: party row
  ("coop_hero_party", [
    (store_script_param_1, ":i"),
  ] + _key("@p{reg20}_n", j=0) + [
    (dict_get_int, ":sn", "$g_coop_btl_dict", s51, 0),
    (try_for_range, ":j", 0, ":sn"),
  ] + _key("@p{reg20}_s{reg21}_t") + [
      (dict_get_int, ":troop", "$g_coop_btl_dict", s51, -1),
      (gt, ":troop", 0),
      (troop_is_hero, ":troop"),
      (call_script, "script_coop_hero_apply", "$g_coop_btl_dict", 0, ":troop", ":troop"),
    (try_end),
  ]),

  # Battle server: how healthy did the companions and lords come out of it? INPUT: party row or -1 for everybody
  ("coop_hero_healths", [
    (store_script_param_1, ":row"),
    (assign, ":kind", 0),
    (try_for_agents, ":agent"),
      (agent_is_active, ":agent"),
      (agent_is_human, ":agent"),
      (agent_is_alive, ":agent"),
      (agent_is_non_player, ":agent"),
      (agent_get_troop_id, ":id", ":agent"),
      (troop_is_hero, ":id"),
      (this_or_next|eq, ":row", -1),
      (agent_slot_eq, ":agent", slot_agent_coop_party_idx, ":row"),
      (store_agent_hit_points, ":health", ":agent", 0),
      (val_clamp, ":health", 1, 101),
  ] + _hk("end") + [
      (dict_set_int, "$g_coop_btl_res_dict", s51, ":health"),
    (try_end),
  ]),

  # Battle server: a companion or lord brought somebody down. INPUT: killer
  ("coop_hero_kill", [
    (store_script_param_1, ":killer"),
    (try_begin),
      (ge, ":killer", 0),
      (agent_is_active, ":killer"),
      (agent_is_human, ":killer"),
      (agent_is_non_player, ":killer"),
      (agent_get_troop_id, ":id", ":killer"),
      (troop_is_hero, ":id"),
      (assign, ":kind", 0),
  ] + _hk("kills") + [
      (dict_get_int, ":value", "$g_coop_btl_res_dict", s51, 0),
      (val_add, ":value", 1),
      (dict_set_int, "$g_coop_btl_res_dict", s51, ":value"),
    (try_end),
  ]),

  # Campaign: health and experience come home. INPUT: result, troop, 1 = he fell
  ("coop_hero_home", [
    (store_script_param, ":d", 1),
    (store_script_param, ":id", 2),
    (store_script_param, ":fell", 3),
    (try_begin),
      (gt, ":id", 0),
      (troop_is_hero, ":id"),
      (assign, ":kind", 0),
      (try_begin),
        (eq, ":fell", 0), # who fell got his ten percent already
  ] + _hk("end") + [
        (dict_get_int, ":health", ":d", s51, -1),
        (is_between, ":health", 1, 101),
        (troop_set_health, ":id", ":health"),
      (try_end),
      (try_begin),
        (is_between, ":id", companions_begin, companions_end),
        (call_script, "script_coop_practice_home", ":d", 0, ":id", ":id", -1),
      (try_end),
  ] + _hk("kills") + [
      (dict_get_int, ":kills", ":d", s51, 0),
      (gt, ":kills", 0),
      (val_mul, ":kills", 35), # as for the player
  ] + _hk("kxp") + [
      (dict_get_int, ":kills", ":d", s51, ":kills"),
      (call_script, "script_coop_give_xp", ":id", ":kills"),
    (try_end),
  ]),

  # Native party_add_xp: the companions learn from a victory as well. INPUT: party, experience of the player
  ("coop_hero_share", [
    (store_script_param, ":party", 1),
    (store_script_param, ":xp", 2),
    (val_div, ":xp", 4),
    (party_get_num_companion_stacks, ":n", ":party"),
    (try_for_range, ":i", 0, ":n"),
      (gt, ":xp", 0),
      (party_stack_get_troop_id, ":troop", ":party", ":i"),
      (is_between, ":troop", companions_begin, companions_end),
      (call_script, "script_coop_give_xp", ":troop", ":xp"),
    (try_end),
  ]),
]

_map = [
  # The engine treats every player party like the single one if it knows three things about it.
  # Every campaign hour and after every load, so old saves get it as well.
  ("coop_war_player_parties", [
    (try_for_range, ":i", 0, coop_max_players),
      (store_add, ":party", "p_coop_player_00", ":i"),
      (party_slot_ge, ":party", slot_party_coop_owner_uid, 1),
      (store_add, ":troop", "trp_coop_player_00", ":i"),
      (party_set_aggressiveness, ":party", 8), # p_main_party has this from a new game on. Others flee from it
      (troop_set_slot, ":troop", slot_troop_leaded_party, ":party"), # who follows a marshal looks here
      # Native simple trigger "Update how good a target player is for bandits"
      (store_troop_gold, ":value", ":troop"),
      (troop_get_inventory_capacity, ":size", ":troop"),
      (try_for_range, ":k", 0, ":size"),
        (troop_get_inventory_slot, ":item", ":troop", ":k"),
        (is_between, ":item", trade_goods_begin, trade_goods_end),
        (store_item_value, ":price", ":item"),
        (val_add, ":value", ":price"),
      (try_end),
      (store_div, ":attraction", ":value", 100), # 10000 denars = excellent target
      (val_clamp, ":attraction", 0, 101),
      (party_set_bandit_attraction, ":party", ":attraction"),
    (try_end),
  ]),

  # The engine asks this for every pair of parties in sight. Nobody sees a player who is in a battle, inside a place,
  # in a menu or a talk, or who just came out of a fight.
  ("game_check_party_sees_party", [
    (store_script_param, ":seer", 1),
    (store_script_param, ":seen", 2),
    (assign, ":sees", 1),
    (try_begin),
      (store_add, ":end", "p_coop_player_00", coop_max_players),
      (is_between, ":seen", "p_coop_player_00", ":end"),
      (multiplayer_is_campaign),
      (multiplayer_is_server),
      (neq, ":seer", ":seen"),
      (assign, ":friend", 0),
      (try_begin), (is_between, ":seer", "p_coop_player_00", ":end"), (assign, ":friend", 1), (try_end),
      (this_or_next|eq, ":friend", 0), # friends see each other, but not through the walls of a town
      (party_slot_ge, ":seen", slot_party_coop_inside, 1),
      (assign, ":sees", 0),
      (eq, ":friend", 0),
      (party_get_slot, ":player", ":seen", slot_party_coop_player),
      (gt, ":player", 0),
      (val_sub, ":player", 1),
      (call_script, "script_cf_coop_def_prey", ":player"),
      (assign, ":sees", 1),
    (try_end),
    (set_trigger_result, ":sees"),
  ]),
]

# ---------------------------------------------------------------- battle server
def _men(dest):
  """Men of stack j in party i who wait and are not ordered yet."""
  return (_key("@p{reg20}_s{reg21}_rem") + [(dict_get_int, dest, "$g_coop_btl_dict", s51, 0)] +
          _key("@p{reg20}_s{reg21}_due") + [(dict_get_int, ":due", "$g_coop_btl_dict", s51, 0), (val_sub, dest, ":due")])


def _order(take):
  """Adds men of stack j to the wave."""
  return (_key("@p{reg20}_s{reg21}_due") + [
      (dict_get_int, ":due", "$g_coop_btl_dict", s51, 0),
      (val_add, ":due", take),
      (dict_set_int, "$g_coop_btl_dict", s51, ":due"),
      (val_add, "$g_coop_btl_wave_left", take)])


_PARTY = (_key("@p{reg20}_n", j=0) + [(dict_get_int, ":sn", "$g_coop_btl_dict", s51, 0)])
_OWN_SIDE = (_key("@p{reg20}_side", j=0) + [(dict_get_int, ":pside", "$g_coop_btl_dict", s51, 0), (eq, ":pside", ":side")])
_WAIT = (_key("@p{reg20}_wait", j=0) + [(dict_get_int, ":wait", "$g_coop_btl_dict", s51, 0)])

_waves = [
  # INPUT: side. OUTPUT: reg0 = men on their feet, reg1 = men in reserve, reg2 = reserve already ordered to the field
  ("coop_btl_side_count", [
    (store_script_param_1, ":side"),
    (assign, ":alive", 0),
    (try_for_agents, ":agent"),
      (agent_is_alive, ":agent"),
      (agent_is_human, ":agent"),
      (agent_get_team, ":team", ":agent"),
      (eq, ":team", ":side"),
      (agent_slot_eq, ":agent", slot_agent_is_running_away, 0),
      (agent_is_non_player, ":agent"), # players and their companions take no place from the soldiers
      (assign, ":counts", 1),
      (try_begin),
        (agent_get_group, ":chief", ":agent"),
        (ge, ":chief", 0),
        (agent_get_troop_id, ":troop", ":agent"),
        (troop_is_hero, ":troop"),
        (assign, ":counts", 0),
      (try_end),
      (eq, ":counts", 1),
      (val_add, ":alive", 1),
    (try_end),
    (assign, ":reserve", 0), (assign, ":ordered", 0),
    (try_for_range, ":i", 0, "$g_coop_btl_num_p"),
  ] + _OWN_SIDE + _WAIT + _PARTY + [
      (try_for_range, ":j", 0, ":sn"),
  ] + _men(":free") + [
        (val_add, ":reserve", ":free"),
        (val_add, ":reserve", ":due"),
        (eq, ":wait", 0),
        (val_add, ":ordered", ":due"),
      (try_end),
    (try_end),
    (assign, reg0, ":alive"), (assign, reg1, ":reserve"), (assign, reg2, ":ordered"),
  ]),

  # How many men of a side may stand on the field? Half of battle_size, more if the other side cannot fill its half.
  # INPUT: side. OUTPUT: reg0
  ("coop_btl_side_share", [
    (store_script_param_1, ":side"),
    (assign, ":size", "$g_coop_btl_size"), # [Coop] battle_size of the campaign server, in every battle
    (store_sub, ":other", 1, ":side"),
    (call_script, "script_coop_btl_side_count", ":other"),
    (store_sub, ":share", ":size", reg0),
    (val_sub, ":share", reg1),
    (store_div, ":half", ":size", 2),
    (val_max, ":share", ":half"),
    (assign, reg0, ":share"),
  ]),

  # A party sends men into the wave: its heroes first, then from every stack by its size.
  # INPUT: party row, men. OUTPUT: reg0 = men it sent
  ("coop_btl_wave_party", [
    (store_script_param, ":i", 1),
    (store_script_param, ":men", 2),
    (assign, ":left", ":men"),
    (assign, ":total", 0),
  ] + _PARTY + [
    (try_for_range, ":j", 0, ":sn"),
  ] + _men(":free") + [
      (gt, ":free", 0),
  ] + _key("@p{reg20}_s{reg21}_t") + [
      (dict_get_int, ":troop", "$g_coop_btl_dict", s51, -1),
      (gt, ":troop", 0),
      (try_begin),
        (troop_is_hero, ":troop"),
        (val_min, ":free", ":left"),
        (gt, ":free", 0),
        (val_sub, ":left", ":free"),
  ] + _order(":free") + [
      (else_try),
        (neg|troop_is_hero, ":troop"),
        (val_add, ":total", ":free"),
      (try_end),
    (try_end),
    (val_min, ":left", ":total"),
    (assign, ":sent", ":men"),
    (try_for_range, ":j", 0, ":sn"),
      (gt, ":left", 0),
  ] + _men(":free") + [
      (gt, ":free", 0),
  ] + _key("@p{reg20}_s{reg21}_t") + [
      (dict_get_int, ":troop", "$g_coop_btl_dict", s51, -1),
      (gt, ":troop", 0),
      (neg|troop_is_hero, ":troop"),
      (gt, ":total", 0),
      (store_mul, ":take", ":left", ":free"),
      (val_mul, ":take", 2),
      (val_add, ":take", ":total"),
      (store_mul, ":twice", ":total", 2),
      (val_div, ":take", ":twice"),
      (val_min, ":take", ":free"),
      (val_min, ":take", ":left"),
      (val_sub, ":total", ":free"),
      (gt, ":take", 0),
      (val_sub, ":left", ":take"),
  ] + _order(":take") + [
    (try_end),
    (assign, reg0, ":sent"),
  ]),

  # One wave for a side, shared by its parties according to the men they have left. INPUT: side, men
  ("coop_btl_wave_plan", [
    (store_script_param, ":side", 1),
    (store_script_param, ":men", 2),
    (try_for_range, ":row", 0, 5),
      (store_mul, ":slot", ":side", 10),
      (val_add, ":slot", ":row"),
      (val_add, ":slot", coop_war_row),
      (troop_set_slot, _T, ":slot", 0),
    (try_end),
    (assign, ":total", 0),
    (try_for_range, ":i", 0, "$g_coop_btl_num_p"),
  ] + _OWN_SIDE + _WAIT + [(eq, ":wait", 0)] + _PARTY + [
      (assign, ":own", 0),
      (try_for_range, ":j", 0, ":sn"),
  ] + _men(":free") + [
        (val_add, ":own", ":free"),
      (try_end),
      (store_add, ":slot", coop_war_row + 100, ":i"),
      (troop_set_slot, _T, ":slot", ":own"),
      (val_add, ":total", ":own"),
    (try_end),
    (val_min, ":men", ":total"),
    (try_for_range, ":i", 0, "$g_coop_btl_num_p"),
      (gt, ":men", 0),
      (gt, ":total", 0),
  ] + _OWN_SIDE + _WAIT + [
      (eq, ":wait", 0),
      (store_add, ":slot", coop_war_row + 100, ":i"),
      (troop_get_slot, ":own", _T, ":slot"),
      (gt, ":own", 0),
      (store_mul, ":take", ":men", ":own"),
      (val_mul, ":take", 2),
      (val_add, ":take", ":total"),
      (store_mul, ":twice", ":total", 2),
      (val_div, ":take", ":twice"),
      (val_max, ":take", 1), # a small party is there as well, its lord at least
      (val_min, ":take", ":own"),
      (val_min, ":take", ":men"),
      (val_sub, ":total", ":own"),
      (val_sub, ":men", ":take"),
      (call_script, "script_coop_btl_wave_party", ":i", ":take"),
    (try_end),
  ]),

  # The first men of both sides stand on the field before the players arrive.
  ("coop_btl_wave_open", [
    (try_for_range, ":slot", coop_war_row, coop_outer_row + 40),
      (troop_set_slot, _T, ":slot", 0),
    (try_end),
    (try_for_range, ":slot", coop_foe_row, coop_foe_row + 6), (troop_set_slot, _T, ":slot", 0), (try_end), # v66: nobody of the last battle
    (assign, "$g_coop_btl_wave_left", 0),
    (assign, "$g_coop_btl_wave_no_0", 0),
    (assign, "$g_coop_btl_wave_no_1", 0),
    (assign, "$g_coop_btl_fight_ms", 0),
    (store_application_time, ":now"),
    (assign, "$g_coop_btl_wave_look_ms", ":now"),
    (assign, "$g_coop_btl_wave_ms_0", ":now"),
    (assign, "$g_coop_btl_wave_ms_1", ":now"),
    (try_for_range, ":side", 0, 2),
      (call_script, "script_coop_btl_side_share", ":side"),
      (call_script, "script_coop_btl_wave_plan", ":side", reg0),
    (try_end),
  ]),

  # Native add_reinforcements_to_entry: looks once per second, nothing in the first 10 seconds, at least 5 seconds
  # between two waves (defenders of a wall 3), and only when the side is down to half. Then all of them at once.
  ("coop_btl_wave_look", [
    (store_script_param_1, ":now"),
    (try_begin),
      (gt, "$g_coop_btl_fight_ms", 0),
      (store_sub, ":fought", ":now", "$g_coop_btl_fight_ms"),
      (ge, ":fought", coop_wave_first_ms),
      (try_for_range, ":side", 0, 2),
        (assign, ":last", "$g_coop_btl_wave_ms_0"),
        (assign, ":gap", coop_wave_gap_ms),
        (try_begin),
          (eq, ":side", 1),
          (assign, ":last", "$g_coop_btl_wave_ms_1"),
          (eq, "$g_coop_btl_is_siege", 1),
          (assign, ":gap", coop_wave_gap_wall_ms),
        (try_end),
        (store_sub, ":since", ":now", ":last"),
        (ge, ":since", ":gap"),
        (call_script, "script_coop_btl_side_count", ":side"),
        (store_add, ":men", reg0, reg2),
        (gt, reg1, reg2), # somebody is left
        (call_script, "script_coop_btl_side_share", ":side"),
        (assign, ":share", reg0),
        (store_mul, ":twice", ":men", 2),
        (lt, ":twice", ":share"),
        (store_sub, ":room", ":share", ":men"),
        (call_script, "script_coop_btl_wave_plan", ":side", ":room"),
        (try_begin),
          (eq, ":side", 0),
          (assign, "$g_coop_btl_wave_ms_0", ":now"),
          (val_add, "$g_coop_btl_wave_no_0", 1),
        (else_try),
          (assign, "$g_coop_btl_wave_ms_1", ":now"),
          (val_add, "$g_coop_btl_wave_no_1", 1),
        (try_end),
      (try_end),
    (try_end),
  ]),

  # A party that came later: its fair part of the side takes the field at once, next to its player.
  # INPUT: party row, side, 1 = a player leads it
  ("coop_btl_wave_join", [
    (store_script_param, ":i", 1),
    (store_script_param, ":side", 2),
    (store_script_param, ":is_player", 3),
    (assign, ":own", 0), (assign, ":heroes", 0),
  ] + _PARTY + [
    (try_for_range, ":j", 0, ":sn"),
  ] + _men(":free") + [
      (val_add, ":own", ":free"),
  ] + _key("@p{reg20}_s{reg21}_t") + [
      (dict_get_int, ":troop", "$g_coop_btl_dict", s51, -1),
      (gt, ":troop", 0),
      (troop_is_hero, ":troop"),
      (val_add, ":heroes", ":free"),
    (try_end),
    (try_begin),
      (gt, ":own", 0),
      (call_script, "script_coop_btl_side_count", ":side"),
      (assign, ":alive", reg0), (assign, ":all", reg1), (assign, ":ordered", reg2),
      (val_add, ":all", ":alive"),
      (val_max, ":all", 1),
      (call_script, "script_coop_btl_side_share", ":side"),
      (assign, ":share", reg0),
      (store_sub, ":room", ":share", ":alive"),
      (val_sub, ":room", ":ordered"),
      (val_max, ":room", 0),
      # "His own part, the rest comes as waves" for a lord. A player brings all for whom there is room.
      (try_begin),
        (eq, ":is_player", 0),
        (store_mul, ":fair", ":share", ":own"),
        (val_div, ":fair", ":all"),
        (val_max, ":fair", 5),
        (val_min, ":room", ":fair"),
      (try_end),
      (val_add, ":room", ":heroes"), # a leader never waits for a place
      (val_min, ":room", ":own"),
      (gt, ":room", 0),
      (try_begin),
        (eq, ":is_player", 1),
        (store_application_time, ":now"),
  ] + _key("@p{reg20}_wait", j=0) + [
        (dict_set_int, "$g_coop_btl_dict", s51, ":now"),
      (try_end),
      (call_script, "script_coop_btl_wave_party", ":i", ":room"),
    (try_end),
  ]),

  # Where does the next man stand? pos51 = the player of a party that came later.
  # INPUT: side, troop, party row, 1 = next to pos51 / 2 = outside the walls. OUTPUT: pos50
  ("coop_btl_wave_place", [
    (store_script_param, ":side", 1),
    (store_script_param, ":troop", 2),
    (store_script_param, ":i", 3),
    (store_script_param, ":near", 4),
    (set_fixed_point_multiplier, 100),
    (assign, ":kind", 0), # 0 foot, 1 archers, 2 horse
    (try_begin),
      (troop_is_guarantee_horse, ":troop"),
      (assign, ":kind", 2),
    (else_try),
      (troop_is_guarantee_ranged, ":troop"),
      (assign, ":kind", 1),
    (try_end),
    (store_mul, ":base", ":side", 10),
    (val_add, ":base", coop_war_row),
    (try_begin),
      (eq, ":near", 1),
      (store_add, ":base", coop_war_row + 50, ":i"),
  ] + _row(":k", ":base") + [
      (copy_position, pos50, pos51),
      (store_mod, ":dx", ":k", 8),
      (val_mul, ":dx", 150),
      (val_sub, ":dx", 525),
      (store_div, ":dy", ":k", 8),
      (val_mul, ":dy", -180),
      (val_sub, ":dy", 250),
    (else_try),
      (eq, ":near", 2),
      (store_add, ":base", coop_outer_row, ":side"),
  ] + _row(":k", ":base") + [
      (val_add, ":k", 10), # behind the players
      (call_script, "script_coop_btl_outer_place", ":side", ":k"),
      (assign, ":dx", 0), (assign, ":dy", 0),
    (else_try),
      (eq, "$g_coop_btl_is_siege", 1),
      (eq, ":side", 1),
      (call_script, "script_coop_btl_siege_entry", ":troop"), # pos50
      (assign, ":dx", 0), (assign, ":dy", 0),
    (else_try),
      (neq, "$g_coop_btl_field", coop_field_open),
      (eq, "$g_coop_btl_is_siege", 0),
  ] + _row(":k", ":base") + [
      (val_add, ":k", 5), # behind the players
      (call_script, "script_coop_btl_field_entry", ":side", ":k"),
      (assign, ":dx", 0), (assign, ":dy", 0),
    (else_try),
      (entry_point_get_position, pos50, 0),
      (try_begin),
        (eq, ":side", 1),
        (entry_point_get_position, pos50, 32),
        (position_get_x, ":x", pos50),
        (position_get_y, ":y", pos50),
        (eq, ":x", 0),
        (eq, ":y", 0),
        (entry_point_get_position, pos50, 16),
      (try_end),
      (try_begin), (eq, "$g_coop_btl_is_siege", 1), (assign, ":kind", 0), (try_end), # one column before the ladders
      (val_add, ":base", ":kind"),
  ] + _row(":k", ":base") + [
      (try_begin),
        (eq, ":kind", 2), # on both wings
        (store_mod, ":wing", ":k", 2),
        (val_div, ":k", 2),
        (assign, ":cols", 6), (assign, ":first", 1600),
        (try_begin), (gt, "$g_coop_btl_size", 300), (assign, ":cols", 12), (assign, ":first", 2900), (try_end), # v66: broader, not deeper
        (store_mod, ":dx", ":k", ":cols"),
        (val_mul, ":dx", 220),
        (val_add, ":dx", ":first"),
        (try_begin), (eq, ":wing", 1), (val_mul, ":dx", -1), (try_end),
        (store_div, ":dy", ":k", ":cols"), (val_mod, ":dy", 25),
        (val_mul, ":dy", -300),
        (val_sub, ":dy", 220),
      (else_try),
        (assign, ":cols", 16), (assign, ":first", 1200),
        (try_begin), (gt, "$g_coop_btl_size", 300), (eq, "$g_coop_btl_is_siege", 0), (assign, ":cols", 32), (assign, ":first", 2480), (try_end),
        (store_mod, ":dx", ":k", ":cols"),
        (val_mul, ":dx", 160),
        (val_sub, ":dx", ":first"),
        (store_div, ":dy", ":k", ":cols"), (val_mod, ":dy", 25),
        (val_mul, ":dy", -180),
        (try_begin),
          (eq, ":kind", 1), # archers before the line
          (val_mul, ":dy", -1),
          (val_add, ":dy", 500),
        (else_try),
          (val_sub, ":dy", 220),
        (try_end),
      (try_end),
    (try_end),
    (try_begin),
      (this_or_next|neq, ":dx", 0),
      (neq, ":dy", 0),
      (position_move_x, pos50, ":dx"),
      (position_move_y, pos50, ":dy"),
      (try_begin), # v66: nobody is born beyond the edge of the field
        (get_scene_boundaries, pos53, pos54),
        (position_get_x, ":min_x", pos53), (position_get_y, ":min_y", pos53),
        (position_get_x, ":max_x", pos54), (position_get_y, ":max_y", pos54),
        (val_add, ":min_x", 1500), (val_add, ":min_y", 1500), (val_sub, ":max_x", 1500), (val_sub, ":max_y", 1500),
        (lt, ":min_x", ":max_x"), (lt, ":min_y", ":max_y"),
        (position_get_x, ":x", pos50), (position_get_y, ":y", pos50),
        (val_clamp, ":x", ":min_x", ":max_x"), (val_clamp, ":y", ":min_y", ":max_y"),
        (position_set_x, pos50, ":x"), (position_set_y, pos50, ":y"),
      (try_end),
      (position_set_z_to_ground_level, pos50),
    (try_end),
  ]),

  # Brings the ordered men onto the field, a few in each frame so that nobody notices.
  ("coop_btl_wave_spawn", [
    (store_application_time, ":now"),
    (assign, ":budget", coop_wave_batch),
    (assign, ":still", 0),
    (set_fixed_point_multiplier, 100),
    (try_for_range, ":i", 0, "$g_coop_btl_num_p"),
  ] + _key("@p{reg20}_side", j=0) + [(dict_get_int, ":pside", "$g_coop_btl_dict", s51, 0)] + _WAIT + _PARTY + [
      (assign, ":commander", -1),
      (try_for_players, ":candidate", 1),
        (player_slot_eq, ":candidate", slot_player_coop_btl_pidx, ":i"),
        (call_script, "script_cf_coop_order_owner", ":candidate"),
        (assign, ":commander", ":candidate"),
      (try_end),
      (assign, ":near", 0), (assign, ":hold", 0),
      (try_begin),
        (gt, ":wait", 0),
        (assign, ":hold", 1),
        (try_begin),
          (ge, ":commander", 0),
          (player_get_agent_id, ":leader", ":commander"),
          (ge, ":leader", 0),
          (agent_is_active, ":leader"),
          (agent_is_alive, ":leader"),
          (agent_get_position, pos51, ":leader"),
          (assign, ":near", 1), (assign, ":hold", 0),
        (else_try),
          (store_sub, ":spent", ":now", ":wait"),
          (neg|is_between, ":spent", 0, coop_wave_player_ms),
          (assign, ":hold", 0),
        (try_end),
      (try_end),
      (assign, ":of_party", 0),
      (assign, ":outside", 0),
      (try_begin),
        (eq, "$g_coop_btl_is_siege", 1),
        (call_script, "script_coop_btl_outside", ":i", ":pside"),
        (assign, ":outside", reg0),
      (try_end),
      (try_begin), (eq, ":outside", 1), (eq, ":near", 0), (assign, ":near", 2), (try_end),
      (try_for_range, ":j", 0, ":sn"),
  ] + _key("@p{reg20}_s{reg21}_due") + [
        (dict_get_int, ":due", "$g_coop_btl_dict", s51, 0),
        (gt, ":due", 0),
  ] + _key("@p{reg20}_s{reg21}_rem") + [
        (dict_get_int, ":rem", "$g_coop_btl_dict", s51, 0),
        (val_min, ":due", ":rem"), # the party may have left meanwhile
        (try_begin),
          (eq, ":hold", 0),
          (gt, ":due", 0),
  ] + _key("@p{reg20}_s{reg21}_t") + [
          (dict_get_int, ":troop", "$g_coop_btl_dict", s51, -1),
          (le, ":troop", 0),
          (call_script, "script_coop_btl_unborn", ":i", ":j", ":rem", 2),
          (assign, ":rem", 0), (assign, ":due", 0),
        (try_end),
        (try_begin),
          (eq, ":hold", 0),
          (gt, ":budget", 0),
          (gt, ":due", 0),
  ] + _key("@p{reg20}_s{reg21}_t") + [
          (dict_get_int, ":troop", "$g_coop_btl_dict", s51, -1),
          (gt, ":troop", 0),
          (assign, ":take", ":due"),
          (val_min, ":take", ":budget"),
          (call_script, "script_coop_btl_announce_banner", ":i", ":troop"),
          (assign, ":created", 0),
          (call_script, "script_coop_kit_on", ":troop", ":pside"), (assign, ":dressed", reg0),
          (try_for_range, ":u", 0, ":take"),
            (eq, ":u", ":created"),
            (call_script, "script_coop_btl_wave_place", ":pside", ":troop", ":i", ":near"),
            (set_spawn_position, pos50),
            (spawn_agent, ":troop"),
            (assign, ":agent", reg0),
            (ge, ":agent", 0),
            (agent_is_active, ":agent"),
            (val_add, ":created", 1),
            (try_begin),
              # Native: af_override_horse in every siege and hideout
              (this_or_next|eq, "$g_coop_btl_is_siege", 1),
              (this_or_next|gt, "$g_coop_btl_kit", 0),
              (this_or_next|is_between, "$g_coop_btl_field", coop_field_duel, coop_field_tavern + 1),
              (eq, "$g_coop_btl_field", coop_field_lair),
              (eq, ":outside", 0), # who rides to the walls gets off before them
              (agent_get_horse, ":horse", ":agent"),
              (ge, ":horse", 0),
              (remove_agent, ":horse"),
              (agent_set_position, ":agent", pos50),
            (try_end),
            (agent_set_team, ":agent", ":pside"),
            (agent_set_group, ":agent", ":commander"),
            (agent_set_slot, ":agent", slot_agent_coop_party_idx, ":i"),
            (agent_set_slot, ":agent", slot_agent_coop_side, ":pside"),
            (agent_set_slot, ":agent", slot_agent_coop_counted, 0),
            (agent_set_slot, ":agent", slot_agent_coop_is_player, 0),
            (agent_set_slot, ":agent", slot_agent_coop_sent, 0),
            (agent_set_slot, ":agent", slot_agent_coop_outside, ":outside"),
            (call_script, "script_coop_btl_courage", ":agent", ":troop", ":i"),
            (try_begin),
              (troop_is_hero, ":troop"),
              (call_script, "script_coop_hero_born", "$g_coop_btl_dict", 0, ":troop", ":agent"),
            (try_end),
          (try_end),
          (try_begin), (eq, ":dressed", 1), (call_script, "script_coop_kit_off", ":troop"), (try_end),
          (try_begin),
            (this_or_next|gt, ":created", 0),
            (eq, "$g_coop_btl_block_ms", 0),
            (assign, "$g_coop_btl_block_ms", ":now"),
          (try_end),
          (try_begin), # the engine has no room for him now
            (lt, ":created", ":take"),
            (assign, ":budget", 0),
            (eq, ":created", 0),
            (store_sub, ":spent", ":now", "$g_coop_btl_block_ms"),
            (ge, ":spent", coop_unborn_ms),
            (call_script, "script_coop_btl_side_count", ":pside"),
            (lt, reg0, 10), # a full field is no reason, an empty one is
            (call_script, "script_coop_btl_unborn", ":i", ":j", ":due", 1),
            (val_sub, ":rem", ":due"),
            (assign, ":due", 0),
            (assign, "$g_coop_btl_block_ms", ":now"),
          (else_try),
            (val_sub, ":budget", ":created"),
          (try_end),
          (val_sub, ":rem", ":created"),
          (val_sub, ":due", ":created"),
  ] + _key("@p{reg20}_s{reg21}_rem") + [
          (dict_set_int, "$g_coop_btl_dict", s51, ":rem"),
        (try_end),
  ] + _key("@p{reg20}_s{reg21}_due") + [
        (dict_set_int, "$g_coop_btl_dict", s51, ":due"),
        (val_add, ":of_party", ":due"),
      (try_end),
      (val_add, ":still", ":of_party"),
      (try_begin), # the first group is there, the rest comes with the waves of the side
        (gt, ":wait", 0),
        (eq, ":hold", 0),
        (eq, ":of_party", 0),
  ] + _key("@p{reg20}_wait", j=0) + [
        (dict_set_int, "$g_coop_btl_dict", s51, 0),
      (try_end),
    (try_end),
    (assign, "$g_coop_btl_wave_left", ":still"),
    (try_begin), (eq, ":still", 0), (assign, "$g_coop_btl_block_ms", 0), (try_end),
    (call_script, "script_coop_btl_send_agents", -1),
  ]),
]

_mind = [
  # Native lead_charge, ti_on_agent_spawn. INPUT: agent, troop, party row
  ("coop_btl_courage", [
    (store_script_param, ":agent", 1),
    (store_script_param, ":troop", 2),
    (store_script_param, ":i", 3),
    (agent_set_slot, ":agent", slot_agent_is_running_away, 0),
    (assign, ":courage", 5000),
    (store_character_level, ":level", ":troop"),
    (val_mul, ":level", 35),
    (val_add, ":courage", ":level"),
    (store_random_in_range, ":luck", 0, 3000),
    (val_add, ":courage", ":luck"),
  ] + _key("@p{reg20}_morale", j=0) + [
    (dict_get_int, ":morale", "$g_coop_btl_dict", s51, 70),
    (val_sub, ":morale", 70),
    (val_mul, ":morale", 30),
    (val_add, ":courage", ":morale"),
    (agent_set_slot, ":agent", slot_agent_courage_score, ":courage"),
  ]),

  # Once per second. Native does this every three seconds for everybody. Here a third of the men each time.
  ("coop_btl_morale_tick", [
    (try_begin),
      (multiplayer_is_server),
      (neg|multiplayer_is_campaign),
      (eq, "$g_coop_btl_state", 1),
      (eq, "$g_coop_btl_mode", 0),
      (eq, "$g_coop_btl_is_siege", 0), # Native: nobody runs from a wall or a hideout
      (neq, "$g_coop_btl_field", coop_field_lair),
      (neq, "$g_coop_btl_field", coop_field_duel),
      (gt, "$g_coop_btl_fight_ms", 0),
      (store_application_time, ":now"),
      (store_sub, ":time", ":now", "$g_coop_btl_fight_ms"),
      (val_div, ":time", 1000),
      (ge, ":time", 3),
      (val_add, "$g_coop_btl_mind_part", 1),
      (val_mod, "$g_coop_btl_mind_part", 3),
      (call_script, "script_coop_btl_courage_spread"),
      (set_fixed_point_multiplier, 100),
      (get_scene_boundaries, pos58, pos59),
      (position_get_x, ":min_x", pos58), (position_get_y, ":min_y", pos58),
      (position_get_x, ":max_x", pos59), (position_get_y, ":max_y", pos59),
      (val_add, ":min_x", 1500), (val_add, ":min_y", 1500),
      (val_sub, ":max_x", 1500), (val_sub, ":max_y", 1500),
      (try_for_agents, ":agent"),
        (agent_is_active, ":agent"), # a horse removed below may still be in this list
        (agent_is_human, ":agent"),
        (agent_is_alive, ":agent"),
        (agent_is_non_player, ":agent"),
        (agent_get_slot, ":before", ":agent", slot_agent_is_running_away),
        (try_begin),
          (store_mod, ":part", ":agent", 3),
          (eq, ":part", "$g_coop_btl_mind_part"),
          (call_script, "script_coop_btl_run_or_stay", ":agent", ":time"),
        (try_end),
        (agent_get_slot, ":running", ":agent", slot_agent_is_running_away),
        (try_begin),
          (neq, ":before", ":running"),
          (agent_set_slot, ":agent", slot_agent_coop_run_ms, ":now"),
          (agent_set_slot, ":agent", slot_agent_is_in_scripted_mode, 0),
        (try_end),
        (eq, ":running", 1),
        # Who is off the field lives on in his party: neither dead nor wounded.
        (agent_get_slot, ":since", ":agent", slot_agent_coop_run_ms),
        (store_sub, ":spent", ":now", ":since"),
        (ge, ":spent", 5000),
        (agent_get_position, pos56, ":agent"),
        (position_get_x, ":x", pos56), (position_get_y, ":y", pos56),
        (assign, ":gone", 0),
        (try_begin),
          (this_or_next|lt, ":x", ":min_x"), (this_or_next|gt, ":x", ":max_x"),
          (this_or_next|lt, ":y", ":min_y"), (gt, ":y", ":max_y"),
          (assign, ":gone", 1),
        (else_try),
          (ge, ":spent", 45000), # stuck somewhere, the battle must be able to end
          (assign, ":gone", 1),
        (try_end),
        (eq, ":gone", 1),
        (agent_set_slot, ":agent", slot_agent_coop_counted, 1),
        (try_begin),
          (agent_get_horse, ":horse", ":agent"),
          (ge, ":horse", 0),
          (remove_agent, ":horse"),
        (try_end),
        (remove_agent, ":agent"),
      (try_end),
    (try_end),
  ]),

  # Native select_battle_tactic_aux. INPUT: side, agent who leads or -1, 1 = must not defend. Writes the tactic of the side
  ("coop_btl_tactic_pick", [
    (store_script_param, ":side", 1),
    (store_script_param, ":leader", 2),
    (store_script_param, ":no_defence", 3),
    (store_mul, ":base", ":side", 10),
    (val_add, ":base", coop_war_tac),
    (assign, ":tactic", 0),
    (try_begin),
      (ge, ":leader", 0), # only lords know tactics
      (agent_get_slot, ":i", ":leader", slot_agent_coop_party_idx),
  ] + _key("@p{reg20}_fac", j=0) + [
      (dict_get_int, ":fac", "$g_coop_btl_dict", s51, 0),
      (neq, ":fac", "fac_kingdom_3"), # Native: don't let khergits use battle tactics
      (call_script, "script_team_get_class_percentages", ":side", 0),
      (assign, ":archers", reg1),
      (assign, ":horse", reg2),
      (store_random_in_range, ":rand", 0, 100),
      (try_begin),
        (eq, ":no_defence", 0),
        (gt, ":archers", 50),
        (lt, ":horse", 35),
        (team_set_leader, ":side", ":leader"),
        (team_get_leader, ":known", ":side"),
        (eq, ":known", ":leader"),
        (assign, ":tactic", btactic_hold),
        (call_script, "script_find_high_ground_around_pos1", ":side", 30), # pos52
        (position_get_x, ":x", pos52), (position_get_y, ":y", pos52),
        (store_add, ":slot", ":base", 2), (troop_set_slot, _T, ":slot", ":x"),
        (store_add, ":slot", ":base", 3), (troop_set_slot, _T, ":slot", ":y"),
      (else_try),
        (lt, ":rand", 80),
        (assign, ":tactic", btactic_follow_leader),
      (try_end),
    (try_end),
    (troop_set_slot, _T, ":base", 1),
    (store_add, ":slot", ":base", 1),
    (troop_set_slot, _T, ":slot", ":tactic"),
    (assign, reg1, ":side"), (assign, reg2, ":tactic"), (assign, reg3, ":leader"),
    (str_store_string, s60, "@[COOP-BTL] Taktik: taraf={reg1} taktik={reg2} (0 hucum, 1 bekle, 2 lideri izle) lider={reg3}"),
    (server_add_message_to_log, s60),
  ]),

  # Native battle_tactic_apply_aux: when does a side stop waiting? INPUT: side, leader, his distance to the enemy, seconds
  ("coop_btl_tactic_apply", [
    (store_script_param, ":side", 1),
    (store_script_param, ":leader", 2),
    (store_script_param, ":distance", 3),
    (store_script_param, ":time", 4),
    (store_mul, ":base", ":side", 10),
    (val_add, ":base", coop_war_tac),
    (store_add, ":slot", ":base", 1),
    (troop_get_slot, ":tactic", _T, ":slot"),
    (try_begin),
      (eq, ":tactic", btactic_hold),
      (store_add, ":slot_x", ":base", 2), (troop_get_slot, ":x", _T, ":slot_x"),
      (store_add, ":slot_y", ":base", 3), (troop_get_slot, ":y", _T, ":slot_y"),
      (init_position, pos1),
      (position_set_x, pos1, ":x"), (position_set_y, pos1, ":y"),
      (position_set_z_to_ground_level, pos1),
      (call_script, "script_get_closest3_distance_of_enemies_at_pos1", ":side", 1),
      (this_or_next|lt, reg1, 1000),
      (lt, reg0, 4000),
      (assign, ":tactic", 0),
    (else_try),
      (eq, ":tactic", btactic_follow_leader),
      (try_begin),
        (lt, ":leader", 0),
        (assign, ":tactic", 0),
      (else_try),
        (lt, ":distance", 5000),
        (ge, ":time", 30),
        (assign, ":tactic", 0),
      (try_end),
    (try_end),
    (try_begin), (ge, ":time", 300), (assign, ":tactic", 0), (try_end),
    (troop_set_slot, _T, ":slot", ":tactic"),
    (assign, reg0, ":tactic"),
  ]),

  # The living lord who speaks for a side. INPUT: side. OUTPUT: reg0 = agent or -1
  ("coop_btl_side_leader", [
    (store_script_param_1, ":side"),
    (assign, ":leader", -1),
    (assign, ":first", 1000),
    (try_for_agents, ":agent"),
      (agent_is_human, ":agent"),
      (agent_is_alive, ":agent"),
      (agent_is_non_player, ":agent"),
      (agent_get_team, ":team", ":agent"),
      (eq, ":team", ":side"),
      (agent_get_group, ":chief", ":agent"),
      (lt, ":chief", 0),
      (agent_get_troop_id, ":troop", ":agent"),
      (troop_is_hero, ":troop"),
      (agent_get_slot, ":i", ":agent", slot_agent_coop_party_idx),
      (lt, ":i", ":first"),
      (assign, ":first", ":i"),
      (assign, ":leader", ":agent"),
    (try_end),
    (assign, reg0, ":leader"),
  ]),
]


def _native_mind(scripts):
  """Native moral betikleri, agent_is_ally yerine taraf numarasi ile."""
  native = dict((s[0], [inst if isinstance(inst, tuple) else (inst,) for inst in s[1]]) for s in scripts if s[0] in (
      "apply_death_effect_on_courage_scores", "apply_effect_of_other_people_on_courage_scores", "decide_run_away_or_not"))

  def sides(ops):
    out, k = [], 0
    while k < len(ops):
      inst = ops[k]
      if inst[0] == agent_is_ally and ops[k + 1][0] == val_sub:
        out.append((eq, 0, 1)) # only weakens the men of the single player
      elif inst[0] == agent_is_ally:
        out += [(agent_get_team, ":team_x", inst[1]), (eq, ":team_x", 0)]
      elif inst[0] == get_player_agent_no:
        pass
      elif len(inst) > 2 and inst[2] == ":player_agent":
        assert inst[0] in (eq, neq), inst
        out.append(((agent_is_non_player if inst[0] == neq else neg|agent_is_non_player), inst[1]))
      else:
        assert ":player_agent" not in inst, inst
        out.append(inst)
      k += 1
    return out

  death = sides(native["apply_death_effect_on_courage_scores"])
  spread = sides(native["apply_effect_of_other_people_on_courage_scores"])
  at = [k for k, inst in enumerate(spread) if inst[0] == agent_is_alive][0]
  assert spread[at][1] == ":centered_agent_no"
  spread[at + 1:at + 1] = [(store_mod, ":part_x", ":centered_agent_no", 3), (eq, ":part_x", "$g_coop_btl_mind_part")]
  # v66: Native multiplies by 0 what a man who stands gets from another who stands, so for him only those who run count. They are
  # listed once, and he looks at nobody else: the scores stay the same, a battle in which nobody runs costs nothing.
  loops = [k for k, inst in enumerate(spread) if inst[0] == try_for_agents]
  assert len(loops) == 2 and loops[0] == 0 and [inst[0] for inst in spread[-2:]] == [try_end, try_end]
  body = spread[loops[1] + 1:-2]
  # Native gives a badly wounded man no value of his own (below 25 of 100, a hero below 15), so he handed on what the one before him
  # had given, multiplied once more. He gives nothing.
  first = [k for k, inst in enumerate(body) if inst[0] == agent_get_slot and inst[1:] == (":agent_is_running_away_or_not", ":agent_no", slot_agent_is_running_away)][0]
  body[first:first] = [(assign, ":agent_delta_courage_score", 0)]
  spread = [
    (assign, ":running", coop_run_row),
    (try_for_agents, ":agent_no"),
      (lt, ":running", coop_run_row + coop_run_most),
      (agent_is_human, ":agent_no"), (agent_is_alive, ":agent_no"), (agent_slot_eq, ":agent_no", slot_agent_is_running_away, 1),
      (troop_set_slot, _T, ":running", ":agent_no"), (val_add, ":running", 1),
    (try_end)] + spread[:loops[1]] + [
        (try_begin),
          (agent_slot_eq, ":centered_agent_no", slot_agent_is_running_away, 0),
          (try_for_range, ":row_x", coop_run_row, ":running"),
            (troop_get_slot, ":agent_no", _T, ":row_x")] + body + [
          (try_end),
        (else_try),
          (try_for_agents, ":agent_no")] + body + [
          (try_end),
        (try_end),
      (try_end)]
  # The retreat order of a team means something else in multiplayer, so that block goes.
  run = native["decide_run_away_or_not"]
  first = [k for k, inst in enumerate(run) if inst[0] == try_begin][0]
  last = [k for k, inst in enumerate(run) if inst[0] == try_end][0]
  assert any(inst[0] == team_get_movement_order for inst in run[first:last])
  run = [inst for inst in run[:first] + run[last + 1:] if inst[0] not in (agent_get_team, agent_get_division)]
  return [("coop_btl_courage_death", death), ("coop_btl_courage_spread", spread), ("coop_btl_run_or_stay", sides(run))]


# ---------------------------------------------------------------- client
_client = [
  # 248. The copy of a party knows the men but not who is hurt.
  ("coop_client_wounded", [
    (multiplayer_cur_message_get_int, ":rows", 8),
    (try_for_range, ":unused", 0, ":rows"),
      (multiplayer_cur_message_get_int, ":party", 16),
      (multiplayer_cur_message_get_int, ":want", 16),
      (multiplayer_cur_message_get_int, ":n", coop_wound_bits),
      (assign, ":here", 0),
      # v54d: a player who was captured is not one more army beside his captor, he sits among the prisoners. Only for the
      # others: his own game needs his party.
      (store_add, ":pl_end", "p_coop_player_00", coop_max_players),
      (assign, ":hidden", 0), (assign, ":captive", 0), (assign, ":away", 0),
      (try_begin), (ge, ":want", coop_wound_captive), (val_sub, ":want", coop_wound_captive), (assign, ":captive", 1), (try_end),
      (try_begin), (ge, ":want", coop_wound_away), (val_sub, ":want", coop_wound_away), (assign, ":away", 1), (try_end),
      (try_begin),
        (is_between, ":party", "p_coop_player_00", ":pl_end"),
        (party_get_slot, ":shown", ":party", slot_party_coop_shown_with),
        (store_sub, ":man", ":party", "p_coop_player_00"), (val_add, ":man", "trp_coop_player_00"),
        (try_begin), # free again, or somebody else has him
          (neq, ":shown", 0),
          (this_or_next|eq, ":captive", 0), (neq, ":shown", ":want"),
          (val_sub, ":shown", 1),
          (try_begin),
            (ge, ":shown", 0), (party_is_active, ":shown"), (party_count_prisoners_of_type, ":n_in", ":shown", ":man"), (gt, ":n_in", 0),
            (party_remove_prisoners, ":shown", ":man", ":n_in"),
          (try_end),
          (try_begin),
            (eq, ":away", 1), (party_set_slot, ":party", slot_party_coop_shown_with, -1),
          (else_try),
            (party_set_slot, ":party", slot_party_coop_shown_with, 0),
            (enable_party, ":party"),
          (try_end),
        (try_end),
        (eq, ":captive", 1), (gt, ":want", 0), (neq, ":party", "$g_coop_my_party"),
        (store_sub, ":captor", ":want", 1), (neq, ":captor", ":party"), (party_is_active, ":captor"),
        (assign, ":hidden", 1),
        (try_begin),
          (party_is_active, ":party"),
          (try_begin), (party_get_attached_to, ":host", ":party"), (ge, ":host", 0), (party_detach, ":party"), (try_end),
          (disable_party, ":party"),
        (try_end),
        (party_set_slot, ":party", slot_party_coop_shown_with, ":want"),
        (party_count_prisoners_of_type, ":n_in", ":captor", ":man"), (eq, ":n_in", 0), # the news of the party may have taken him out
        (party_force_add_prisoners, ":captor", ":man", 1),
      (try_end),
      (try_begin),
        (eq, ":hidden", 0),
        (party_is_active, ":party"),
        (assign, ":here", 1),
        # This message and the engine's own news of who rides with whom may overtake each other. Take the host
        # the server names, so that a lord hidden in the wrong party comes back with the next message.
        (val_sub, ":want", 1),
        # COOP v54: no AI party may ever attach to a player party on the client map
        (store_add, ":pl_end", "p_coop_player_00", coop_max_players),
        (try_begin),
          (ge, ":party", ":pl_end"),
          (this_or_next|eq, ":want", 0),
          (is_between, ":want", "p_coop_player_00", ":pl_end"),
          (assign, ":want", -1),
        (try_end),
        (party_get_attached_to, ":host", ":party"),
        (try_begin),
          (ge, ":host", 0),
          (neq, ":host", ":want"),
          (party_detach, ":party"),
          (assign, ":host", -1),
        (try_end),
        (store_add, ":told", ":want", 2), (party_set_slot, ":party", slot_party_coop_told_host, ":told"),
        (store_application_time, ":now"), (party_set_slot, ":party", slot_party_coop_told_ms, ":now"),
        (try_begin),
          (lt, ":host", 0),
          (ge, ":want", 0),
          (neq, ":want", ":party"),
          (party_is_active, ":want"),
          (party_attach_to_party, ":party", ":want"),
        (try_end),
        (party_get_num_companion_stacks, ":stacks", ":party"),
        (try_for_range, ":i", 0, ":stacks"),
          (party_stack_get_troop_id, ":troop", ":party", ":i"),
          (neg|troop_is_hero, ":troop"),
          (party_stack_get_num_wounded, ":wounded", ":party", ":i"),
          (gt, ":wounded", 0),
          (party_heal_members, ":party", ":troop", ":wounded"),
        (try_end),
      (try_end),
      (try_for_range, ":unused_2", 0, ":n"),
        (multiplayer_cur_message_get_int, ":troop", coop_bits_troop),
        (multiplayer_cur_message_get_int, ":wounded", coop_bits_count),
        (eq, ":here", 1),
        (party_count_members_of_type, ":have", ":party", ":troop"),
        (val_min, ":wounded", ":have"),
        (gt, ":wounded", 0),
        (party_wound_members, ":party", ":troop", ":wounded"),
      (try_end),
    (try_end),
  ]),

  # The engine draws a mark only over men whose group is the player himself. All other friends get ours.
  # INPUT: agent, side, banner
  ("coop_client_label", [
    (store_script_param, ":agent", 1),
    (store_script_param, ":side", 2),
    (store_script_param, ":banner", 3),
    (assign, ":friend", 0),
    (try_begin),
      (eq, ":side", "$g_coop_cur_battle_side"),
      (assign, ":friend", 1),
    (else_try),
      (assign, ":banner", 0),
      (ge, ":side", 0),
      (assign, ":friend", 2), # an enemy
    (try_end),
    (try_begin),
      (neg|agent_slot_eq, ":agent", slot_agent_coop_friend, ":friend"),
      (agent_set_slot, ":agent", slot_agent_coop_friend, ":friend"),
      (assign, "$g_coop_label_dirty", 1),
      (store_application_time, "$g_coop_label_ms"),
    (try_end),
    (try_begin), (le, ":banner", coop_btl_banner_none), (assign, ":banner", 0), (try_end),
    (try_begin),
      (neg|agent_slot_eq, ":agent", slot_agent_coop_label, ":banner"),
      (agent_set_slot, ":agent", slot_agent_coop_label, ":banner"),
      (assign, "$g_coop_label_dirty", 1),
      (store_application_time, "$g_coop_label_ms"),
    (try_end),
  ]),

  # Whose man is this? INPUT: agent. OUTPUT: reg0 = player or -1
  ("coop_client_owner", [
    (store_script_param_1, ":agent"),
    (assign, ":owner", -1),
    (try_begin),
      (agent_is_non_player, ":agent"),
      (agent_get_group, ":owner", ":agent"),
    (else_try),
      (agent_get_player_id, ":owner", ":agent"),
    (try_end),
    (assign, reg0, ":owner"),
  ]),

  # Every frame: new friends need new marks. A wave takes a second to arrive, so wait until it is complete.
  ("coop_client_label_tick", [
    (try_begin), # v48: he leads one of his soldiers now, the dot over that one goes
      (eq, "$g_coop_cur_battle_mode", 0),
      (multiplayer_get_my_player, ":me"), (ge, ":me", 0), (player_get_agent_id, ":own", ":me"),
      (neq, ":own", "$g_coop_own_agent"), (assign, "$g_coop_own_agent", ":own"), (assign, "$g_coop_label_dirty", 1),
    (try_end),
    (try_begin),
      (eq, "$g_coop_cur_battle_mode", 0),
      (eq, "$g_coop_label_dirty", 1),
      (neg|is_presentation_active, "prsnt_coop_loading"),
      (store_application_time, ":now"),
      (store_sub, ":since", ":now", "$g_coop_label_ms"),
      (neg|is_between, ":since", 0, coop_label_settle_ms),
      (neg|is_presentation_active, "prsnt_coop_labels"),
      (start_presentation, "prsnt_coop_labels"),
    (try_end),
  ]),

  # Our own text comes through; coop_client_show_tick right behind it shuts the window again, so that no line of the
  # engine slips in. INPUT: unused since v34
  ("coop_client_show_text", [
    (store_script_param_1, ":length"),
    (try_begin),
      (eq, "$g_coop_kill_list", 1),
      (assign, "$g_coop_show_until", ":length"),
      (assign, "$g_coop_show_on", 1),
      (set_show_messages, 1),
    (try_end),
  ]),

  # Every frame of a battle: the engine knows two colours for the fallen, so its lines stay off and ours are shown.
  ("coop_client_show_tick", [
    (assign, ":on", 1),
    (try_begin),
      (eq, "$g_coop_kill_list", 1),
      (eq, "$g_coop_cur_battle_mode", 0),
      (eq, "$g_coop_btl_returning", 0),
      (assign, ":on", 0),
    (try_end),
    (try_begin),
      (neq, ":on", "$g_coop_show_on"),
      (assign, "$g_coop_show_on", ":on"),
      (set_show_messages, ":on"),
    (try_end),
  ]),

  # A battle scene opens on the client.
  ("coop_client_war_reset", [
    (assign, "$g_coop_label_dirty", 0),
    (assign, "$g_coop_show_until", 0),
    (assign, "$g_coop_show_on", 1),
    (set_show_messages, 1),
    (assign, "$g_coop_kill_list", 1),
    (str_store_module_setting, s60, "@kill_list", "@Coop"),
    (try_begin),
      (str_is_integer, s60),
      (str_to_num, ":value", s60),
      (eq, ":value", 0),
      (assign, "$g_coop_kill_list", 0),
    (try_end),
  ]),

  # Own loss red, enemy loss green, allied loss purple. INPUT: dead, killer, 1 = wounded
  ("coop_client_kill_line", [
    (store_script_param, ":dead", 1),
    (store_script_param, ":killer", 2),
    (store_script_param, ":wounded", 3),
    (try_begin),
      (neg|multiplayer_is_server),
      (neg|multiplayer_is_campaign),
      (eq, "$g_coop_cur_battle_mode", 0),
      (eq, "$g_coop_kill_list", 1),
      (ge, ":dead", 0),
      (agent_is_active, ":dead"),
      (agent_is_human, ":dead"),
      (multiplayer_get_my_player, ":me"),
      (agent_get_team, ":side", ":dead"),
      (assign, ":color", 0xFF66DD66),
      (try_begin),
        (eq, ":side", "$g_coop_cur_battle_side"),
        (assign, ":color", 0xFFB266FF),
        (try_begin),
          (agent_is_non_player, ":dead"),
          (agent_get_group, ":owner", ":dead"),
        (else_try),
          (agent_get_player_id, ":owner", ":dead"),
        (try_end),
        (eq, ":owner", ":me"),
        (assign, ":color", 0xFFFF4040),
      (try_end),
      (str_store_agent_name, s52, ":dead"),
      (assign, ":by", 0),
      (try_begin),
        (ge, ":killer", 0),
        (neq, ":killer", ":dead"),
        (agent_is_active, ":killer"),
        (try_begin),
          (neg|agent_is_human, ":killer"),
          (agent_get_rider, ":rider", ":killer"),
          (ge, ":rider", 0),
          (assign, ":killer", ":rider"),
        (try_end),
        (agent_is_human, ":killer"),
        (neq, ":killer", ":dead"),
        (str_store_agent_name, s53, ":killer"),
        (assign, ":by", 1),
      (try_end),
      (call_script, "script_coop_client_show_text", 1),
      (try_begin),
        (eq, ":wounded", 1), (eq, ":by", 1),
        (display_message, "@{s52} was knocked unconscious by {s53}.", ":color"),
      (else_try),
        (eq, ":wounded", 1),
        (display_message, "@{s52} was knocked unconscious.", ":color"),
      (else_try),
        (eq, ":by", 1),
        (display_message, "@{s52} was killed by {s53}.", ":color"),
      (else_try),
        (display_message, "@{s52} has fallen.", ":color"),
      (try_end),
      (call_script, "script_coop_client_show_tick"),
    (try_end),
  ]),

  # What the engine of the client asks for when the player mounts, lifts a shield or draws a bow.
  # Battle server: goes behind the look of a character. INPUT: troop, 0 = an ordinary soldier
  ("coop_hero_put", [
    (store_script_param, ":troop", 1),
    (store_script_param, ":told", 2),
    (multiplayer_message_put_int, coop_msg_reg, ":told", 1),
    (try_begin),
      (eq, ":told", 1),
      (store_character_level, ":value", ":troop"),
      (val_clamp, ":value", 0, 64),
      (multiplayer_message_put_int, coop_msg_reg, ":value", 6),
      (try_for_range, ":k", 0, 4),
        (store_attribute_level, ":value", ":troop", ":k"),
        (val_clamp, ":value", 0, 256),
        (multiplayer_message_put_int, coop_msg_reg, ":value", 8),
      (try_end),
      (try_for_range, ":k", 0, coop_skill_count),
        (store_skill_level, ":value", ":k", ":troop"),
        (val_clamp, ":value", 0, 16),
        (multiplayer_message_put_int, coop_msg_reg, ":value", 4),
      (try_end),
      (try_for_range, ":k", 0, 6),
        (store_proficiency_level, ":value", ":troop", ":k"),
        (val_clamp, ":value", 0, 1024),
        (multiplayer_message_put_int, coop_msg_reg, ":value", 10),
      (try_end),
    (try_end),
  ]),

  # INPUT: troop
  ("coop_client_hero_get", [
    (store_script_param_1, ":troop"),
    (multiplayer_cur_message_get_int, ":told", 1),
    (try_begin),
      (eq, ":told", 1),
      (multiplayer_cur_message_get_int, ":want", 6),
      (call_script, "script_coop_hero_level", ":troop", ":want"),
      (try_for_range, ":k", 0, 4),
        (multiplayer_cur_message_get_int, ":want", 8),
        (call_script, "script_coop_hero_attribute", ":troop", ":k", ":want"),
      (try_end),
      (try_for_range, ":k", 0, coop_skill_count),
        (multiplayer_cur_message_get_int, ":want", 4),
        (call_script, "script_coop_hero_skill", ":troop", ":k", ":want"),
      (try_end),
      (try_for_range, ":k", 0, 6),
        (multiplayer_cur_message_get_int, ":want", 10),
        (call_script, "script_coop_hero_proficiency", ":troop", ":k", ":want"),
      (try_end),
    (try_end),
  ]),
]

coop_war_presentations = [
  ("coop_labels", prsntf_read_only|prsntf_manual_end_only, 0, [
    (ti_on_presentation_load, [
      (set_fixed_point_multiplier, 1000),
      (assign, "$g_coop_label_dirty", 0),
      (multiplayer_get_my_player, ":me"),
      (assign, "$g_coop_dot_enemy", -1),
      # v66: a dot for each of a thousand men is too much for the screen. His own men come first, then the others.
      (assign, ":own_room", coop_dot_most), (assign, ":ally_room", coop_dot_most),
      (try_for_agents, ":agent"),
        (agent_is_human, ":agent"), (agent_is_alive, ":agent"), (agent_slot_eq, ":agent", slot_agent_coop_friend, 1),
        (call_script, "script_coop_client_owner", ":agent"), (eq, reg0, ":me"),
        (val_sub, ":ally_room", 1),
      (try_end),
      (try_for_agents, ":agent"),
        (agent_set_slot, ":agent", slot_agent_coop_overlay, 0),
        (agent_set_slot, ":agent", slot_agent_coop_dot, 0),
        (try_begin), # a coloured dot over every man of our side: mine green, everybody else purple
          (agent_is_human, ":agent"),
          (agent_is_alive, ":agent"),
          (agent_slot_eq, ":agent", slot_agent_coop_friend, 1),
          (call_script, "script_coop_client_owner", ":agent"),
          (assign, ":owner", reg0),
          (assign, ":color", coop_color_ally),
          (try_begin), (eq, ":owner", ":me"), (assign, ":color", coop_color_own), (try_end),
          (assign, ":self", 0),
          (try_begin), (neg|agent_is_non_player, ":agent"), (eq, ":owner", ":me"), (assign, ":self", 1), (try_end),
          (eq, ":self", 0),
          (try_begin), (eq, ":owner", ":me"), (val_sub, ":own_room", 1), (assign, ":room", ":own_room"),
          (else_try), (val_sub, ":ally_room", 1), (assign, ":room", ":ally_room"), (try_end),
          (assign, ":must", 0), (agent_get_troop_id, ":troop", ":agent"), # players, lords and companions always have theirs
          (try_begin), (this_or_next|neg|agent_is_non_player, ":agent"), (troop_is_hero, ":troop"), (assign, ":must", 1), (try_end),
          (this_or_next|eq, ":must", 1), (ge, ":room", 0),
          (create_mesh_overlay, ":dot", "mesh_white_dot"),
          (overlay_set_color, ":dot", ":color"),
          (overlay_set_display, ":dot", 0),
          (val_add, ":dot", 1),
          (agent_set_slot, ":agent", slot_agent_coop_dot, ":dot"),
        (try_end),
        (agent_is_human, ":agent"),
        (agent_is_alive, ":agent"),
        (agent_get_slot, ":banner", ":agent", slot_agent_coop_label),
        (gt, ":banner", 0),
        (assign, ":mine", 0),
        (try_begin),
          (neg|agent_is_non_player, ":agent"),
          (agent_get_player_id, ":player", ":agent"),
          (eq, ":player", ":me"),
          (assign, ":mine", 1),
        (try_end),
        (eq, ":mine", 0),
        (agent_get_troop_id, ":troop", ":agent"),
        (this_or_next|neg|agent_is_non_player, ":agent"),
        (troop_is_hero, ":troop"), # the dot is enough for the rank and file
        (create_mesh_overlay_with_tableau_material, ":overlay", -1, "tableau_game_troop_label_banner", ":banner"),
        (overlay_set_display, ":overlay", 0),
        (val_add, ":overlay", 1),
        (agent_set_slot, ":agent", slot_agent_coop_overlay, ":overlay"),
      (try_end),
      (create_mesh_overlay, "$g_coop_dot_enemy", "mesh_white_dot"), # one for the enemy under the crosshair
      (overlay_set_color, "$g_coop_dot_enemy", coop_color_enemy),
      (overlay_set_display, "$g_coop_dot_enemy", 0),
      (presentation_set_duration, 999999),
    ]),
    (ti_on_presentation_run, [
      (set_fixed_point_multiplier, 1000),
      (store_application_time, ":now"),
      (store_sub, ":since", ":now", "$g_coop_label_ms"),
      (try_begin),
        (this_or_next|eq, "$g_coop_btl_returning", 1),
        (eq, "$g_coop_label_dirty", 1),
        (this_or_next|eq, "$g_coop_btl_returning", 1),
        (neg|is_between, ":since", 0, coop_label_settle_ms),
        (presentation_set_duration, 0),
      (else_try),
        (mission_cam_get_position, pos55),
        (assign, ":near", coop_dot_aim), # how far from the crosshair
        (assign, ":aimed", -1),
        (try_for_agents, ":agent"),
          (agent_is_human, ":agent"),
          (agent_get_slot, ":overlay", ":agent", slot_agent_coop_overlay),
          (agent_get_slot, ":dot", ":agent", slot_agent_coop_dot),
          (this_or_next|gt, ":overlay", 0),
          (this_or_next|gt, ":dot", 0),
          (agent_slot_eq, ":agent", slot_agent_coop_friend, 2),
          (val_sub, ":overlay", 1),
          (val_sub, ":dot", 1),
          (assign, ":show", 0),
          (try_begin),
            (agent_is_alive, ":agent"),
            (agent_get_position, pos56, ":agent"),
            (get_distance_between_positions, ":distance", pos55, pos56),
            (is_between, ":distance", 1, coop_label_dist_cm),
            (assign, ":height", 2300),
            (try_begin), (agent_get_horse, ":horse", ":agent"), (ge, ":horse", 0), (assign, ":height", 3100), (try_end),
            (position_get_z, ":z", pos56),
            (val_add, ":z", ":height"),
            (position_set_z, pos56, ":z"),
            (position_transform_position_to_local, pos57, pos55, pos56),
            (position_get_y, ":ahead", pos57),
            (gt, ":ahead", 30), # what lies behind the camera has no place on the screen
            (position_get_screen_projection, pos54, pos56),
            (position_get_x, ":x", pos54),
            (position_get_y, ":y", pos54),
            (is_between, ":x", -20, 1021),
            (is_between, ":y", -20, 800),
            (store_div, ":size", 100000, ":distance"), # 100 at 10 metres
            (val_clamp, ":size", 35, 121),
            (try_begin),
              (ge, ":dot", 0),
              (store_mul, ":dot_size", ":size", 2), # Native uses 200 on the battle map
              (position_set_x, pos53, ":dot_size"), (position_set_y, pos53, ":dot_size"),
              (overlay_set_size, ":dot", pos53),
              (overlay_set_position, ":dot", pos54),
            (else_try),
              (agent_slot_eq, ":agent", slot_agent_coop_friend, 2),
              (store_sub, ":dx", ":x", 500), (val_abs, ":dx"),
              (store_sub, ":dy", ":y", 375), (val_abs, ":dy"),
              (val_div, ":dy", 3), # the mark is above the head, the crosshair on the body
              (val_add, ":dx", ":dy"),
              (lt, ":dx", ":near"),
              (assign, ":near", ":dx"),
              (assign, ":aimed", ":size"),
              (copy_position, pos52, pos54),
            (try_end),
            (try_begin),
              (ge, ":overlay", 0),
              (position_set_x, pos53, ":size"), (position_set_y, pos53, ":size"),
              (overlay_set_size, ":overlay", pos53),
              (store_div, ":lift", ":size", 4),
              (val_add, ":y", ":lift"),
              (position_set_y, pos54, ":y"), # the banner stands on the dot
              (overlay_set_position, ":overlay", pos54),
            (try_end),
            (assign, ":show", 1),
          (try_end),
          (try_begin), (ge, ":overlay", 0), (overlay_set_display, ":overlay", ":show"), (try_end),
          (try_begin), (ge, ":dot", 0), (overlay_set_display, ":dot", ":show"), (try_end),
        (try_end),
        (try_begin),
          (gt, ":aimed", 0),
          (val_mul, ":aimed", 2),
          (position_set_x, pos53, ":aimed"), (position_set_y, pos53, ":aimed"),
          (overlay_set_size, "$g_coop_dot_enemy", pos53),
          (overlay_set_position, "$g_coop_dot_enemy", pos52),
          (overlay_set_display, "$g_coop_dot_enemy", 1),
        (else_try),
          (overlay_set_display, "$g_coop_dot_enemy", 0),
        (try_end),
      (try_end),
    ]),
  ]),
]


def coop_war_scripts(scripts):
  return _campaign + _heroes + _map + _waves + _mind + _native_mind(scripts) + _client
