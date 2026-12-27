# -*- coding: utf-8 -*-
# Warband Co-op Campaign - v39
#
# Dunya  : Native'de "trp_player" ve "p_main_party" uzerinden donen isler her oyuncu icin: dunya zorlugu, kira ve gumruk,
#          sohret, yagma haberi, lordlarin oyuncu ordusunu hesaba katmasi, gorevdeki suru.
# Birlik : arkadasini haritada takip etme.
# Sahne  : sehirlerdeki gizli sandiklar, her oyuncuya bir kez.
#
# Bu dosyadaki betikler ve metinler listelerin SONUNA eklenir, eski numaralar degismez.
from header_common import *
from header_operations import *
from header_parties import *
from header_triggers import *
from header_presentations import *
from module_constants import *
from module_coop_constants import *
from module_coop_v60 import coop_add_xp
from header_items import *
from module_coop_war import _hk

_PARTIES = [(store_add, ":pl_end", "p_coop_player_00", coop_max_players)]


def _log(text):
  return [(str_store_string, s60, text), (call_script, "script_coop_server_log")]


_world = [
  # Native reads the level of trp_player for the size of parties, the number of bandits and what they are worth. On the
  # server he never fights, so the world stayed at level 1. He gets the experience of the best character of the world.
  ("coop_world_level", [
    (assign, ":best", 0),
    (try_for_range, ":k", 0, coop_max_players),
      (store_add, ":party", "p_coop_player_00", ":k"),
      (party_slot_ge, ":party", slot_party_coop_owner_uid, 1),
      (party_slot_eq, ":party", slot_party_coop_char_created, 1),
      (store_add, ":actor", "trp_coop_player_00", ":k"),
      (troop_get_xp, ":xp", ":actor"),
      (val_max, ":best", ":xp"),
    (try_end),
    # COOP v54: scale world bandit progression level by [Coop] bandit_scale (50/100/150/200)
    (assign, ":bscale", "$g_coop_rule_bandit"),
    (try_begin), (le, ":bscale", 0), (assign, ":bscale", 100), (try_end),
    (try_begin),
      (neq, ":bscale", 100),
      (val_mul, ":best", ":bscale"),
      (val_div, ":best", 100),
    (try_end),
    (troop_get_xp, ":now", "trp_player"),
    (try_begin),
      (gt, ":best", ":now"),
      (store_character_level, ":old", "trp_player"),
      (store_sub, ":more", ":best", ":now"),
      ] + coop_add_xp(":more", "trp_player") + [
      (store_character_level, ":new", "trp_player"),
      (neq, ":old", ":new"),
      (assign, reg1, ":old"), (assign, reg2, ":new"),
  ] + _log("@[COOP] DUNYA SEVIYESI: {reg1} -> {reg2}") + [
    (try_end),
  ]),

  # What the estates of a player earned since the last pay day, as in the Native budget report: rents and tariffs, less
  # the loss of a realm that is too large for one lord. INPUT: troop. OUTPUT: reg0
  ("coop_collect_rents", [
    (store_script_param_1, ":actor"),
    (assign, ":total", 0), (assign, ":weight", 0),
    (try_for_range, ":center", centers_begin, centers_end),
      (party_slot_eq, ":center", slot_town_lord, ":actor"),
      (val_add, ":weight", 1),
      (assign, ":limit", coop_rent_limit),
      (try_begin),
        (is_between, ":center", towns_begin, towns_end),
        (val_add, ":weight", 1),
        (val_mul, ":limit", 2),
      (try_end),
      (party_get_slot, ":sum", ":center", slot_center_accumulated_rents),
      (party_get_slot, ":tariffs", ":center", slot_center_accumulated_tariffs),
      (val_add, ":sum", ":tariffs"),
      (party_set_slot, ":center", slot_center_accumulated_rents, 0),
      (party_set_slot, ":center", slot_center_accumulated_tariffs, 0),
      # Worlds of older versions never emptied the chest. Nobody gets the money of a whole year at once.
      (val_max, ":sum", 0), (val_min, ":sum", ":limit"),
      (val_add, ":total", ":sum"),
    (try_end),
    (game_get_reduce_campaign_ai, ":ease"),
    (assign, ":free", 4), (assign, ":loss", 4),
    (try_begin), (eq, ":ease", 0), (assign, ":free", 2), (assign, ":loss", 5),
    (else_try), (eq, ":ease", 2), (assign, ":free", 6), (assign, ":loss", 3), (try_end),
    (try_begin),
      (gt, ":weight", ":free"),
      (store_sub, ":ratio", ":weight", ":free"),
      (val_mul, ":ratio", ":loss"),
      (val_min, ":ratio", 65),
      (store_mul, ":lost", ":total", ":ratio"),
      (val_div, ":lost", 100),
      (val_sub, ":total", ":lost"),
    (try_end),
    (assign, reg0, ":total"),
  ]),

  # Native: renown fades by 0.5% a week. INPUT: troop
  ("coop_renown_fades", [
    (store_script_param_1, ":actor"),
    (call_script, "script_coop_read_renown", ":actor"),
    (assign, ":renown", reg0),
    (store_div, ":less", ":renown", 200),
    (try_begin),
      (gt, ":less", 0),
      (val_sub, ":renown", ":less"),
      (troop_set_slot, ":actor", slot_troop_renown, ":renown"),
      (troop_set_slot, ":actor", slot_troop_coop_renown, ":renown"),
    (try_end),
  ]),

  # The lords count the armies of the players as well. Runs after the Native part, which knows lords only. INPUT: party
  ("coop_ai_sees_players", [
    (store_script_param_1, ":party"),
    (store_faction_of_party, ":fac", ":party"),
    (party_get_slot, ":friends", ":party", slot_party_nearby_friend_strength),
    (party_get_slot, ":enemies", ":party", slot_party_nearby_enemy_strength),
  ] + _PARTIES + [
    (try_for_range, ":army", "p_coop_player_00", ":pl_end"),
      (neq, ":army", ":party"),
      (party_is_active, ":army"),
      (party_slot_ge, ":army", slot_party_coop_player, 1),
      (party_slot_eq, ":army", slot_party_coop_captive, 0),
      (store_distance_to_party_from_party, ":distance", ":army", ":party"),
      (lt, ":distance", 20),
      (store_faction_of_party, ":army_fac", ":army"),
      (store_relation, ":relation", ":army_fac", ":fac"),
      (this_or_next|neq, ":relation", 0),
      (eq, ":army_fac", ":fac"),
      (party_get_slot, ":strength", ":army", slot_party_cached_strength),
      (try_begin), (lt, ":distance", 5),
      (else_try), (lt, ":distance", 10), (val_div, ":strength", 2),
      (else_try), (lt, ":distance", 15), (val_div, ":strength", 4),
      (else_try), (val_div, ":strength", 8), (try_end),
      (try_begin),
        (this_or_next|eq, ":army_fac", ":fac"),
        (gt, ":relation", 0),
        (val_add, ":friends", ":strength"),
      (else_try),
        (val_add, ":enemies", ":strength"),
      (try_end),
    (try_end),
    (party_set_slot, ":party", slot_party_nearby_friend_strength, ":friends"),
    (party_set_slot, ":party", slot_party_nearby_enemy_strength, ":enemies"),
  ]),

  ("coop_ai_player_strength", _PARTIES + [
    (try_for_range, ":army", "p_coop_player_00", ":pl_end"),
      (party_is_active, ":army"),
      (party_slot_ge, ":army", slot_party_coop_player, 1),
      (call_script, "script_party_calculate_strength", ":army", 0),
    (try_end),
  ]),

  # Distance from a party to the nearest player who is in the game. OUTPUT: reg0, 0 = nobody is playing
  ("coop_player_distance", [
    (store_script_param_1, ":party"),
    (assign, ":near", 0),
  ] + _PARTIES + [
    (try_for_range, ":army", "p_coop_player_00", ":pl_end"),
      (party_is_active, ":army"),
      (party_slot_ge, ":army", slot_party_coop_player, 1),
      (store_distance_to_party_from_party, ":distance", ":army", ":party"),
      (val_max, ":distance", 1),
      (try_begin),
        (this_or_next|eq, ":near", 0),
        (lt, ":distance", ":near"),
        (assign, ":near", ":distance"),
      (try_end),
    (try_end),
    (assign, reg0, ":near"),
  ]),

  # A village of a player is being raided. INPUT: village, raider
  ("coop_raid_tell", [
    (store_script_param, ":village", 1),
    (store_script_param, ":raider", 2),
    (store_faction_of_party, ":fac", ":raider"),
    (call_script, "script_coop_siege_tell", ":village", ":fac", coop_mail_raided),
  ]),
]


