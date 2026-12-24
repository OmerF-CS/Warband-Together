# -*- coding: utf-8 -*-
# Warband Co-op Campaign - v41, turnuva: Native mnu_town_tournament, birkac oyuncuyla.
# Kampanya: listeler. Ilk yazilan oyuncuyla sure baslar, herkes hazir olunca ya da sure dolunca hepsi arenaya girer.
# Sahne: 64 katilimci, her turda iki ile dort takim, sehrin kendi silahlari, turlar arasinda hazir olma, bahis, liste, cekilme.
from header_common import *
from header_operations import *
from header_parties import *
from header_items import *
from module_constants import *
from module_coop_constants import *

_T = "trp_tournament_participants"            # 0..63: Native list of those who wait for the next round, -1 = nobody
_TROOP, _TEAM, _KILLS, _PLAYER, _HORSE, _WEAPON, _ENTRY, _POINT = [100 + 64 * k for k in range(8)] # the men of this round
_OWN = 640                                    # 640..648 items, 650..658 their quality: what the man had before
_DRESS, _KIT = 620, 630                       # 620..628 items of one man, 630..639 chances of the town
_TEXT = 40                                    # letters of one line of the participants
_PLAYERS_END = [(store_add, ":pl_end", "p_coop_player_00", coop_max_players)]
_FIGHTERS = ("trp_champion_fighter", "trp_veteran_fighter", "trp_regular_fighter", "trp_hired_blade", "trp_sword_sister",
             "trp_mercenary_swordsman")

# Native mnu_town_tournament: horse, lance, sword, axe, bow, javelin, mounted bow, crossbow, armour, helmet
_ARMOR, _TUNIC = "itm_arena_armor_red", "itm_arena_tunic_red"
_TOURNEY, _STEPPE = "itm_tourney_helm_red", "itm_steppe_helmet_red"
_KITS = [
  ("fac_kingdom_1", [(40, 80, 50, 20, 0, 0, 0, 0, _ARMOR, _TOURNEY), (100, 100, 0, 0, 0, 0, 0, 0, _ARMOR, _TOURNEY),
                     (100, 0, 100, 0, 0, 0, 0, 0, _ARMOR, _TOURNEY), (40, 80, 50, 20, 40, 0, 0, 0, _ARMOR, _TOURNEY)]),
  ("fac_kingdom_2", [(40, 80, 50, 20, 0, 0, 0, 0, _ARMOR, _STEPPE), (100, 50, 0, 0, 0, 20, 30, 0, _ARMOR, _STEPPE),
                     (100, 0, 50, 0, 0, 20, 30, 0, _ARMOR, _STEPPE), (40, 80, 50, 20, 30, 0, 60, 0, _ARMOR, _STEPPE)]),
  ("fac_kingdom_3", [(100, 0, 0, 0, 0, 40, 60, 0, _TUNIC, _STEPPE), (100, 50, 25, 0, 0, 30, 50, 0, _TUNIC, _STEPPE)]),
  ("fac_kingdom_4", [(0, 0, 50, 80, 0, 0, 0, 0, _ARMOR, -1), (0, 0, 50, 80, 50, 0, 0, 0, _ARMOR, -1),
                     (40, 0, 0, 100, 0, 0, 0, 0, _ARMOR, -1)]),
  ("fac_kingdom_5", [(25, 100, 60, 0, 30, 0, 30, 50, _TUNIC, "itm_arena_helmet_red")]),
  ("fac_kingdom_6", [(100, 40, 60, 0, 30, 30, 0, 0, _TUNIC, "itm_arena_turban_red"),
                     (50, 0, 60, 0, 30, 30, 0, 0, _TUNIC, "itm_arena_turban_red")]),
]
# weapons: items in the first slots, "shield" = the shield in the colour of the team
_SWORD, _GREAT, _AXE, _CROSSBOW, _BOW, _LANCE, _JAVELIN = range(7)
_WEAPONS = [
  ("itm_practice_sword", "shield"), ("itm_heavy_practice_sword",), ("itm_practice_axe", "shield"),
  ("itm_practice_sword", "itm_practice_crossbow", "itm_practice_bolts"), ("itm_practice_bow", "itm_practice_arrows", "itm_practice_dagger"),
  ("itm_practice_lance", "shield"), ("itm_practice_javelin", "shield"),
]


def _log(text):
  return [(str_store_string, s60, text), (call_script, "script_coop_server_log")]


def _scene_log(text):
  return [(str_store_string, s60, text), (server_add_message_to_log, s60)]


def _send(player, event, fields):
  return [(multiplayer_message_init, coop_msg_reg), (multiplayer_message_put_int, coop_msg_reg, 0, coop_bits_wse2_pad)] + [
    (multiplayer_message_put_int, coop_msg_reg, f[0], f[1]) if isinstance(f, tuple) else (multiplayer_message_put_string, coop_msg_reg, f)
    for f in fields] + [(multiplayer_send_composite_message_to_player, player, event, coop_msg_reg)]


_LISTED = [ # ":party" stands in the lists of ":town"
  (party_is_active, ":party"), (party_slot_eq, ":party", slot_party_coop_tourn_reg_town, ":town"),
]

