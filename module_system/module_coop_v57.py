# -*- coding: utf-8 -*-
# Co-op v57. Clothes that every client sees, the flag of F1, parties that the engine hangs on a player, talks from the menu.
#
# Python 2.7 (Module System) and Python 3.
from header_common import *
from header_operations import *
from header_parties import *
from header_items import *
from header_mission_templates import *
from header_triggers import *
from module_constants import *
from module_coop_constants import *

_WEAR = range(ek_head, ek_horse) # head, body, foot, gloves
_END = (store_add, ":pl_end", "p_coop_player_00", coop_max_players)

# ---- Clothes. mbMission::alterAgentItems asks a hero for the strength (skill) of everything that is put on him from outside, and
# leaves the rest away without a word. It does so on the server for a player and once more on every client for every hero, there
# with the attributes the client happens to know. Native never asks: what is on the body stays on it. The engine tells later changes
# of the weapons only, so the clothes travel in a message of their own.
_wear = [
  # Scene server: whatever he carries on the map and did not come with his body. INPUT: player, agent
  ("coop_btl_dress_player", [
    (store_script_param, ":player", 1), (store_script_param, ":agent", 2),
    (player_get_unique_id, ":uid", ":player"),
    (try_begin),
      (gt, "$g_coop_btl_dict", 0), (gt, ":uid", 0),
      (this_or_next|eq, "$g_coop_ar_state", 0), (player_slot_eq, ":player", slot_player_coop_ar_in, 0),
      (assign, ":missing", 0),
      (try_for_range, ":ek", 0, ek_horse),
        (assign, reg22, ":uid"), (assign, reg23, ":ek"), (str_store_string, s51, "@pl_{reg22}_eq{reg23}"),
        (dict_get_int, ":item", "$g_coop_btl_dict", s51, -1), (is_between, ":item", 1, "itm_items_end"),
        (str_store_string, s51, "@h1_{reg22}_md{reg23}"), (dict_get_int, ":mod", "$g_coop_btl_dict", s51, 0), (val_max, ":mod", 0),
        (assign, ":has", 0),
        (try_begin),
          (ge, ":ek", ek_head),
          (agent_get_item_slot, ":worn", ":agent", ":ek"), (gt, ":worn", 0), (assign, ":has", 1),
        (else_try),
          (lt, ":ek", ek_head), (agent_has_item_equipped, ":agent", ":item"), (assign, ":has", 1),
        (try_end),
        (eq, ":has", 0),
        (try_begin), (ge, ":ek", ek_head), (agent_equip_item, ":agent", ":item"), (agent_set_item_slot_modifier, ":agent", ":ek", ":mod"),
        (else_try), (agent_equip_item, ":agent", ":item", 0, ":mod"), (try_end),
        (val_add, ":missing", 1),
      (try_end),
      (gt, ":missing", 0),
      (assign, reg1, ":uid"), (assign, reg2, ":missing"),
      (str_store_string, s60, "@[COOP] EKSIK_ZIRH: uid={reg1} sonradan giydirilen={reg2}"),
      (call_script, "script_coop_server_log"),
    (try_end),
    (player_set_slot, ":player", slot_player_coop_btl_dress, coop_btl_dress_times),
  ]),

  # Scene server, a shared scene: his body stands there. INPUT: player, agent
  ("coop_btl_guest_born", [
    (store_script_param, ":player", 1), (store_script_param, ":agent", 2),
    (agent_set_slot, ":agent", slot_agent_coop_born, 1),
    (call_script, "script_coop_btl_dress_player", ":player", ":agent"),
    (player_get_unique_id, reg1, ":player"),
    (agent_get_item_slot, reg3, ":agent", ek_head), (agent_get_item_slot, reg4, ":agent", ek_body),
    (agent_get_item_slot, reg5, ":agent", ek_foot), (agent_get_item_slot, reg6, ":agent", ek_gloves),
    (str_store_string, s60, "@[COOP] DOGUS: uid={reg1} sahne bas={reg3} govde={reg4} ayak={reg5} el={reg6}"),
    (call_script, "script_coop_server_log"),
  ]),

  # INPUT: player or -1 for everybody, agent
  ("coop_btl_dress_tell", [
    (store_script_param, ":to", 1), (store_script_param, ":agent", 2),
    (try_for_players, ":player", 1),
      (this_or_next|eq, ":to", -1), (eq, ":to", ":player"),
      (player_is_active, ":player"), (player_slot_eq, ":player", slot_player_coop_btl_admitted, 1),
      (multiplayer_message_init, coop_msg_reg), (multiplayer_message_put_int, coop_msg_reg, 0, coop_bits_wse2_pad),
      (multiplayer_message_put_int, coop_msg_reg, ":agent", 16),
      (try_for_range, ":ek", ek_head, ek_horse),
        (agent_get_item_slot, ":item", ":agent", ":ek"), (val_max, ":item", 0), (val_add, ":item", 1),
        (multiplayer_message_put_int, coop_msg_reg, ":item", coop_bits_item),
      (try_end),
      (multiplayer_send_composite_message_to_player, ":player", coop_ev_btl_s2c_dress, coop_msg_reg),
    (try_end),
  ]),

  # Scene server, once a second: who changed his clothes, and who came in.
  ("coop_btl_dress_tick", [
    (try_begin),
      (multiplayer_is_server), (neg|multiplayer_is_campaign), (eq, "$g_coop_btl_state", 1),
      (assign, ":new", 0),
      (try_for_players, ":player", 1),
        (player_is_active, ":player"), (player_get_slot, ":left", ":player", slot_player_coop_btl_dress), (gt, ":left", 0),
        (assign, ":new", 1),
      (try_end),
      (try_for_agents, ":agent"),
        (agent_is_active, ":agent"), (agent_is_human, ":agent"), (agent_is_alive, ":agent"),
        (agent_get_troop_id, ":troop", ":agent"), (ge, ":troop", 0),
        # v66: a common soldier in a tournament too. He may bring clothes of his own (coop_tn_spawn), only the server saw the colour of his team.
        (this_or_next|troop_is_hero, ":troop"), (agent_slot_ge, ":agent", slot_agent_coop_tn_k, 1),
        (assign, ":sig", 7),
        (try_for_range, ":ek", ek_head, ek_horse),
          (agent_get_item_slot, ":item", ":agent", ":ek"), (val_max, ":item", 0), (val_mul, ":sig", 31), (val_add, ":sig", ":item"),
        (try_end),
        (try_begin),
          (neg|agent_slot_eq, ":agent", slot_agent_coop_dress_sig, ":sig"),
          (agent_set_slot, ":agent", slot_agent_coop_dress_sig, ":sig"), (agent_set_slot, ":agent", slot_agent_coop_dress_left, 2),
        (try_end),
        (try_begin),
          (agent_get_slot, ":left", ":agent", slot_agent_coop_dress_left), (gt, ":left", 0),
          (val_sub, ":left", 1), (agent_set_slot, ":agent", slot_agent_coop_dress_left, ":left"),
          (call_script, "script_coop_btl_dress_tell", -1, ":agent"),
        (else_try),
          (eq, ":new", 1),
          (try_for_players, ":player", 1),
            (player_is_active, ":player"), (player_slot_ge, ":player", slot_player_coop_btl_dress, 1),
            (call_script, "script_coop_btl_dress_tell", ":player", ":agent"),
          (try_end),
        (try_end),
      (try_end),
      (eq, ":new", 1),
      (try_for_players, ":player", 1),
        (player_is_active, ":player"), (player_get_slot, ":left", ":player", slot_player_coop_btl_dress), (gt, ":left", 0),
        (val_sub, ":left", 1), (player_set_slot, ":player", slot_player_coop_btl_dress, ":left"),
      (try_end),
    (try_end),
  ]),

  # Client: 146.
  ("coop_client_dress", [
    (multiplayer_cur_message_get_int, ":agent", 16),
    (assign, ":ok", 0),
    (try_begin), (agent_is_active, ":agent"), (agent_is_human, ":agent"), (assign, ":ok", 1), (try_end),
    (try_for_range, ":k", 0, 4),
      (multiplayer_cur_message_get_int, ":item", coop_bits_item),
      (eq, ":ok", 1),
      (store_add, ":slot", slot_agent_coop_told_wear, ":k"), (agent_set_slot, ":agent", ":slot", ":item"),
    (try_end),
    (eq, ":ok", 1),
    (call_script, "script_coop_client_dress_agent", ":agent"),
  ]),

  # INPUT: agent
  ("coop_client_dress_agent", [
    (store_script_param_1, ":agent"),
    (try_for_range, ":k", 0, 4),
      (store_add, ":slot", slot_agent_coop_told_wear, ":k"), (agent_get_slot, ":told", ":agent", ":slot"), (gt, ":told", 0),
      (val_sub, ":told", 1), (store_add, ":ek", ek_head, ":k"),
      (agent_get_item_slot, ":worn", ":agent", ":ek"), (val_max, ":worn", 0),
      (neq, ":worn", ":told"),
      (try_begin),
        (gt, ":told", 0), (is_between, ":told", 1, "itm_items_end"), (agent_equip_item, ":agent", ":told"),
      (else_try),
        (eq, ":told", 0), (agent_unequip_item, ":agent", ":worn"),
      (try_end),
    (try_end),
  ]),

  # Client: a window or a talk may have put him through the same question again.
  ("coop_client_dress_tick", [
    (try_for_agents, ":agent"),
      (agent_is_active, ":agent"), (agent_is_human, ":agent"), (agent_is_alive, ":agent"),
      (agent_slot_ge, ":agent", slot_agent_coop_told_wear + 1, 1),
      (call_script, "script_coop_client_dress_agent", ":agent"),
    (try_end),
  ]),
]