_ride = [
  # INPUT: party of the player who follows, party of his friend
  ("coop_follow_start", [
    (store_script_param, ":party", 1),
    (store_script_param, ":friend", 2),
    (party_set_slot, ":friend", slot_party_coop_follow, 0), # nobody follows in a circle
    (store_add, ":mark", ":friend", 1),
    (party_set_slot, ":party", slot_party_coop_follow, ":mark"),
    (party_set_ai_behavior, ":party", ai_bhvr_escort_party),
    (party_set_ai_object, ":party", ":friend"),
    (party_get_slot, ":player", ":party", slot_party_coop_player), (val_sub, ":player", 1),
    (try_begin),
      (ge, ":player", 0), (player_is_active, ":player"),
      (str_store_party_name, s55, ":friend"),
      (str_store_string, s61, "str_coop_v39_follow"),
      (call_script, "script_coop_server_notice", ":player"),
    (try_end),
    (party_get_slot, ":player", ":friend", slot_party_coop_player), (val_sub, ":player", 1),
    (try_begin),
      (ge, ":player", 0), (player_is_active, ":player"),
      (str_store_party_name, s55, ":party"),
      (str_store_string, s61, "str_coop_v39_followed"),
      (call_script, "script_coop_server_notice", ":player"),
    (try_end),
  ]),

  # Four times a second while nothing holds the party. Any order of his own ends it. INPUT: player, party
  ("coop_follow_tick", [
    (store_script_param, ":player", 1),
    (store_script_param, ":party", 2),
    (party_get_slot, ":friend", ":party", slot_party_coop_follow),
    (try_begin),
      (gt, ":friend", 0),
      (val_sub, ":friend", 1),
      (assign, ":go", 0),
      (try_begin),
        (party_is_active, ":friend"),
        (party_slot_ge, ":friend", slot_party_coop_player, 1),
        (party_slot_eq, ":friend", slot_party_coop_captive, 0),
        (assign, ":go", 1),
      (try_end),
      (get_party_ai_behavior, ":behavior", ":party"),
      (get_party_ai_object, ":object", ":party"),
      (try_begin),
        (eq, ":go", 1),
        # A window that closed left the party standing. He rides on.
        (eq, ":behavior", ai_bhvr_hold),
        (party_slot_eq, ":party", slot_party_coop_mnu_rest_on, 0),
        (party_set_ai_behavior, ":party", ai_bhvr_escort_party),
        (party_set_ai_object, ":party", ":friend"),
      (else_try),
        (this_or_next|eq, ":go", 0),
        (this_or_next|neq, ":behavior", ai_bhvr_escort_party),
        (neq, ":object", ":friend"),
        (party_set_slot, ":party", slot_party_coop_follow, 0),
        (try_begin), (eq, ":go", 0), (party_set_ai_behavior, ":party", ai_bhvr_hold), (try_end),
        (str_store_party_name, s55, ":friend"),
        (str_store_string, s61, "str_coop_v39_follow_end"),
        (call_script, "script_coop_server_notice", ":player"),
      (try_end),
    (try_end),
  ]),
]