_campaign = [
  # INPUT: player, town, 1 = he is ready. OUTPUT: reg0 = 1 he stands in the lists
  ("coop_tn_enter", [
    (store_script_param, ":player", 1), (store_script_param, ":town", 2), (store_script_param, ":ready", 3),
    (assign, ":ok", 0),
    (try_begin),
      (player_is_active, ":player"), (player_get_party_id, ":own", ":player"), (gt, ":own", 0), (party_is_active, ":own"),
      (is_between, ":town", towns_begin, towns_end), (party_slot_ge, ":town", slot_town_has_tournament, 1),
      (party_slot_eq, ":own", slot_party_coop_battle, 0), (party_slot_eq, ":own", slot_party_coop_captive, 0),
      (store_distance_to_party_from_party, ":distance", ":own", ":town"), (le, ":distance", 1),
      (this_or_next|party_slot_eq, ":own", slot_party_coop_tourn_reg_town, ":town"), (neg|is_currently_night),
      (assign, ":ok", 1),
      (party_set_slot, ":own", slot_party_coop_in_post_btl, 0),
      (try_begin),
        (neg|party_slot_eq, ":own", slot_party_coop_tourn_reg_town, ":town"),
        (store_application_time, ":now"), (store_add, ":due", ":now", coop_tourn_wait_ms),
      ] + _PLAYERS_END + [
        (try_for_range, ":party", "p_coop_player_00", ":pl_end"), # the time runs since the first one
        ] + _LISTED + [
          (party_get_slot, ":other", ":party", slot_party_coop_tourn_due),
          (is_between, ":other", ":now", ":due"), (assign, ":due", ":other"),
        (try_end),
        (party_set_slot, ":own", slot_party_coop_tourn_reg_town, ":town"),
        (party_set_slot, ":own", slot_party_coop_tourn_ready, 0),
        (party_set_slot, ":own", slot_party_coop_tourn_due, ":due"),
        (str_store_player_username, s54, ":player"), (str_store_party_name, s55, ":town"),
        (store_sub, reg1, ":due", ":now"), (val_div, reg1, 1000),
        (str_store_string, s61, "str_coop_tn_listed"),
        (try_for_players, ":op", 1), (player_is_active, ":op"), (neq, ":op", ":player"), (call_script, "script_coop_server_notice", ":op"), (try_end),
        (call_script, "script_coop_tn_redraw", ":town", ":own"),
      (try_end),
      (eq, ":ready", 1), (party_slot_eq, ":own", slot_party_coop_tourn_ready, 0),
      (party_set_slot, ":own", slot_party_coop_tourn_ready, 1),
      (call_script, "script_coop_tn_redraw", ":town", ":own"),
    (try_end),
    (assign, reg0, ":ok"),
  ]),

  # INPUT: party. He is no longer in the lists.
  ("coop_tn_strike", [
    (store_script_param, ":own", 1),
    (party_get_slot, ":town", ":own", slot_party_coop_tourn_reg_town),
    (party_set_slot, ":own", slot_party_coop_tourn_reg_town, 0), (party_set_slot, ":own", slot_party_coop_tourn_ready, 0),
    (party_set_slot, ":own", slot_party_coop_tourn_due, 0),
    (try_begin), (gt, ":town", 0), (call_script, "script_coop_tn_redraw", ":town", ":own"), (try_end),
  ]),

  # The others who look at the lists see them anew. INPUT: town, party that does not need it
  ("coop_tn_redraw", [
    (store_script_param, ":town", 1), (store_script_param, ":own", 2),
    ] + _PLAYERS_END + [
    (try_for_range, ":party", "p_coop_player_00", ":pl_end"),
      ] + _LISTED + [
      (neq, ":party", ":own"),
      (party_slot_eq, ":party", slot_party_coop_mnu_active, coop_tourn_menu + 1),
      (party_get_slot, ":player", ":party", slot_party_coop_player), (val_sub, ":player", 1), (ge, ":player", 0), (player_is_active, ":player"),
      (party_set_slot, ":party", slot_party_coop_tourn_draw, 1),
    (try_end),
  ]),

  # The text of the menu. INPUT: party. OUTPUT: s2 = names, reg5 = seconds, reg9 = 1 he is ready, reg10 = 1 he stands there
  ("coop_tn_menu", [
    (store_script_param, ":own", 1),
    (party_get_slot, ":town", ":own", slot_party_coop_tourn_reg_town),
    (store_application_time, ":now"), (party_get_slot, ":left", ":own", slot_party_coop_tourn_due), (val_sub, ":left", ":now"),
    (val_clamp, ":left", 0, coop_tourn_wait_ms + 1), (val_div, ":left", 1000),
    (assign, ":first", 1), (str_store_string, s2, "str_coop_tn_nobody"),
    ] + _PLAYERS_END + [
    (try_for_range, ":party", "p_coop_player_00", ":pl_end"),
      (gt, ":town", 0),
      ] + _LISTED + [
      (store_sub, ":troop", ":party", "p_coop_player_00"), (val_add, ":troop", "trp_coop_player_00"),
      (str_store_troop_name, s53, ":troop"), (party_get_slot, reg8, ":party", slot_party_coop_tourn_ready),
      (try_begin), (eq, ":first", 1), (assign, ":first", 0), (str_store_string, s2, "str_coop_tn_name"),
      (else_try), (str_store_string, s2, "str_coop_tn_names"), (try_end),
    (try_end),
    (assign, reg5, ":left"), (party_get_slot, reg9, ":own", slot_party_coop_tourn_ready),
    (assign, reg10, 0), (try_begin), (gt, ":town", 0), (assign, reg10, 1), (try_end),
  ]),

  # Four times a second: who rode away, whose time is over, who is ready?
  ("coop_tn_lists", [
    (store_application_time, ":now"),
    ] + _PLAYERS_END + [
    (try_for_range, ":own", "p_coop_player_00", ":pl_end"),
      (party_is_active, ":own"), (party_slot_ge, ":own", slot_party_coop_tourn_reg_town, 1),
      (party_get_slot, ":town", ":own", slot_party_coop_tourn_reg_town),
      (assign, ":stays", 0),
      (party_get_slot, ":player", ":own", slot_party_coop_player), (val_sub, ":player", 1),
      (try_begin),
        (ge, ":player", 0), (player_is_active, ":player"),
        (is_between, ":town", towns_begin, towns_end), (party_slot_ge, ":town", slot_town_has_tournament, 1),
        (party_slot_eq, ":own", slot_party_coop_captive, 0), (party_slot_eq, ":own", slot_party_coop_interact_with, 0),
        (store_distance_to_party_from_party, ":distance", ":own", ":town"), (le, ":distance", 1),
        (assign, ":stays", 1),
      (try_end),
      (try_begin),
        (eq, ":stays", 0), (call_script, "script_coop_tn_strike", ":own"),
        (ge, ":player", 0), (player_is_active, ":player"),
        (str_store_string, s61, "str_coop_tn_struck"), (call_script, "script_coop_server_notice", ":player"),
      (else_try), # the seconds and the names in his menu
        (party_slot_eq, ":own", slot_party_coop_mnu_active, coop_tourn_menu + 1),
        (party_get_slot, ":drawn", ":own", slot_party_coop_tourn_drawn_ms), (store_sub, ":since", ":now", ":drawn"),
        (this_or_next|party_slot_eq, ":own", slot_party_coop_tourn_draw, 1), (neg|is_between, ":since", 0, coop_tourn_draw_ms),
        (party_set_slot, ":own", slot_party_coop_tourn_draw, 0), (party_set_slot, ":own", slot_party_coop_tourn_drawn_ms, ":now"),
        (call_script, "script_coop_mnu_step", ":player", coop_tourn_menu, -1),
      (try_end),
    (try_end),
    (try_for_range, ":town", towns_begin, towns_end),
      (party_slot_ge, ":town", slot_town_has_tournament, 1),
      (assign, ":listed", 0), (assign, ":ready", 0), (assign, ":over", 0),
      (try_for_range, ":party", "p_coop_player_00", ":pl_end"),
        ] + _LISTED + [
        (val_add, ":listed", 1),
        (try_begin), (party_slot_eq, ":party", slot_party_coop_tourn_ready, 1), (val_add, ":ready", 1), (try_end),
        (party_get_slot, ":due", ":party", slot_party_coop_tourn_due), (store_sub, ":left", ":due", ":now"),
        (neg|is_between, ":left", 1, coop_tourn_wait_ms + 1), # later than any: the time of another server process
        (assign, ":over", 1),
      (try_end),
      (gt, ":listed", 0),
      (this_or_next|eq, ":ready", ":listed"), (eq, ":over", 1),
      (call_script, "script_coop_tn_open", ":town"),
    (try_end),
  ]),

  # The horn sounds. INPUT: town
  ("coop_tn_open", [
    (store_script_param, ":town", 1),
    (val_add, "$g_coop_tn_next", 1), (try_begin), (neg|is_between, "$g_coop_tn_next", 1, 30000), (assign, "$g_coop_tn_next", 1), (try_end),
    (store_add, ":mark", ":town", 1), (assign, "$g_coop_tn_count", 0),
    ] + _PLAYERS_END + [
    (try_for_range, ":party", "p_coop_player_00", ":pl_end"), # nobody is still in the last one
      (party_slot_eq, ":party", slot_party_coop_tourn_in, ":mark"), (party_set_slot, ":party", slot_party_coop_tourn_in, 0),
    (try_end),
    (try_for_range, ":party", "p_coop_player_00", ":pl_end"),
      ] + _LISTED + [
      (party_set_slot, ":party", slot_party_coop_tourn_reg_town, 0), (party_set_slot, ":party", slot_party_coop_tourn_ready, 0),
      (party_set_slot, ":party", slot_party_coop_tourn_due, 0),
      (party_get_slot, ":player", ":party", slot_party_coop_player), (val_sub, ":player", 1), (ge, ":player", 0), (player_is_active, ":player"),
      (try_begin),
        (party_slot_eq, ":party", slot_party_coop_battle, 0),
        (party_set_slot, ":party", slot_party_coop_tourn_in, ":mark"), (val_add, "$g_coop_tn_count", 1),
        (party_set_slot, ":party", slot_party_coop_bet, 0), (party_set_slot, ":party", slot_party_coop_bet_win, 0),
        (party_set_slot, ":party", slot_party_coop_bet_tier, 0),
      (else_try), # he sits in the tavern
        (str_store_string, s61, "str_coop_tn_missed"), (call_script, "script_coop_server_notice", ":player"),
      (try_end),
    (try_end),
    (str_store_party_name, s55, ":town"), (assign, reg1, "$g_coop_tn_count"),
    (assign, "$g_coop_auto_tourney_launch", "$g_coop_tn_next"),
    (assign, ":gone", 0),
    (try_for_range, ":party", "p_coop_player_00", ":pl_end"),
      (party_slot_eq, ":party", slot_party_coop_tourn_in, ":mark"),
      (party_get_slot, ":player", ":party", slot_party_coop_player), (val_sub, ":player", 1),
      (call_script, "script_coop_mnu_close", ":player"), (call_script, "script_coop_mnu_drop", ":party"),
      (player_set_slot, ":player", slot_player_coop_center, 0),
      (str_store_party_name, s55, ":town"), (assign, reg1, "$g_coop_tn_count"),
      (str_store_string, s61, "str_coop_tn_starts"), (call_script, "script_coop_server_notice", ":player"),
      (call_script, "script_coop_server_enter_scene_do", ":player", ":town", coop_scene_arena),
      (try_begin),
        (party_slot_ge, ":party", slot_party_coop_battle, 1), (val_add, ":gone", 1),
      (else_try),
        (party_set_slot, ":party", slot_party_coop_tourn_in, 0),
      (try_end),
    (try_end),
    (assign, "$g_coop_auto_tourney_launch", 0),
    (try_begin), (gt, ":gone", 0), (party_set_slot, ":town", slot_town_has_tournament, 0), (try_end), # Native: no way back
    (assign, reg1, ":town"), (assign, reg2, "$g_coop_tn_next"), (assign, reg3, "$g_coop_tn_count"), (assign, reg4, ":gone"),
    ] + _log("@[COOP] TURNUVA: merkez=#{reg1} no={reg2} yazilan={reg3} arenaya giren={reg4}") + [
  ]),

  # What the arena has to know. INPUT: dict of the scene, uid, town. Does something only while script_coop_tn_open runs.
  ("coop_tn_dict", [
    (store_script_param, ":d", 1), (store_script_param, ":uid", 2), (store_script_param, ":town", 3),
    (try_begin),
      (gt, "$g_coop_auto_tourney_launch", 0),
      (assign, reg22, ":uid"), (str_store_string, s51, "@pl_{reg22}_tn"), (dict_set_int, ":d", s51, "$g_coop_auto_tourney_launch"),
      (dict_get_int, ":known", ":d", "@tn_run", 0), (neq, ":known", "$g_coop_auto_tourney_launch"),
      (dict_set_int, ":d", "@tn_run", "$g_coop_auto_tourney_launch"),
      (dict_set_int, ":d", "@tn_count", "$g_coop_tn_count"),
      (party_get_slot, ":teams", ":town", slot_town_tournament_max_teams), (dict_set_int, ":d", "@tn_teams", ":teams"),
      (party_get_slot, ":size", ":town", slot_town_tournament_max_team_size), (dict_set_int, ":d", "@tn_size", ":size"),
      (party_get_slot, ":odds", ":town", slot_town_player_odds), (dict_set_int, ":d", "@tn_odds", ":odds"),
      (party_get_slot, ":home", ":town", slot_center_original_faction), (assign, ":index", 0),
      (try_for_range, ":other", towns_begin, ":town"), (party_slot_eq, ":other", slot_center_original_faction, ":home"), (val_add, ":index", 1), (try_end),
      (val_sub, ":home", "fac_kingdom_1"), (val_mul, ":home", 100), (val_add, ":home", ":index"), (dict_set_int, ":d", "@tn_kit", ":home"),
      # Native fill_tournament_participants_troop, with the companions of all who take part. Players do not stand in this list.
      (try_for_range, ":i", 0, 64), (troop_set_slot, _T, ":i", -1), (try_end),
      (call_script, "script_fill_tournament_participants_troop", ":town", 0),
      (assign, ":n", 0), (store_add, ":pt_end", "trp_coop_player_00", coop_max_players),
      (try_for_range, ":i", 0, 64), # first the heroes, moved to the top
        (troop_get_slot, ":troop", _T, ":i"), (troop_set_slot, _T, ":i", -1),
        (gt, ":troop", 0), (troop_is_hero, ":troop"), (neg|is_between, ":troop", "trp_coop_player_00", ":pt_end"),
        (troop_set_slot, _T, ":n", ":troop"), (val_add, ":n", 1),
      (try_end),
      (store_add, ":mark", ":town", 1),
      ] + _PLAYERS_END + [
      (try_for_range, ":party", "p_coop_player_00", ":pl_end"),
        (party_slot_eq, ":party", slot_party_coop_tourn_in, ":mark"),
        (party_get_num_companion_stacks, ":stacks", ":party"),
        (try_for_range, ":stack", 0, ":stacks"),
          (party_stack_get_troop_id, ":troop", ":party", ":stack"), (troop_is_hero, ":troop"), (neq, ":troop", "trp_kidnapped_girl"),
          (neg|is_between, ":troop", "trp_coop_player_00", ":pt_end"),
          (assign, ":double", 0), (try_for_range, ":i", 0, ":n"), (troop_slot_eq, _T, ":i", ":troop"), (assign, ":double", 1), (try_end),
          (eq, ":double", 0), (lt, ":n", 64),
          (troop_set_slot, _T, ":n", ":troop"), (val_add, ":n", 1),
        (try_end),
      (try_end),
      (store_sub, ":places", 64, "$g_coop_tn_count"), (val_max, ":places", 2), (val_min, ":n", ":places"),
      (dict_set_int, ":d", "@tn_n", ":places"),
      (try_for_range, ":i", 0, ":places"),
        (try_begin),
          (lt, ":i", ":n"), (troop_get_slot, ":troop", _T, ":i"),
        (else_try),
          (store_random_in_range, ":kind", 0, len(_FIGHTERS)),
          ] + sum([[(try_begin), (eq, ":kind", k), (assign, ":troop", t), (try_end)] for k, t in enumerate(_FIGHTERS)], []) + [
        (try_end),
        (assign, reg20, ":i"), (str_store_string, s51, "@tn_{reg20}"), (dict_set_int, ":d", s51, ":troop"),
      (try_end),
    (try_end),
  ]),

  # What the arena tells. INPUT: party, troop, town, act, number. OUTPUT: reg0 = 1 done, reg1 = value
  ("coop_tn_told", [
    (store_script_param, ":party", 1), (store_script_param, ":troop", 2), (store_script_param, ":town", 3),
    (store_script_param, ":act", 4), (store_script_param, ":arg", 5),
    (assign, ":ok", 0), (assign, ":val", 0), (store_add, ":mark", ":town", 1),
    (try_begin),
      (eq, ":act", coop_center_act_tn_bet), # Native tournament_place_bet. number = round x 1024 + denars
      (party_slot_eq, ":party", slot_party_coop_tourn_in, ":mark"),
      (store_div, ":tier", ":arg", 1024), (store_mod, ":amount", ":arg", 1024), (is_between, ":amount", 5, 101),
      (store_add, ":now_tier", ":tier", 1), (neg|party_slot_ge, ":party", slot_party_coop_bet_tier, ":now_tier"), # one bet in each round
      (store_troop_gold, ":gold", ":troop"), (ge, ":gold", ":amount"),
      (party_get_slot, ":odds", ":town", slot_town_player_odds),
      (call_script, "script_coop_tn_worth", ":odds", ":tier"),
      (store_mul, ":win", reg0, ":amount"), (val_div, ":win", 100), (val_sub, ":win", ":amount"),
      (troop_remove_gold, ":troop", ":amount"), (party_set_slot, ":party", slot_party_coop_bet_tier, ":now_tier"),
      (party_get_slot, ":sum", ":party", slot_party_coop_bet), (val_add, ":sum", ":amount"), (party_set_slot, ":party", slot_party_coop_bet, ":sum"),
      (party_get_slot, ":sum", ":party", slot_party_coop_bet_win), (val_add, ":sum", ":win"), (party_set_slot, ":party", slot_party_coop_bet_win, ":sum"),
      (assign, ":ok", 1), (assign, ":val", ":amount"),
    (else_try),
      (eq, ":act", coop_center_act_tn_lost), # number = round in which he was beaten
      (party_slot_eq, ":party", slot_party_coop_tourn_in, ":mark"),
      (party_get_slot, ":bet", ":party", slot_party_coop_bet), (val_div, ":bet", 5),
      (party_get_slot, ":odds", ":town", slot_town_player_odds), (val_add, ":odds", ":bet"), (val_min, ":odds", 4000), (val_max, ":odds", 250),
      (party_set_slot, ":town", slot_town_player_odds, ":odds"),
      (call_script, "script_coop_tn_leave", ":party", ":town", ":arg"),
      (assign, ":ok", 1),
    (else_try),
      (eq, ":act", coop_center_act_tn_lord), # a lord or a companion has won it
      (gt, ":arg", 0), (troop_is_hero, ":arg"), (store_add, ":pt_end", "trp_coop_player_00", coop_max_players), (neg|is_between, ":arg", "trp_coop_player_00", ":pt_end"),
      (call_script, "script_change_troop_renown", ":arg", 20),
      (assign, ":ok", 1),
    (try_end),
    (assign, reg0, ":ok"), (assign, reg1, ":val"),
  ]),

  # He is out, or has won. Native: who came far may sit at the feast of the town. INPUT: party, town, rounds
  ("coop_tn_leave", [
    (store_script_param, ":party", 1), (store_script_param, ":town", 2), (store_script_param, ":tier", 3),
    (party_set_slot, ":party", slot_party_coop_tourn_in, 0), (party_set_slot, ":party", slot_party_coop_bet, 0),
    (party_set_slot, ":party", slot_party_coop_bet_win, 0), (party_set_slot, ":party", slot_party_coop_bet_tier, 0),
    (try_begin), (gt, ":tier", 5), (party_set_slot, ":party", slot_party_coop_feast_ok, ":town"), (try_end),
  ]),

  # Native get_win_amount_for_tournament_bet. INPUT: odds, round. OUTPUT: reg0 = denars for 100
  ("coop_tn_worth", [
    (store_script_param, ":odds", 1), (store_script_param, ":tier", 2),
    (try_begin), (eq, ":tier", 0), (assign, ":win", 120), (else_try), (eq, ":tier", 1), (assign, ":win", 90),
    (else_try), (eq, ":tier", 2), (assign, ":win", 60), (else_try), (eq, ":tier", 3), (assign, ":win", 40),
    (else_try), (eq, ":tier", 4), (assign, ":win", 20), (else_try), (assign, ":win", 8), (try_end),
    (val_mul, ":win", ":odds"), (val_div, ":win", 100), (val_add, ":win", 100),
    (assign, reg0, ":win"),
  ]),
]


