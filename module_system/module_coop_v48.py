# -*- coding: utf-8 -*-
# v48: the bar beside the speaker, the inside and the warehouse of an enterprise, the assassin in the tavern, giving up a siege.
from header_common import *
from header_operations import *
from header_parties import *
from header_items import *
from header_presentations import *
from header_sounds import sf_looping
from module_constants import *
from module_coop_constants import *

_FIRST = ek_food + 1 # places 0..9 are what he wears
_owner = lambda out, troop: (store_sub, out, troop, "trp_coop_player_00")


def _own_menu(name):
  from module_coop_v41 import coop_v41_server_menus
  return 1000 + [m[0] for m in coop_v41_server_menus].index(name)


def _bar(x, y, wide, high, color, alpha):
  """A filled rectangle. White plane: 50 = one point of the window."""
  return [
    (create_mesh_overlay, ":bar", "mesh_white_plane"), (overlay_set_color, ":bar", color), (overlay_set_alpha, ":bar", alpha),
    (store_mul, ":size", wide, 50), (position_set_x, pos1, ":size"), (position_set_y, pos1, high * 50), (overlay_set_size, ":bar", pos1),
    (position_set_x, pos1, x), (position_set_y, pos1, y), (overlay_set_position, ":bar", pos1),
  ]


def _word(text, x, y, size, color):
  return [
    (create_text_overlay, ":word", text, tf_left_align), (overlay_set_color, ":word", color),
    (position_set_x, pos1, size), (position_set_y, pos1, size), (overlay_set_size, ":word", pos1),
    (position_set_x, pos1, x), (position_set_y, pos1, y), (overlay_set_position, ":word", pos1),
  ]


_talk = [
  # Native setup_talk_info and setup_talk_info_companions, inside a talk of the server. INPUT: 1 = companion (morale)
  ("coop_talk_bar", [
    (store_script_param_1, ":friend"),
    (try_begin),
      (gt, "$g_coop_dlg_pt", 0),
      (try_begin),
        (eq, ":friend", 1),
        (call_script, "script_coop_dx_npc_morale", "$g_talk_troop"), (assign, ":value", reg0),
        (val_clamp, ":value", 0, 101), (val_add, ":value", coop_talk_bar_morale),
      (else_try),
        (assign, ":value", "$g_talk_troop_relation"),
        (val_clamp, ":value", -100, 101), (val_add, ":value", coop_talk_bar_zero),
      (try_end),
      (troop_set_slot, "$g_coop_dlg_pt", slot_troop_coop_dlg_bar, ":value"),
    (try_end),
  ]),

  # Client, while the talk window is drawn: number, bar and word under the portrait, as the engine shows them in Native.
  ("coop_client_talk_bar", [
    (try_begin),
      (is_between, "$g_coop_dlg_bar", 1, coop_talk_bar_morale + 101),
      (set_fixed_point_multiplier, 1000),
      (assign, ":x", 65), (assign, ":wide", 280),
      ] + _bar(":x", 330, ":wide", 10, 0x3A2A1A, 0xB0) + [
      (try_begin),
        (ge, "$g_coop_dlg_bar", coop_talk_bar_morale),
        (store_sub, reg1, "$g_coop_dlg_bar", coop_talk_bar_morale), (str_store_string, s3, "str_morale_reg1"), (str_clear, s4),
        (store_mul, ":wide", reg1, 280), (val_div, ":wide", 100), (assign, ":color", 0x4F7A2A),
        (try_begin), (lt, reg1, 40), (assign, ":color", 0x9A2A1A), (try_end),
      (else_try),
        (store_sub, reg1, "$g_coop_dlg_bar", coop_talk_bar_zero), (str_store_string, s3, "str_relation_reg1"),
        (store_add, ":word", reg1, 105), (val_div, ":word", 10), (val_clamp, ":word", 0, 20), # Native describe_relation_to_s63
        (val_add, ":word", "str_relation_mnus_100"), (str_store_string, s4, ":word"),
        (store_mul, ":wide", reg1, 140), (val_div, ":wide", 100), (assign, ":color", 0x4F7A2A), (assign, ":x", 205),
        (lt, reg1, 0), (val_mul, ":wide", -1), (assign, ":color", 0x9A2A1A), (store_sub, ":x", 205, ":wide"),
      (try_end),
      (try_begin), (gt, ":wide", 0), ] + _bar(":x", 330, ":wide", 10, ":color", 0xFF) + [(try_end),
      (try_begin), (lt, "$g_coop_dlg_bar", coop_talk_bar_morale), (assign, ":wide", 2), (assign, ":x", 204), ] + _bar(":x", 327, ":wide", 16, 0x1A0F06, 0xFF) + [(try_end),
      ] + _word(s3, 60, 342, 850, 0x22160A) + _word(s4, 60, 300, 850, 0x22160A) + [
    (try_end),
  ]),

  # Native finish_mission in a talk: he leaves the place when it is over. On the map there is nothing to leave.
  ("coop_talk_over", [
    (try_begin),
      (gt, "$g_coop_dlg_pt", 0), (troop_slot_ge, "$g_coop_dlg_pt", slot_troop_coop_dlg_battle_id, 1),
      (assign, "$g_coop_talk_window", coop_talk_win_leave),
    (try_end),
  ]),

  # Scene server: back to the map without Tab. INPUT: player
  ("coop_btl_send_home", [
    (store_script_param_1, ":player"),
    (try_begin),
      (eq, "$g_coop_btl_mode", 1), (player_is_active, ":player"),
      (player_set_slot, ":player", slot_player_coop_btl_bye, 0),
      (multiplayer_message_init, coop_msg_reg), (multiplayer_message_put_int, coop_msg_reg, 0, coop_bits_wse2_pad),
      (multiplayer_message_put_int, coop_msg_reg, coop_return_left, coop_bits_side), (multiplayer_message_put_int, coop_msg_reg, 0, coop_bits_troop),
      (multiplayer_message_put_int, coop_msg_reg, 0, coop_bits_center_gold), (multiplayer_message_put_int, coop_msg_reg, 0, coop_bits_center_gold),
      (multiplayer_send_composite_message_to_player, ":player", coop_ev_btl_s2c_return, coop_msg_reg),
      (call_script, "script_coop_btl_visitor_gone", ":player"),
      (call_script, "script_coop_btl_check_end"),
    (try_end),
  ]),
]