_chests = [
  # Client of a visit, twice a second: say that the chest can be opened, once each time he comes near.
  ("coop_client_chest_hint", [
    (store_mission_timer_a_msec, ":now"),
    (try_begin),
      (store_sub, ":since", ":now", "$g_coop_chest_ms"),
      (neg|is_between, ":since", 0, 500),
      (assign, "$g_coop_chest_ms", ":now"),
      (assign, ":near", 0),
      (try_begin),
        (multiplayer_get_my_player, ":me"),
        (ge, ":me", 0),
        (player_get_agent_id, ":agent", ":me"),
        (ge, ":agent", 0), (agent_is_active, ":agent"),
        (call_script, "script_cf_coop_near_chest", ":agent"),
        (assign, ":near", 1),
      (try_end),
      (neq, ":near", "$g_coop_chest_near"),
      (assign, "$g_coop_chest_near", ":near"),
      (eq, ":near", 1),
      (display_message, "str_coop_v39_chest_hint", 0xFFE0C080),
    (try_end),
  ]),

  # The hidden chest of a town: Sargoth and Tihr share one, as in Native. INPUT: center. OUTPUT: reg0 = 1..3, 0 = none
  ("coop_chest_of", [
    (store_script_param_1, ":center"),
    (assign, reg0, 0),
    (try_begin), (eq, ":center", "p_town_13"), (assign, reg0, 1),
    (else_try), (eq, ":center", "p_town_5"), (assign, reg0, 2),
    (else_try), (eq, ":center", "p_town_2"), (assign, reg0, 3), (try_end),
  ]),

  # Is this agent next to a chest? Fails when he is not. INPUT: agent
  ("cf_coop_near_chest", [
    (store_script_param_1, ":agent"),
    (store_current_scene, ":scene"), # there are chests in castles and houses too, those are furniture
    (this_or_next|eq, ":scene", "scn_town_13_center"),
    (this_or_next|eq, ":scene", "scn_town_5_center"),
    (eq, ":scene", "scn_town_2_center"),
    (agent_get_position, pos51, ":agent"),
    (assign, ":found", 0),
  ] + [op for prop in ("spr_chest_a", "spr_container_small_chest", "spr_container_chest_b", "spr_container_chest_c")
       for op in (
      (scene_prop_get_num_instances, ":n", prop),
      (try_for_range, ":i", 0, ":n"),
        (scene_prop_get_instance, ":instance", prop, ":i"),
        (ge, ":instance", 0),
        (prop_instance_get_position, pos52, ":instance"),
        (get_distance_between_positions, ":distance", pos51, pos52),
        (le, ":distance", coop_chest_reach_cm),
        (assign, ":found", 1),
      (try_end))] + [
    (eq, ":found", 1),
  ]),

  # Scene server, when the people of a visit are placed. Of the Native town scenes only Rivacheg still has its chest. In Tihr
  # and Jelkala it stands behind the barrels farthest from every entry.
  ("coop_chest_place", [
    (store_script_param_1, ":center"),
    (assign, ":barrel", -1),
    (try_begin), (eq, ":center", "p_town_2"), (assign, ":barrel", 1),
    (else_try), (eq, ":center", "p_town_5"), (assign, ":barrel", 13), (try_end),
    (scene_prop_get_num_instances, ":there", "spr_container_chest_b"),
    (try_begin),
      (ge, ":barrel", 0),
      (eq, ":there", 0),
      (scene_prop_get_num_instances, ":n", "spr_tavern_barrel"),
      (lt, ":barrel", ":n"),
      (scene_prop_get_instance, ":instance", "spr_tavern_barrel", ":barrel"),
      (ge, ":instance", 0),
      (prop_instance_get_position, pos52, ":instance"),
      (set_fixed_point_multiplier, 100),
      (position_get_x, ":x", pos52), (position_get_y, ":y", pos52),
      (init_position, pos52), # upright, whatever way the barrel lies
      (val_add, ":x", 130),
      (position_set_x, pos52, ":x"), (position_set_y, pos52, ":y"),
      (position_set_z, pos52, 3000),
      (position_set_z_to_ground_level, pos52),
      (set_spawn_position, pos52),
      (spawn_scene_prop, "spr_container_chest_b"),
      (assign, ":there", 1),
    (try_end),
    (assign, reg1, ":center"), (assign, reg2, ":there"),
  ] + _log("@[COOP] SANDIK: merkez=#{reg1} sahnede={reg2}") + [
  ]),

  # Campaign server: the chest opens once for every character. INPUT: party, troop, center. OUTPUT: reg0 = done, reg1 = what
  # it was: chest 1..3, 10 = already empty, 11 = no room
  ("coop_chest_take", [
    (store_script_param, ":party", 1),
    (store_script_param, ":actor", 2),
    (store_script_param, ":center", 3),
    (assign, ":ok", 0), (assign, ":what", 10),
    (call_script, "script_coop_chest_of", ":center"),
    (assign, ":chest", reg0),
    (try_begin),
      (gt, ":chest", 0),
      (assign, ":bit", 1),
      (try_begin), (eq, ":chest", 2), (assign, ":bit", 2), (else_try), (eq, ":chest", 3), (assign, ":bit", 4), (try_end),
      (party_get_slot, ":taken", ":party", slot_party_coop_chests),
      (store_and, ":mine", ":taken", ":bit"),
      (eq, ":mine", 0),
      (store_free_inventory_capacity, ":room", ":actor"),
      (try_begin),
        (lt, ":room", 2),
        (assign, ":what", 11),
      (else_try),
        (val_or, ":taken", ":bit"),
        (party_set_slot, ":party", slot_party_coop_chests, ":taken"),
        (try_begin),
          (eq, ":chest", 1),
          (troop_add_item, ":actor", "itm_strange_armor", 0), (troop_add_item, ":actor", "itm_strange_short_sword", 0),
        (else_try),
          (eq, ":chest", 2),
          (troop_add_item, ":actor", "itm_strange_boots", 0), (troop_add_item, ":actor", "itm_strange_sword", 0),
        (else_try),
          (troop_add_item, ":actor", "itm_strange_helmet", 0), (troop_add_item, ":actor", "itm_strange_great_sword", 0),
        (try_end),
        (assign, ":ok", 1), (assign, ":what", ":chest"),
      (try_end),
    (try_end),
    (assign, reg0, ":ok"), (assign, reg1, ":what"),
  ]),
]

