# -*- coding: utf-8 -*-
# Warband Co-op Campaign - v38
#
# Kampanya : savasa katilan lordlarin kurali, yardim edenle iliski, kampta esir ve yemin, sahneyi onceden yukleme,
#            haritada baska birligin icinde takili kalan lordlar.
# Savas    : dunyanin kurallari (dost hasari, oyuncunun aldigi hasar), kusatmada takilan askerler.
# Istemci  : savas sahnesinde karakter dogana kadar yukleme ekrani.
#
# Bu dosyadaki betikler ve metinler listelerin SONUNA eklenir, eski numaralar degismez.
from header_common import *
from header_operations import *
from header_parties import *
from header_triggers import *
from module_constants import *
from module_coop_constants import *

_PLAYERS_END = [(store_add, ":pl_end", "p_coop_player_00", coop_max_players)]


def _rule(key, target, default, allowed):
  """Reads one number of [Coop]. Anything unexpected leaves the default."""
  return [
    (assign, target, default),
    (str_store_module_setting, s60, "@" + key, "@Coop"),
    (try_begin),
      (str_is_integer, s60),
      (str_to_num, ":value", s60),
  ] + [(this_or_next|eq, ":value", value) for value in allowed[:-1]] + [
      (eq, ":value", allowed[-1]),
      (assign, target, ":value"),
    (try_end),
  ]