# Native keeps the goods of an enterprise with the master craftsman of the town. Here up to sixteen players share that man, so his
# baggage belongs to one of them at a time (slot_troop_coop_works_holder); what the others have waits in his slots.
_works = [
  # INPUT: town, 0..15 (whose enterprise). Afterwards the baggage of the craftsman is his warehouse. OUTPUT: reg0 = craftsman
  ("coop_works_load", [
    (store_script_param, ":town", 1), (store_script_param, ":owner", 2),
    (assign, ":master", -1),
    (try_begin),
      (is_between, ":town", towns_begin, towns_end), (is_between, ":owner", 0, coop_max_players),
      (store_sub, ":master", ":town", towns_begin), (val_add, ":master", "trp_town_1_master_craftsman"),
      (troop_get_slot, ":holder", ":master", slot_troop_coop_works_holder), (store_add, ":want", ":owner", 1),
      (neq, ":holder", ":want"),
      (troop_get_inventory_capacity, ":cap", ":master"), (val_min, ":cap", coop_inv_max_slots),
      (store_mul, ":new", ":owner", coop_works_step), (val_add, ":new", slot_troop_coop_works_begin),
      (store_sub, ":old", ":holder", 1), (val_mul, ":old", coop_works_step), (val_add, ":old", slot_troop_coop_works_begin),
      (try_for_range, ":i", _FIRST, ":cap"),
        (try_begin),
          (gt, ":holder", 0),
          (assign, ":value", 0),
          (try_begin),
            (troop_get_inventory_slot, ":item", ":master", ":i"), (gt, ":item", 0),
            (troop_get_inventory_slot_modifier, ":mod", ":master", ":i"), (troop_inventory_slot_get_item_amount, ":amount", ":master", ":i"),
            (val_clamp, ":mod", 0, 256), (val_clamp, ":amount", 0, 256),
            (store_mul, ":value", ":item", 65536), (val_mul, ":mod", 256), (val_add, ":value", ":mod"), (val_add, ":value", ":amount"),
          (try_end),
          (store_add, ":slot", ":old", ":i"), (neg|troop_slot_eq, ":master", ":slot", ":value"),
          (troop_set_slot, ":master", ":slot", ":value"),
        (try_end),
        (store_add, ":slot", ":new", ":i"), (troop_get_slot, ":value", ":master", ":slot"),
        (troop_set_inventory_slot, ":master", ":i", -1),
        (gt, ":value", 0),
        (store_div, ":item", ":value", 65536), (store_mod, ":amount", ":value", 256), (store_div, ":mod", ":value", 256), (val_mod, ":mod", 256),
        (is_between, ":item", all_items_begin, all_items_end),
        (troop_set_inventory_slot, ":master", ":i", ":item"), (troop_set_inventory_slot_modifier, ":master", ":i", ":mod"),
        (troop_inventory_slot_get_item_max_amount, ":max", ":master", ":i"), (gt, ":max", 0),
        (val_min, ":amount", ":max"), (troop_inventory_slot_set_item_amount, ":master", ":i", ":amount"),
      (try_end),
      (troop_set_slot, ":master", slot_troop_coop_works_holder, ":want"),
    (try_end),
    (assign, reg0, ":master"),
  ]),

  # A talk with a master craftsman goes on: his baggage is that of the one who speaks. INPUT: player troop
  ("coop_works_talk", [
    (store_script_param_1, ":actor"),
    (try_begin),
      (is_between, "$g_coop_dlg_troop", "trp_town_1_master_craftsman", "trp_zendar_chest"),
      (store_sub, ":town", "$g_coop_dlg_troop", "trp_town_1_master_craftsman"), (val_add, ":town", towns_begin),
      _owner(":owner", ":actor"),
      (call_script, "script_coop_works_load", ":town", ":owner"),
    (try_end),
  ]),

  # "Let's check the inventories." The window needs the map of the client: he goes there and finds the warehouse open.
  ("coop_works_asked", [
    (assign, "$g_coop_talk_window", coop_talk_win_works),
    (try_begin),
      (troop_slot_ge, "$g_coop_dlg_pt", slot_troop_coop_dlg_battle_id, 1),
      (call_script, "script_coop_mnu_pend", "$g_coop_dlg_pp", _own_menu("coop_works"), "$current_town"),
    (try_end),
  ]),

  # The menu of the warehouse opens: his client needs to know what lies there. INPUT: party, town
  ("coop_works_show", [
    (store_script_param, ":party", 1), (store_script_param, ":town", 2),
    (store_sub, ":owner", ":party", "p_coop_player_00"),
    (party_get_slot, ":player", ":party", slot_party_coop_player), (val_sub, ":player", 1),
    (try_begin),
      (call_script, "script_cf_coop_works_mine", ":town", ":party"),
      (call_script, "script_coop_works_load", ":town", ":owner"), (assign, ":master", reg0),
      (gt, ":master", 0), (ge, ":player", 0), (player_is_active, ":player"),
      (call_script, "script_coop_server_send_inventory", ":player", ":master"),
    (try_end),
  ]),

  # Does he own an enterprise here? INPUT: town, party. OUTPUT: reg0 = goods
  ("cf_coop_works_mine", [
    (store_script_param, ":town", 1), (store_script_param, ":party", 2),
    (is_between, ":town", towns_begin, towns_end),
    (store_sub, ":slot", ":party", "p_coop_player_00"), (is_between, ":slot", 0, coop_max_players), (val_add, ":slot", slot_center_coop_ent_begin),
    (party_get_slot, ":goods", ":town", ":slot"), (gt, ":goods", 1),
    (assign, reg0, ":goods"),
  ]),

  # Shops of the campaign server. The warehouse is that of the one who asks. INPUT: party, center, shop
  ("cf_coop_works_shop", [
    (store_script_param, ":party", 1), (store_script_param, ":center", 2), (store_script_param, ":shop", 3),
    (assign, ":ok", 1),
    (try_begin),
      (eq, ":shop", coop_market_works), (assign, ":ok", 0),
      (call_script, "script_cf_coop_works_mine", ":center", ":party"),
      (store_sub, ":owner", ":party", "p_coop_player_00"), (call_script, "script_coop_works_load", ":center", ":owner"),
      (assign, ":ok", 1),
    (try_end),
    (eq, ":ok", 1),
  ]),

  # Native budget_report, the enterprise of one week. INPUT: town, 0..15, 1 = it is pay day, 0 = only a look. OUTPUT: reg0 = net
  ("coop_works_week", [
    (store_script_param, ":town", 1), (store_script_param, ":owner", 2), (store_script_param, ":real", 3),
    (store_add, ":slot", slot_center_coop_ent_begin, ":owner"), (party_get_slot, ":goods", ":town", ":slot"),
    (call_script, "script_coop_works_load", ":town", ":owner"), (assign, ":master", reg0),
    (call_script, "script_process_player_enterprise", ":goods", ":town"),
    (assign, ":net", reg0), (assign, ":one", reg4), (assign, ":one_in", reg5), (assign, ":one_second", reg10),
    (item_get_slot, ":sold", ":goods", slot_item_output_per_run), (assign, ":kept", 0),
    (item_get_slot, ":raw", ":goods", slot_item_primary_raw_material), (item_get_slot, ":second", ":goods", slot_item_secondary_raw_material),
    (item_get_slot, ":need", ":goods", slot_item_input_number), (assign, ":need_second", 0),
    (try_begin), (gt, ":second", 0), (assign, ":need_second", ":need"), (try_end),
    (assign, ":empty", 0), (assign, ":had", 0), (assign, ":had_second", 0),
    (troop_get_inventory_capacity, ":cap", ":master"), (val_min, ":cap", coop_inv_max_slots),
    (try_for_range, ":i", _FIRST, ":cap"),
      (troop_get_inventory_slot, ":item", ":master", ":i"),
      (try_begin), (lt, ":item", 1), (val_add, ":empty", 1),
      (else_try), (eq, ":item", ":raw"), (lt, ":had", ":need"), (val_add, ":had", 1),
      (else_try), (gt, ":second", 0), (eq, ":item", ":second"), (lt, ":had_second", ":need_second"), (val_add, ":had_second", 1), (try_end),
    (try_end),
    (try_begin), # goods stay in the warehouse
      (store_add, ":slot", slot_troop_coop_works_order, ":owner"), (troop_slot_eq, ":master", ":slot", 1),
      (assign, ":kept", ":sold"), (val_min, ":kept", ":empty"), (gt, ":kept", 0),
      (store_mul, ":less", ":one", ":kept"), (val_sub, ":net", ":less"), (val_sub, ":sold", ":kept"),
    (try_end),
    (try_begin), (gt, ":had", 0), (store_mul, ":more", ":one_in", ":had"), (val_add, ":net", ":more"), (try_end),
    (try_begin), (gt, ":had_second", 0), (val_add, ":net", ":one_second"), (try_end),
    (try_begin),
      (eq, ":real", 1),
      (try_begin), (gt, ":kept", 0), (troop_add_items, ":master", ":goods", ":kept"), (try_end),
      (try_begin), (gt, ":had", 0), (troop_remove_items, ":master", ":raw", ":had"), (try_end),
      (try_begin), (gt, ":had_second", 0), (troop_remove_items, ":master", ":second", ":had_second"), (try_end),
      (store_mul, ":push", ":sold", 15), (store_mul, ":pull", ":push", -1),
      (call_script, "script_coop_works_price", ":town", ":goods", ":pull"),
      (call_script, "script_coop_works_price", ":town", ":raw", ":push"),
      (gt, ":need_second", ":had_second"),
      (call_script, "script_coop_works_price", ":town", ":second", 15),
    (try_end),
    (assign, reg0, ":net"),
  ]),
  ("coop_works_price", [
    (store_script_param, ":town", 1), (store_script_param, ":item", 2), (store_script_param, ":by", 3),
    (try_begin),
      (is_between, ":item", trade_goods_begin, trade_goods_end),
      (store_sub, ":slot", ":item", trade_goods_begin), (val_add, ":slot", slot_town_trade_good_prices_begin),
      (party_get_slot, ":index", ":town", ":slot"), (val_add, ":index", ":by"),
      (val_clamp, ":index", minimum_price_factor, maximum_price_factor + 1), # sixteen enterprises can work in one town
      (party_set_slot, ":town", ":slot", ":index"),
    (try_end),
  ]),

  # Native town_enterprise. INPUT: town, party. OUTPUT: reg0 = scene or 0
  ("coop_works_scene", [
    (store_script_param, ":town", 1), (store_script_param, ":party", 2),
    (assign, ":scene", 0),
    (try_begin),
      (call_script, "script_cf_coop_works_mine", ":town", ":party"), (assign, ":goods", reg0),
      (assign, ":scene", "scn_enterprise_mill"),
      (try_begin), (eq, ":goods", "itm_ale"), (assign, ":scene", "scn_enterprise_brewery"),
      (else_try), (eq, ":goods", "itm_oil"), (assign, ":scene", "scn_enterprise_oil_press"),
      (else_try), (eq, ":goods", "itm_wine"), (assign, ":scene", "scn_enterprise_winery"),
      (else_try), (eq, ":goods", "itm_leatherwork"), (assign, ":scene", "scn_enterprise_tannery"),
      (else_try), (eq, ":goods", "itm_wool_cloth"), (assign, ":scene", "scn_enterprise_wool_weavery"),
      (else_try), (eq, ":goods", "itm_linen"), (assign, ":scene", "scn_enterprise_linen_weavery"),
      (else_try), (eq, ":goods", "itm_velvet"), (assign, ":scene", "scn_enterprise_dyeworks"),
      (else_try), (eq, ":goods", "itm_tools"), (assign, ":scene", "scn_enterprise_smithy"), (try_end),
    (try_end),
    (assign, reg0, ":scene"),
  ]),
]