_field = [
  # Scene server: weapons and shields that the last visit or battle left on the ground. A scene that is used again without a
  # restart (inns, towns) kept them. Never while somebody plays here.
  ("coop_btl_sweep", [
    (assign, ":busy", 0),
    (try_for_agents, ":agent"),
      (agent_is_active, ":agent"), (agent_is_human, ":agent"), (agent_is_alive, ":agent"),
      (neg|agent_is_non_player, ":agent"),
      (assign, ":busy", 1),
    (try_end),
    (try_begin),
      (eq, ":busy", 0),
      (call_script, "script_coop_btl_left_count"), (assign, ":before", reg0),
      (multiplayer_clear_scene),
      (gt, ":before", 0),
      (call_script, "script_coop_btl_left_count"), (assign, reg2, reg0),
      (assign, reg1, ":before"),
  ] + _log("@[COOP] YERDEKI ESYA: {reg1} -> {reg2}") + [
    (try_end),
  ]),

  # OUTPUT: reg0 = items that lie on the ground
  ("coop_btl_left_count", [
    (assign, ":total", 0),
    (try_for_range, ":item", 1, "itm_items_end"),
      (scene_spawned_item_get_num_instances, ":n", ":item"),
      (val_add, ":total", ":n"),
    (try_end),
    (assign, reg0, ":total"),
  ]),

  # A visitor goes: his weapons go with him. INPUT: player
  ("coop_btl_visitor_strip", [
    (store_script_param_1, ":player"),
    (try_begin),
      (player_get_agent_id, ":agent", ":player"),
      (ge, ":agent", 0), (agent_is_active, ":agent"),
      (try_for_range, ":slot", 0, 4),
        (agent_get_item_slot, ":item", ":agent", ":slot"),
        (gt, ":item", 0),
        (agent_unequip_item, ":agent", ":item", ":slot"),
      (try_end),
    (try_end),
  ]),
]

_store = [
  # Native has a troop for the seneschal of every town and castle and never uses it. His baggage is the chest of the place:
  # it is saved with the world and stays with the place when its lord changes. INPUT: center. OUTPUT: reg0 = troop or -1
  ("coop_store_troop", [
    (store_script_param_1, ":center"),
    (assign, ":troop", -1),
    (try_begin),
      (is_between, ":center", towns_begin, towns_end),
      (store_sub, ":troop", ":center", towns_begin), (val_add, ":troop", "trp_town_1_seneschal"),
    (else_try),
      (is_between, ":center", castles_begin, castles_end),
      (store_sub, ":troop", ":center", castles_begin), (val_add, ":troop", "trp_castle_1_seneschal"),
    (try_end),
    (assign, reg0, ":troop"),
  ]),
]