_campaign = [
  # The launcher writes them for every world, see rulesConfig in golauncher/files.go.
  ("coop_world_rules", _rule("friendly_fire", "$g_coop_rule_ff", 0, (0, 50, 100)) +
                       _rule("player_damage", "$g_coop_rule_damage", 100, (25, 50, 100)) +
                       _rule("lord_help", "$g_coop_lord_help", coop_lord_help_called, (0, 1, 2, 3)) +
                       _rule("loot", "$g_coop_rule_loot", 100, (100, 200, 300)) +
                       _rule("soldier", "$g_coop_rule_soldier", 1, (1, 2, 3, 4, 5)) +
                       _rule("bandit_scale", "$g_coop_rule_bandit", 100, (50, 100, 150, 200)) +
                       _rule("campaign_ai", "$g_coop_rule_campaign_ai", 2, (1, 2, 3)) +
                       _rule("combat_ai", "$g_coop_rule_combat_ai", 2, (1, 2, 3)) +
                       _rule("time_speed", "$g_coop_rule_time_speed", 100, (50, 100, 150, 200)) +
                       _rule("cheats", "$g_coop_rule_cheats", 0, (0, 1, 2)) + [
    (store_sub, ":eng_cai", 3, "$g_coop_rule_campaign_ai"),
    (options_set_campaign_ai, ":eng_cai"),
    (store_sub, ":eng_bai", 3, "$g_coop_rule_combat_ai"),
    (options_set_combat_ai, ":eng_bai"),
    (assign, "$g_coop_world_paused", 0),
    # v54c: until the host is there it is the first character of the world, as before
    (assign, "$g_coop_host_party", "p_coop_player_00"), (assign, "$g_coop_host_key", 0),
    (str_store_module_setting, s60, "@host_key", "@Coop"),
    (try_begin), (str_is_integer, s60), (str_to_num, "$g_coop_host_key", s60), (try_end),
    (assign, "$g_coop_time_last", 0),
    (assign, "$g_coop_time_rem", 0),
    (assign, "$g_coop_join_window", coop_battle_join_window_sec),
    (assign, "$g_coop_join_cap", coop_battle_max_reinforcements),
    (try_begin),
      (eq, "$g_coop_lord_help", coop_lord_help_nobody),
      (assign, "$g_coop_join_window", 0),
      (assign, "$g_coop_join_cap", 0),
    (else_try),
      (eq, "$g_coop_lord_help", coop_lord_help_all),
      (assign, "$g_coop_join_window", coop_battle_join_window_all),
      (assign, "$g_coop_join_cap", coop_battle_max_reinf_all),
    (try_end),
    (assign, reg1, "$g_coop_rule_ff"), (assign, reg2, "$g_coop_rule_damage"), (assign, reg3, "$g_coop_lord_help"), (assign, reg4, "$g_coop_rule_loot"), (assign, reg5, "$g_coop_rule_soldier"),
    (assign, reg6, "$g_coop_rule_bandit"), (assign, reg7, "$g_coop_rule_campaign_ai"), (assign, reg8, "$g_coop_rule_combat_ai"), (assign, reg9, "$g_coop_rule_time_speed"), (assign, reg10, "$g_coop_rule_cheats"),
    (str_store_string, s60, "@[COOP] Dunya kurallari: friendly_fire={reg1} player_damage={reg2} lord_help={reg3} loot={reg4} soldier={reg5} bandit={reg6} camp_ai={reg7} combat_ai={reg8} time={reg9} cheats={reg10}"),
    (call_script, "script_coop_server_log"),
  ]),

  # May this lord enter the battle? A kingdom never risks more than a third of its lords in one battle, and on the side
  # of a player only those come who like one of the players there. INPUT: party, side, slot, parties in the battle so far
  ("cf_coop_lord_allowed", [
    (store_script_param, ":party", 1),
    (store_script_param, ":side", 2),
    (store_script_param, ":slot", 3),
    (store_script_param, ":count", 4),
    (store_faction_of_party, ":fac", ":party"),
    (store_add, ":lock", ":slot", 1),
    (store_add, ":meta", "p_coop_player_00", ":slot"),
    (assign, ":all", 0), (assign, ":in", 0),
    (try_for_parties, ":other"),
      (party_slot_eq, ":other", slot_party_type, spt_kingdom_hero_party),
      (store_faction_of_party, ":its", ":other"),
      (eq, ":its", ":fac"),
      (val_add, ":all", 1),
      (neq, ":other", ":party"),
      (this_or_next|party_slot_eq, ":other", slot_party_coop_battle, ":lock"),
      (party_slot_eq, ":other", slot_party_coop_help, ":lock"),
      (val_add, ":in", 1),
    (try_end),
    (val_div, ":all", 3),
    (val_max, ":all", 2),
    (call_script, "script_coop_lord_called", ":party", -1), # v49: whoever follows a player goes where he goes
    (this_or_next|eq, reg0, 1),
    (lt, ":in", ":all"),
    (assign, ":players", 0), (assign, ":liked", 0),
    (try_begin),
      (neq, "$g_coop_lord_help", coop_lord_help_all),
      (party_get_num_companion_stacks, ":stacks", ":party"),
      (gt, ":stacks", 0),
      (party_stack_get_troop_id, ":lord", ":party", 0),
      (troop_is_hero, ":lord"),
  ] + _PLAYERS_END + [
      (val_clamp, ":count", 0, coop_battle_max_parties + 1),
      (try_for_range, ":k", 0, ":count"),
        (store_add, ":field", slot_battle_meta_parties_begin, ":k"),
        (party_get_slot, ":member", ":meta", ":field"),
        (is_between, ":member", "p_coop_player_00", ":pl_end"),
        (party_slot_eq, ":member", slot_party_coop_battle_side, ":side"),
        (val_add, ":players", 1),
        (try_begin), # v49
          (eq, "$g_coop_lord_help", coop_lord_help_called),
          (call_script, "script_coop_lord_called", ":party", ":member"), (eq, reg0, 1), (assign, ":liked", 1),
        (try_end),
        (neq, "$g_coop_lord_help", coop_lord_help_called),
        (store_sub, ":personal", ":member", "p_coop_player_00"),
        (val_add, ":personal", slot_troop_coop_personal_begin), # slot_troop_player_relation of that player
        (troop_get_slot, ":relation", ":lord", ":personal"),
        (assign, ":need", coop_lord_help_relation),
        (store_faction_of_party, ":own", ":member"),
        (try_begin), (eq, ":own", ":fac"), (assign, ":need", 0), (try_end),
        (ge, ":relation", ":need"),
        (assign, ":liked", 1),
      (try_end),
    (try_end),
    (this_or_next|eq, ":players", 0), # nobody he could know: the enemy of the players
    (eq, ":liked", 1),
  ]),

  # A lord who came to help and won likes the players on his side a little more. INPUT: party, battle record, parties
  ("coop_lord_thanks", [
    (store_script_param, ":party", 1),
    (store_script_param, ":meta", 2),
    (store_script_param, ":count", 3),
    (try_begin),
      (party_slot_eq, ":party", slot_party_type, spt_kingdom_hero_party),
      (party_slot_eq, ":party", slot_party_coop_help, -1),
      (party_get_num_companion_stacks, ":stacks", ":party"),
      (gt, ":stacks", 0),
      (party_stack_get_troop_id, ":lord", ":party", 0),
      (troop_is_hero, ":lord"),
      (party_get_slot, ":side", ":party", slot_party_coop_battle_side),
  ] + _PLAYERS_END + [
      (val_clamp, ":count", 0, coop_battle_max_parties + 1),
      (try_for_range, ":k", 0, ":count"),
        (store_add, ":field", slot_battle_meta_parties_begin, ":k"),
        (party_get_slot, ":member", ":meta", ":field"),
        (is_between, ":member", "p_coop_player_00", ":pl_end"),
        (party_slot_eq, ":member", slot_party_coop_battle_side, ":side"),
        (store_sub, ":personal", ":member", "p_coop_player_00"),
        (val_add, ":personal", slot_troop_coop_personal_begin),
        (troop_get_slot, ":relation", ":lord", ":personal"),
        (val_add, ":relation", 1),
        (val_clamp, ":relation", -100, 101),
        (troop_set_slot, ":lord", ":personal", ":relation"),
        (party_get_slot, ":player", ":member", slot_party_coop_player),
        (val_sub, ":player", 1),
        (ge, ":player", 0),
        (player_is_active, ":player"),
        (str_store_troop_name, s55, ":lord"),
        (str_store_string, s61, "str_coop_v38_thanks"),
        (call_script, "script_coop_server_notice", ":player"),
      (try_end),
    (try_end),
  ]),

  # ---- camp menu
  # INPUT: own party. OUTPUT: reg0 = party of a player he holds prisoner
  ("cf_coop_camp_prisoner", [
    (store_script_param_1, ":party"),
    (assign, ":found", 0),
    (store_add, ":mark", ":party", 1),
  ] + _PLAYERS_END + [
    (try_for_range, ":other", "p_coop_player_00", ":pl_end"),
      (eq, ":found", 0),
      (party_slot_ge, ":other", slot_party_coop_peer_captured, 1),
      (party_slot_eq, ":other", slot_party_coop_captive, ":mark"),
      (assign, ":found", ":other"),
    (try_end),
    (gt, ":found", 0),
    (assign, reg0, ":found"),
  ]),

  # A player who has no lord and no kingdom yet, and the nearest player who rules one. INPUT: own party. OUTPUT: reg0
  ("cf_coop_camp_king", [
    (store_script_param_1, ":party"),
    (party_slot_eq, ":party", slot_party_coop_vassal_fac, 0),
    (party_slot_eq, ":party", slot_party_coop_merc_faction, 0),
    (store_sub, ":index", ":party", "p_coop_player_00"),
    (store_add, ":actor", "trp_coop_player_00", ":index"),
    (troop_slot_eq, ":actor", slot_troop_coop_has_homage, 0),
    (troop_get_slot, ":own", ":actor", slot_troop_coop_own_kingdom_fac),
    (is_between, ":own", coop_kingdoms_begin, coop_kingdoms_end),
    (neg|faction_slot_eq, ":own", slot_faction_state, sfs_active),
    (assign, ":found", 0), (assign, ":best", 1000000),
  ] + _PLAYERS_END + [
    (try_for_range, ":other", "p_coop_player_00", ":pl_end"),
      (neq, ":other", ":party"),
      (party_slot_ge, ":other", slot_party_coop_player, 1), # on the campaign map right now
      (store_sub, ":index", ":other", "p_coop_player_00"),
      (store_add, ":king", "trp_coop_player_00", ":index"),
      (troop_get_slot, ":fac", ":king", slot_troop_coop_own_kingdom_fac),
      (is_between, ":fac", coop_kingdoms_begin, coop_kingdoms_end),
      (faction_slot_eq, ":fac", slot_faction_state, sfs_active),
      (faction_slot_eq, ":fac", slot_faction_leader, ":king"),
      (store_distance_to_party_from_party, ":distance", ":party", ":other"),
      (lt, ":distance", ":best"),
      (assign, ":best", ":distance"),
      (assign, ":found", ":other"),
    (try_end),
    (gt, ":found", 0),
    (assign, reg0, ":found"),
  ]),

  # INPUT: player, coop_menu_act_prisoner or coop_menu_act_oath. The camp menu is closed already.
  ("coop_camp_act", [
    (store_script_param, ":player", 1),
    (store_script_param, ":act", 2),
    (player_get_party_id, ":party", ":player"),
    (try_begin),
      (eq, ":act", coop_menu_act_prisoner),
      (call_script, "script_cf_coop_camp_prisoner", ":party"),
      (assign, ":other", reg0),
      (party_get_position, pos61, ":party"),
      (party_set_position, ":other", pos61), # he is carried along, the talk asks for a short distance
      (call_script, "script_coop_peer_open", ":player", ":other"),
    (else_try),
      (eq, ":act", coop_menu_act_oath),
      (call_script, "script_cf_coop_camp_king", ":party"),
      (assign, ":other", reg0),
      (store_distance_to_party_from_party, ":distance", ":party", ":other"),
      (try_begin),
        (gt, ":distance", 3),
        (str_store_party_name, s55, ":other"),
        (str_store_string, s61, "str_coop_v38_oath_far"),
        (call_script, "script_coop_server_notice", ":player"),
      (else_try),
        (call_script, "script_coop_peer_open", ":player", ":other"),
        (eq, reg0, 1),
        (player_get_slot, ":token", ":player", slot_player_coop_peer_token),
        (call_script, "script_coop_peer_choose", ":player", 9, ":other", ":token"), # "I wish to swear allegiance to you."
      (try_end),
    (try_end),
  ]),

  # ---- scenes loaded before they are needed
  ("coop_warm_scene", [
    (store_script_param_1, ":scene"),
    (try_begin),
      (gt, ":scene", 0),
      (eq, "$g_coop_ipc_initialized", 1),
      (assign, ":slot", -1),
      (lua_set_top, 0),
      (lua_push_int, ":scene"),
      (lua_push_int, coop_battle_field_scene),
      (lua_call, "@coop_ipc_campaign_warm", 2),
      (lua_to_int, ":slot", 1),
      (lua_set_top, 0),
      (ge, ":slot", 0),
      (assign, reg1, ":slot"), (assign, reg2, ":scene"),
      (str_store_string, s60, "@[COOP] SAHNE_ONCEDEN: slot={reg1} sahne={reg2}"),
      (call_script, "script_coop_server_log"),
    (try_end),
  ]),

  # A talk or menu that can end in a battle has opened. INPUT: player party, the other party
  ("coop_warm_meeting", [
    (store_script_param, ":pp", 1),
    (store_script_param, ":target", 2),
    (try_begin),
      (eq, "$g_coop_native_fields", 1),
      (gt, ":target", 0),
      (party_is_active, ":target"),
      (neg|is_between, ":target", centers_begin, centers_end),
      (store_faction_of_party, ":fac", ":pp"),
      (store_faction_of_party, ":foe", ":target"),
      (store_relation, ":relation", ":fac", ":foe"),
      (this_or_next|lt, ":relation", 0),
      (party_slot_eq, ":target", slot_party_type, spt_bandit_lair),
      (call_script, "script_coop_field_pick", ":pp", ":target"),
      (call_script, "script_coop_warm_scene", reg0),
    (try_end),
  ]),

  # The besieger waits for his ladders in the menu. INPUT: player party, the place
  ("coop_warm_siege", [
    (store_script_param, ":pp", 1),
    (store_script_param, ":center", 2),
    (try_begin),
      (is_between, ":center", walled_centers_begin, walled_centers_end),
      (party_slot_eq, ":pp", slot_party_coop_siege_center, ":center"),
      (party_slot_eq, ":center", slot_party_coop_battle, 0),
      (party_get_slot, ":ready", ":pp", slot_party_coop_siege_ready_h),
      (gt, ":ready", 0),
      (store_current_hours, ":hour"),
      (val_add, ":hour", 1),
      (ge, ":hour", ":ready"),
      (try_begin),
        (party_slot_eq, ":center", slot_party_type, spt_town),
        (party_get_slot, ":scene", ":center", slot_town_walls),
      (else_try),
        (party_get_slot, ":scene", ":center", slot_castle_exterior),
      (try_end),
      (call_script, "script_coop_warm_scene", ":scene"),
    (try_end),
  ]),

  # A lord whom the engine left inside another party after a battle of the map: nobody sees him any more. The hourly
  # coop_party_sweep asks the same questions, this runs for those next to a player. INPUT: party
  ("coop_war_loosen", [
    (store_script_param_1, ":party"),
    (try_begin),
      (party_slot_eq, ":party", slot_party_type, spt_kingdom_hero_party),
      (party_slot_eq, ":party", slot_party_coop_battle, 0),
      (party_slot_eq, ":party", slot_party_coop_interact_with, 0),
      (party_slot_eq, ":party", slot_party_coop_encounter_locked, 0),
      (party_get_attached_to, ":host", ":party"),
      (ge, ":host", 0),
      (neg|is_between, ":host", centers_begin, centers_end),
      (party_get_battle_opponent, ":foe", ":party"),
      (lt, ":foe", 0),
      (assign, ":busy", 0),
      (try_begin),
        (party_is_active, ":host"),
        (assign, ":busy", 1),
        (party_slot_eq, ":host", slot_party_coop_battle, 0),
        (party_slot_eq, ":host", slot_party_coop_interact_with, 0),
        (party_get_battle_opponent, ":foe", ":host"),
        (lt, ":foe", 0),
        (call_script, "script_coop_sweep_fights", ":host"),
        (assign, ":busy", reg0),
      (try_end),
      (eq, ":busy", 0),
      (party_detach, ":party"),
      # COOP v54: separate slightly and reset AI target so the engine does not immediately re-attach them in a loop
      (try_begin),
        (party_is_active, ":host"),
        (party_set_ai_behavior, ":party", ai_bhvr_hold),
        (store_distance_to_party_from_party, ":dsep", ":party", ":host"),
        (le, ":dsep", 1),
        (party_relocate_near_party, ":party", ":host", 2),
      (try_end),
      (call_script, "script_coop_party_wake", ":party"),
      (assign, reg1, ":party"), (assign, reg2, ":host"),
      (str_store_string, s60, "@[COOP] BIRLIK_AYRILDI: lord=#{reg1} baska birligin (#{reg2}) icinde kalmisti"),
      (call_script, "script_coop_server_log"),
    (try_end),
  ]),
]