def _kit_rows():
  out = [(assign, ":found", 0)]
  for k, (_, rows) in enumerate(_KITS):
    for i, row in enumerate(rows):
      out += [(try_begin), (eq, ":found", 0), (eq, ":home", k)]
      if len(rows) > 1:
        out += [(store_mod, ":mod", ":index", len(rows)), (eq, ":mod", i)]
      out += [(assign, ":found", 1)] + [(troop_set_slot, _T, _KIT + n, v) for n, v in enumerate(row)] + [(try_end)]
  return out + [(try_begin), (eq, ":found", 0)] + [(troop_set_slot, _T, _KIT + n, v) for n, v in enumerate(_KITS[-1][1][0])] + [(try_end)]


def _chance(slot, weapon):
  return [(troop_get_slot, ":c", _T, _KIT + slot), (val_sub, ":r", ":c"), (lt, ":r", 0), (assign, ":weapon", weapon)]


def _dress():
  out = [(try_for_range, ":s", _DRESS, _DRESS + 9), (troop_set_slot, _T, ":s", -1), (try_end),
         (store_add, ":shield", "itm_arena_shield_red", ":team")]
  for k, items in enumerate(_WEAPONS):
    out += [(try_begin), (eq, ":weapon", k)] + [(troop_set_slot, _T, _DRESS + n, ":shield" if i == "shield" else i) for n, i in enumerate(items)] + [(try_end)]
  return out


_IN = [ # ":p" still takes part
  (player_is_active, ":p"), (player_slot_eq, ":p", slot_player_coop_tn_state, 1),
]