# Native: who fights with a weapon gets better with it. The engine does that for the one player of a single player game only.
_practice = [
  # Battle server, for every blow. INPUT: who was hit, who hit, damage, weapon or missile
  ("coop_btl_practice", [
    (store_script_param, ":hurt", 1),
    (store_script_param, ":from", 2),
    (store_script_param, ":damage", 3),
    (store_script_param, ":weapon", 4),
    (try_begin),
      (eq, "$g_coop_btl_mode", 0),
      (gt, "$g_coop_btl_res_dict", 0),
      (gt, ":damage", 0),
      (is_between, ":weapon", all_items_begin, all_items_end),
      (ge, ":hurt", 0), (ge, ":from", 0),
      (agent_is_active, ":hurt"), (agent_is_active, ":from"),
      (agent_is_human, ":from"),
      (try_begin),
        (neg|agent_is_human, ":hurt"),
        (agent_get_rider, ":hurt", ":hurt"),
      (try_end),
      (ge, ":hurt", 0),
      (agent_get_team, ":a", ":hurt"), (agent_get_team, ":b", ":from"),
      (neq, ":a", ":b"),
      (assign, ":kind", -1), (assign, ":id", 0),
      (try_begin),
        (neg|agent_is_non_player, ":from"), (agent_slot_eq, ":from", slot_agent_coop_is_player, 1), # v48: not as a soldier
        (agent_get_player_id, ":player", ":from"),
        (ge, ":player", 0), (player_is_active, ":player"),
        (player_get_unique_id, ":id", ":player"),
        (gt, ":id", 0),
        (assign, ":kind", 1),
      (else_try),
        (agent_is_non_player, ":from"),
        (agent_get_troop_id, ":id", ":from"),
        (is_between, ":id", companions_begin, companions_end),
        (assign, ":kind", 0),
      (try_end),
      (ge, ":kind", 0),
      (item_get_type, ":type", ":weapon"),
      (assign, ":k", -1),
      (try_begin), (eq, ":type", itp_type_one_handed_wpn), (assign, ":k", 0),
      (else_try),
        (eq, ":type", itp_type_two_handed_wpn), (assign, ":k", 1),
        (agent_get_wielded_item, ":shield", ":from", 1),
        (gt, ":shield", 0), (assign, ":k", 0), # a bastard sword next to a shield
      (else_try), (eq, ":type", itp_type_polearm), (assign, ":k", 2),
      (else_try), (this_or_next|eq, ":type", itp_type_bow), (eq, ":type", itp_type_arrows), (assign, ":k", 3),
      (else_try), (this_or_next|eq, ":type", itp_type_crossbow), (eq, ":type", itp_type_bolts), (assign, ":k", 4),
      (else_try), (eq, ":type", itp_type_thrown), (assign, ":k", 5), (try_end),
      (ge, ":k", 0),
      (val_min, ":damage", 100), # nobody has more to lose
  ] + _hk("use", ":k") + [
      (dict_get_int, ":sum", "$g_coop_btl_res_dict", s51, 0),
      (val_add, ":sum", ":damage"),
      (dict_set_int, "$g_coop_btl_res_dict", s51, ":sum"),
    (try_end),
  ]),

  # Battle server: what a fallen enemy is worth to the one who brought him down. Native: (level + 10) squared, a tenth of it.
  # INPUT: killer, dead
  ("coop_btl_kill_worth", [
    (store_script_param, ":killer", 1),
    (store_script_param, ":dead", 2),
    (try_begin),
      (eq, "$g_coop_btl_mode", 0),
      (gt, "$g_coop_btl_res_dict", 0),
      (ge, ":killer", 0), (ge, ":dead", 0),
      (agent_is_active, ":killer"), (agent_is_active, ":dead"),
      (agent_is_human, ":killer"), (agent_is_human, ":dead"),
      (agent_get_team, ":a", ":killer"), (agent_get_team, ":b", ":dead"),
      (neq, ":a", ":b"),
      (agent_get_troop_id, ":troop", ":dead"),
      (store_character_level, ":worth", ":troop"),
      (val_add, ":worth", 10), (val_mul, ":worth", ":worth"), (val_div, ":worth", 10),
      (val_add, ":worth", 15),
      (assign, ":kind", -1),
      (try_begin),
        (neg|agent_is_non_player, ":killer"), (agent_slot_eq, ":killer", slot_agent_coop_is_player, 1), # v48
        (agent_get_player_id, ":player", ":killer"),
        (ge, ":player", 0), (player_is_active, ":player"),
        (player_get_unique_id, ":id", ":player"),
        (gt, ":id", 0),
        (assign, ":kind", 1),
      (else_try),
        (agent_is_non_player, ":killer"),
        (agent_get_troop_id, ":id", ":killer"),
        (troop_is_hero, ":id"),
        (assign, ":kind", 0),
      (try_end),
      (ge, ":kind", 0),
  ] + _hk("kxp") + [
      (dict_get_int, ":sum", "$g_coop_btl_res_dict", s51, 0),
      (val_add, ":sum", ":worth"),
      (dict_set_int, "$g_coop_btl_res_dict", s51, ":sum"),
    (try_end),
  ]),

  # Campaign: Native party_give_xp_and_gold, what the beaten side was worth. Heroes do not count. INPUT: result, rows, side that won,
  # number of the beaten. OUTPUT: reg0 = experience
  ("coop_beaten_worth", [
    (store_script_param, ":d", 1),
    (store_script_param, ":rows", 2),
    (store_script_param, ":winner", 3),
    (store_script_param, ":beaten", 4),
    (assign, ":total", 0),
    (try_for_range, ":i", 0, ":rows"),
      (assign, reg20, ":i"),
      (str_store_string, s51, "@p{reg20}_side"),
      (dict_get_int, ":side", ":d", s51, ":winner"),
      (neq, ":side", ":winner"),
      (str_store_string, s51, "@p{reg20}_n"),
      (dict_get_int, ":stacks", ":d", s51, 0),
      (try_for_range, ":j", 0, ":stacks"),
        (assign, reg21, ":j"),
        (str_store_string, s51, "@p{reg20}_s{reg21}_t"),
        (dict_get_int, ":troop", ":d", s51, -1),
        (gt, ":troop", 0),
        (neg|troop_is_hero, ":troop"),
        (str_store_string, s51, "@p{reg20}_s{reg21}_dead"),
        (dict_get_int, ":fell", ":d", s51, 0),
        (str_store_string, s51, "@p{reg20}_s{reg21}_wnd"),
        (dict_get_int, ":more", ":d", s51, 0),
        (val_add, ":fell", ":more"),
        (gt, ":fell", 0),
        (store_character_level, ":worth", ":troop"),
        (val_add, ":worth", 10), (val_mul, ":worth", ":worth"), (val_div, ":worth", 10),
        (val_mul, ":worth", ":fell"),
        (val_add, ":total", ":worth"),
      (try_end),
    (try_end),
    (try_begin),
      (eq, ":total", 0),
      (store_mul, ":total", ":beaten", 22),
    (try_end),
    (val_min, ":total", 40000),
    (assign, reg0, ":total"),
  ]),

  # Campaign, with the result of a battle, won or lost. INPUT: result, 1 player / 0 companion, uid / troop, troop, party to tell or -1
  ("coop_practice_home", [
    (store_script_param, ":d", 1),
    (store_script_param, ":kind", 2),
    (store_script_param, ":id", 3),
    (store_script_param, ":troop", 4),
    (store_script_param, ":party", 5),
    (store_skill_level, ":ease", "skl_weapon_master", ":troop"),
    (val_mul, ":ease", 20), (val_add, ":ease", 100),
    (try_for_range, ":k", 0, 6),
  ] + _hk("use", ":k") + [
      (dict_get_int, ":points", ":d", s51, 0),
      (gt, ":points", 0),
      (val_mul, ":points", ":ease"), (val_div, ":points", 100),
      (store_proficiency_level, ":level", ":troop", ":k"),
      (assign, ":more", 0),
      (assign, ":end", 20), # points in one battle
      (try_for_range, ":unused", 0, ":end"),
        (store_add, ":cost", ":level", coop_wp_cost), (val_add, ":cost", ":more"),
        (try_begin),
          (ge, ":points", ":cost"),
          (val_sub, ":points", ":cost"),
          (val_add, ":more", 1),
        (else_try),
          (assign, ":end", 0),
          (store_random_in_range, ":luck", 0, ":cost"), # the rest is not lost
          (lt, ":luck", ":points"),
          (val_add, ":more", 1),
        (try_end),
      (try_end),
      (store_sub, ":room", coop_wp_max, ":level"),
      (val_min, ":more", ":room"),
      (gt, ":more", 0),
      (troop_raise_proficiency_linear, ":troop", ":k", ":more"),
      (ge, ":party", 0),
      (store_proficiency_level, ":level", ":troop", ":k"),
      (store_add, ":slot", slot_party_coop_wp_new, ":k"),
      (party_set_slot, ":party", ":slot", ":level"),
      (party_set_slot, ":party", slot_party_coop_wp_tell, 1),
    (try_end),
  ]),

  # The player and his part of a result. INPUT: result, party
  ("coop_practice_player", [
    (store_script_param, ":d", 1),
    (store_script_param, ":party", 2),
    (try_begin),
      (store_sub, ":index", ":party", "p_coop_player_00"),
      (is_between, ":index", 0, coop_max_players),
      (party_get_slot, ":uid", ":party", slot_party_coop_owner_uid),
      (gt, ":uid", 0),
      (store_add, ":troop", "trp_coop_player_00", ":index"),
      (call_script, "script_coop_practice_home", ":d", 1, ":uid", ":troop", ":party"),
    (try_end),
  ]),

  # He is on the map and no window is open. INPUT: player, party
  ("coop_practice_tell", [
    (store_script_param, ":player", 1),
    (store_script_param, ":party", 2),
    (try_begin),
      (party_slot_eq, ":party", slot_party_coop_wp_tell, 1),
      (party_set_slot, ":party", slot_party_coop_wp_tell, 0),
      (try_for_range, ":k", 0, 6),
        (store_add, ":slot", slot_party_coop_wp_new, ":k"),
        (party_get_slot, reg1, ":party", ":slot"),
        (gt, reg1, 0),
        (party_set_slot, ":party", ":slot", 0),
        (store_add, ":text", "str_coop_v39_wp_0", ":k"),
        (str_store_string, s61, ":text"),
        (call_script, "script_coop_server_notice", ":player"),
      (try_end),
      (call_script, "script_coop_server_send_char_sync", ":player"),
    (try_end),
  ]),

  # Battle server: a party left early and its result is on its way. If it comes back, it starts from nothing. INPUT: uid
  ("coop_practice_sent", [
    (store_script_param_1, ":id"),
    (assign, ":kind", 1),
    (try_for_range, ":k", 0, 6),
  ] + _hk("use", ":k") + [
      (dict_set_int, "$g_coop_btl_res_dict", s51, 0),
    (try_end),
  ]),
]