_scene = [
  # ti_on_agent_hit, after the protections. INPUT: who was hit, who hit him, damage, 1 = both on the same side
  # OUTPUT: reg0 = damage that counts, reg1 = 1 when it differs
  ("coop_btl_rule_damage", [
    (store_script_param, ":hurt", 1),
    (store_script_param, ":from", 2),
    (store_script_param, ":damage", 3),
    (store_script_param, ":friends", 4),
    (assign, ":out", ":damage"),
    (try_begin),
      (eq, ":friends", 1),
      (val_mul, ":out", "$g_coop_btl_ff"),
      (val_div, ":out", 100),
    (try_end),
    (try_begin),
      (gt, ":out", 0),
      (is_between, "$g_coop_btl_pdmg", 1, 100),
      (neq, ":hurt", ":from"),
      (agent_is_human, ":hurt"),
      (neg|agent_is_non_player, ":hurt"),
      (neq, "$g_coop_btl_field", coop_field_duel),
      (val_mul, ":out", "$g_coop_btl_pdmg"),
      (val_div, ":out", 100),
      (val_max, ":out", 1),
    (try_end),
    (assign, ":changed", 0),
    (try_begin), (neq, ":out", ":damage"), (assign, ":changed", 1), (try_end),
    (assign, reg0, ":out"), (assign, reg1, ":changed"),
  ]),

  # A besieger on his way to the ladder who has not moved for some seconds walks around whatever holds him: a few steps
  # back and to the side, then coop_btl_storm_tick sends him on. Once per second, only in a siege.
  ("coop_btl_unstick_tick", [
    (set_fixed_point_multiplier, 100),
    (entry_point_get_position, pos55, 10),
    (position_get_x, ":bx", pos55), (position_get_y, ":by", pos55),
    (try_for_agents, ":agent"),
      (agent_is_human, ":agent"), (agent_is_alive, ":agent"), (agent_is_non_player, ":agent"),
      (agent_get_team, ":team", ":agent"),
      (eq, ":team", 0),
      (agent_get_position, pos56, ":agent"),
      (get_distance_between_positions, ":distance", pos55, pos56),
      (position_get_x, ":x", pos56), (position_get_y, ":y", pos56),
      (agent_get_slot, ":detour", ":agent", slot_agent_coop_detour),
      (try_begin),
        (gt, ":detour", 0),
        (val_sub, ":detour", 1),
        (agent_set_slot, ":agent", slot_agent_coop_detour, ":detour"),
        (eq, ":detour", 0),
        (agent_set_slot, ":agent", slot_agent_is_in_scripted_mode, 0), # storm_tick gives him his goal again
      (else_try),
        (eq, ":detour", 0),
        (agent_slot_eq, ":agent", slot_agent_coop_queue, 1), # who waits for his turn may stand still
        (agent_slot_eq, ":agent", slot_agent_is_in_scripted_mode, 1),
        (ge, ":distance", coop_stuck_far_cm), # before the ladder they stand in line
        (agent_get_slot, ":was_x", ":agent", slot_agent_coop_stuck_x),
        (agent_get_slot, ":was_y", ":agent", slot_agent_coop_stuck_y),
        (store_sub, ":dx", ":x", ":was_x"), (val_abs, ":dx"),
        (store_sub, ":dy", ":y", ":was_y"), (val_abs, ":dy"),
        (val_add, ":dx", ":dy"),
        (try_begin),
          (ge, ":dx", coop_stuck_step_cm),
          (agent_set_slot, ":agent", slot_agent_coop_stuck_x, ":x"),
          (agent_set_slot, ":agent", slot_agent_coop_stuck_y, ":y"),
          (agent_set_slot, ":agent", slot_agent_coop_stuck_n, 0),
        (else_try),
          (agent_get_slot, ":n", ":agent", slot_agent_coop_stuck_n),
          (val_add, ":n", 1),
          (agent_set_slot, ":agent", slot_agent_coop_stuck_n, ":n"),
          (store_mod, ":rest", ":n", coop_stuck_sec),
          (eq, ":rest", 0),
          # Every try goes a little farther, on the other side of what is in his way.
          (store_div, ":try", ":n", coop_stuck_sec),
          (val_min, ":try", 5),
          (store_add, ":turn", ":agent", ":try"),
          (val_mod, ":turn", 2),
          (store_mul, ":side", ":try", 250),
          (val_add, ":side", 250),
          (try_begin), (eq, ":turn", 1), (val_mul, ":side", -1), (try_end),
          (val_max, ":distance", 1),
          (store_sub, ":ux", ":x", ":bx"), (val_mul, ":ux", 100), (val_div, ":ux", ":distance"),
          (store_sub, ":uy", ":y", ":by"), (val_mul, ":uy", 100), (val_div, ":uy", ":distance"),
          (store_mul, ":px", ":ux", 250), (store_mul, ":z", ":uy", ":side"), (val_add, ":px", ":z"), (val_div, ":px", 100), (val_add, ":px", ":x"),
          (store_mul, ":py", ":uy", 250), (store_mul, ":z", ":ux", ":side"), (val_sub, ":py", ":z"), (val_div, ":py", 100), (val_add, ":py", ":y"),
          (init_position, pos58),
          (position_set_x, pos58, ":px"), (position_set_y, pos58, ":py"),
          (position_set_z_to_ground_level, pos58),
          (agent_set_scripted_destination, ":agent", pos58, 1, 0),
          (agent_set_slot, ":agent", slot_agent_coop_detour, coop_stuck_detour_sec),
        (try_end),
      (try_end),
    (try_end),
  ]),

  # Another scene is wanted while nobody uses this server. INPUT: scene
  ("coop_btl_warm", [
    (store_script_param_1, ":scene"),
    (try_begin),
      (eq, "$g_coop_btl_state", 0),
      (eq, "$g_coop_btl_id", 0),
      (eq, "$g_coop_btl_pending_id", 0),
      (eq, "$g_coop_btl_warming", 0),
      (gt, ":scene", 0),
      (store_current_scene, ":cur"),
      (neq, ":cur", ":scene"),
      (assign, "$g_coop_btl_warming", 1), # coop_btl_report_idle ends it when the scene stands
      (assign, "$g_coop_btl_mode", 0),
      (start_multiplayer_mission, "mt_coop_battle", ":scene", 1),
      (finish_mission, 0),
    (else_try),
      (eq, "$g_coop_btl_warming", 0),
      (assign, "$g_coop_btl_idle_reported", 0), # says again what it has, or it would never be used
    (try_end),
  ]),
]