_danger = [
  # Native town_tavern: a lord of bad character who hates him and stays in this town has sent somebody. Each player has his own week.
  # INPUT: player, party, center, kind of place. OUTPUT: reg0 = 1, he fights instead of entering
  ("coop_tavern_trap", [
    (store_script_param, ":player", 1), (store_script_param, ":party", 2), (store_script_param, ":center", 3), (store_script_param, ":kind", 4),
    (assign, ":trap", 0),
    (try_begin),
      (eq, "$g_coop_native_menus", 1), (eq, ":kind", coop_scene_tavern), (is_between, ":center", towns_begin, towns_end),
      (player_get_troop_id, ":actor", ":player"), (neg|troop_is_wounded, ":actor"),
      (store_current_hours, ":now"), (party_get_slot, ":last", ":party", slot_party_coop_assassin_hour),
      (store_sub, ":since", ":now", ":last"), (gt, ":since", 168),
      (assign, ":enemy", 0),
      (try_for_range, ":lord", active_npcs_begin, active_npcs_end),
        (eq, ":enemy", 0),
        (troop_slot_eq, ":lord", slot_lord_reputation_type, lrep_debauched),
        (troop_get_slot, ":led", ":lord", slot_troop_leaded_party), (gt, ":led", 0), (party_is_active, ":led"),
        (party_get_attached_to, ":where", ":led"), (eq, ":where", ":center"),
        (call_script, "script_troop_get_relation_with_troop", ":actor", ":lord"), (lt, reg0, -20),
        (assign, ":enemy", ":lord"),
      (try_end),
      (gt, ":enemy", 0),
      (try_begin), # v66: he sits in the tavern and waits for him, as in Native
        (troop_get_slot, ":seat", "trp_hired_assassin", slot_troop_cur_center),
        (call_script, "script_coop_tavern_free", ":seat"), (assign, ":free", reg0),
        (call_script, "script_coop_tavern_free", ":center"), (val_mul, ":free", reg0),
        (eq, ":free", 1),
        (troop_set_slot, "trp_hired_assassin", slot_troop_cur_center, ":center"),
        (store_add, ":end", "p_coop_player_00", coop_max_players), # one man, one victim
        (try_for_range, ":other", "p_coop_player_00", ":end"), (party_set_slot, ":other", slot_party_coop_assassin_at, 0), (try_end),
        (party_set_slot, ":party", slot_party_coop_assassin_at, ":center"),
        (party_set_slot, ":party", slot_party_coop_assassin_hour, ":now"),
        (assign, reg1, ":player"), (assign, reg2, ":center"), (assign, reg3, ":enemy"),
        (str_store_string, s60, "@[COOP] SUIKASTCI: oyuncu={reg1} yer=#{reg2} gonderen lord={reg3}"), (call_script, "script_coop_server_log"),
        (assign, ":enemy", 0),
      (try_end),
      (gt, ":enemy", 0), # a friend is inside already and the people of the room are chosen: he strikes at the door
      (party_set_slot, ":party", slot_party_coop_mnu_indoor, 1),
      (call_script, "script_coop_man_fight", ":player", ":party", ":center", "trp_hired_assassin", _own_menu("coop_assassin_end")),
      (party_set_slot, ":party", slot_party_coop_mnu_indoor, 0),
      (party_slot_ge, ":party", slot_party_coop_battle, 1),
      (party_set_slot, ":party", slot_party_coop_assassin_hour, ":now"),
      (assign, reg1, ":player"), (assign, reg2, ":center"), (assign, reg3, ":enemy"),
      (str_store_string, s60, "@[COOP] SUIKASTCI: oyuncu={reg1} yer=#{reg2} gonderen lord={reg3}"), (call_script, "script_coop_server_log"),
      (assign, ":trap", 1),
    (try_end),
    (assign, reg0, ":trap"),
  ]),

  # He gives himself up to those who besiege the place he is in, with everybody who rides with him. The garrison fights on.
  # INPUT: player, party, center
  ("coop_give_up", [
    (store_script_param, ":player", 1), (store_script_param, ":party", 2), (store_script_param, ":center", 3),
    (try_begin),
      (is_between, ":center", walled_centers_begin, walled_centers_end),
      (party_get_slot, ":besieger", ":center", slot_center_is_besieged_by), (gt, ":besieger", 0), (party_is_active, ":besieger"),
      (store_add, ":end", "p_coop_player_00", coop_max_players), (neg|is_between, ":besieger", "p_coop_player_00", ":end"),
      (party_slot_eq, ":party", slot_party_coop_battle, 0), (party_slot_eq, ":party", slot_party_coop_captive, 0),
      (call_script, "script_coop_mnu_close", ":player"),
      (player_set_slot, ":player", slot_player_coop_center, 0),
      (party_set_slot, ":party", slot_party_coop_battle_dead, 0), (party_set_slot, ":party", slot_party_coop_battle_wounded, 0),
      # The way of a lost battle: the enemy is the winning leader.
      (store_add, ":meta", "p_coop_player_00", coop_battle_auto_slot),
      (party_set_slot, ":meta", slot_battle_meta_lead_1, ":besieger"),
      (call_script, "script_coop_mnu_defeated", ":party", ":meta", 1, coop_outcome_defeat),
    (else_try),
      (call_script, "script_coop_def_gone", ":player"),
    (try_end),
  ]),
]