def _pad(event_ops, send):
  return [(multiplayer_message_init, coop_msg_reg), (multiplayer_message_put_int, coop_msg_reg, 0, coop_bits_wse2_pad)] + event_ops + [send]


_chat = [
  # Client on the map, Enter: a line for the others who are on the map.
  ("coop_client_chat_key", [
    (try_begin),
      (this_or_next|key_clicked, key_enter),
      (key_clicked, key_numpad_enter),
      (map_free),
      (eq, "$g_coop_boot_guard_done", 1),
      (eq, "$g_coop_nm_active", 0),
      (eq, "$nr_window", 0),
      (eq, "$g_coop_in_center", 0),
      (neg|is_presentation_active, "prsnt_coop_dialog"),
      (neg|is_presentation_active, "prsnt_coop_loading"),
      (neg|is_presentation_active, "prsnt_coop_battle_join"),
      (neg|is_presentation_active, "prsnt_coop_chat"),
      (start_presentation, "prsnt_coop_chat"),
    (try_end),
  ]),

  # INPUT: 0 = the line in s1, 1 = "come to me"
  ("coop_client_chat_send", [
    (store_script_param_1, ":kind"),
  ] + _pad([(multiplayer_message_put_int, coop_msg_reg, ":kind", 4), (multiplayer_message_put_string, coop_msg_reg, s1)],
           (multiplayer_send_composite_message_to_server, coop_ev_c2s_chat, coop_msg_reg)) + [
  ]),

  # Campaign server. INPUT: player
  ("coop_chat_recv", [
    (store_script_param_1, ":player"),
    (multiplayer_cur_message_get_int, ":kind", 4),
    (multiplayer_cur_message_get_string, s56),
    (try_begin),
      (player_slot_ge, ":player", slot_player_coop_state, coop_state_hello_ok),
      (player_get_party_id, ":party", ":player"),
      (ge, ":party", 0), (party_is_active, ":party"),
      (store_application_time, ":now"),
      (player_get_slot, ":last", ":player", slot_player_coop_chat_ms),
      (store_sub, ":since", ":now", ":last"),
      (neg|is_between, ":since", 0, coop_chat_gap_ms),
      (player_set_slot, ":player", slot_player_coop_chat_ms, ":now"),
      (assign, ":ok", 1),
      (try_begin),
        (eq, ":kind", 1),
        # Where he is, by the nearest place.
        (assign, ":best", -1), (assign, ":near", 1000000),
        (try_for_range, ":center", centers_begin, centers_end),
          (party_is_active, ":center"),
          (store_distance_to_party_from_party, ":distance", ":party", ":center"),
          (lt, ":distance", ":near"),
          (assign, ":near", ":distance"), (assign, ":best", ":center"),
        (try_end),
        (try_begin), (ge, ":best", 0), (str_store_party_name, s56, ":best"), (else_try), (assign, ":ok", 0), (try_end),
        (call_script, "script_coop_beacon_on", ":party"),
      (else_try),
        (eq, ":kind", 0),
        (str_length, ":length", s56),
        (neg|is_between, ":length", 1, coop_chat_max + 1),
        (assign, ":ok", 0),
      (else_try),
        (neq, ":kind", 0),
        (assign, ":ok", 0),
      (try_end),
      (eq, ":ok", 1),
      (str_store_party_name, s55, ":party"),
      (assign, ":others", 0),
      (try_for_players, ":other", 1),
        (player_is_active, ":other"),
        (player_slot_ge, ":other", slot_player_coop_state, coop_state_hello_ok),
  ] + _pad([(multiplayer_message_put_int, coop_msg_reg, ":kind", 4), (multiplayer_message_put_string, coop_msg_reg, s55),
            (multiplayer_message_put_string, coop_msg_reg, s56)],
           (multiplayer_send_composite_message_to_player, ":other", coop_ev_s2c_chat, coop_msg_reg)) + [
        (neq, ":other", ":player"),
        (val_add, ":others", 1),
      (try_end),
      (call_script, "script_coop_chat_put", 0, ":kind"), # v41: friends in a battle or a town read it too
      (eq, ":others", 0),
      (assign, ":scenes", 0),
      (try_for_range, ":slot", 0, coop_battle_max_slots),
        (store_add, ":meta", "p_coop_player_00", ":slot"), (party_slot_eq, ":meta", slot_battle_meta_active, 1), (assign, ":scenes", 1),
      (try_end),
      (eq, ":scenes", 0),
      (str_store_string, s61, "str_coop_v39_chat_alone"),
      (call_script, "script_coop_server_notice", ":player"),
    (try_end),
  ]),
]