# ---- Orders. Native: F1 held down shows a flag where he looks, the men go there when the key comes up.
_flag = [
  # Client: where does he look? mbTacticalWindow::updateUse: from his eyes, a thousand metres. OUTPUT: reg0 = 1, reg1 = x, reg2 = y in cm
  ("coop_client_flag_ray", [
    (assign, reg0, 0), (assign, ":found", 0), (assign, ":x", 0), (assign, ":y", 0),
    (try_begin),
      (call_script, "script_coop_panel_me"), (ge, "$g_coop_panel_agent", 0),
      (set_fixed_point_multiplier, 100),
      (agent_get_look_position, pos3, "$g_coop_panel_agent"),
      (agent_get_bone_position, pos4, "$g_coop_panel_agent", hb_head, 1), (position_get_z, ":eye", pos4), (position_set_z, pos3, ":eye"),
      (cast_ray, reg1, pos4, pos3, 100000),
      (position_get_x, ":x", pos4), (position_get_y, ":y", pos4), (assign, ":found", 1),
    (try_end),
    (set_fixed_point_multiplier, 1000),
    (assign, reg0, ":found"), (assign, reg1, ":x"), (assign, reg2, ":y"),
  ]),

  # Client, every frame of a battle.
  ("coop_client_flag_frame", [
    (assign, ":down", 0),
    (try_begin),
      (eq, "$g_coop_cur_battle_mode", 0), (eq, "$g_coop_btl_returning", 0),
      # In the two-step menu only a held movement key can place the flag: the first F1, or the second one, which closes the menu.
      (this_or_next|eq, "$g_coop_btl_native_orders", 1), (this_or_next|gt, "$g_coop_f1_down_ms", 0), (eq, "$g_coop_ord_menu", 1),
      (neg|is_presentation_active, "prsnt_coop_loading"), (neg|is_presentation_active, "prsnt_coop_dialog"),
      (neg|is_presentation_active, "prsnt_coop_npc_panel"), (neg|is_presentation_active, "prsnt_coop_battle_panel"),
      (neg|key_is_down, key_left_control), (neg|key_is_down, key_right_control),
      (game_key_is_down, gk_order_1),
      (assign, ":down", 1),
    (try_end),
    (store_application_time, ":now"),
    (try_begin),
      (eq, ":down", 1), (eq, "$g_coop_f1_down_ms", 0),
      (assign, "$g_coop_f1_down_ms", ":now"), (assign, "$g_coop_f1_flag_on", 0),
    (else_try),
      (eq, ":down", 1),
      (store_sub, ":held", ":now", "$g_coop_f1_down_ms"),
      (assign, "$g_coop_f1_flag_on", 0), # he may look into the sky now, then there is no flag
      (gt, ":held", coop_flag_hold_ms),
      (call_script, "script_coop_client_flag_ray"),
      (assign, "$g_coop_f1_flag_on", reg0), (assign, "$g_coop_f1_flag_x", reg1), (assign, "$g_coop_f1_flag_y", reg2),
    (else_try),
      (eq, ":down", 0), (gt, "$g_coop_f1_down_ms", 0),
      (assign, "$g_coop_f1_down_ms", 0),
      (eq, "$g_coop_f1_flag_on", 1),
      (assign, "$g_coop_f1_flag_on", 0),
      (game_key_released, gk_order_1),
      (store_add, ":x", "$g_coop_f1_flag_x", 1000000), (val_clamp, ":x", 0, 2000000),
      (store_add, ":y", "$g_coop_f1_flag_y", 1000000), (val_clamp, ":y", 0, 2000000),
      (multiplayer_message_init, coop_msg_reg), (multiplayer_message_put_int, coop_msg_reg, 0, coop_bits_wse2_pad),
      (multiplayer_message_put_int, coop_msg_reg, coop_tord_hold, coop_bits_tact_ord),
      (assign, ":group", 0), (assign, ":there", 2), (assign, ":mask", "$g_coop_ord_mask"),
      (try_begin), # v66: our own order menu sends them as the map of the order screen does
        (eq, "$g_coop_btl_native_orders", 0),
        (assign, "$g_coop_ord_menu", 0), (assign, ":there", 1), (assign, ":mask", 511), (assign, ":group", "$g_coop_btl_sel_grp"),
        (gt, ":group", 0), (store_sub, ":class", ":group", 1), (store_shl, ":mask", 1, ":class"),
      (try_end),
      (multiplayer_message_put_int, coop_msg_reg, ":group", coop_bits_tact_grp),
      (multiplayer_message_put_int, coop_msg_reg, ":there", 4), # 2 = to the flag, with the classes he speaks to
      (multiplayer_message_put_int, coop_msg_reg, ":x", 24), (multiplayer_message_put_int, coop_msg_reg, ":y", 24),
      (try_begin), (eq, ":there", 2), (multiplayer_message_put_int, coop_msg_reg, ":mask", 10), (try_end),
      (multiplayer_send_composite_message_to_server, coop_ev_btl_c2s_order, coop_msg_reg),
      (call_script, "script_coop_panel_note", mordr_hold, ":mask"),
      (assign, ":bit", 1), # v66: the map of the order screen shows the flag, not the place where he stood
      (try_for_range, ":class", 0, 9),
        (store_div, ":told", ":mask", ":bit"), (val_mod, ":told", 2), (val_mul, ":bit", 2),
        (eq, ":told", 1),
        (store_add, ":slot", coop_panel + 50, ":class"), (troop_set_slot, coop_btl_agent_table, ":slot", "$g_coop_f1_flag_x"),
        (store_add, ":slot", coop_panel + 60, ":class"), (troop_set_slot, coop_btl_agent_table, ":slot", "$g_coop_f1_flag_y"),
      (try_end),
    (try_end),
  ]),

  # Scene server. The order of the engine itself, so that they stand and fight as in Native. INPUT: player, classes, x, y in cm
  ("coop_btl_flag_order", [
    (store_script_param, ":player", 1), (store_script_param, ":mask", 2), (store_script_param, ":x", 3), (store_script_param, ":y", 4),
    (try_begin),
      (multiplayer_is_server), (neg|multiplayer_is_campaign), (eq, "$g_coop_btl_state", 1), (eq, "$g_coop_btl_mode", 0),
      (call_script, "script_cf_coop_order_owner", ":player"),
      (is_between, ":mask", 1, 512),
      (call_script, "script_coop_btl_let_go", ":player", ":mask"),
      (set_fixed_point_multiplier, 100),
      (init_position, pos50), (position_set_x, pos50, ":x"), (position_set_y, pos50, ":y"), (position_set_z_to_ground_level, pos50),
      (assign, ":bit", 1),
      (try_for_range, ":class", 0, 9),
        (store_div, ":told", ":mask", ":bit"), (val_mod, ":told", 2), (val_mul, ":bit", 2),
        (eq, ":told", 1),
        (store_add, ":slot", slot_player_coop_btl_said, ":class"), (player_set_slot, ":player", ":slot", mordr_hold + 1),
        (store_add, ":slot", slot_player_coop_btl_div_ord_begin, ":class"), (player_set_slot, ":player", ":slot", coop_btl_order_charge),
        (set_show_messages, 0),
        (team_give_order, ":player", ":class", mordr_hold), # the engine puts the place of the leader here, so the flag comes after it
        (set_show_messages, 1),
        (team_set_order_position, ":player", ":class", pos50),
      (try_end),
      (assign, reg1, ":player"), (assign, reg2, ":mask"), (assign, reg3, ":x"), (assign, reg4, ":y"),
      (str_store_string, s60, "@[COOP] EMIR: oyuncu={reg1} bayraga git siniflar={reg2} x={reg3} y={reg4}"),
      (call_script, "script_coop_server_log"),
    (try_end),
  ]),
]