_soldier = [
  # Battle server, four times a second. Who fell looks on for three seconds, then he goes on as one of his own soldiers, again and
  # again until the battle is over. His own character stays wounded, a soldier who falls under him is lost like every other one.
  ("coop_btl_soldier_tick", [
    (try_begin),
      (multiplayer_is_server), (eq, "$g_coop_btl_mode", 0), (eq, "$g_coop_btl_state", 1), (neq, "$g_coop_btl_field", coop_field_duel),
      (gt, "$g_coop_btl_dict", 0), (neq, "$g_coop_btl_as_soldier", 2), # v49: a rule of the world
      (store_application_time, ":now"), (val_max, ":now", 1),
      (try_for_players, ":player", 1),
        (player_is_active, ":player"), (player_slot_eq, ":player", slot_player_coop_btl_spawned, 1), (player_slot_eq, ":player", slot_player_coop_btl_retreated, 0),
        (player_get_agent_id, ":agent", ":player"),
        (assign, ":down", 0),
        (try_begin), (ge, ":agent", 0), (agent_is_active, ":agent"), (neg|agent_is_alive, ":agent"), (assign, ":down", 1), (try_end),
        # The body of a soldier may be gone already, that of his own character is looked after by coop_btl_no_body.
        (try_begin), (eq, ":down", 0), (this_or_next|player_slot_ge, ":player", slot_player_coop_btl_fell_ms, 1), (player_slot_ge, ":player", slot_player_coop_btl_soldier, 1), (this_or_next|lt, ":agent", 0), (neg|agent_is_active, ":agent"), (assign, ":down", 1), (try_end),
        (try_begin),
          (eq, ":down", 0), (player_set_slot, ":player", slot_player_coop_btl_fell_ms, 0),
        (else_try),
          (player_slot_eq, ":player", slot_player_coop_btl_fell_ms, 0), (player_set_slot, ":player", slot_player_coop_btl_fell_ms, ":now"),
        (else_try),
          (player_get_slot, ":since", ":player", slot_player_coop_btl_fell_ms), (store_sub, ":since", ":now", ":since"),
          (ge, ":since", coop_soldier_wait_ms),
          (call_script, "script_coop_btl_soldier_pick", ":player"), (assign, ":man", reg0),
          (ge, ":man", 0),
          (player_set_slot, ":player", slot_player_coop_btl_fell_ms, 0),
          (store_add, ":mark", ":man", 1), (player_set_slot, ":player", slot_player_coop_btl_soldier, ":mark"),
          (agent_clear_scripted_mode, ":man"), (agent_set_speed_limit, ":man", 100), # nothing of what he was told to do holds him back
          (player_control_agent, ":player", ":man"),
          (agent_get_troop_id, ":troop", ":man"), (str_store_troop_name, s55, ":troop"),
          (str_store_string, s61, "str_coop_v48_soldier"),
          (multiplayer_message_init, coop_msg_reg), (multiplayer_message_put_int, coop_msg_reg, 0, coop_bits_wse2_pad),
          (multiplayer_message_put_string, coop_msg_reg, s61),
          (multiplayer_send_composite_message_to_player, ":player", coop_ev_btl_s2c_notice, coop_msg_reg),
        (try_end),
      (try_end),
    (try_end),
  ]),

  # One of his soldiers who still stands, by chance. No companions: they are people of their own. INPUT: player. OUTPUT: reg0 = agent or -1
  ("coop_btl_soldier_pick", [
    (store_script_param_1, ":player"),
    (assign, ":man", -1), (assign, ":count", 0),
    (player_get_slot, ":row", ":player", slot_player_coop_btl_pidx),
    # v49: how good he may be is a rule of the world: 1 any, 3 the weakest, 4 the middle, 5 the best of those who stand
    (assign, ":low", 1000), (assign, ":high", 0), (assign, ":least", 1000),
    (try_for_range, ":round", 0, 3),
    (this_or_next|eq, ":round", 2), (is_between, "$g_coop_btl_as_soldier", 3, 6),
    (store_add, ":goal", ":low", ":high"), (val_div, ":goal", 2),
    (try_begin), (eq, "$g_coop_btl_as_soldier", 3), (assign, ":goal", ":low"), (else_try), (eq, "$g_coop_btl_as_soldier", 5), (assign, ":goal", ":high"), (try_end),
    (try_for_agents, ":agent"),
      (is_between, ":row", 0, "$g_coop_btl_num_p"),
      (agent_is_active, ":agent"), (agent_is_human, ":agent"), (agent_is_alive, ":agent"), (agent_is_non_player, ":agent"),
      (agent_slot_eq, ":agent", slot_agent_coop_party_idx, ":row"), (agent_slot_eq, ":agent", slot_agent_coop_is_player, 0),
      (agent_slot_eq, ":agent", slot_agent_coop_counted, 0), (agent_slot_eq, ":agent", slot_agent_is_running_away, 0),
      (agent_get_troop_id, ":troop", ":agent"), (neg|troop_is_hero, ":troop"),
      (store_character_level, ":level", ":troop"), (store_sub, ":off", ":level", ":goal"), (val_abs, ":off"),
      (try_begin), (eq, ":round", 0), (val_min, ":low", ":level"), (val_max, ":high", ":level"),
      (else_try), (eq, ":round", 1), (val_min, ":least", ":off"), (try_end),
      (eq, ":round", 2),
      (this_or_next|neg|is_between, "$g_coop_btl_as_soldier", 3, 6), (eq, ":off", ":least"),
      (val_add, ":count", 1), (store_random_in_range, ":luck", 0, ":count"), (eq, ":luck", 0), # every one has the same chance
      (assign, ":man", ":agent"),
    (try_end),
    (try_end),
    (assign, reg0, ":man"),
  ]),
]