def _label(var, text, x, y, size, color, flags=tf_with_outline):
  return [
    (create_text_overlay, var, text, flags),
    (overlay_set_color, var, color),
    (position_set_x, pos1, size), (position_set_y, pos1, size), (overlay_set_size, var, pos1),
    (position_set_x, pos1, x), (position_set_y, pos1, y), (overlay_set_position, var, pos1),
  ]


# $g_coop_chat_done: 1 = this window has said what it had to say. The key that opened it must not close it again.
coop_v39_presentations = [
  ("coop_chat", prsntf_manual_end_only, 0, [
    (ti_on_presentation_load, [
      (set_fixed_point_multiplier, 1000),
      (assign, "$g_coop_chat_done", 0),
      (create_mesh_overlay, ":back", "mesh_white_plane"),
      (overlay_set_color, ":back", 0x101010), (overlay_set_alpha, ":back", 0xB0),
      (position_set_x, pos1, 28000), (position_set_y, pos1, 6500), (overlay_set_size, ":back", pos1),
      (position_set_x, pos1, 220), (position_set_y, pos1, 100), (overlay_set_position, ":back", pos1),
  ] + _label(":title", "str_coop_v39_chat_title", 240, 200, 900, 0xFFFFDD88) + [
      (create_simple_text_box_overlay, "$g_coop_chat_box"),
      (position_set_x, pos1, 240), (position_set_y, pos1, 165), (overlay_set_position, "$g_coop_chat_box", pos1),
      (position_set_x, pos1, 520), (position_set_y, pos1, 1000), (overlay_set_size, "$g_coop_chat_box", pos1),
      (create_game_button_overlay, "$g_coop_chat_say", "str_coop_v39_chat_say"),
      (position_set_x, pos1, 310), (position_set_y, pos1, 110), (overlay_set_position, "$g_coop_chat_say", pos1),
      (create_game_button_overlay, "$g_coop_chat_come", "str_coop_v39_chat_come"),
      (position_set_x, pos1, 500), (position_set_y, pos1, 110), (overlay_set_position, "$g_coop_chat_come", pos1),
      (create_game_button_overlay, "$g_coop_chat_shut", "str_coop_v39_chat_shut"),
      (position_set_x, pos1, 690), (position_set_y, pos1, 110), (overlay_set_position, "$g_coop_chat_shut", pos1),
      (overlay_obtain_focus, "$g_coop_chat_box"),
      (store_application_time, "$g_coop_chat_open_ms"),
      (presentation_set_duration, 999999),
    ]),
    (ti_on_presentation_event_state_change, [
      (store_trigger_param_1, ":object"),
      (try_begin),
        (eq, "$g_coop_chat_done", 0),
        (eq, ":object", "$g_coop_chat_come"),
        (assign, "$g_coop_chat_done", 1),
        (str_clear, s1),
        (call_script, "script_coop_client_chat_send", 1),
        (presentation_set_duration, 0),
      (else_try),
        (eq, "$g_coop_chat_done", 0),
        (eq, ":object", "$g_coop_chat_say"),
        (assign, "$g_coop_chat_done", 1),
        (str_store_overlay_text, s1, "$g_coop_chat_box"),
        (try_begin), (neg|str_is_empty, s1), (call_script, "script_coop_client_chat_send", 0), (try_end),
        (presentation_set_duration, 0),
      (else_try),
        (eq, ":object", "$g_coop_chat_shut"),
        (assign, "$g_coop_chat_done", 1),
        (presentation_set_duration, 0),
      (try_end),
    ]),
    (ti_on_presentation_run, [
      (store_application_time, ":now"),
      (store_sub, ":since", ":now", "$g_coop_chat_open_ms"),
      (try_begin),
        (key_clicked, key_escape),
        (assign, "$g_coop_chat_done", 1),
        (presentation_set_duration, 0),
      (else_try),
        (eq, "$g_coop_chat_done", 0),
        (neg|is_between, ":since", 0, 250),
        (this_or_next|key_clicked, key_enter),
        (key_clicked, key_numpad_enter),
        (assign, "$g_coop_chat_done", 1),
        (str_store_overlay_text, s1, "$g_coop_chat_box"),
        (try_begin), (neg|str_is_empty, s1), (call_script, "script_coop_client_chat_send", 0), (try_end),
        (presentation_set_duration, 0),
      (try_end),
    ]),
  ]),
]