_scene = [
  # The keys of a tournament from the file of the scene, when somebody comes in later. INPUT: file, uid
  ("coop_tn_take", [
    (store_script_param, ":f", 1), (store_script_param, ":uid", 2),
    (assign, reg22, ":uid"), (str_store_string, s51, "@pl_{reg22}_tn"),
    (dict_get_int, ":run", ":f", s51, 0), (dict_set_int, "$g_coop_btl_dict", s51, ":run"),
    (dict_get_int, ":new", ":f", "@tn_run", 0), (dict_get_int, ":old", "$g_coop_btl_dict", "@tn_run", 0),
    (try_begin),
      (gt, ":new", 0), (neq, ":new", ":old"),
      ] + sum([[(dict_get_int, ":v", ":f", "@tn_" + key, 0), (dict_set_int, "$g_coop_btl_dict", "@tn_" + key, ":v")]
               for key in ("run", "count", "teams", "size", "odds", "kit", "n")], []) + [
      (try_for_range, ":i", 0, ":v"), # the last one read is their number
        (assign, reg20, ":i"), (str_store_string, s51, "@tn_{reg20}"),
        (dict_get_int, ":troop", ":f", s51, -1), (dict_set_int, "$g_coop_btl_dict", s51, ":troop"),
      (try_end),
    (try_end),
  ]),

  # Once a second in the arena
  ("coop_tn_tick", [
    (store_application_time, ":now"),
    (try_begin), # a new one
      (eq, "$g_coop_ar_state", 0),
      (dict_get_int, ":run", "$g_coop_btl_dict", "@tn_run", 0), (gt, ":run", 0), (neq, ":run", "$g_coop_tn_run"),
      (assign, "$g_coop_tn_run", ":run"), (assign, "$g_coop_tn_tier", 0), (assign, "$g_coop_tn_fight", 0), (assign, "$g_coop_tn_over", 0),
      (assign, "$g_coop_tn_since", ":now"),
      (dict_get_int, "$g_coop_tn_odds", "$g_coop_btl_dict", "@tn_odds", 1000),
      (dict_get_int, ":index", "$g_coop_btl_dict", "@tn_kit", 0), (store_div, ":home", ":index", 100), (val_mod, ":index", 100),
      ] + _kit_rows() + [
      (dict_get_int, ":n", "$g_coop_btl_dict", "@tn_n", 0),
      (try_for_range, ":i", 0, 64),
        (assign, ":troop", -1),
        (try_begin), (lt, ":i", ":n"), (assign, reg20, ":i"), (str_store_string, s51, "@tn_{reg20}"), (dict_get_int, ":troop", "$g_coop_btl_dict", s51, -1), (try_end),
        (troop_set_slot, _T, ":i", ":troop"),
      (try_end),
      (try_for_players, ":p", 1), (player_is_active, ":p"), (player_set_slot, ":p", slot_player_coop_tn_state, 0), (try_end),
      (call_script, "script_coop_tn_pause"),
    (else_try),
      (eq, "$g_coop_ar_state", 3),
      (call_script, "script_coop_tn_wait", ":now"),
    (else_try),
      (eq, "$g_coop_ar_state", 2),
      (store_sub, ":since", ":now", "$g_coop_ar_t0"), (ge, ":since", 5000),
      (call_script, "script_coop_tn_standing"), # reg0 = teams, reg1 = one of them, reg2 = players, reg3 = the strongest team
      (assign, ":teams", reg0), (assign, ":team", reg1), (assign, ":players", reg2),
      (try_begin),
        (ge, ":since", coop_tourn_fight_ms), (assign, ":teams", 1), (assign, ":team", reg3),
      (try_end),
      (this_or_next|le, ":teams", 1), (eq, ":players", 0),
      (try_begin),
        (eq, "$g_coop_tn_over", 0), (store_add, "$g_coop_tn_over", ":now", coop_tourn_after_ms), # Native waits four seconds
      (else_try),
        (ge, ":now", "$g_coop_tn_over"), (assign, "$g_coop_tn_over", 0),
        (try_begin), (gt, ":teams", 1), (assign, ":team", -1), (try_end), # all players lie in the dust, the others go on without them
        (call_script, "script_coop_tn_judge", ":team"),
      (try_end),
    (try_end),
  ]),

  # OUTPUT: reg0 = teams that still stand, reg1 = the last of them, reg2 = players who stand, reg3 = the team with most men
  ("coop_tn_standing", [
    (try_for_range, ":k", 0, 4), (store_add, ":s", _POINT, ":k"), (troop_set_slot, _T, ":s", 0), (try_end),
    (assign, ":players", 0),
    (try_for_agents, ":agent"),
      (agent_is_active, ":agent"), (agent_is_human, ":agent"), (agent_is_alive, ":agent"),
      (assign, ":fights", 0),
      (try_begin),
        (agent_slot_eq, ":agent", slot_agent_coop_arena, 1), (assign, ":fights", 1),
      (else_try),
        (neg|agent_is_non_player, ":agent"), (agent_get_player_id, ":p", ":agent"), (ge, ":p", 0),
        ] + _IN + [
        (player_slot_eq, ":p", slot_player_coop_ar_out, 0), (assign, ":fights", 1), (val_add, ":players", 1),
      (try_end),
      (eq, ":fights", 1), (agent_get_team, ":team", ":agent"), (is_between, ":team", 0, 4),
      (store_add, ":s", _POINT, ":team"), (troop_get_slot, ":n", _T, ":s"), (val_add, ":n", 1), (troop_set_slot, _T, ":s", ":n"),
    (try_end),
    (store_application_time, ":now"), (val_sub, ":now", "$g_coop_ar_t0"),
    (try_begin), # v46: who has a place in this round but has not been born yet still stands
      (lt, ":now", 20000),
      (try_for_players, ":p", 1), ] + _IN + [
        (player_slot_eq, ":p", slot_player_coop_ar_in, 1), (player_slot_eq, ":p", slot_player_coop_ar_out, 0),
        (assign, ":born", 0), (player_get_agent_id, ":agent", ":p"),
        (try_begin), (ge, ":agent", 0), (agent_is_active, ":agent"), (agent_is_alive, ":agent"), (assign, ":born", 1), (try_end),
        (eq, ":born", 0), (player_get_slot, ":team", ":p", slot_player_coop_ar_team), (is_between, ":team", 0, 4), (val_add, ":players", 1),
        (store_add, ":s", _POINT, ":team"), (troop_get_slot, ":n", _T, ":s"), (val_add, ":n", 1), (troop_set_slot, _T, ":s", ":n"),
      (try_end),
    (try_end),
    (assign, ":teams", 0), (assign, ":last", -1), (assign, ":most", 0), (assign, ":best", -1),
    (try_for_range, ":k", 0, 4),
      (store_add, ":s", _POINT, ":k"), (troop_get_slot, ":n", _T, ":s"), (gt, ":n", 0),
      (val_add, ":teams", 1), (assign, ":last", ":k"),
      (gt, ":n", ":most"), (assign, ":most", ":n"), (assign, ":best", ":k"),
    (try_end),
    (assign, reg0, ":teams"), (assign, reg1, ":last"), (assign, reg2, ":players"), (assign, reg3, ":best"),
  ]),

  # OUTPUT: reg0 = all who are left, reg1 = players among them
  ("coop_tn_left", [
    (call_script, "script_get_num_tournament_participants"), (assign, ":n", reg0), (assign, ":players", 0),
    (try_for_players, ":p", 1), ] + _IN + [(val_add, ":players", 1), (try_end),
    (store_add, reg0, ":n", ":players"), (assign, reg1, ":players"),
  ]),

  # Native get_random_tournament_team_amount_and_size. Every player who is left must find a place.
  ("coop_tn_draw", [
    (call_script, "script_coop_tn_left"), (assign, ":n", reg0), (assign, ":players", reg1),
    (dict_get_int, ":most_teams", "$g_coop_btl_dict", "@tn_teams", 4), (val_clamp, ":most_teams", 2, 5),
    (dict_get_int, ":most_men", "$g_coop_btl_dict", "@tn_size", 8), (val_clamp, ":most_men", 1, 9),
    (val_add, ":most_teams", 1), (val_min, ":most_teams", ":n"), (val_add, ":most_men", 1), (val_min, ":most_men", ":n"),
    (val_max, ":most_teams", 3), (val_max, ":most_men", 2),
    (assign, ":least", 1),
    (try_begin), (ge, ":n", 32), (assign, ":least", 2), (store_sub, ":top", ":most_men", 1), (val_min, ":least", ":top"), (try_end),
    (assign, ":end", 500), (assign, ":teams", 2), (assign, ":size", 1),
    (try_for_range, ":unused", 0, ":end"),
      (store_random_in_range, ":a", 2, ":most_teams"), (store_random_in_range, ":b", ":least", ":most_men"),
      (store_mul, ":all", ":a", ":b"), (le, ":all", ":n"), (ge, ":all", ":players"),
      (store_sub, ":rest", ":n", ":all"), (neq, ":rest", 1),
      (assign, ":teams", ":a"), (assign, ":size", ":b"), (assign, ":end", 0),
    (try_end),
    (try_begin),
      (gt, ":end", 0),
      (try_begin), (is_between, ":players", 3, 5), (assign, ":teams", ":players"), # each for himself
      (else_try), (gt, ":players", 4), (store_add, ":size", ":players", 1), (val_div, ":size", 2), (val_min, ":size", 8), (try_end),
    (try_end),
    (assign, "$g_coop_tn_teams", ":teams"), (assign, "$g_coop_tn_size", ":size"),
  ]),

  # Native mnu_town_tournament: between two rounds
  ("coop_tn_pause", [
    (assign, "$g_coop_ar_state", 3), (store_application_time, ":now"),
    (store_add, "$g_coop_ar_next", ":now", coop_tourn_round_ms), (assign, "$g_coop_tn_said", 0),
    (try_begin), (eq, "$g_coop_tn_tier", 0), (store_add, "$g_coop_ar_next", ":now", coop_tourn_first_ms), (try_end),
    (call_script, "script_coop_tn_draw"),
    (try_for_players, ":p", 1), # v49: whoever still stands on the sands waits above like the others
      (player_is_active, ":p"), (player_slot_eq, ":p", slot_player_coop_ar_in, 1), (player_slot_eq, ":p", slot_player_coop_ar_out, 0),
      (player_set_slot, ":p", slot_player_coop_ar_out, coop_ar_on_stand), (call_script, "script_coop_ar_respawn_player", ":p"),
    (try_end),
    (try_for_players, ":p", 1), ] + _IN + [
      (player_set_slot, ":p", slot_player_coop_tn_ready, 0), (call_script, "script_coop_tn_page", ":p", 0),
    (try_end),
  ]),

  # INPUT: ms
  ("coop_tn_wait", [
    (store_script_param, ":now", 1),
    (try_begin), # the first round has not begun: whoever stands in the lists and has come in
      (eq, "$g_coop_tn_tier", 0),
      (try_for_players, ":p", 1),
        (player_is_active, ":p"), (player_slot_eq, ":p", slot_player_coop_tn_state, 0), (player_slot_eq, ":p", slot_player_coop_btl_spawned, 1),
        (player_get_unique_id, ":uid", ":p"), (assign, reg22, ":uid"), (str_store_string, s51, "@pl_{reg22}_tn"),
        (dict_get_int, ":run", "$g_coop_btl_dict", s51, 0), (eq, ":run", "$g_coop_tn_run"),
        (player_set_slot, ":p", slot_player_coop_tn_state, 1), (player_set_slot, ":p", slot_player_coop_tn_ready, 0),
        (player_set_slot, ":p", slot_player_coop_tn_bet, 0), (player_set_slot, ":p", slot_player_coop_tn_bets, 0), (player_set_slot, ":p", slot_player_coop_tn_wins, 0),
        (player_set_slot, ":p", slot_player_coop_tn_won, -1),
        (call_script, "script_coop_tn_draw"), (call_script, "script_coop_tn_page", ":p", 0),
      (try_end),
    (try_end),
    (assign, ":in", 0), (assign, ":ready", 0),
    (try_for_players, ":p", 1), ] + _IN + [
      (val_add, ":in", 1), (player_slot_eq, ":p", slot_player_coop_tn_ready, 1), (val_add, ":ready", 1),
    (try_end),
    (assign, ":wait", 0),
    (try_begin), # some are still on their way
      (eq, "$g_coop_tn_tier", 0), (dict_get_int, ":count", "$g_coop_btl_dict", "@tn_count", 1), (lt, ":in", ":count"),
      (store_sub, ":since", ":now", "$g_coop_tn_since"), (is_between, ":since", 0, coop_tourn_first_ms), (assign, ":wait", 1),
    (try_end),
    (store_sub, ":left", "$g_coop_ar_next", ":now"),
    (try_begin),
      (eq, ":in", 0),
      (try_begin), (this_or_next|gt, "$g_coop_tn_tier", 0), (le, ":left", 0), (call_script, "script_coop_tn_stranger"), (try_end),
    (else_try),
      (eq, ":wait", 0),
      (this_or_next|eq, ":ready", ":in"), (le, ":left", 0),
      (call_script, "script_coop_tn_round"),
    (else_try), # how long he may still wait
      (store_div, ":step", ":left", coop_tourn_say_ms), (val_add, ":step", 1), (neq, ":step", "$g_coop_tn_said"),
      (assign, "$g_coop_tn_said", ":step"), (gt, ":left", 0),
      (store_div, reg1, ":left", 1000), (assign, reg2, ":ready"), (assign, reg3, ":in"),
      (str_store_string, s61, "str_coop_tn_soon"), (call_script, "script_coop_ar_say"),
    (try_end),
  ]),

  # One page of the window. INPUT: player, 0 round / 1 bet / 2 participants / 3 withdraw / 10 + denars: sure?
  ("coop_tn_page", [
    (store_script_param, ":p", 1), (store_script_param, ":page", 2),
    (assign, ":n", 0),
    (try_for_range, ":k", 0, 8), (store_add, ":s", slot_player_coop_tn_opt, ":k"), (player_set_slot, ":p", ":s", 0), (try_end),
    (player_set_slot, ":p", slot_player_coop_tn_page, ":page"), (player_set_slot, ":p", slot_player_coop_ad_page, 0),
    (player_get_gold, ":gold", ":p"),
    (call_script, "script_coop_tn_worth", "$g_coop_tn_odds", "$g_coop_tn_tier"), (assign, ":worth", reg0),
    (store_add, ":tier", "$g_coop_tn_tier", 1),
    ] + sum([[(try_begin)] + cond + [(store_add, ":s", slot_player_coop_tn_opt, ":n"), (player_set_slot, ":p", ":s", code), (val_add, ":n", 1), (try_end)]
             for cond, code in (
      ([(eq, ":page", 0), (player_slot_eq, ":p", slot_player_coop_tn_ready, 0)], 1),
      ([(eq, ":page", 0), (neg|player_slot_ge, ":p", slot_player_coop_tn_bet, ":tier")], 2),
      ([(eq, ":page", 0)], 3), ([(eq, ":page", 0)], 4),
      ([(eq, ":page", 1), (ge, ":gold", 100)], 110), ([(eq, ":page", 1), (ge, ":gold", 50)], 60), ([(eq, ":page", 1), (ge, ":gold", 20)], 30),
      ([(eq, ":page", 1), (ge, ":gold", 10)], 20), ([(eq, ":page", 1), (ge, ":gold", 5)], 15),
      ([(ge, ":page", 10)], 5), ([(ge, ":page", 10)], 6), ([(eq, ":page", 3)], 7), ([(eq, ":page", 3)], 8),
      ([(is_between, ":page", 1, 3)], 9))], []) + [
    (str_clear, s51),
    (try_begin),
      (eq, ":page", 0),
      (call_script, "script_coop_tn_left"), (assign, reg1, reg0),
      (assign, reg0, ":tier"), (assign, reg2, "$g_coop_tn_teams"), (assign, reg3, "$g_coop_tn_size"), (store_sub, reg4, reg3, 1),
      (str_clear, s1),
      (try_begin), (player_slot_eq, ":p", slot_player_coop_tn_won, 1), (str_store_string, s1, "str_coop_tn_victory"),
      (else_try), (player_slot_eq, ":p", slot_player_coop_tn_won, 0), (str_store_string, s1, "str_coop_tn_bested"), (try_end),
      (store_application_time, ":now"), (store_sub, reg5, "$g_coop_ar_next", ":now"), (val_max, reg5, 0), (val_div, reg5, 1000),
      (player_get_slot, reg9, ":p", slot_player_coop_tn_ready),
      (str_store_string, s51, "str_coop_tn_round"),
    (else_try),
      (eq, ":page", 1),
      (player_get_slot, reg1, ":p", slot_player_coop_tn_bets), (player_get_slot, reg2, ":p", slot_player_coop_tn_wins), (assign, reg3, ":worth"),
      (str_store_string, s51, "str_coop_tn_odds"),
    (else_try),
      (eq, ":page", 2), (str_store_string, s51, "str_coop_tn_criers"),
    (else_try),
      (eq, ":page", 3), (str_store_string, s51, "str_coop_tn_withdraw"),
    (else_try),
      (store_sub, reg1, ":page", 10), (store_mul, reg2, reg1, ":worth"), (val_div, reg2, 100),
      (str_store_string, s51, "str_coop_tn_sure"),
    (try_end),
    (assign, ":master", "trp_tournament_master"),
    (dict_get_int, ":there", "$g_coop_btl_dict", "@npc_0_t", 0), (try_begin), (gt, ":there", 0), (assign, ":master", ":there"), (try_end),
    ] + _send(":p", coop_ev_btl_s2c_dlg_line, [(":master", coop_bits_troop), (":n", coop_bits_dlg_n), (0, coop_bits_order), (0, coop_bits_talk_bar), s51]) + [
    (try_begin), (eq, ":page", 2), (call_script, "script_coop_tn_names", ":p"), (try_end),
    (try_for_range, ":k", 0, ":n"),
      (store_add, ":s", slot_player_coop_tn_opt, ":k"), (player_get_slot, ":code", ":p", ":s"),
      (str_store_string, s52, "str_coop_tn_o9"),
      ] + sum([[(try_begin), (eq, ":code", c), (str_store_string, s52, "str_coop_tn_o%d" % c), (try_end)] for c in range(1, 9)], []) + [
      (try_begin), (ge, ":code", 10), (store_sub, reg1, ":code", 10), (str_store_string, s52, "str_coop_tn_o10"), (try_end),
      ] + _send(":p", coop_ev_btl_s2c_dlg_opt, [(":k", coop_bits_dlg_n), (0, coop_bits_order), s52]) + [
    (try_end),
    ] + _send(":p", coop_ev_btl_s2c_dlg_close, [(1, coop_bits_order)]) + [
  ]),

  # Who is still in it, heroes by name, the others by number. Each line is a part of its own (option 254 = the text goes on).
  ("coop_tn_names", [
    (store_script_param, ":to", 1),
    (try_for_players, ":p", 1), ] + _IN + [
      (player_get_slot, ":troop", ":p", slot_player_coop_btl_troop), (gt, ":troop", 0),
      (str_store_troop_name, s53, ":troop"), (str_store_string, s52, "str_coop_tn_line"),
      ] + _send(":to", coop_ev_btl_s2c_dlg_opt, [(254, coop_bits_dlg_n), (1, coop_bits_order), s52]) + [
    (try_end),
    (try_for_range, ":i", 0, 64),
      (troop_get_slot, ":troop", _T, ":i"), (gt, ":troop", 0), (troop_is_hero, ":troop"),
      (str_store_troop_name, s53, ":troop"), (str_store_string, s52, "str_coop_tn_line"),
      ] + _send(":to", coop_ev_btl_s2c_dlg_opt, [(254, coop_bits_dlg_n), (1, coop_bits_order), s52]) + [
    (try_end),
    ] + sum([[
      (assign, reg1, 0), (try_for_range, ":i", 0, 64), (troop_slot_eq, _T, ":i", troop), (val_add, reg1, 1), (try_end),
      (try_begin),
        (gt, reg1, 0), (str_store_troop_name, s53, troop), (str_store_string, s52, "str_coop_tn_line_n"),
        ] + _send(":to", coop_ev_btl_s2c_dlg_opt, [(254, coop_bits_dlg_n), (1, coop_bits_order), s52]) + [
      (try_end)] for troop in _FIGHTERS], []) + [
  ]),

  # INPUT: player, option. OUTPUT: reg0 = 1 it was one of these windows
  ("coop_tn_pick", [
    (store_script_param, ":p", 1), (store_script_param, ":idx", 2),
    (assign, ":ours", 0),
    (try_begin),
      (eq, "$g_coop_ar_state", 3),
      ] + _IN + [
      (assign, ":ours", 1), (assign, ":code", 0), (player_get_slot, ":page", ":p", slot_player_coop_tn_page),
      (try_begin), (is_between, ":idx", 0, 8), (store_add, ":s", slot_player_coop_tn_opt, ":idx"), (player_get_slot, ":code", ":p", ":s"), (try_end),
      (assign, ":next", -1),
      (try_begin), (eq, ":code", 1), (player_set_slot, ":p", slot_player_coop_tn_ready, 1), (call_script, "script_coop_tn_ready_said", ":p"),
      (else_try), (eq, ":code", 2), (assign, ":next", 1), (else_try), (eq, ":code", 3), (assign, ":next", 2), (else_try), (eq, ":code", 4), (assign, ":next", 3),
      (else_try),
        (eq, ":code", 5), (store_sub, ":amount", ":page", 10), (is_between, ":amount", 5, 101),
        (store_mul, ":arg", "$g_coop_tn_tier", 1024), (val_add, ":arg", ":amount"),
        (store_add, ":tier", "$g_coop_tn_tier", 1), (neg|player_slot_ge, ":p", slot_player_coop_tn_bet, ":tier"),
        (player_set_slot, ":p", slot_player_coop_tn_bet, ":tier"),
        (call_script, "script_coop_ar_reward", ":p", coop_center_act_tn_bet, ":arg"), (assign, ":next", 0),
      (else_try), (eq, ":code", 6), (assign, ":next", 1), (else_try), (this_or_next|eq, ":code", 8), (eq, ":code", 9), (assign, ":next", 0),
      (else_try), (eq, ":code", 7), (call_script, "script_coop_tn_out", ":p"),
      (else_try), (ge, ":code", 10), (assign, ":next", ":code"),
      (try_end),
      (try_begin), (ge, ":next", 0), (call_script, "script_coop_tn_page", ":p", ":next"),
      (else_try), ] + _send(":p", coop_ev_btl_s2c_dlg_close, [(0, coop_bits_order)]) + [
      (try_end),
    (try_end),
    (assign, reg0, ":ours"),
  ]),

  ("coop_tn_ready_said", [
    (store_script_param, ":p", 1), (str_store_player_username, s1, ":p"), (str_store_string, s61, "str_coop_tn_is_ready"), (call_script, "script_coop_ar_say"),
  ]),

  # He is out. INPUT: player
  ("coop_tn_out", [
    (store_script_param, ":p", 1),
    (player_set_slot, ":p", slot_player_coop_tn_state, 2), (player_set_slot, ":p", slot_player_coop_ar_in, 1),
    (player_get_slot, ":out", ":p", slot_player_coop_ar_out), (val_max, ":out", 1), (player_set_slot, ":p", slot_player_coop_ar_out, ":out"), # v49
    (store_add, ":tier", "$g_coop_tn_tier", 0), (val_max, ":tier", 1),
    (call_script, "script_coop_ar_reward", ":p", coop_center_act_tn_lost, ":tier"),
    (str_store_string, s61, "str_coop_tn_out"),
    ] + _send(":p", coop_ev_btl_s2c_notice, [s61]) + [
    (try_begin), (neq, ":out", coop_ar_on_stand), (player_get_agent_id, ":agent", ":p"), (call_script, "script_coop_ar_gone", ":agent"), (try_end), # v49
  ]),

  # The next round. Native tournament_join_next_fight and set_items_for_tournament.
  ("coop_tn_round", [
    (call_script, "script_coop_ar_clear_npcs"),
    (try_for_players, ":p", 1), (player_is_active, ":p"), ] + _send(":p", coop_ev_btl_s2c_dlg_close, [(0, coop_bits_order)]) + [(try_end),
    (call_script, "script_coop_tn_left"), (assign, ":all", reg0), (assign, ":players", reg1),
    (store_mul, ":men", "$g_coop_tn_teams", "$g_coop_tn_size"),
    (try_begin), # somebody has left since the last draw
      (this_or_next|gt, ":men", ":all"), (lt, ":men", ":players"),
      (call_script, "script_coop_tn_draw"), (store_mul, ":men", "$g_coop_tn_teams", "$g_coop_tn_size"), (val_min, ":men", ":all"),
    (try_end),
    (val_clamp, ":men", 2, 33),
    (val_add, "$g_coop_tn_tier", 1), (assign, "$g_coop_tn_men", ":men"), (assign, "$g_coop_tn_over", 0),
    (assign, "$g_coop_ar_state", 2), (store_application_time, "$g_coop_ar_t0"),
    (assign, ":k", 0),
    (try_for_players, ":p", 1), ] + _IN + [
      (lt, ":k", ":men"), (store_add, ":s", _PLAYER, ":k"), (troop_set_slot, _T, ":s", ":p"), (val_add, ":k", 1),
    (try_end),
    (assign, ":own", ":k"),
    (try_for_range, ":i", ":own", ":men"),
      (store_add, ":s", _PLAYER, ":i"), (troop_set_slot, _T, ":s", -1),
      (call_script, "script_get_random_tournament_participant"), (store_add, ":s", _TROOP, ":i"), (troop_set_slot, _T, ":s", reg0),
    (try_end),
    # Who stands with whom: a place in a shuffled row, teams one after the other. Colours and entries are drawn as well.
    (try_for_range, ":i", 0, ":men"), (troop_set_slot, "trp_temp_array_a", ":i", ":i"), (try_end),
    (call_script, "script_shuffle_troop_slots", "trp_temp_array_a", 0, ":men"),
    (try_for_range, ":i", 0, 4), (troop_set_slot, "trp_temp_array_b", ":i", ":i"), (try_end),
    (call_script, "script_shuffle_troop_slots", "trp_temp_array_b", 0, 4),
    (try_for_range, ":i", 0, 8), (troop_set_slot, "trp_temp_array_c", ":i", ":i"), (try_end),
    (call_script, "script_shuffle_troop_slots", "trp_temp_array_c", 0, 8),
    (try_for_range, ":a", 0, 4), (try_for_range, ":b", 0, 4),
      (try_begin), (eq, ":a", ":b"), (team_set_relation, ":a", ":b", 1), (else_try), (team_set_relation, ":a", ":b", -1), (try_end),
    (try_end), (team_set_relation, ":a", 7, 1), (team_set_relation, 7, ":a", 1), (try_end), # v49: 7 = whoever looks on
    (try_for_range, ":i", 0, ":men"),
      (troop_get_slot, ":row", "trp_temp_array_a", ":i"),
      (store_mod, ":team", ":row", "$g_coop_tn_teams"), (troop_get_slot, ":team", "trp_temp_array_b", ":team"),
      (store_div, ":place", ":row", "$g_coop_tn_teams"), (val_mod, ":place", 8), (troop_get_slot, ":place", "trp_temp_array_c", ":place"),
      (store_mul, ":entry", ":team", 8), (val_add, ":entry", ":place"),
      (store_add, ":s", _TEAM, ":i"), (troop_set_slot, _T, ":s", ":team"),
      (store_add, ":s", _ENTRY, ":i"), (troop_set_slot, _T, ":s", ":entry"),
      (store_add, ":s", _KILLS, ":i"), (troop_set_slot, _T, ":s", 0),
      (store_add, ":s", _PLAYER, ":i"), (troop_get_slot, ":p", _T, ":s"),
      (store_add, ":s", _TROOP, ":i"), (troop_get_slot, ":troop", _T, ":s"),
      # horse and weapon
      (assign, ":rides", 0), (store_random_in_range, ":r", 0, 100), (troop_get_slot, ":c", _T, _KIT), (try_begin), (lt, ":r", ":c"), (assign, ":rides", 1), (try_end),
      (try_begin), # the engine gives a common soldier a horse only if he is a rider
        (lt, ":p", 0), (neg|troop_is_hero, ":troop"), (neg|troop_is_guarantee_horse, ":troop"), (assign, ":rides", 0),
      (try_end),
      (assign, ":sum", 0),
      (try_for_range, ":c", 1, 8),
        (assign, ":may", 1),
        (try_begin), (eq, ":rides", 1), (eq, ":c", 4), (assign, ":may", 0), # the bow on foot
        (else_try), (eq, ":rides", 0), (this_or_next|eq, ":c", 1), (this_or_next|eq, ":c", 5), (eq, ":c", 6), (assign, ":may", 0), (try_end),
        (eq, ":may", 1), (store_add, ":s", _KIT, ":c"), (troop_get_slot, ":v", _T, ":s"), (val_add, ":sum", ":v"),
      (try_end),
      (assign, ":weapon", _SWORD),
      (try_begin),
        (gt, ":sum", 0),
        (store_random_in_range, ":r", 0, ":sum"),
        (try_begin), ] + _chance(2, _SWORD) + [
          (store_random_in_range, ":c", 0, 100), (try_begin), (ge, ":c", 50), (assign, ":weapon", _GREAT), (try_end),
        (else_try), ] + _chance(3, _AXE) + [(else_try), ] + _chance(7, _CROSSBOW) + [
        (else_try), (eq, ":rides", 0), ] + _chance(4, _BOW) + [
        (else_try), (eq, ":rides", 1), ] + _chance(1, _LANCE) + [
        (else_try), (eq, ":rides", 1), ] + _chance(5, _JAVELIN) + [
        (else_try), (eq, ":rides", 1), (assign, ":weapon", _BOW), (try_end),
      (else_try), # a town of lances, and he has no horse
        (store_random_in_range, ":c", 0, 100), (lt, ":c", 50), (assign, ":weapon", _GREAT),
      (try_end),
      (store_add, ":s", _HORSE, ":i"), (troop_set_slot, _T, ":s", ":rides"),
      (store_add, ":s", _WEAPON, ":i"), (troop_set_slot, _T, ":s", ":weapon"),
      (try_begin),
        (ge, ":p", 0),
        (player_set_slot, ":p", slot_player_coop_tn_k, ":i"),
        (player_set_slot, ":p", slot_player_coop_ar_in, 1), (player_set_slot, ":p", slot_player_coop_ar_out, 0),
        (player_set_slot, ":p", slot_player_coop_ar_team, ":team"), (player_set_slot, ":p", slot_player_coop_ar_kills, 0),
        (call_script, "script_coop_ar_respawn_player", ":p"),
      (else_try),
        (call_script, "script_coop_tn_spawn", ":i"),
      (try_end),
    (try_end),
    # everybody else looks on
    (try_for_players, ":p", 1),
      (player_is_active, ":p"), (neg|player_slot_eq, ":p", slot_player_coop_tn_state, 1),
      (player_set_slot, ":p", slot_player_coop_ar_in, 1), (player_set_slot, ":p", slot_player_coop_ar_out, coop_ar_on_stand), # v49
    (try_end),
    (assign, reg1, "$g_coop_tn_tier"), (assign, reg2, "$g_coop_tn_teams"), (assign, reg3, "$g_coop_tn_size"), (assign, reg4, ":all"), (assign, reg5, ":players"),
    ] + _scene_log("@[COOP-BTL] TURNUVA tur={reg1} takim={reg2} takim basina={reg3} katilimci={reg4} oyuncu={reg5}") + [
    (store_sub, reg4, reg3, 1), (str_store_string, s61, "str_coop_tn_begins"), (call_script, "script_coop_ar_say"),
  ]),

  # The items of one man in the slots 620..628. INPUT: number of the man
  ("coop_tn_dress", [
    (store_script_param, ":i", 1),
    (store_add, ":s", _TEAM, ":i"), (troop_get_slot, ":team", _T, ":s"),
    (store_add, ":s", _WEAPON, ":i"), (troop_get_slot, ":weapon", _T, ":s"),
    ] + _dress() + [
    (troop_get_slot, ":item", _T, _KIT + 9), (try_begin), (ge, ":item", 0), (val_add, ":item", ":team"), (troop_set_slot, _T, _DRESS + ek_head, ":item"), (try_end),
    (troop_get_slot, ":item", _T, _KIT + 8), (val_add, ":item", ":team"), (troop_set_slot, _T, _DRESS + ek_body, ":item"),
    (troop_set_slot, _T, _DRESS + ek_foot, "itm_hide_boots"),
    (store_add, ":s", _HORSE, ":i"), (try_begin), (troop_slot_eq, _T, ":s", 1), (troop_set_slot, _T, _DRESS + ek_horse, "itm_practice_horse"), (try_end),
  ]),

  # pos50 = his entry of Native mt_arena_melee_fight. INPUT: number of the man. OUTPUT: reg0 = entry
  ("coop_tn_place", [
    (store_script_param, ":i", 1), (set_fixed_point_multiplier, 100),
    (store_add, ":s", _ENTRY, ":i"), (troop_get_slot, ":entry", _T, ":s"),
    (entry_point_get_position, pos50, ":entry"), (position_get_x, ":x", pos50), (position_get_y, ":y", pos50),
    (assign, reg0, ":entry"),
    (try_begin), # a scene without them
      (eq, ":x", 0), (eq, ":y", 0), (store_add, ":s", _TEAM, ":i"), (troop_get_slot, ":team", _T, ":s"),
      (call_script, "script_coop_ar_entry", ":team", ":entry"),
    (try_end),
  ]),

  # INPUT: number of the man
  ("coop_tn_spawn", [
    (store_script_param, ":i", 1),
    (store_add, ":s", _TROOP, ":i"), (troop_get_slot, ":troop", _T, ":s"),
    (try_begin),
      (gt, ":troop", 0),
      (call_script, "script_coop_tn_dress", ":i"),
      (try_for_range, ":ek", 0, 9), # v49: what he has of his own comes back below, the same server fights battles later
        (troop_get_inventory_slot, ":item", ":troop", ":ek"), (store_add, ":s", _OWN, ":ek"), (troop_set_slot, _T, ":s", ":item"),
        (troop_get_inventory_slot_modifier, ":item", ":troop", ":ek"), (val_add, ":s", 10), (troop_set_slot, _T, ":s", ":item"),
        (store_add, ":s", _DRESS, ":ek"), (troop_get_slot, ":item", _T, ":s"), (troop_set_inventory_slot, ":troop", ":ek", ":item"), (troop_set_inventory_slot_modifier, ":troop", ":ek", 0),
      (try_end),
      (call_script, "script_coop_tn_place", ":i"),
      (set_spawn_position, pos50), (spawn_agent, ":troop"), (assign, ":agent", reg0),
      (try_for_range, ":ek", 0, 9),
        (store_add, ":s", _OWN, ":ek"), (troop_get_slot, ":item", _T, ":s"), (troop_set_inventory_slot, ":troop", ":ek", ":item"),
        (val_add, ":s", 10), (troop_get_slot, ":item", _T, ":s"), (troop_set_inventory_slot_modifier, ":troop", ":ek", ":item"),
      (try_end),
      (ge, ":agent", 0), (agent_is_active, ":agent"),
      (store_add, ":s", _TEAM, ":i"), (troop_get_slot, ":team", _T, ":s"),
      (agent_set_team, ":agent", ":team"), (agent_set_slot, ":agent", slot_agent_coop_arena, 1), (agent_set_slot, ":agent", slot_agent_coop_side, ":team"),
      (agent_set_slot, ":agent", slot_agent_coop_is_player, 0), (agent_set_slot, ":agent", slot_agent_coop_counted, 1),
      (store_add, ":s", ":i", 1), (agent_set_slot, ":agent", slot_agent_coop_tn_k, ":s"),
      # A common soldier may have picked something else out of his own things.
      (assign, ":wrong", 0),
      (try_for_range, ":ek", 0, 7),
        (store_add, ":s", _DRESS, ":ek"), (troop_get_slot, ":want", _T, ":s"), (agent_get_item_slot, ":has", ":agent", ":ek"),
        (neq, ":has", ":want"), (val_add, ":wrong", 1), (store_add, ":place", ":ek", 1),
        (try_begin), (ge, ":has", 0),
          (try_begin), (lt, ":ek", 4), (agent_unequip_item, ":agent", ":has", ":place"), (else_try), (agent_unequip_item, ":agent", ":has"), (try_end),
        (try_end),
        (try_begin), (ge, ":want", 0),
          (try_begin), (lt, ":ek", 4), (agent_equip_item, ":agent", ":want", ":place"), (else_try), (agent_equip_item, ":agent", ":want"), (try_end),
        (try_end),
      (try_end),
      (try_begin), (gt, ":wrong", 0), (troop_get_slot, ":item", _T, _DRESS), (gt, ":item", 0), (agent_set_wielded_item, ":agent", ":item"), (try_end),
    (try_end),
  ]),

  # INPUT: player who is born for this round
  ("coop_tn_kit", [
    (store_script_param, ":p", 1), (player_get_slot, ":i", ":p", slot_player_coop_tn_k),
    (call_script, "script_coop_tn_dress", ":i"),
    (try_for_range, ":ek", 0, 9), (store_add, ":s", _DRESS, ":ek"), (troop_get_slot, ":item", _T, ":s"), (ge, ":item", 0), (player_add_spawn_item, ":p", ":ek", ":item"), (try_end),
  ]),

  # INPUT: the one who fell, the one who did it
  ("coop_tn_fell", [
    (store_script_param, ":dead", 1), (store_script_param, ":killer", 2),
    (try_begin),
      (eq, "$g_coop_ar_state", 2), (ge, ":dead", 0), (agent_is_human, ":dead"), (ge, ":killer", 0), (neq, ":killer", ":dead"), (agent_is_active, ":killer"),
      (agent_is_human, ":killer"), (agent_get_team, ":a", ":dead"), (agent_get_team, ":b", ":killer"), (neq, ":a", ":b"),
      (assign, ":i", -1),
      (try_begin),
        (agent_slot_ge, ":killer", slot_agent_coop_tn_k, 1), (agent_get_slot, ":i", ":killer", slot_agent_coop_tn_k), (val_sub, ":i", 1),
      (else_try),
        (neg|agent_is_non_player, ":killer"), (agent_get_player_id, ":p", ":killer"), (ge, ":p", 0), ] + _IN + [
        (player_get_slot, ":i", ":p", slot_player_coop_tn_k),
      (try_end),
      (is_between, ":i", 0, 64), (store_add, ":s", _KILLS, ":i"), (troop_get_slot, ":n", _T, ":s"), (val_add, ":n", 1), (troop_set_slot, _T, ":s", ":n"),
    (try_end),
  ]),

  # Native end_tournament_fight. INPUT: the team that won, -1 = all players fell before it was over
  ("coop_tn_judge", [
    (store_script_param, ":team", 1),
    (call_script, "script_get_num_tournament_participants"), (store_div, ":less", reg0, 2),
    (call_script, "script_remove_tournament_participants_randomly", ":less"), # they fought elsewhere
    (try_for_range, ":i", 0, "$g_coop_tn_men"),
      (store_add, ":s", _KILLS, ":i"), (troop_get_slot, ":kills", _T, ":s"), (store_mul, ":point", ":kills", 160000),
      (assign, ":won", 0), (store_add, ":s", _TEAM, ":i"), (try_begin), (troop_slot_eq, _T, ":s", ":team"), (assign, ":won", 1), (val_add, ":point", 5000000), (try_end),
      (store_add, ":s", _PLAYER, ":i"), (troop_get_slot, ":p", _T, ":s"),
      (try_begin),
        (ge, ":p", 0), (val_add, ":point", 120000),
        (assign, ":in", 0),
        (try_begin), ] + _IN + [(player_slot_eq, ":p", slot_player_coop_tn_k, ":i"), (assign, ":in", 1), (player_set_slot, ":p", slot_player_coop_tn_won, ":won"), (try_end),
        (try_begin), (eq, ":won", 0), (lt, ":kills", 2), (this_or_next|lt, ":kills", 1), (gt, "$g_coop_tn_tier", 1), (assign, ":point", 0), (try_end),
        (try_begin), (eq, ":in", 0), (assign, ":point", 0), (try_end), # he has gone home
      (else_try),
        (store_add, ":s", _TROOP, ":i"), (troop_get_slot, ":troop", _T, ":s"),
        (call_script, "script_get_troop_priority_point_for_tournament", ":troop"), (val_add, ":point", reg0),
      (try_end),
      (store_add, ":s", _POINT, ":i"), (troop_set_slot, _T, ":s", ":point"),
    (try_end),
    (store_div, ":places", "$g_coop_tn_men", 2),
    (try_for_range, ":unused", 0, ":places"),
      (assign, ":best", -1), (assign, ":most", 0),
      (try_for_range, ":i", 0, "$g_coop_tn_men"),
        (store_add, ":s", _POINT, ":i"), (troop_get_slot, ":point", _T, ":s"), (gt, ":point", ":most"), (assign, ":most", ":point"), (assign, ":best", ":i"),
      (try_end),
      (ge, ":best", 0), (store_add, ":s", _POINT, ":best"), (troop_set_slot, _T, ":s", -1),
      (store_add, ":s", _PLAYER, ":best"), (troop_slot_eq, _T, ":s", -1),
      (store_add, ":s", _TROOP, ":best"), (troop_get_slot, ":troop", _T, ":s"), (call_script, "script_add_tournament_participant", ":troop"),
    (try_end),
    (try_for_range, ":i", 0, "$g_coop_tn_men"),
      (store_add, ":s", _PLAYER, ":i"), (troop_get_slot, ":p", _T, ":s"), (ge, ":p", 0), ] + _IN + [(player_slot_eq, ":p", slot_player_coop_tn_k, ":i"),
      (store_add, ":s", _POINT, ":i"), (neg|troop_slot_eq, _T, ":s", -1),
      (call_script, "script_coop_tn_out", ":p"),
    (try_end),
    (call_script, "script_coop_ar_clear_npcs"),
    (call_script, "script_coop_tn_left"),
    (try_begin),
      (eq, reg1, 0), (call_script, "script_coop_tn_stranger"),
    (else_try),
      (eq, reg0, 1),
      (try_for_players, ":p", 1), ] + _IN + [
        (str_store_player_username, s1, ":p"), (assign, reg2, coop_arena_tourney_prize), (str_store_string, s61, "str_coop_tn_champion"),
        (call_script, "script_coop_ar_say"),
        (call_script, "script_coop_ar_reward", ":p", coop_center_act_tourney, coop_arena_tourney_prize),
      (try_end),
      (call_script, "script_coop_tn_end"),
    (else_try),
      (call_script, "script_coop_tn_pause"),
    (try_end),
  ]),

  # Native mnu_town_tournament_won_by_another
  ("coop_tn_stranger", [
    (call_script, "script_get_num_tournament_participants"), (assign, ":n", reg0),
    (try_begin),
      (gt, ":n", 0), (store_sub, ":less", ":n", 1), (call_script, "script_remove_tournament_participants_randomly", ":less"),
      (assign, ":winner", -1), (try_for_range, ":i", 0, 64), (troop_slot_ge, _T, ":i", 0), (troop_get_slot, ":winner", _T, ":i"), (try_end),
      (gt, ":winner", 0),
      (str_store_troop_name, s1, ":winner"), (str_store_string, s61, "str_coop_tn_another"), (call_script, "script_coop_ar_say"),
      (troop_is_hero, ":winner"), (assign, ":told", 0),
      (try_for_players, ":p", 1),
        (eq, ":told", 0), (player_is_active, ":p"), (call_script, "script_coop_ar_reward", ":p", coop_center_act_tn_lord, ":winner"), (assign, ":told", 1),
      (try_end),
    (try_end),
    (call_script, "script_coop_tn_end"),
  ]),

  ("coop_tn_end", [
    (try_for_players, ":p", 1),
      (player_is_active, ":p"), (player_set_slot, ":p", slot_player_coop_tn_state, 0), (player_set_slot, ":p", slot_player_coop_ar_in, 1),
    ] + _send(":p", coop_ev_btl_s2c_dlg_close, [(0, coop_bits_order)]) + [
    (try_end),
    (call_script, "script_coop_ar_finish_players"),
  ]),

  # The campaign has answered. INPUT: player, act, 1 = done, value
  ("coop_tn_answer", [
    (store_script_param, ":p", 1), (store_script_param, ":act", 2), (store_script_param, ":ok", 3), (store_script_param, ":val", 4),
    (try_begin),
      (eq, ":act", coop_center_act_tn_bet),
      (try_begin),
        (eq, ":ok", 1),
        (call_script, "script_coop_tn_worth", "$g_coop_tn_odds", "$g_coop_tn_tier"), (store_mul, ":win", reg0, ":val"), (val_div, ":win", 100),
        (player_get_slot, ":sum", ":p", slot_player_coop_tn_bets), (val_add, ":sum", ":val"), (player_set_slot, ":p", slot_player_coop_tn_bets, ":sum"),
        (player_get_slot, ":sum", ":p", slot_player_coop_tn_wins), (val_add, ":sum", ":win"), (player_set_slot, ":p", slot_player_coop_tn_wins, ":sum"),
        (player_get_gold, ":gold", ":p"), (val_sub, ":gold", ":val"), (val_max, ":gold", 0), (player_set_gold, ":p", ":gold", 10000000),
        (player_get_unique_id, ":uid", ":p"), (assign, reg22, ":uid"), (str_store_string, s51, "@pl_{reg22}_gold"), (dict_set_int, "$g_coop_btl_dict", s51, ":gold"), # he is born again for every round
        (assign, reg1, ":val"), (assign, reg2, ":win"), (str_store_string, s61, "str_coop_tn_bet_ok"),
      (else_try),
        (player_set_slot, ":p", slot_player_coop_tn_bet, "$g_coop_tn_tier"), (str_store_string, s61, "str_coop_tn_bet_no"),
      (try_end),
      ] + _send(":p", coop_ev_btl_s2c_notice, [s61]) + [
    (try_end),
  ]),
]