_walk_entries = (9, 10, 12) + tuple(range(32, 40)) # Native set_town_walker_destination
def _doors(prop, turn):
  return [
    (scene_prop_get_num_instances, ":end", prop),
    (try_for_range, ":i", 0, ":end"),
      (scene_prop_get_instance, ":door", prop, ":i"), (ge, ":door", 0),
      (prop_instance_get_starting_position, pos1, ":door"), (position_rotate_z, pos1, turn), (prop_instance_animate_to_position, ":door", pos1, 1),
    (try_end),
  ]
def _sounds(*names):
  """Native rolls 0..6 every two seconds and has a sound for up to three of the numbers."""
  out = []
  for number, name in names:
    out += [(try_begin), (eq, ":roll", number), (play_sound, name), (try_end)]
  return out

_town = [
  # Campaign server, the scene file of a street: Native init_town_walkers and the four soldiers at the entries 25-28 of a town.
  # INPUT: dictionary, place, people in it. OUTPUT: reg0 = people in it now
  ("coop_town_people", [
    (store_script_param, ":d", 1), (store_script_param, ":center", 2), (store_script_param, ":n", 3),
    (try_begin), (is_currently_night), (dict_set_int, ":d", "@night", 1), (try_end),
    (try_begin),
      (neg|is_currently_night),
      (try_for_range, ":walker", 0, num_town_walkers),
        (store_add, ":slot", slot_center_walker_0_troop, ":walker"), (party_get_slot, ":troop", ":center", ":slot"), (gt, ":troop", 0),
        (store_add, ":entry", town_walker_entries_start, ":walker"), (store_add, ":mark", ":walker", 1),
        (assign, reg20, ":n"),
        (str_store_string, s51, "@npc_{reg20}_t"), (dict_set_int, ":d", s51, ":troop"),
        (str_store_string, s51, "@npc_{reg20}_ep"), (dict_set_int, ":d", s51, ":entry"),
        (str_store_string, s51, "@npc_{reg20}_w"), (dict_set_int, ":d", s51, ":mark"),
        (val_add, ":n", 1),
      (try_end),
    (try_end),
    (try_begin),
      (is_between, ":center", towns_begin, towns_end),
      (store_faction_of_party, ":realm", ":center"),
      (try_begin), (neg|is_between, ":realm", npc_kingdoms_begin, npc_kingdoms_end), (party_get_slot, ":realm", ":center", slot_center_original_faction), (try_end),
      (faction_get_slot, ":two", ":realm", slot_faction_tier_2_troop), (faction_get_slot, ":three", ":realm", slot_faction_tier_3_troop),
      (gt, ":two", 0), (gt, ":three", 0),
      (try_for_range, ":entry", 25, 29),
        (assign, ":troop", ":two"), (try_begin), (lt, ":entry", 27), (assign, ":troop", ":three"), (try_end),
        (assign, reg20, ":n"),
        (str_store_string, s51, "@npc_{reg20}_t"), (dict_set_int, ":d", s51, ":troop"),
        (str_store_string, s51, "@npc_{reg20}_ep"), (dict_set_int, ":d", s51, ":entry"),
        (val_add, ":n", 1),
      (try_end),
    (try_end),
    (assign, reg0, ":n"),
  ]),

  # Scene server: what a visitor hears outside. OUTPUT: reg0
  ("coop_btl_air", [
    (assign, ":air", 0),
    (try_begin),
      (gt, "$g_coop_btl_dict", 0), (eq, "$g_coop_btl_mode", 1),
      (dict_get_int, ":kind", "$g_coop_btl_dict", "@skind", -1), (dict_get_int, ":center", "$g_coop_btl_dict", "@center", -1),
      (dict_get_int, ":night", "$g_coop_btl_dict", "@night", 0),
      (try_begin), (eq, ":kind", coop_scene_village), (store_add, ":air", coop_air_village, ":night"),
      (else_try), (eq, ":kind", coop_scene_town), (is_between, ":center", towns_begin, towns_end), (store_add, ":air", coop_air_town, ":night"), (try_end),
    (try_end),
    (assign, reg0, ":air"),
  ]),

  # Scene server and every client: Native opens the gates of a town by day.
  ("coop_town_doors", [
    (try_begin), (eq, "$g_coop_doors_open", 0), (assign, "$g_coop_doors_open", 1), # once for a loaded scene, always from the place of the map
    (set_fixed_point_multiplier, 100),
  ] + _doors("spr_towngate_door_left", -100) + _doors("spr_towngate_rectangle_door_left", -80) +
      _doors("spr_towngate_door_right", 100) + _doors("spr_towngate_rectangle_door_right", 80) + [
    (try_end),
  ]),

  # Scene server, every three seconds: Native tick_town_walkers. Who is spoken to stands still.
  ("coop_btl_walkers", [
    (try_begin),
      (multiplayer_is_server), (eq, "$g_coop_btl_mode", 1), (eq, "$g_coop_btl_state", 1),
      (set_fixed_point_multiplier, 100), (store_application_time, ":now"),
      (try_for_agents, ":agent"),
        (agent_is_active, ":agent"), (agent_is_human, ":agent"), (agent_is_alive, ":agent"), (agent_slot_ge, ":agent", slot_agent_coop_walker, 1),
        (agent_get_position, pos2, ":agent"),
        (agent_get_slot, ":hold", ":agent", slot_agent_coop_walk_hold),
        (assign, ":talks", 0),
        (try_begin),
          (gt, ":hold", 0), # he waits until they go
          (try_begin),
            (lt, ":now", ":hold"), (assign, ":talks", 1),
          (else_try),
            (agent_set_slot, ":agent", slot_agent_coop_walk_hold, 0), (agent_set_slot, ":agent", slot_agent_coop_walk_to, 0),
          (try_end),
        (try_end),
        (eq, ":talks", 0),
        (agent_get_slot, ":to", ":agent", slot_agent_coop_walk_to),
        (assign, ":go", 1),
        (try_begin),
          (gt, ":to", 0),
          (entry_point_get_position, pos1, ":to"),
          (try_begin), (lt, ":to", 32), (position_move_y, pos1, 250), (try_end),
          (get_distance_between_positions, ":distance", pos1, pos2),
          (try_begin),
            (ge, ":distance", 400), (assign, ":go", 0),
          (else_try),
            (lt, ":to", 32), (store_random_in_range, ":luck", 0, 100), (ge, ":luck", 20), (assign, ":go", 0), # he looks at the wares
          (try_end),
        (try_end),
        (eq, ":go", 1),
        (call_script, "script_coop_btl_walker_goes", ":agent"),
      (try_end),
    (try_end),
  ]),

  # One of the places where nobody goes just now. INPUT: agent
  ("coop_btl_walker_goes", [
    (store_script_param_1, ":agent"),
    (assign, ":best", 0), (assign, ":count", 0),
  ] + [x for entry in _walk_entries for x in [
    (try_begin),
      (assign, ":free", 1),
      (try_for_agents, ":other"),
        (agent_slot_ge, ":other", slot_agent_coop_walker, 1), (agent_slot_eq, ":other", slot_agent_coop_walk_to, entry), (assign, ":free", 0),
      (try_end),
      (eq, ":free", 1),
      (entry_point_get_position, pos1, entry), (position_get_x, ":x", pos1), (position_get_y, ":y", pos1),
      (this_or_next|neq, ":x", 0), (neq, ":y", 0), # this scene has such a place
      (val_add, ":count", 1), (store_random_in_range, ":luck", 0, ":count"), (eq, ":luck", 0), (assign, ":best", entry),
    (try_end),
  ]] + [
    (try_begin),
      (gt, ":best", 0),
      (agent_set_slot, ":agent", slot_agent_coop_walk_to, ":best"),
      (entry_point_get_position, pos1, ":best"),
      (try_begin), (lt, ":best", 32), (position_move_y, pos1, 250), (try_end),
      (agent_set_scripted_destination, ":agent", pos1, 0), (agent_set_speed_limit, ":agent", 5),
    (try_end),
  ]),

  # Scene server: a visitor speaks to somebody. INPUT: player's agent, agent
  ("coop_btl_walker_stops", [
    (store_script_param, ":from", 1), (store_script_param, ":agent", 2),
    (assign, "$g_coop_talk_walker", 0),
    (try_begin),
      (agent_slot_ge, ":agent", slot_agent_coop_walker, 1),
      (agent_get_slot, "$g_coop_talk_walker", ":agent", slot_agent_coop_walker),
      (store_application_time, ":until"), (val_add, ":until", coop_walker_talk_ms), (agent_set_slot, ":agent", slot_agent_coop_walk_hold, ":until"),
      (agent_get_position, pos1, ":agent"), (agent_set_scripted_destination, ":agent", pos1, 0),
      (agent_set_look_target_agent, ":agent", ":from"),
    (try_end),
  ]),

  # Client, every two seconds: Native center_ambiance_sounds
  ("coop_client_air", [
    (try_begin),
      (gt, "$g_coop_air", 0), (eq, "$g_coop_cur_battle_mode", 1), (eq, "$g_coop_btl_returning", 0),
      (store_random_in_range, ":roll", 0, 7),
      (try_begin), (eq, "$g_coop_air", coop_air_village),
      ] + _sounds((3, "snd_distant_chicken")) + [
      (else_try), (eq, "$g_coop_air", coop_air_village_night),
      ] + _sounds((1, "snd_distant_dog_bark"), (2, "snd_distant_owl")) + [
      (else_try), (eq, "$g_coop_air", coop_air_town),
      ] + _sounds((1, "snd_distant_carpenter"), (2, "snd_distant_blacksmith"), (3, "snd_distant_dog_bark")) + [
      (else_try), (eq, "$g_coop_air", coop_air_town_night),
      ] + _sounds((1, "snd_distant_dog_bark")) + [
      (try_end),
    (try_end),
  ]),

  # Client: he came to a street. INPUT: air
  ("coop_client_air_begins", [
    (store_script_param_1, ":air"),
    (try_begin), # the message can come again
      (neq, "$g_coop_air", ":air"), (assign, "$g_coop_air", ":air"),
      (eq, ":air", coop_air_town), (play_sound, "snd_town_ambiance", sf_looping), (call_script, "script_coop_town_doors"),
    (try_end),
  ]),

  # Server and client, before a scene is built: the yard of a castle is the scene of its siege. Native clears ladders, towers and
  # broken walls away for a visit. INPUT: scene
  ("coop_yard_tidy", [
    (store_script_param_1, ":scene"),
    (assign, reg0, 0),
    (try_begin),
      (is_between, ":scene", "scn_castle_1_exterior", "scn_castle_48_prison"),
      (store_sub, ":place", ":scene", "scn_castle_1_exterior"), (val_mod, ":place", 3), (eq, ":place", 0),
      (assign, reg0, 1),
    (try_end),
  ]),
]