# ---- mbGame::startEncounter hangs a party on whoever fights the man it wanted to attack. In Native the map stands still while the
# player fights, here it goes on: everybody who passed by was inside the party of the player.
_guests = [
  # Campaign server, every tick. Nobody rides inside a player or inside anybody who is in a battle with him.
  ("coop_guests_out", [
    _END,
    (try_for_range, ":pp", "p_coop_player_00", ":pl_end"),
      (party_is_active, ":pp"),
      (party_get_num_attached_parties, ":n", ":pp"), (gt, ":n", 0),
      (call_script, "script_coop_guests_of", ":pp"),
    (try_end),
    (try_for_range, ":slot", 0, coop_battle_max_slots),
      (store_add, ":meta", "p_coop_player_00", ":slot"),
      (party_slot_eq, ":meta", slot_battle_meta_active, 1), (party_slot_eq, ":meta", slot_battle_meta_mode, 0),
      (party_get_slot, ":count", ":meta", slot_battle_meta_num_p), (val_clamp, ":count", 0, coop_battle_max_parties + 1),
      (store_add, ":lock", ":slot", 1),
      (try_for_range, ":i", 0, ":count"),
        (store_add, ":field", slot_battle_meta_parties_begin, ":i"), (party_get_slot, ":party", ":meta", ":field"),
        (gt, ":party", 0), (neg|is_between, ":party", "p_coop_player_00", ":pl_end"), (neg|is_between, ":party", centers_begin, centers_end),
        (party_is_active, ":party"), (party_slot_eq, ":party", slot_party_coop_battle, ":lock"),
        (party_get_num_attached_parties, ":n", ":party"), (gt, ":n", 0),
        (call_script, "script_coop_guests_of", ":party"),
      (try_end),
    (try_end),
  ]),

  # INPUT: party
  ("coop_guests_of", [
    (store_script_param_1, ":host"),
    _END,
    (party_get_num_attached_parties, ":n", ":host"),
    (try_for_range_backwards, ":rank", 0, ":n"),
      (party_get_attached_party_with_rank, ":guest", ":host", ":rank"),
      (gt, ":guest", 0), (party_is_active, ":guest"),
      (neg|is_between, ":guest", "p_coop_player_00", ":pl_end"), (neg|is_between, ":guest", centers_begin, centers_end),
      (party_detach, ":guest"),
      (party_get_slot, ":lock", ":host", slot_party_coop_battle), (assign, ":rides", 0), (assign, ":bid", 0),
      (try_begin), # a lord goes in as a helper: with his own men, as anybody who sees the battle from afar
        (ge, ":lock", 1),
        (store_add, ":meta", "p_coop_player_00", ":lock"), (val_sub, ":meta", 1),
        (party_slot_eq, ":meta", slot_battle_meta_mode, 0), (party_slot_eq, ":meta", slot_battle_meta_peer_kind, 0),
        (party_get_slot, ":bid", ":meta", slot_battle_meta_id), (gt, ":bid", 0),
        (party_slot_eq, ":guest", slot_party_type, spt_kingdom_hero_party),
        (party_slot_eq, ":guest", slot_party_coop_battle, 0), (party_slot_eq, ":guest", slot_party_coop_interact_with, 0),
        (neg|party_slot_eq, ":guest", slot_party_coop_aside_bid, ":bid"), # once for each battle
        (call_script, "script_coop_battle_side_for", ":guest", ":host"), (ge, reg0, 0),
        (party_set_slot, ":guest", slot_party_coop_aside_bid, ":bid"),
        (party_set_slot, ":guest", slot_party_coop_help, ":lock"), (party_set_slot, ":guest", slot_party_coop_help_bid, ":bid"),
        (store_application_time, ":eta"), (party_set_slot, ":guest", slot_party_coop_help_eta, ":eta"),
        (party_set_ai_behavior, ":guest", ai_bhvr_hold),
        (assign, ":rides", 1),
      (else_try),
        (call_script, "script_coop_aside", ":guest", ":host"),
      (try_end),
      (assign, reg1, ":guest"), (assign, reg2, ":host"), (assign, reg3, ":rides"), (assign, reg4, ":bid"),
      (str_store_string, s60, "@[COOP] MISAFIR_CIKTI: birlik=#{reg1} motor onu #{reg2} partisine baglamisti, takviye={reg3} id=#{reg4}"),
      (call_script, "script_coop_server_log"),
    (try_end),
  ]),

  # He waits beside the battle: with initiative he would run into it again at once. INPUT: party, whose battle
  ("coop_aside", [
    (store_script_param, ":party", 1), (store_script_param, ":host", 2),
    (try_begin),
      (gt, ":party", 0), (party_is_active, ":party"), (party_slot_eq, ":party", slot_party_coop_battle, 0),
      (store_add, ":mark", ":host", 1), (party_set_slot, ":party", slot_party_coop_aside, ":mark"),
      (party_set_ai_behavior, ":party", ai_bhvr_hold), (party_set_ai_initiative, ":party", 0),
      (assign, "$g_coop_aside_n", 1),
    (try_end),
  ]),

  # Campaign server, once a second.
  ("coop_aside_tick", [
    (try_begin),
      (gt, "$g_coop_aside_n", 0),
      (assign, ":left", 0),
      (try_for_parties, ":party"),
        (party_slot_ge, ":party", slot_party_coop_aside, 1),
        (party_get_slot, ":host", ":party", slot_party_coop_aside), (val_sub, ":host", 1), (assign, ":busy", 0),
        (try_begin),
          (party_is_active, ":host"),
          (try_begin),
            (this_or_next|party_slot_ge, ":host", slot_party_coop_battle, 1), (party_slot_ge, ":host", slot_party_coop_interact_with, 1),
            (assign, ":busy", 1),
          (else_try),
            (party_get_battle_opponent, ":foe", ":host"), (ge, ":foe", 0), (assign, ":busy", 1),
          (try_end),
        (try_end),
        (try_begin),
          (eq, ":busy", 1), (party_is_active, ":party"), (party_slot_eq, ":party", slot_party_coop_battle, 0),
          (val_add, ":left", 1),
        (else_try),
          (party_set_slot, ":party", slot_party_coop_aside, 0),
          (party_is_active, ":party"),
          (try_begin), (party_slot_eq, ":party", slot_party_coop_ignore_mask, 0), (party_set_ai_initiative, ":party", 100), (try_end),
          (call_script, "script_coop_party_wake", ":party"),
        (try_end),
      (try_end),
      (assign, "$g_coop_aside_n", ":left"),
    (try_end),
  ]),
]

