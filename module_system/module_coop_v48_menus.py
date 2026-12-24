# -*- coding: utf-8 -*-
# v48: menus of the server, appended to those of module_coop_v41.py.
from header_common import *
from header_operations import *
from module_constants import *
from module_coop_constants import *

coop_v48_server_menus = [
  ("coop_works", 0, "The master craftsman leads you to the warehouse. Raw materials that you leave here are used before anything is bought on the market.", "none", [
    (call_script, "script_coop_works_show", "p_main_party", "$g_encountered_party"),
  ], [
    ("works_open", [], "Check the inventories.", [(change_screen_return)]), # _CLIENT in module_coop_menus.py
    ("works_back", [], "Go back.", [(jump_to_menu, "mnu_town")]),
  ]),

  # Native mt_town_default and the tavernkeeper after it, lost_tavern_duel
  ("coop_assassin_end", 0, "{s1}", "none", [
    (try_begin),
      (eq, "$g_battle_result", 1),
      (str_store_string, s1, "str_strange_that_one_didnt_seem_like_your_ordenary_troublemaker_he_didnt_drink_all_that_much__he_just_stood_there_quietly_and_watched_the_door_you_may_wish_to_consider_whether_you_have_any_enemies_who_know_you_are_in_town_a_pity_that_blood_had_to_be_spilled_in_my_establishment"),
      (call_script, "script_troop_add_gold", "trp_player", 50), (troop_add_item, "trp_player", "itm_sword_viking_1", 0),
    (else_try),
      (str_store_string, s1, "str_lost_tavern_duel_assassin"),
    (try_end),
  ], [("continue", [], "Continue...", [(jump_to_menu, "mnu_town")])]),

  ("coop_give_up", 0, "{s1} lies before the walls. If you give yourself up, you will be taken prisoner and the men who ride with you will be lost. The garrison fights on without you.", "none", [
    (party_get_slot, ":besieger", "$g_encountered_party", slot_center_is_besieged_by), (str_store_string, s1, "str_noone"),
    (try_begin), (gt, ":besieger", 0), (party_is_active, ":besieger"), (str_store_party_name, s1, ":besieger"), (try_end),
  ], [
    ("give_up_yes", [], "Surrender.", [(assign, "$g_coop_mnu_act", coop_menu_act_give_up), (change_screen_return)]),
    ("give_up_no", [], "Go back.", [(jump_to_menu, "mnu_castle_outside")]),
  ]),
]

# v49, appended
coop_v48_server_menus += [
  ("coop_fled", 0, "You turned your back on the battle, but {s1} will not let you go. Your side is still fighting. Ride back or surrender. If the battle is won without you, you are free.", "none", [
    (str_store_party_name, s1, "$g_encountered_party"),
  ], [
    ("fled_back", [(neg|troop_is_wounded, "trp_player")], "Ride back into the battle.", [(assign, "$g_coop_mnu_act", coop_menu_act_fled_back), (change_screen_return)]),
    ("fled_yield", [], "Surrender.", [(assign, "$g_coop_mnu_act", coop_menu_act_fled_yield), (change_screen_return)]),
  ]),
]
