# -*- coding: utf-8 -*-
# Warband Co-op Campaign - v40: konusma icinde satis (fidyeci, Ramun, kitapci).
# Betikler ve metinler listelerin SONUNA eklenir.
from header_common import *
from header_operations import *
from header_items import *
from module_constants import *
from module_coop_constants import *

_PP = "$g_coop_dlg_pp"
_PT = "$g_coop_dlg_pt"
_ONE, _FIVE, _GROUP, _ALL, _TYPE, _OTHER, _DONE, _BOOK = range(8)


def _offer(kind, text, state=":again"):
  from module_coop_dialogs import _analyze
  return [
    (str_store_string, _analyze()["out_sreg"], "str_coop_v40_" + text),
    (call_script, "script_coop_dlg_add_opt", coop_talk_trade_base + kind, state),
  ]


def _say(text):
  from module_coop_dialogs import _analyze
  return [
    (str_store_string, _analyze()["msg_sreg"], "str_coop_v40_" + text),
    (call_script, "script_coop_dlg_msg"),
  ]


def coop_v40_scripts():
  return [
    # Native member_separate_yes. INPUT: player, companion (already checked)
    ("coop_friend_leaves", [
      (store_script_param, ":player", 1),
      (store_script_param, ":friend", 2),
      (player_get_party_id, ":party", ":player"),
      (party_remove_members, ":party", ":friend", 1),
      (try_begin),
        (gt, reg0, 0),
        (troop_set_slot, ":friend", slot_troop_occupation, 0),
        (troop_set_slot, ":friend", slot_troop_playerparty_history, pp_history_dismissed),
        (troop_set_slot, ":friend", slot_troop_coop_owner_uid, 0),
        (str_store_troop_name, s1, ":friend"),
        (str_store_string, s61, "str_coop_v40_parted"),
        (call_script, "script_coop_server_notice", ":player"),
        (call_script, "script_coop_server_autosave"),
      (try_end),
      (call_script, "script_coop_server_send_party_sync", ":player"),
    ]),

    ("coop_client_friend_leave", [
      (store_script_param_1, ":friend"),
      (multiplayer_message_init, coop_msg_reg), (multiplayer_message_put_int, coop_msg_reg, 0, coop_bits_wse2_pad),
      (multiplayer_message_put_int, coop_msg_reg, coop_friend_leave, 4),
      (multiplayer_message_put_int, coop_msg_reg, ":friend", coop_bits_troop),
      (multiplayer_send_composite_message_to_server, coop_ev_c2s_friend, coop_msg_reg),
    ]),

    # Native game_get_prisoner_price for the man he talks to. INPUT: troop. OUTPUT: reg0
    ("coop_talk_prisoner_price", [
      (store_script_param_1, ":troop"),
      (assign, reg0, 50),
      (try_begin),
        (is_between, "$g_coop_dlg_troop", ransom_brokers_begin, ransom_brokers_end),
        (store_character_level, reg0, ":troop"),
        (val_add, reg0, 10), (val_mul, reg0, reg0), (val_div, reg0, 6),
      (try_end),
    ]),

    # Sells some prisoners of one type. INPUT: troop, number. OUTPUT: reg0 = sold, reg1 = money
    ("coop_talk_sell", [
      (store_script_param, ":troop", 1),
      (store_script_param, ":number", 2),
      (assign, ":sold", 0), (assign, ":money", 0),
      (try_begin),
        (gt, ":troop", 0),
        (neg|troop_is_hero, ":troop"),
        (party_count_prisoners_of_type, ":count", _PP, ":troop"),
        (val_min, ":number", ":count"),
        (gt, ":number", 0),
        (call_script, "script_coop_talk_prisoner_price", ":troop"),
        (assign, ":price", reg0),
        (store_mul, ":sum", ":price", ":number"),
        (store_troop_gold, ":gold", _PT),
        (val_add, ":gold", ":sum"),
        (le, ":gold", coop_market_gold_limit),
        (party_remove_prisoners, _PP, ":troop", ":number"),
        (assign, ":sold", reg0),
        (gt, ":sold", 0),
        (store_mul, ":money", ":price", ":sold"),
        (troop_add_gold, _PT, ":money"),
      (try_end),
      (assign, reg0, ":sold"), (assign, reg1, ":money"),
    ]),

    # INPUT: kind, state that shows the offer again, state after the trade
    ("coop_talk_trade_options", [
      (store_script_param, ":kind", 1),
      (store_script_param, ":again", 2),
      (store_script_param, ":back", 3),
      (assign, "$g_coop_dlg_rep", -1),
      (try_begin),
        (eq, ":kind", coop_talk_trade_prisoners),
        (party_get_slot, ":chosen", _PP, slot_party_coop_sale_troop),
        (assign, ":held", 0),
        (try_begin), (gt, ":chosen", 0), (party_count_prisoners_of_type, ":held", _PP, ":chosen"), (try_end),
        (try_begin),
          (gt, ":held", 0),
          (assign, "$g_coop_dlg_rep", ":chosen"),
          (call_script, "script_coop_talk_prisoner_price", ":chosen"),
          (assign, ":price", reg0),
          (str_store_troop_name, s1, ":chosen"),
          (assign, reg1, ":price"),
        ] + _offer(_ONE, "one") + [
          (try_begin),
            (gt, ":held", 5),
            (store_mul, reg1, ":price", 5),
        ] + _offer(_FIVE, "five") + [
          (try_end),
          (try_begin),
            (gt, ":held", 1),
            (assign, reg2, ":held"),
            (store_mul, reg1, ":price", ":held"),
        ] + _offer(_GROUP, "group") + [
          (try_end),
          (assign, "$g_coop_dlg_rep", -1),
        ] + _offer(_OTHER, "other") + _offer(_DONE, "done", ":back") + [
        (else_try),
          (party_set_slot, _PP, slot_party_coop_sale_troop, 0),
          (party_get_num_prisoner_stacks, ":n", _PP),
          (assign, ":types", 0), (assign, ":men", 0), (assign, ":sum", 0),
          (try_for_range, ":i", 0, ":n"),
            (party_prisoner_stack_get_troop_id, ":troop", _PP, ":i"),
            (neg|troop_is_hero, ":troop"),
            (party_prisoner_stack_get_size, ":size", _PP, ":i"),
            (call_script, "script_coop_talk_prisoner_price", ":troop"),
            (val_mul, reg0, ":size"),
            (val_add, ":sum", reg0), (val_add, ":men", ":size"), (val_add, ":types", 1),
          (try_end),
          (gt, ":types", 0),
          (try_begin),
            (gt, ":types", 1),
            (assign, reg1, ":sum"), (assign, reg2, ":men"),
        ] + _offer(_ALL, "all") + [
          (try_end),
          (assign, ":shown", 0),
          (try_for_range, ":i", 0, ":n"),
            (lt, ":shown", 16), # the rest come up when some of these are gone
            (party_prisoner_stack_get_troop_id, ":troop", _PP, ":i"),
            (neg|troop_is_hero, ":troop"),
            (party_prisoner_stack_get_size, reg2, _PP, ":i"),
            (assign, ":size", reg2),
            (call_script, "script_coop_talk_prisoner_price", ":troop"),
            (assign, reg1, reg0), (assign, reg2, ":size"),
            (str_store_troop_name, s1, ":troop"),
            (assign, "$g_coop_dlg_rep", ":troop"),
        ] + _offer(_TYPE, "type") + [
            (val_add, ":shown", 1),
          (try_end),
          (assign, "$g_coop_dlg_rep", -1),
        ] + _offer(_DONE, "done", ":back") + [
        (try_end),
      (else_try),
        (eq, ":kind", coop_talk_trade_books),
        (assign, ":shown", 0),
        (troop_get_inventory_capacity, ":cap", "$g_coop_dlg_troop"),
        (try_for_range, ":slot", num_equipment_kinds, ":cap"),
          (lt, ":shown", 17),
          (troop_get_inventory_slot, ":item", "$g_coop_dlg_troop", ":slot"),
          (gt, ":item", 0),
          (item_get_type, ":type", ":item"),
          (eq, ":type", itp_type_book),
          (call_script, "script_coop_market_price", _PP, "$current_town", coop_market_buy, ":item", coop_market_goods),
          (assign, reg1, reg0),
          (str_store_item_name, s1, ":item"),
          (assign, "$g_coop_dlg_rep", ":item"),
      ] + _offer(_BOOK, "book") + [
          (val_add, ":shown", 1),
        (try_end),
        (assign, "$g_coop_dlg_rep", -1),
        (gt, ":shown", 0),
      ] + _offer(_DONE, "no_book", ":back") + [
      (try_end),
    ]),

    # INPUT: what he picked. The troop or the item is in $g_coop_dlg_rep. Everything is counted again here.
    ("coop_talk_trade_pick", [
      (store_script_param_1, ":pick"),
      (assign, ":what", "$g_coop_dlg_rep"),
      (try_begin),
        (eq, ":pick", coop_talk_pick_caravan), (assign, "$g_coop_talk_window", coop_talk_win_caravan), # v59
      (else_try),
        (eq, ":pick", _TYPE),
        (party_set_slot, _PP, slot_party_coop_sale_troop, ":what"),
      (else_try),
        (this_or_next|eq, ":pick", _OTHER),
        (eq, ":pick", _DONE),
        (party_set_slot, _PP, slot_party_coop_sale_troop, 0),
      (else_try),
        (is_between, ":pick", _ONE, _ALL + 1),
        (this_or_next|is_between, "$g_coop_dlg_troop", ransom_brokers_begin, ransom_brokers_end),
        (this_or_next|eq, "$g_coop_dlg_troop", "trp_galeas"),
        (eq, "$g_coop_dlg_troop", "trp_ramun_the_slave_trader"),
        (assign, ":men", 0), (assign, ":money", 0),
        (try_begin),
          (eq, ":pick", _ALL),
          (party_get_num_prisoner_stacks, ":n", _PP),
          (try_for_range_backwards, ":i", 0, ":n"),
            (party_prisoner_stack_get_troop_id, ":troop", _PP, ":i"),
            (party_prisoner_stack_get_size, ":size", _PP, ":i"),
            (call_script, "script_coop_talk_sell", ":troop", ":size"),
            (val_add, ":men", reg0), (val_add, ":money", reg1),
          (try_end),
        (else_try),
          (assign, ":size", 1),
          (try_begin), (eq, ":pick", _FIVE), (assign, ":size", 5),
          (else_try), (eq, ":pick", _GROUP), (party_count_prisoners_of_type, ":size", _PP, ":what"), (try_end),
          (call_script, "script_coop_talk_sell", ":what", ":size"),
          (assign, ":men", reg0), (assign, ":money", reg1),
        (try_end),
        (try_begin),
          (gt, ":men", 0),
          (assign, reg1, ":money"), (assign, reg2, ":men"),
      ] + _say("sold") + [
        (else_try),
      ] + _say("not_sold") + [
        (try_end),
      (else_try),
        (eq, ":pick", _BOOK),
        (is_between, "$g_coop_dlg_troop", tavern_booksellers_begin, tavern_booksellers_end),
        (assign, ":done", 0),
        (try_begin),
          (gt, ":what", 0),
          (assign, ":from", -1),
          (troop_get_inventory_capacity, ":cap", "$g_coop_dlg_troop"),
          (try_for_range, ":slot", num_equipment_kinds, ":cap"),
            (eq, ":from", -1),
            (troop_get_inventory_slot, ":item", "$g_coop_dlg_troop", ":slot"),
            (eq, ":item", ":what"),
            (assign, ":from", ":slot"),
          (try_end),
          (ge, ":from", 0),
          (item_get_type, ":type", ":what"),
          (eq, ":type", itp_type_book),
          (call_script, "script_coop_market_price", _PP, "$current_town", coop_market_buy, ":what", coop_market_goods),
          (assign, ":price", reg0),
          (gt, ":price", 0),
          (store_troop_gold, ":gold", _PT),
          (ge, ":gold", ":price"),
          (store_free_inventory_capacity, ":room", _PT),
          (gt, ":room", 0),
          (troop_set_inventory_slot, "$g_coop_dlg_troop", ":from", -1),
          (troop_remove_gold, _PT, ":price"),
          (troop_add_gold, "$g_coop_dlg_troop", ":price"),
          (troop_add_item, _PT, ":what", 0),
          (assign, ":done", 1),
          (str_store_item_name, s1, ":what"),
          (assign, reg1, ":price"),
      ] + _say("bought") + [
        (try_end),
        (eq, ":done", 0),
      ] + _say("not_bought") + [
      (try_end),
    ]),
  ]

