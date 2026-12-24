# -*- coding: utf-8 -*-
# v39c. Append to the end of the compiled script and string lists.
from header_common import *
from header_operations import *
from header_item_modifiers import imod_fresh, imod_rotten
from module_constants import *
from module_coop_constants import *

coop_v39c_strings = [
  ("coop_wage_debt", "Outstanding balance: {reg14} denars. It will carry over to next week and lower morale."),
]


coop_v39c_scripts = [
  # Native buy/sell events, applied to a specific center only after the stock transfer succeeds.
  ("coop_market_move_price", [
    (store_script_param, ":center", 1),
    (store_script_param, ":side", 2),
    (store_script_param, ":item", 3),
    (store_script_param, ":moved", 4),
    (store_script_param, ":amount", 5),
    (assign, reg0, 0),
    (try_begin,),
      (is_between, ":center", centers_begin, centers_end),
      (is_between, ":item", trade_goods_begin, trade_goods_end),
      (store_sub, ":slot", ":item", trade_goods_begin),
      (val_add, ":slot", slot_town_trade_good_prices_begin),
      (party_get_slot, ":factor", ":center", ":slot"),
      (try_begin,), (le, ":factor", 0), (assign, ":factor", average_price_factor), (try_end,),
      (store_item_value, ":delta", ":item"),
      (val_sub, ":delta", 100), (val_max, ":delta", 0), (val_div, ":delta", 8),
      (try_begin,),
        (eq, ":side", coop_market_buy), (val_add, ":delta", 20),
      (else_try,),
        (val_add, ":delta", 30), (val_mul, ":delta", -1),
      (try_end,),
      (try_begin,),
        (gt, ":amount", 0), (lt, ":moved", ":amount"),
        (val_mul, ":delta", ":moved"), (val_div, ":delta", ":amount"),
      (try_end,),
      (val_add, ":factor", ":delta"),
      (val_clamp, ":factor", minimum_price_factor, maximum_price_factor + 1),
      (party_set_slot, ":center", ":slot", ":factor"),
      (assign, reg0, 1),
    (try_end,),
  ]),
  ("coop_market_refresh_prices", [
    (store_script_param_1, ":center"),
    (store_add, ":visit", ":center", 1),
    (try_for_players, ":visitor", 1),
      (player_slot_eq, ":visitor", slot_player_coop_center, ":visit"),
      (call_script, "script_coop_server_send_center_prices", ":visitor", ":center"),
    (try_end,),
  ]),
  ("coop_age_food", [
    (store_script_param_1, ":actor"),
    (troop_get_inventory_capacity, ":cap", ":actor"),
    (val_min, ":cap", coop_inv_max_slots),
    (assign, ":changed", 0),
    (try_for_range, ":slot", 0, ":cap"),
      (troop_get_inventory_slot, ":item", ":actor", ":slot"),
      (this_or_next|eq, ":item", "itm_cattle_meat"),
      (this_or_next|eq, ":item", "itm_chicken"),
      (eq, ":item", "itm_pork"),
      (troop_get_inventory_slot_modifier, ":mod", ":actor", ":slot"),
      (lt, ":mod", imod_rotten),
      (val_add, ":mod", 1), (val_max, ":mod", imod_fresh),
      (troop_set_inventory_slot_modifier, ":actor", ":slot", ":mod"),
      (val_add, ":changed", 1),
    (try_end,),
    (assign, reg0, ":changed"),
  ]),
  ("coop_ransom_price", [
    # Native game_get_prisoner_price, without changing the global dialogue actor or trigger result.
    (store_script_param_1, ":center"), (store_script_param_2, ":troop"),
    (party_get_slot, ":broker", ":center", slot_center_ransom_broker),
    (assign, reg0, 50),
    (try_begin,),
      (is_between, ":broker", ransom_brokers_begin, ransom_brokers_end),
      (store_character_level, reg0, ":troop"),
      (val_add, reg0, 10), (val_mul, reg0, reg0), (val_div, reg0, 6),
    (try_end,),
  ]),
]