_client = [
  # The scene is there, the character is not yet: keep the loading screen until he stands on the field.
  ("coop_client_scene_curtain", [
    (try_begin),
      (neg|multiplayer_is_server),
      (neg|multiplayer_is_campaign),
      (assign, "$g_coop_load_close", 0),
      (assign, "$g_coop_load_dirty", 1),
      (str_store_string, s64, "str_coop_v38_curtain"),
      (neg|is_presentation_active, "prsnt_coop_loading"),
      (start_presentation, "prsnt_coop_loading"),
    (try_end),
  ]),

  # A new line for the open talk. The window draws itself again instead of closing and opening. OUTPUT: reg0 = 1
  ("coop_client_dlg_show", [
    (assign, ":kept", 0),
    (try_begin),
      (is_presentation_active, "prsnt_coop_dialog"),
      (eq, "$g_coop_dlg_kill", 0),
      (assign, "$g_coop_dlg_fresh", 1),
      (assign, ":kept", 1),
    (try_end),
    (assign, reg0, ":kept"),
  ]),
]

coop_v38_scripts = _campaign + _scene + _client

coop_v38_strings = [
  ("coop_v38_prisoner", "Speak with your prisoner {s1}."),
  ("coop_v38_oath", "Swear allegiance to {s1}."),
  ("coop_v38_oath_far", "Ride next to {s55} to swear your oath."),
  ("coop_v38_thanks", "{s55} is pleased that you fought side by side. (+1)"),
  ("coop_v38_curtain", "Taking the field..."),
  ("coop_v38_captor_notice", "{s53} is your prisoner. Open your camp menu to release them or ask for a ransom."),
]