# ---- The engine tells a client where a party is and where it goes, the way between the two the client walks by itself, with the speed
# that mbParty::calculateSpeed finds there. It asks for the goods and horses in the bags of all heroes, their riding, athletics and
# path-finding, and the morale. Of the other players a client knew none of these: they walked too fast or too slow and were put
# back at every message.
_HEROES = 16
_GOODS = ("itm_iron", "itm_salt", "itm_furs", "itm_grain", "itm_apples", "itm_smoked_fish", "itm_sausages", "itm_honey") # 60, 50, 40, 30, 20, 15, 10, 5

_travel = [
  # What the engine asks for. INPUT: player party. OUTPUT: reg0 = sum of it all, reg1 = morale, reg2 = goods in kg, reg3 = horses, reg4 = heroes (rows)
  ("coop_travel_read", [
    (store_script_param_1, ":pp"),
    (assign, ":sig", 0), (assign, ":kg", 0), (assign, ":horses", 0), (assign, ":heroes", 0),
    (set_fixed_point_multiplier, 100),
    (party_get_morale, ":morale", ":pp"), (val_clamp, ":morale", 0, 101),
    (party_get_num_companion_stacks, ":n", ":pp"),
    (try_for_range, ":i", 0, ":n"),
      (lt, ":heroes", _HEROES),
      (party_stack_get_troop_id, ":troop", ":pp", ":i"), (troop_is_hero, ":troop"),
      (store_mul, ":row", ":heroes", 2), (val_add, ":row", coop_travel_rows),
      (troop_set_slot, "trp_temp_array_b", ":row", ":troop"),
      (store_skill_level, ":skills", "skl_riding", ":troop"), (val_mul, ":skills", 16),
      (store_skill_level, ":skill", "skl_athletics", ":troop"), (val_add, ":skills", ":skill"), (val_mul, ":skills", 16),
      (store_skill_level, ":skill", "skl_pathfinding", ":troop"), (val_add, ":skills", ":skill"), (val_mul, ":skills", 2),
      (troop_get_inventory_slot, ":horse", ":troop", ek_horse),
      (try_begin), (ge, ":horse", 0), (val_add, ":skills", 1), (try_end),
      (val_add, ":row", 1), (troop_set_slot, "trp_temp_array_b", ":row", ":skills"),
      (val_add, ":heroes", 1),
      (store_mul, ":part", ":troop", 7), (val_add, ":part", ":skills"), (val_mul, ":sig", 3), (val_add, ":sig", ":part"), (val_mod, ":sig", 1000003),
      (troop_get_inventory_capacity, ":cap", ":troop"),
      (try_for_range, ":slot", 0, ":cap"),
        (troop_get_inventory_slot, ":item", ":troop", ":slot"), (ge, ":item", 0),
        (item_get_type, ":type", ":item"),
        (try_begin), (eq, ":type", itp_type_horse), (val_add, ":horses", 1),
        (else_try), (eq, ":type", itp_type_goods), (item_get_weight, ":weight", ":item"), (val_add, ":kg", ":weight"), (try_end),
      (try_end),
    (try_end),
    (val_add, ":kg", 50), (val_div, ":kg", 100), (val_clamp, ":kg", 0, 16384), (val_clamp, ":horses", 0, 256),
    (store_mul, ":part", ":kg", 11), (val_add, ":sig", ":part"), (store_mul, ":part", ":horses", 104729), (val_add, ":sig", ":part"),
    (store_div, ":part", ":morale", 5), (val_mul, ":part", 7919), (val_add, ":sig", ":part"), (val_add, ":sig", 1), # his morale goes up and down all the time
    (assign, reg0, ":sig"), (assign, reg1, ":morale"), (assign, reg2, ":kg"), (assign, reg3, ":horses"), (assign, reg4, ":heroes"),
  ]),

  # Campaign server: the next player party.
  ("coop_travel_tick", [
    (store_application_time, ":now"), (store_sub, ":since", ":now", "$g_coop_travel_ms"),
    (try_begin),
      (neg|is_between, ":since", 0, coop_travel_step_ms),
      (assign, "$g_coop_travel_ms", ":now"),
      (val_add, "$g_coop_travel_i", 1), (val_mod, "$g_coop_travel_i", coop_max_players),
      (call_script, "script_coop_ride_tell"), # v59
      (store_add, ":pp", "p_coop_player_00", "$g_coop_travel_i"),
      (try_begin),
        (party_is_active, ":pp"), (party_slot_ge, ":pp", slot_party_coop_player, 1),
        (call_script, "script_coop_travel_read", ":pp"),
        (assign, ":sig", reg0), (assign, ":morale", reg1), (assign, ":kg", reg2), (assign, ":horses", reg3), (assign, ":heroes", reg4),
        (assign, ":told", 1),
        (try_begin), (neg|party_slot_eq, ":pp", slot_party_coop_travel_sig, ":sig"), (party_set_slot, ":pp", slot_party_coop_travel_sig, ":sig"), (assign, ":told", 0), (try_end),
        (try_for_players, ":player", 1),
          (player_is_active, ":player"), (player_slot_ge, ":player", slot_player_coop_state, coop_state_hello_ok),
          (player_get_party_id, ":own", ":player"), (neq, ":own", ":pp"), # his own he knows
          (this_or_next|eq, ":told", 0), (player_slot_ge, ":player", slot_player_coop_travel_left, 1),
          (multiplayer_message_init, coop_msg_reg), (multiplayer_message_put_int, coop_msg_reg, 0, coop_bits_wse2_pad),
          (multiplayer_message_put_int, coop_msg_reg, "$g_coop_travel_i", 5), (multiplayer_message_put_int, coop_msg_reg, ":morale", 7),
          (multiplayer_message_put_int, coop_msg_reg, ":kg", 14), (multiplayer_message_put_int, coop_msg_reg, ":horses", 8),
          (multiplayer_message_put_int, coop_msg_reg, ":heroes", 5),
          (try_for_range, ":i", 0, ":heroes"),
            (store_mul, ":row", ":i", 2), (val_add, ":row", coop_travel_rows),
            (troop_get_slot, ":troop", "trp_temp_array_b", ":row"), (val_add, ":row", 1), (troop_get_slot, ":skills", "trp_temp_array_b", ":row"),
            (multiplayer_message_put_int, coop_msg_reg, ":troop", coop_bits_troop), (multiplayer_message_put_int, coop_msg_reg, ":skills", 13),
          (try_end),
          (multiplayer_send_composite_message_to_player, ":player", coop_ev_s2c_travel, coop_msg_reg),
        (try_end),
      (try_end),
      (try_for_players, ":player", 1),
        (player_is_active, ":player"), (player_get_slot, ":left", ":player", slot_player_coop_travel_left), (gt, ":left", 0),
        (player_slot_ge, ":player", slot_player_coop_state, coop_state_hello_ok),
        (val_sub, ":left", 1), (player_set_slot, ":player", slot_player_coop_travel_left, ":left"),
      (try_end),
    (try_end),
  ]),

  # Client: 147.
  ("coop_client_travel", [
    (multiplayer_cur_message_get_int, ":index", 5), (multiplayer_cur_message_get_int, ":morale", 7),
    (multiplayer_cur_message_get_int, ":kg", 14), (multiplayer_cur_message_get_int, ":horses", 8), (multiplayer_cur_message_get_int, ":heroes", 5),
    (val_clamp, ":index", 0, coop_max_players),
    (store_add, ":pp", "p_coop_player_00", ":index"), (store_add, ":leader", "trp_coop_player_00", ":index"),
    (assign, ":ok", 0),
    (try_begin), (neg|multiplayer_is_server), (neq, ":pp", "$g_coop_my_party"), (party_is_active, ":pp"), (assign, ":ok", 1), (try_end),
    (try_for_range, ":unused", 0, ":heroes"),
      (multiplayer_cur_message_get_int, ":troop", coop_bits_troop), (multiplayer_cur_message_get_int, ":skills", 13),
      (eq, ":ok", 1), (gt, ":troop", 0), (le, ":troop", "trp_coop_player_15"), (troop_is_hero, ":troop"),
      (call_script, "script_coop_travel_hero", ":troop", ":skills", ":leader"),
      (val_sub, ":horses", reg0), # the horse a hero sits on counts by itself
    (try_end),
    (try_begin),
      (eq, ":ok", 1),
      (call_script, "script_coop_travel_load", ":pp", ":leader", ":morale", ":kg", ":horses"),
    (try_end),
  ]),

  # INPUT: hero, riding * 512 + athletics * 32 + path-finding * 2 + has a horse, leader of his party. OUTPUT: reg0 = has a horse
  ("coop_travel_hero", [
    (store_script_param, ":troop", 1), (store_script_param, ":skills", 2), (store_script_param, ":leader", 3),
    (store_mod, ":rides", ":skills", 2), (val_div, ":skills", 2),
    (store_mod, ":path", ":skills", 16), (val_div, ":skills", 16), (store_mod, ":foot", ":skills", 16), (val_div, ":skills", 16),
    (call_script, "script_coop_hero_skill", ":troop", "skl_pathfinding", ":path"),
    (call_script, "script_coop_hero_skill", ":troop", "skl_athletics", ":foot"),
    (call_script, "script_coop_hero_skill", ":troop", "skl_riding", ":skills"),
    (troop_get_inventory_slot, ":horse", ":troop", ek_horse),
    (try_begin), (eq, ":rides", 1), (lt, ":horse", 0), (troop_set_inventory_slot, ":troop", ek_horse, "itm_saddle_horse"),
    (else_try), (eq, ":rides", 0), (ge, ":horse", 0), (troop_set_inventory_slot, ":troop", ek_horse, -1), (try_end),
    (try_begin), # what his companions carry is in the bags of the leader now
      (neq, ":troop", ":leader"),
      (troop_get_inventory_capacity, ":cap", ":troop"),
      (try_for_range, ":slot", 10, ":cap"), (troop_set_inventory_slot, ":troop", ":slot", -1), (try_end),
    (try_end),
    (assign, reg0, ":rides"),
  ]),

  # The copy of the other leader gets bags that weigh the same. INPUT: party, leader, morale, kg, spare horses
  ("coop_travel_load", [
    (store_script_param, ":pp", 1), (store_script_param, ":leader", 2), (store_script_param, ":morale", 3),
    (store_script_param, ":kg", 4), (store_script_param, ":horses", 5),
    (call_script, "script_coop_hero_skill", ":leader", "skl_inventory_management", 10),
    (set_fixed_point_multiplier, 100),
    (store_mul, ":left", ":kg", 100),
    (troop_get_inventory_capacity, ":cap", ":leader"),
    (try_for_range, ":slot", 10, ":cap"),
      (assign, ":item", -1),
      (try_begin), (gt, ":horses", 0), (val_sub, ":horses", 1), (assign, ":item", "itm_sumpter_horse"), (try_end),
  ] + [row for item in _GOODS for row in (
      (try_begin), (eq, ":item", -1), (item_get_weight, ":weight", item), (gt, ":weight", 0), (ge, ":left", ":weight"),
      (assign, ":item", item), (val_sub, ":left", ":weight"), (try_end))] + [
      (troop_set_inventory_slot, ":leader", ":slot", ":item"),
    (try_end),
    (party_set_morale, ":pp", ":morale"),
    # The engine reckons the speed again when somebody joins or leaves.
    (party_add_members, ":pp", "trp_farmer", 1), (party_remove_members, ":pp", "trp_farmer", 1),
  ]),
]