coop_v39_scripts = _world + _ride + _chests + _field + _chat + _store + _practice

coop_v39_strings = [
  ("coop_v39_follow", "You ride with {s55}. Click anywhere on the map to go your own way."),
  ("coop_v39_followed", "{s55} rides with you."),
  ("coop_v39_follow_end", "You no longer ride with {s55}."),
  ("coop_v39_raided", "Your village {s55} is being raided by {s56}!"),
  ("coop_v39_ride", "Lead the way, I will ride with you."),
  ("coop_v39_chest", "You found an old chest: {s1} and {s2}. They are in your baggage."),
  ("coop_v39_chest_empty", "The chest is empty."),
  ("coop_v39_chest_full", "You need two free places in your baggage."),
  ("coop_v39_chest_hint", "An old chest. Press F to open it."),
  ("coop_v39_said", "{s55}: {s56}"),
  ("coop_v39_come", "{s55} is waiting for you near {s56}."),
  ("coop_v39_chat_alone", "Nobody else is on the map right now."),
  ("coop_v39_chat_title", "Message to the other players"),
  ("coop_v39_chat_say", "Send"),
  ("coop_v39_chat_come", "Come to me!"),
  ("coop_v39_chat_shut", "Cancel"),
  ("coop_v39_store", "Open the chest."),
  ("coop_v39_store_name", "Chest"),
  ("coop_v39_wp_0", "Your skill with one handed weapons has grown to {reg1}."), # six in this order
  ("coop_v39_wp_1", "Your skill with two handed weapons has grown to {reg1}."),
  ("coop_v39_wp_2", "Your skill with polearms has grown to {reg1}."),
  ("coop_v39_wp_3", "Your skill in archery has grown to {reg1}."),
  ("coop_v39_wp_4", "Your skill with crossbows has grown to {reg1}."),
  ("coop_v39_wp_5", "Your skill in throwing has grown to {reg1}."),
]
