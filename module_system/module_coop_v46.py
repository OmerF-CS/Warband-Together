# -*- coding: utf-8 -*-
# v46: every player reads the lines of the server in the language of his own launcher.
# The server says in which language it runs (S2C_WELCOME). The client recognises its lines and says them with the texts of
# its own language: module_files/lua/coop/text.lua, lists written by golauncher/texts.go.
from header_common import *
from header_operations import *
from header_parties import *
from header_items import *
from module_constants import *
from module_coop_constants import *


def own_words(*registers):
  """Client: a line of the server in the language of this game. Without a translation the register stays as it is."""
  body = []
  for reg in registers:
    body += [(try_begin), (lua_set_top, 0), (lua_push_str, reg), (lua_call, "@coop_text_say", 1), (lua_to_str, reg, 1), (try_end), (lua_set_top, 0)]
  return body


def own_dialogue():
  # Native stores the 16 backstories in three consecutive blocks. The speaker
  # already came with the dialogue. Never use a server-supplied string ID.
  return [
    (assign, ":story", 0),
    (try_begin),
      (is_between, "$g_coop_dlg_troop", companions_begin, companions_end),
      (lua_set_top, 0), (lua_push_str, s2), (lua_call, "@coop_text_story", 1),
      (lua_to_int, ":story", 1), (lua_to_int, ":place", 2), (lua_to_str, s24, 3),
    (try_end),
    (lua_set_top, 0),
    (try_begin),
      (is_between, ":story", 1, 3),
      (str_store_string, s19, "str_here_plus_space"), (str_clear, s20),
      (try_begin),
        (is_between, ":place", centers_begin, centers_end),
        (str_store_party_name, s20, ":place"),
      (try_end),
      (store_sub, ":npc", "$g_coop_dlg_troop", companions_begin),
      (store_add, ":key", "str_npc1_backstory_b", ":npc"), (str_store_string, s22, ":key"),
      (store_add, ":key", "str_npc1_backstory_c", ":npc"), (str_store_string, s23, ":key"),
      (try_begin),
        (eq, ":story", 1),
        (store_add, ":key", "str_npc1_backstory_a", ":npc"), (str_store_string, s21, ":key"),
        (str_store_string, s2, "@{s21}^^{s22}^^{s23}{s24}"),
      (else_try),
        (str_store_string, s2, "@{s22}^^{s23}{s24}"),
      (try_end),
    (else_try),
  ] + own_words(s2) + [(try_end,)]