coop_v40_strings = [
  ("coop_v40_one", "One {s1} for {reg1} denars."),
  ("coop_v40_five", "Five of them for {reg1} denars."),
  ("coop_v40_group", "All {reg2} of them for {reg1} denars."),
  ("coop_v40_all", "All my prisoners, {reg2} men, for {reg1} denars."),
  ("coop_v40_type", "{s1}: {reg2} men, {reg1} denars each."),
  ("coop_v40_other", "Let me pick someone else."),
  ("coop_v40_done", "That is all for today."),
  ("coop_v40_book", "{s1} for {reg1} denars."),
  ("coop_v40_no_book", "I have seen enough, thank you."),
  ("coop_v40_sold", "You sold {reg2} prisoners for {reg1} denars."),
  ("coop_v40_not_sold", "The sale did not take place. Look at your prisoners and your purse."),
  ("coop_v40_bought", "You bought {s1} for {reg1} denars."),
  ("coop_v40_part_sure", "Your friend will wait in a tavern somewhere. Choose it once more if you mean it."),
  ("coop_v40_parted", "{s1} leaves to look for work in the towns. Look in the taverns if you want your friend back."),
  ("coop_v40_merchant_short", "The merchant has only {reg1} denars left. Nothing was sold. Keep an item or two and try again."),
  ("coop_v40_price_moved", "The price changed while you were looking. Nothing was lost, open the trade once more."),
  ("coop_v40_not_bought", "You have too little money, no room in your bag, or the book is gone."),
]