# ---- He need not walk through the scene for a word with them.
def _start():
  import module_coop_dialogs
  return module_coop_dialogs._analyze()["states"]["start"]


_talk = [
  # Campaign server, from the menu. INPUT: player, party, center
  ("coop_elder_open", [
    (store_script_param, ":player", 1), (store_script_param, ":party", 2), (store_script_param, ":center", 3),
    (assign, ":open", 0),
    (try_begin),
      (is_between, ":center", centers_begin, centers_end),
      (party_get_slot, ":elder", ":center", slot_town_elder), (gt, ":elder", 0),
      (this_or_next|party_slot_eq, ":center", slot_party_type, spt_town), (party_slot_eq, ":center", slot_party_type, spt_village),
      (store_add, ":mark", ":center", 1), (party_set_slot, ":party", slot_party_coop_talk_back, ":mark"),
      (call_script, "script_coop_talk_open", ":player", ":elder", tc_town_talk, _start(), ":center"),
      (assign, ":open", reg0),
    (try_end),
    (assign, reg0, ":open"),
  ]),
]

coop_v57_scripts = _wear + _flag + _guests + _travel + _talk

coop_v57_strings = [
  ("coop_v57_guild", "Speak with the guild master."),
  ("coop_v57_elder", "Speak with the village elder."),
]