coop_v46_scripts = [
  # INPUT: s64 = language of the server
  ("coop_client_language", [
    (str_store_string, s65, "str_coop_v46_language"),
    (try_begin), (lua_set_top, 0), (lua_push_str, s64), (lua_push_str, s65), (lua_call, "@coop_text_start", 2), (try_end),
    (lua_set_top, 0),
    (assign, "$g_coop_names_at", 0), (assign, "$g_coop_give_open", 0),
  ]),

  # The server names the parties it makes (a lord and his men). 200 of them at a time, about three times a second.
  ("coop_client_names_tick", [
    (assign, ":on", 0),
    (try_begin), (lua_set_top, 0), (lua_call, "@coop_text_on", 0), (lua_to_int, ":on", 1), (try_end),
    (lua_set_top, 0),
    (try_begin),
      (eq, ":on", 1),
      (assign, ":seen", 0),
      (store_add, ":to", "$g_coop_names_at", 200),
      (store_add, ":first", "p_coop_player_00", coop_max_players), # places have their name from the game itself, players from themselves
      (try_for_parties, ":p"),
        (val_add, ":seen", 1),
        (gt, ":seen", "$g_coop_names_at"), (le, ":seen", ":to"),
        (ge, ":p", ":first"),
        (str_store_party_name, s65, ":p"),
        (assign, ":new", 0),
        (try_begin), (lua_set_top, 0), (lua_push_str, s65), (lua_call, "@coop_text_name", 1), (lua_to_int, ":new", 1), (lua_to_str, s66, 2), (try_end),
        (lua_set_top, 0),
        (eq, ":new", 1),
        (party_set_name, ":p", s66),
      (try_end),
      (assign, "$g_coop_names_at", ":to"),
      (le, ":seen", ":to"), (assign, "$g_coop_names_at", 0),
    (try_end),
  ]),

  # Scene server: up to five guests near the winner applaud. INPUT: winner, loser
  ("coop_btl_applause", [
    (store_script_param, ":winner", 1), (store_script_param, ":loser", 2),
    (set_fixed_point_multiplier, 100),
    (agent_get_position, pos52, ":winner"), (assign, ":left", 5),
    (try_for_agents, ":agent"),
      (gt, ":left", 0), (neq, ":agent", ":winner"), (neq, ":agent", ":loser"),
      (agent_is_active, ":agent"), (agent_is_alive, ":agent"), (agent_is_human, ":agent"), (agent_is_non_player, ":agent"),
      (agent_slot_eq, ":agent", slot_agent_coop_act, 0), (agent_slot_eq, ":agent", slot_agent_coop_con_kind, 0),
      (agent_get_position, pos53, ":agent"), (get_distance_between_positions, ":distance", pos52, pos53), (le, ":distance", 900),
      (val_sub, ":left", 1),
      (call_script, "script_coop_btl_act_do", ":agent", coop_act_clap),
    (try_end),
  ]),

  # Client: a lord changed sides. His name here follows, as Native does it on the server. INPUT: troop, his new faction
  ("coop_lord_title", [
    (store_script_param, ":troop", 1), (store_script_param, ":fac", 2),
    (try_begin),
      (is_between, ":fac", kingdoms_begin, kingdoms_end),
      (is_between, ":troop", active_npcs_begin, active_npcs_end),
      (troop_get_type, ":title", ":troop"),
      (try_begin), (eq, ":title", 0), (assign, ":title", kingdom_titles_male_begin), (else_try), (assign, ":title", kingdom_titles_female_begin), (try_end),
      (try_begin), (lt, ":fac", npc_kingdoms_end), (val_add, ":title", ":fac"), (val_sub, ":title", kingdoms_begin), (try_end),
      (str_store_troop_name_plural, s0, ":troop"),
      (str_store_string, s1, ":title"),
      (troop_set_name, ":troop", s1),
      (call_script, "script_coop_chaos_title", ":troop", ":fac"), # v56
    (try_end),
  ]),

  # Campaign server, once when a world opens: until v45 the men of a player's kingdom were named with the titles of women.
  ("coop_titles_repair", [
    (try_for_range, ":troop", active_npcs_begin, active_npcs_end),
      (troop_slot_eq, ":troop", slot_troop_occupation, slto_kingdom_hero),
      (store_troop_faction, ":fac", ":troop"),
      (is_between, ":fac", coop_kingdoms_begin, coop_kingdoms_end),
      (call_script, "script_troop_set_title_according_to_faction", ":troop", ":fac"),
    (try_end),
  ]),

  # Tavern, hall, street, arena: who leaves is gone, he does not fall down dead. INPUT: player
  ("coop_btl_visitor_gone", [
    (store_script_param_1, ":player"),
    (try_begin),
      (eq, "$g_coop_btl_mode", 1),
      (player_set_slot, ":player", slot_player_coop_btl_retreated, 1), # nobody gives him a new one
      (player_get_agent_id, ":agent", ":player"), (ge, ":agent", 0), (agent_is_active, ":agent"),
      (try_begin), (agent_get_horse, ":horse", ":agent"), (ge, ":horse", 0), (agent_fade_out, ":horse"), (try_end),
      (agent_fade_out, ":agent"),
    (try_end),
  ]),
  # Once a second. A lost connection kills his man, the body goes away too. Those who fell in the arena stay until the bout is over.
  ("coop_btl_no_corpses", [
    (try_begin),
      (multiplayer_is_server), (eq, "$g_coop_btl_mode", 1), (eq, "$g_coop_ar_state", 0),
      (try_for_agents, ":agent"),
        (agent_is_active, ":agent"), (agent_is_human, ":agent"), (neg|agent_is_alive, ":agent"),
        (agent_fade_out, ":agent"),
      (try_end),
    (try_end),
  ]),

  # Every king has a minister of his own. Native knows one prominent citizen for the one player; here each kingdom gets
  # another man of the area (heroes of the quick battles, nobody else meets them). OUTPUT: reg0. INPUT: kingdom of a player
  ("coop_own_minister", [
    (store_script_param_1, ":fac"),
    (assign, reg0, "trp_temporary_minister"),
    (try_begin),
      (is_between, ":fac", coop_kingdoms_begin, coop_kingdoms_end),
      (store_sub, ":k", ":fac", coop_kingdoms_begin),
      (store_sub, ":all", quick_battle_troops_end, quick_battle_troops_begin), (val_mod, ":k", ":all"),
      (store_add, reg0, ":k", quick_battle_troops_begin),
    (try_end),
  ]),
  ("coop_minister_appointed", [
    (call_script, "script_coop_own_minister", "$g_coop_cur_player_fac"), (assign, "$g_player_minister", reg0),
  ]),
  # Worlds from before
  ("coop_ministers_repair", [
    (try_for_range, ":fac", coop_kingdoms_begin, coop_kingdoms_end),
      (faction_slot_eq, ":fac", slot_faction_coop_minister_troop, "trp_temporary_minister"),
      (call_script, "script_coop_own_minister", ":fac"), (faction_set_slot, ":fac", slot_faction_coop_minister_troop, reg0),
    (try_end),
  ]),
  # INPUT: character of a player, troop, place. OUTPUT: reg0 = 1 the minister of somebody else, s65 = his king
  ("coop_foreign_minister", [
    (store_script_param, ":actor", 1), (store_script_param, ":troop", 2), (store_script_param, ":center", 3),
    (assign, ":foreign", 0),
    (try_begin),
      (this_or_next|eq, ":troop", "trp_temporary_minister"), (is_between, ":troop", quick_battle_troops_begin, quick_battle_troops_end),
      (try_for_range, ":fac", coop_kingdoms_begin, coop_kingdoms_end),
        (faction_slot_eq, ":fac", slot_faction_coop_court_center, ":center"),
        (faction_slot_eq, ":fac", slot_faction_coop_minister_troop, ":troop"),
        (neg|faction_slot_eq, ":fac", slot_faction_coop_owner_troop, ":actor"),
        (assign, ":foreign", 1),
        (faction_get_slot, ":king", ":fac", slot_faction_coop_owner_troop), (val_max, ":king", 0), (str_store_troop_name, s65, ":king"),
      (try_end),
    (try_end),
    (assign, reg0, ":foreign"),
  ]),

  # The game itself writes the name of the multiplayer profile ("New_Player") over orders and lines. WSE2 can give a player
  # another name when he joins, so every server learns beforehand how the character of each player is called.
  # Campaign server. INPUT: party of a player
  ("coop_player_named", [
    (store_script_param_1, ":party"),
    (try_begin),
      (party_slot_eq, ":party", slot_party_coop_char_created, 1),
      (party_get_slot, ":uid", ":party", slot_party_coop_owner_uid), (gt, ":uid", 0),
      (store_sub, ":troop", ":party", "p_coop_player_00"), (val_add, ":troop", "trp_coop_player_00"),
      (str_store_troop_name, s65, ":troop"),
      (add_anonymous_player, ":uid", s65),
      (party_get_slot, ":player", ":party", slot_party_coop_player), (val_sub, ":player", 1),
      (ge, ":player", 0), (player_is_active, ":player"),
      (player_get_unique_id, ":his", ":player"), (eq, ":his", ":uid"),
      (player_set_username, ":player", s65), # what the servers say until he joins again
    (try_end),
  ]),
  ("coop_players_named", [
    (store_add, ":end", "p_coop_player_00", coop_max_players),
    (try_for_range, ":party", "p_coop_player_00", ":end"), (call_script, "script_coop_player_named", ":party"), (try_end),
  ]),

  # Campaign server, before a battle or a scene is handed over: the names of all players, and in a hall what the people of
  # rank wear. The scene server knows only the things a new game starts with: a third of the ladies had no dress there.
  ("coop_scene_people", [
    (store_script_param_1, ":d"),
    (assign, ":n", 0),
    (store_add, ":end", "p_coop_player_00", coop_max_players),
    (try_for_range, ":party", "p_coop_player_00", ":end"),
      (party_slot_eq, ":party", slot_party_coop_char_created, 1),
      (party_get_slot, ":uid", ":party", slot_party_coop_owner_uid), (gt, ":uid", 0),
      (store_sub, ":troop", ":party", "p_coop_player_00"), (val_add, ":troop", "trp_coop_player_00"),
      (assign, reg20, ":n"),
      (str_store_string, s51, "@an_{reg20}_u"), (dict_set_int, ":d", s51, ":uid"),
      (str_store_string, s51, "@an_{reg20}_n"), (str_store_troop_name, s65, ":troop"), (dict_set_str, ":d", s51, s65),
      (val_add, ":n", 1),
    (try_end),
    (dict_set_int, ":d", "@an_n", ":n"),
    (dict_get_int, ":npcs", ":d", "@npc_n", 0), (val_clamp, ":npcs", 0, 25),
    (dict_get_int, ":kind", ":d", "@skind", -1),
    (try_begin),
      (this_or_next|eq, ":kind", coop_scene_castle), (eq, ":kind", coop_scene_wedding),
      (try_for_range, ":k", 0, ":npcs"),
        (assign, reg20, ":k"),
        (str_store_string, s51, "@npc_{reg20}_t"), (dict_get_int, ":troop", ":d", s51, 0),
        (gt, ":troop", 0), (troop_is_hero, ":troop"),
        (call_script, "script_coop_civil_things", ":troop"),
        (assign, ":head", reg0), (assign, ":body", reg1), (assign, ":foot", reg2), (assign, ":hand", reg3),
        (try_begin),
          (le, ":body", 0), (troop_get_type, ":woman", ":troop"), (val_mod, ":woman", 2), (eq, ":woman", 1), (assign, ":body", "itm_lady_dress_blue"),
        (try_end),
        (try_begin), # a minister does not come in arms
          (is_between, ":troop", quick_battle_troops_begin, quick_battle_troops_end),
          (troop_get_type, ":woman", ":troop"), (val_mod, ":woman", 2), (eq, ":woman", 0),
          (assign, ":head", -1), (assign, ":body", "itm_rich_outfit"), (assign, ":foot", "itm_wrapping_boots"), (assign, ":hand", -1),
        (try_end),
        (gt, ":body", 0),
        (assign, reg20, ":k"),
        (str_store_string, s51, "@npc_{reg20}_h"), (dict_set_int, ":d", s51, ":head"),
        (str_store_string, s51, "@npc_{reg20}_b"), (dict_set_int, ":d", s51, ":body"),
        (str_store_string, s51, "@npc_{reg20}_f"), (dict_set_int, ":d", s51, ":foot"),
        (str_store_string, s51, "@npc_{reg20}_g"), (dict_set_int, ":d", s51, ":hand"),
      (try_end),
    (try_end),
  ]),

  # The best civil things somebody owns. INPUT: troop. OUTPUT: reg0 head, reg1 body, reg2 foot, reg3 hand; -1 none
  ("coop_civil_things", [
    (store_script_param_1, ":troop"),
    (assign, ":head", -1), (assign, ":body", -1), (assign, ":foot", -1), (assign, ":hand", -1),
    (assign, ":head_n", -1), (assign, ":body_n", -1), (assign, ":foot_n", -1), (assign, ":hand_n", -1),
    (troop_get_inventory_capacity, ":cap", ":troop"),
    (try_for_range, ":k", 0, ":cap"),
      (troop_get_inventory_slot, ":item", ":troop", ":k"), (gt, ":item", 0),
      (item_has_property, ":item", itp_civilian),
      (item_get_type, ":type", ":item"),
      (item_get_head_armor, ":worth", ":item"), (item_get_body_armor, ":w", ":item"), (val_add, ":worth", ":w"),
      (item_get_leg_armor, ":w", ":item"), (val_add, ":worth", ":w"),
      (try_begin), (eq, ":type", itp_type_head_armor), (gt, ":worth", ":head_n"), (assign, ":head_n", ":worth"), (assign, ":head", ":item"),
      (else_try), (eq, ":type", itp_type_body_armor), (gt, ":worth", ":body_n"), (assign, ":body_n", ":worth"), (assign, ":body", ":item"),
      (else_try), (eq, ":type", itp_type_foot_armor), (gt, ":worth", ":foot_n"), (assign, ":foot_n", ":worth"), (assign, ":foot", ":item"),
      (else_try), (eq, ":type", itp_type_hand_armor), (gt, ":worth", ":hand_n"), (assign, ":hand_n", ":worth"), (assign, ":hand", ":item"), (try_end),
    (try_end),
    (assign, reg0, ":head"), (assign, reg1, ":body"), (assign, reg2, ":foot"), (assign, reg3, ":hand"),
  ]),

  # Scene server: a battle was read. INPUT: file
  ("coop_btl_players_named", [
    (store_script_param_1, ":d"),
    (dict_get_int, ":n", ":d", "@an_n", 0), (val_clamp, ":n", 0, coop_max_players + 1),
    (try_for_range, ":k", 0, ":n"),
      (assign, reg20, ":k"),
      (str_store_string, s51, "@an_{reg20}_u"), (dict_get_int, ":uid", ":d", s51, 0), (gt, ":uid", 0),
      (str_store_string, s51, "@an_{reg20}_n"), (dict_get_str, s65, ":d", s51, "@-"),
      (neg|str_equals, s65, "@-"), (neg|str_is_empty, s65),
      (add_anonymous_player, ":uid", s65),
    (try_end),
  ]),

  # Server. A lord takes soldiers and prisoners: the party window opens with an empty side for him. INPUT: player, party of the lord
  ("coop_give_roster", [
    (store_script_param, ":player", 1), (store_script_param, ":with", 2),
    (player_set_slot, ":player", 7000, ":with"),
    (multiplayer_message_init, coop_msg_reg),
    (multiplayer_message_put_int, coop_msg_reg, 0, coop_bits_wse2_pad),
    (multiplayer_message_put_int, coop_msg_reg, ":with", coop_bits_troop),
    (multiplayer_message_put_int, coop_msg_reg, 0, coop_bits_stacks),
    (multiplayer_message_put_int, coop_msg_reg, 1, 1),
    (multiplayer_message_put_int, coop_msg_reg, 0, 6),
    (multiplayer_send_composite_message_to_player, ":player", coop_ev_s2c_garrison_open, coop_msg_reg),
  ]),

  # Client, from the frames of the map. 1 = the talk has asked for the window
  ("coop_client_give_tick", [
    (try_begin),
      (eq, "$g_coop_give_open", 1),
      (map_free),
      (eq, "$g_coop_nm_active", 0), (eq, "$nr_window", 0), (eq, "$g_coop_in_center", 0),
      (neg|is_presentation_active, "prsnt_coop_dialog"), (neg|is_presentation_active, "prsnt_coop_loading"),
      (neg|is_presentation_active, "prsnt_coop_battle_join"), (neg|is_presentation_active, "prsnt_coop_chat"),
      (neg|is_presentation_active, "prsnt_coop_character"),
      (jump_to_menu, "mnu_coop_give"),
    (try_end),
  ]),
  ("coop_client_give_entry", [
    (try_begin),
      (eq, "$g_coop_give_open", 1), (gt, "$g_coop_gar_center", 0), (party_is_active, "$g_coop_gar_center"),
      (assign, "$g_coop_give_open", 2),
      (str_store_party_name, s65, "$g_coop_gar_center"), (party_set_name, "p_temp_party", s65),
      (call_script, "script_coop_client_mirror_to_native"),
      (call_script, "script_coop_client_garrison_base"),
      (call_script, "script_coop_client_garrison_sig"), (assign, "$g_coop_gar_sig", reg0),
      (assign, "$g_coop_gar_wait", 1),
      (change_screen_give_members, "p_temp_party"), # v47: as in Native
    (else_try), # the window is closed
      (assign, "$g_coop_give_open", 0),
      (call_script, "script_coop_client_check_trade"),
      (assign, "$g_coop_gar_wait", 0),
      (try_begin), (eq, "$g_coop_nm_active", 1), (call_script, "script_coop_client_nm_show"), # v53: back to the menu of the town
      (else_try), (change_screen_return), (try_end),
    (try_end),
  ]),

  # Two players who ride together touch all the time. Only a click opens their talk. INPUT: who was met, who rode. OUTPUT: reg0 = 1
  ("coop_ride_together", [
    (store_script_param, ":met", 1), (store_script_param, ":rider", 2),
    (assign, ":with", 0),
    (store_add, ":mark_met", ":met", 1), (store_add, ":mark_rider", ":rider", 1),
    (try_begin),
      (this_or_next|party_slot_eq, ":met", slot_party_coop_follow, ":mark_rider"),
      (party_slot_eq, ":rider", slot_party_coop_follow, ":mark_met"),
      (assign, ":with", 1),
      (get_party_ai_behavior, ":way", ":rider"), (eq, ":way", ai_bhvr_travel_to_party),
      (get_party_ai_object, ":goal", ":rider"), (eq, ":goal", ":met"),
      (assign, ":with", 0),
    (try_end),
    (assign, reg0, ":with"),
  ]),
]

# The party window needs a menu behind it, like coop_friend_gear.
coop_v46_menus = [
  ("coop_give", 0, "{!}.", "none", [(call_script, "script_coop_client_give_entry")], [("coop_give_go", [], "{!}.", [(change_screen_return)])]),
]

coop_v46_strings = [
  ("coop_v46_language", "en"), # the code of the language, in every translation its own
  ("coop_v46_his_minister", "I serve {s65}. Your own minister waits at your own court."),
  ("coop_v46_tourney_ask", "How do I take part in the tournament?"),
  ("coop_v46_tourney_how", "A tournament is being held in this town. Leave the arena and choose 'Join the tournament.' in the menu of the town. It goes on round by round until one is left."),
]