coop_tournament_scripts = _campaign + _scene

coop_tournament_strings = [
  ("coop_dlg_more", "(Show me the others.)"),
  ("coop_tn_listed", "{s54} has entered the lists of the tournament in {s55}. It begins in {reg1} seconds, everybody in the town can still join."),
  ("coop_tn_nobody", "nobody"),
  ("coop_tn_name", "{s53}{reg8? (ready):}"),
  ("coop_tn_names", "{s2}, {s53}{reg8? (ready):}"),
  ("coop_tn_struck", "You have left the lists of the tournament."),
  ("coop_tn_missed", "The tournament has begun without you."),
  ("coop_tn_starts", "The tournament in {s55} begins! From your company: {reg1}. You enter the arena."),
  ("coop_tn_victory", "Victory is yours! You have won this melee, but now you must prepare yourself for the next round. "),
  ("coop_tn_bested", "You have been bested in this melee, but the master of ceremonies declares a recognition of your skill and bravery, allowing you to take part in the next round. "),
  ("coop_tn_round", "{s1}You are at tier {reg0} of the tournament, with {reg1} participants remaining. In the next round, there will be {reg2} teams with {reg3} {reg4?fighters:fighter} each.^^{reg9?You are ready.:The round begins as soon as all of you are ready, at the latest in {reg5} seconds.}"),
  ("coop_tn_odds", "Win the tournament and you get {reg3} denars back for every 100 denars you bet now.{reg1? You have already bet {reg1} denars on yourself, and if you win, you will earn {reg2} denars.:} How much do you want to bet?"),
  ("coop_tn_criers", "You ask one of the criers for the names of the tournament participants. They are:^"),
  ("coop_tn_withdraw", "Are you sure you want to withdraw from the tournament?"),
  ("coop_tn_sure", "If you bet {reg1} denars, you will earn {reg2} denars if you win the tournament. Is that all right?"),
  ("coop_tn_o1", "Fight in the next round."),
  ("coop_tn_o2", "Place a bet on yourself."),
  ("coop_tn_o3", "View participants."),
  ("coop_tn_o4", "Withdraw from the tournament."),
  ("coop_tn_o5", "Go ahead."),
  ("coop_tn_o6", "Forget it."),
  ("coop_tn_o7", "Yes. This is a pointless affectation."),
  ("coop_tn_o8", "No, not as long as there is a chance of victory!"),
  ("coop_tn_o9", "Go back."),
  ("coop_tn_o10", "{reg1} denars."),
  ("coop_tn_line", "^{s53}"),
  ("coop_tn_line_n", "^{s53}: {reg1}"),
  ("coop_tn_soon", "The next round begins in {reg1} seconds. Ready: {reg2} of {reg3}."),
  ("coop_tn_is_ready", "{s1} is ready for the next round."),
  ("coop_tn_out", "You have been eliminated from the tournament. You can stay and watch, or leave with Tab."),
  ("coop_tn_begins", "Round {reg1} begins: {reg2} teams with {reg3} {reg4?fighters:fighter} each!"),
  ("coop_tn_champion", "{s1} has won the tournament! The crowd cheers his name. Prize: {reg2} denars."),
  ("coop_tn_another", "As the only one to remain undefeated this day, {s1} wins the lists and the glory of this tournament."),
  ("coop_tn_bet_ok", "You have bet {reg1} denars on yourself. If you win the tournament, you will earn {reg2} denars."),
  ("coop_tn_bet_no", "The bet was not accepted."),
]