_bag_key = [(assign, reg22, ":uid"), (assign, reg23, ":k"), (str_store_string, s51, "@pl_{reg22}_bag{reg23}")]
_is_ammo = lambda kind: [(this_or_next|eq, kind, itp_type_arrows), (this_or_next|eq, kind, itp_type_bolts),
                         (this_or_next|eq, kind, itp_type_bullets), (eq, kind, itp_type_thrown)]

_baggage = [
  # Native: the baggage lies behind the leader on the field, he can take another weapon or a full quiver from it. Here a key does it,
  # one thing at a time, because the battle does not wait. Campaign server, the battle file. INPUT: dictionary, uid, troop
  ("coop_bag_pack", [
    (store_script_param, ":d", 1), (store_script_param, ":uid", 2), (store_script_param, ":troop", 3),
    (assign, ":k", 0), (troop_get_inventory_capacity, ":cap", ":troop"),
    (try_for_range, ":slot", ek_food + 1, ":cap"),
      (lt, ":k", coop_bag_max),
      (troop_get_inventory_slot, ":item", ":troop", ":slot"), (gt, ":item", 0), (item_get_type, ":type", ":item"),
      (this_or_next|is_between, ":type", itp_type_one_handed_wpn, itp_type_goods), (is_between, ":type", itp_type_pistol, itp_type_animal),
      (troop_get_inventory_slot_modifier, "$g_coop_legal_mod", ":troop", ":slot"), (assign, ":mod", "$g_coop_legal_mod"),
      (assign, ":fits", 0),
      (try_begin), (call_script, "script_cf_coop_inventory_slot_legal", ":troop", 0, ":item"), (assign, ":fits", 1), (try_end),
      (eq, ":fits", 1),
      (store_mul, ":value", ":mod", 65536), (val_add, ":value", ":item"),
  ] + _bag_key + [
      (dict_set_int, ":d", s51, ":value"), (val_add, ":k", 1),
    (try_end),
    (assign, reg22, ":uid"), (str_store_string, s51, "@pl_{reg22}_bagn"), (dict_set_int, ":d", s51, ":k"),
  ]),

  # Scene server: he stands on the field. INPUT: player
  ("coop_btl_bag_place", [
    (store_script_param_1, ":player"),
    (player_set_slot, ":player", slot_player_coop_btl_bag_n, 0), (player_set_slot, ":player", slot_player_coop_btl_bag_next, 0),
    (try_begin),
      (eq, "$g_coop_btl_mode", 0), (eq, "$g_coop_btl_is_siege", 0), (eq, "$g_coop_btl_field", coop_field_open), (gt, "$g_coop_btl_dict", 0),
      (player_get_unique_id, ":uid", ":player"), (gt, ":uid", 0),
      (assign, reg22, ":uid"), (str_store_string, s51, "@pl_{reg22}_bagn"), (dict_get_int, ":n", "$g_coop_btl_dict", s51, 0), (gt, ":n", 0),
      (player_get_agent_id, ":agent", ":player"), (ge, ":agent", 0), (agent_is_active, ":agent"),
      (set_fixed_point_multiplier, 100),
      (agent_get_position, pos50, ":agent"), (position_move_y, pos50, -400), (position_set_z_to_ground_level, pos50),
      (position_get_x, ":x", pos50), (position_get_y, ":y", pos50),
      (set_spawn_position, pos50), (spawn_scene_prop, "spr_container_small_chest"),
      (player_set_slot, ":player", slot_player_coop_btl_bag_x, ":x"), (player_set_slot, ":player", slot_player_coop_btl_bag_y, ":y"),
      (player_set_slot, ":player", slot_player_coop_btl_bag_n, ":n"),
      (str_store_string, s61, "str_coop_v48_bag"),
      (call_script, "script_coop_btl_tell", ":player"),
    (try_end),
  ]),

  # A line for one player. INPUT: player, s61
  ("coop_btl_tell", [
    (store_script_param_1, ":player"),
    (multiplayer_message_init, coop_msg_reg), (multiplayer_message_put_int, coop_msg_reg, 0, coop_bits_wse2_pad),
    (multiplayer_message_put_string, coop_msg_reg, s61),
    (multiplayer_send_composite_message_to_player, ":player", coop_ev_btl_s2c_notice, coop_msg_reg),
  ]),

  # Scene server: the key beside his baggage. First what he shot away, then the next weapon. A quiver is used up. INPUT: player
  ("coop_btl_bag_use", [
    (store_script_param_1, ":player"),
    (player_get_slot, ":n", ":player", slot_player_coop_btl_bag_n),
    (try_begin),
      (gt, ":n", 0), (eq, "$g_coop_btl_mode", 0), (eq, "$g_coop_btl_state", 1), (gt, "$g_coop_btl_dict", 0),
      (player_get_unique_id, ":uid", ":player"),
      (player_get_agent_id, ":agent", ":player"), (ge, ":agent", 0), (agent_is_active, ":agent"), (agent_is_alive, ":agent"),
      (agent_slot_eq, ":agent", slot_agent_coop_is_player, 1), # a soldier does not open the baggage of his lord
      (set_fixed_point_multiplier, 100),
      (player_get_slot, ":x", ":player", slot_player_coop_btl_bag_x), (player_get_slot, ":y", ":player", slot_player_coop_btl_bag_y),
      (agent_get_position, pos50, ":agent"), (position_get_x, ":ax", pos50), (position_get_y, ":ay", pos50),
      (val_sub, ":ax", ":x"), (val_sub, ":ay", ":y"), (val_abs, ":ax"), (val_abs, ":ay"),
      (le, ":ax", coop_bag_reach_cm), (le, ":ay", coop_bag_reach_cm),
      (assign, ":take", -1), (assign, ":place", -1),
      (try_for_range, ":k", 0, ":n"),
        (eq, ":take", -1),
  ] + _bag_key + [
        (dict_get_int, ":value", "$g_coop_btl_dict", s51, 0), (gt, ":value", 0), (store_mod, ":item", ":value", 65536), (item_get_type, ":type", ":item"),
  ] + _is_ammo(":type") + [
        (try_for_range, ":at", 0, 4),
          (eq, ":take", -1),
          (agent_get_item_slot, ":old", ":agent", ":at"), (gt, ":old", 0), (item_get_type, ":kind", ":old"), (eq, ":kind", ":type"),
          (agent_get_ammo_for_slot, ":left", ":agent", ":at"), (item_get_max_ammo, ":full", ":old"), (lt, ":left", ":full"),
          (assign, ":take", ":k"), (assign, ":place", ":at"),
        (try_end),
      (try_end),
      (try_begin),
        (eq, ":take", -1),
        (player_get_slot, ":next", ":player", slot_player_coop_btl_bag_next),
        (try_for_range, ":step", 0, ":n"),
          (eq, ":take", -1),
          (store_add, ":k", ":next", ":step"), (val_mod, ":k", ":n"),
  ] + _bag_key + [
          (dict_get_int, ":value", "$g_coop_btl_dict", s51, 0), (gt, ":value", 0),
          (assign, ":take", ":k"), (store_add, ":next_time", ":k", 1), (player_set_slot, ":player", slot_player_coop_btl_bag_next, ":next_time"),
          (store_mod, ":item", ":value", 65536), (item_get_type, ":type", ":item"),
          (agent_get_wielded_item, ":held", ":agent", 0), (assign, ":empty", -1), (assign, ":hand", 0),
          (try_for_range, ":back", 0, 4),
            (store_sub, ":at", 3, ":back"), # the first of a kind wins
            (agent_get_item_slot, ":old", ":agent", ":at"),
            (try_begin), (le, ":old", 0), (assign, ":empty", ":at"),
            (else_try),
              (try_begin), (eq, ":old", ":held"), (assign, ":hand", ":at"), (try_end),
              (item_get_type, ":kind", ":old"), (eq, ":kind", ":type"), (assign, ":place", ":at"),
            (try_end),
          (try_end),
          (try_begin), (eq, ":place", -1), (assign, ":place", ":empty"), (try_end),
          (try_begin), (eq, ":place", -1), (assign, ":place", ":hand"), (try_end),
        (try_end),
      (try_end),
      (try_begin),
        (ge, ":take", 0),
        (assign, ":k", ":take"),
  ] + _bag_key + [
        (dict_get_int, ":value", "$g_coop_btl_dict", s51, 0),
        (store_mod, ":item", ":value", 65536), (store_div, ":mod", ":value", 65536), (assign, ":back", 0),
        (store_add, ":seat", ":place", 1),
        (agent_get_item_slot, ":old", ":agent", ":place"),
        (try_begin),
          (gt, ":old", 0),
          (agent_get_item_slot_modifier, ":old_mod", ":agent", ":place"), (val_max, ":old_mod", 0),
          (store_mul, ":back", ":old_mod", 65536), (val_add, ":back", ":old"),
          (item_get_type, ":kind", ":old"),
          (try_begin), # a quiver he drew from does not fill itself in the bag
  ] + _is_ammo(":kind") + [
            (agent_get_ammo_for_slot, ":left", ":agent", ":place"), (item_get_max_ammo, ":full", ":old"), (lt, ":left", ":full"), (assign, ":back", 0),
          (try_end),
          (agent_unequip_item, ":agent", ":old", ":seat"),
        (try_end),
        (agent_equip_item, ":agent", ":item", ":seat", ":mod"),
        (dict_set_int, "$g_coop_btl_dict", s51, ":back"),
        (str_store_item_name, s55, ":item"), (str_store_string, s61, "str_coop_v48_bag_took"),
      (else_try),
        (str_store_string, s61, "str_coop_v48_bag_empty"),
      (try_end),
      (call_script, "script_coop_btl_tell", ":player"),
    (try_end),
  ]),

  # Native check_friendly_kills: a point of morale for every man of his own he kills himself. INPUT: dead, killer
  ("coop_btl_own_kill", [
    (store_script_param, ":dead", 1), (store_script_param, ":killer", 2),
    (try_begin),
      (ge, ":killer", 0), (neq, ":killer", ":dead"), (agent_is_active, ":killer"), (agent_is_human, ":killer"), (neg|agent_is_non_player, ":killer"),
      (agent_slot_eq, ":dead", slot_agent_coop_is_player, 0),
      (agent_get_player_id, ":player", ":killer"), (ge, ":player", 0), (player_is_active, ":player"),
      (player_get_slot, ":row", ":player", slot_player_coop_btl_pidx), (agent_slot_eq, ":dead", slot_agent_coop_party_idx, ":row"),
      (player_get_unique_id, reg22, ":player"), (gt, reg22, 0),
      (str_store_string, s51, "@pl_{reg22}_own"), (dict_get_int, ":count", "$g_coop_btl_res_dict", s51, 0), (val_add, ":count", 1),
      (dict_set_int, "$g_coop_btl_res_dict", s51, ":count"),
      (assign, reg1, 1), (str_store_string, s61, "str_party_lost_morale"), (call_script, "script_coop_btl_tell", ":player"),
    (try_end),
  ]),

  # Native mnu_notification_sortie_possible, for the visitors of the place. INPUT: center, party that rides out
  ("coop_sortie_tell", [
    (store_script_param, ":center", 1), (store_script_param, ":riders", 2),
    (store_faction_of_party, ":realm", ":center"), (store_add, ":visit", ":center", 1),
    (try_for_players, ":player", 1),
      (player_is_active, ":player"), (player_slot_ge, ":player", slot_player_coop_state, coop_state_hello_ok),
      (player_slot_eq, ":player", slot_player_coop_center, ":visit"),
      (player_get_party_id, ":party", ":player"), (ge, ":party", 0), (party_is_active, ":party"),
      (store_faction_of_party, ":own", ":party"), (store_relation, ":relation", ":own", ":realm"), (ge, ":relation", 0),
      (str_store_party_name, s1, ":riders"), (str_store_party_name, s2, ":center"),
      (str_store_string, s61, "str_coop_v48_sortie"),
      (call_script, "script_coop_server_notice", ":player"),
    (try_end),
  ]),

  # Client: the key. Only beside a heap of baggage, so nothing is sent otherwise.
  ("coop_client_bag_key", [
    (try_begin),
      (eq, "$g_coop_cur_battle_mode", 0), (eq, "$g_coop_btl_returning", 0),
      (multiplayer_get_my_player, ":me"), (ge, ":me", 0), (player_get_agent_id, ":agent", ":me"), (ge, ":agent", 0), (agent_is_active, ":agent"), (agent_is_alive, ":agent"),
      (set_fixed_point_multiplier, 100),
      (agent_get_position, pos50, ":agent"), (assign, ":near", 0),
      (scene_prop_get_num_instances, ":n", "spr_container_small_chest"),
      (try_for_range, ":i", 0, ":n"),
        (scene_prop_get_instance, ":heap", "spr_container_small_chest", ":i"), (ge, ":heap", 0),
        (prop_instance_get_position, pos51, ":heap"), (get_distance_between_positions, ":distance", pos50, pos51),
        (le, ":distance", coop_bag_reach_cm), (assign, ":near", 1),
      (try_end),
      (eq, ":near", 1),
      (multiplayer_message_init, coop_msg_reg), (multiplayer_message_put_int, coop_msg_reg, 0, coop_bits_wse2_pad),
      (multiplayer_message_put_int, coop_msg_reg, 0, coop_bits_troop),
      (multiplayer_send_composite_message_to_server, coop_ev_btl_c2s_npc_use, coop_msg_reg),
    (try_end),
  ]),
]

coop_v48_scripts = _talk + _works + _danger + _soldier + _town + _baggage

coop_v48_strings = [
  ("coop_v48_soldier", "You fell. Now you fight on as one of your men: {s55}."),
  ("coop_v48_looted", "Your village {s55} has been looted and burnt by {s56}!"),
  ("coop_v48_sortie", "{s1} rides out of {s2} against the enemy before the walls. If you leave now you can fight beside them."),
  ("coop_v48_bag", "Your baggage lies behind you. Press F beside it for full quivers and your other weapons."),
  ("coop_v48_bag_took", "From your baggage: {s55}."),
  ("coop_v48_bag_empty", "There is nothing left in your baggage that you could use here."),
]
