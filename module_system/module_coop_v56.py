# -*- coding: utf-8 -*-
# v56. Chaos in Calradia: every town is a kingdom of its own and all of them are at war. A choice for a new world.
#
# The 16 new kingdoms (fac_town_realm_*) stand at the END of the list of factions, behind the bandits. An older save knows
# fewer factions, and the engine loads it as long as the first ones keep their numbers (mbGame::loadFactions of WSE2 1.1.5.8).
# "The kingdoms" of Native is one range from-to. widen() rewrites these ranges when the module is built, so that they
# mean the old range and the new one. In every other world $g_coop_chaos is 0 and nothing touches the new kingdoms.
from header_common import *
from header_operations import *
from header_parties import *
from module_constants import *
from module_coop_constants import *

_FROM, _TO = coop_town_realms_begin, coop_town_realms_end
_BEGINS = (kingdoms_begin, npc_kingdoms_begin)
_ENDS = (kingdoms_end, npc_kingdoms_end)
_FLAGS = neg | this_or_next
try:
  _OPCODE_TYPES = (int, long) # Python 2.7 on Windows stores negated operations as long.
except NameError:
  _OPCODE_TYPES = (int,)
# Arrays with a place for each of the six kingdoms only, and windows of the quick battle: they stay as they are.
_KEEP = ("game_quick_start", "spawn_quick_battle_army", "game_receive_network_message", "multiplayer_fill_available_factions_combo_button",
         "game_custom_battle_designer", "multiplayer_show_factions_list", "faction_note_mesh_for_menu", "faction_note_mesh")


def _code(op):
  return (op[0] if isinstance(op, tuple) and op else op)


def _is_ops(x):
  return isinstance(x, list)


def _widen_ops(ops):
  out, before, chain = [], 0, []
  for k, op in enumerate(ops):
    code = _code(op)
    if isinstance(op, (list, tuple)) and any(isinstance(y, (list, tuple)) for y in op):
      op = _widen(op)
    elif isinstance(op, tuple) and len(op) == 4 and isinstance(code, _OPCODE_TYPES) and op[2] in _BEGINS and op[3] in _ENDS:
      kind, flags = code & ~_FLAGS, code & _FLAGS
      near = [y for x in ops[k + 1:k + 4] if isinstance(x, tuple) for y in x]
      if slot_party_coop_fac_mood in near or slot_faction_morale_of_player_troops in near:
        pass # six places in the memory of a party
      elif kind == is_between:
        chained = before & this_or_next
        if flags & neg:
          if flags & this_or_next: raise ValueError("widen: a negated range at the head of a chain: %r" % (op,))
          out.append((neg | is_between, op[1], _FROM, _TO))
          if chained: out += chain # (a or not old) and (a or not new)
        else:
          out.append((this_or_next | is_between, op[1], _FROM, _TO))
      elif kind in (try_for_range, try_for_range_backwards):
        out.append((code, op[1], op[2], _TO))
        out.append((neg | is_between, op[1], op[3], _FROM))
        out.append((this_or_next | eq, "$g_coop_chaos", 1))
        out.append((lt, op[1], _FROM))
        before = 0
        continue
      elif kind == store_random_in_range:
        out.append(op)
        out += [(try_begin), (eq, "$g_coop_chaos", 1),
                  (store_random_in_range, op[1], 0, 22),
                  (try_begin), (lt, op[1], 6), (val_add, op[1], npc_kingdoms_begin),
                  (else_try), (val_add, op[1], _FROM), (val_sub, op[1], 6), (try_end),
                (try_end)]
        before = 0
        continue
    out.append(op)
    before = code if isinstance(op, tuple) and isinstance(code, _OPCODE_TYPES) else 0
    chain = chain + [op] if before & this_or_next else []
  return out


def _widen(x):
  if isinstance(x, list): return _widen_ops(x)
  if isinstance(x, tuple): return tuple(_widen(y) if isinstance(y, (list, tuple)) else y for y in x)
  return x


def widen(entries):
  """In place: other files of the module hold on to the same list."""
  for k, entry in enumerate(entries):
    if entry[0] not in _KEEP: entries[k] = _widen(entry) if isinstance(entry, tuple) else type(entry)(_widen(tuple(entry)))


# ---------------------------------------------------------------- the campaign server
_T = "trp_temp_array_a"
_REALM, _COUNT = 40000, 41000 # kingdom of a place, how many lords a kingdom has
_all = lambda var: (try_for_range, var, 0, 22) # number of a kingdom, 0..5 Native, 6..21 new
_fac = lambda var, k: [(try_begin), (lt, k, 6), (store_add, var, k, npc_kingdoms_begin), (else_try), (store_add, var, k, _FROM), (val_sub, var, 6), (try_end)]
_NOT_COPIED = ((slot_faction_state, sfs_active), (slot_faction_ai_state, sfai_default), (slot_faction_ai_object, -1), (slot_faction_marshall, -1),
               (slot_faction_has_rebellion_chance, 0), (slot_faction_political_issue, 0), (slot_faction_number_of_parties, 0))

coop_v56_scripts = [
  # New world, the last step of game_start: is it one of these?
  ("coop_chaos_begin", [
    (assign, "$g_coop_chaos", 0), (assign, ":wanted", 0),
    (str_store_module_setting, s60, "@world_kind", "@Coop"),
    (try_begin), (str_is_integer, s60), (str_to_num, ":wanted", s60), (try_end),
    (try_begin),
      (eq, ":wanted", 1), (multiplayer_is_server), (multiplayer_is_campaign),
      (assign, "$g_coop_chaos", 1),
      (call_script, "script_coop_chaos_towns"),
      (call_script, "script_coop_chaos_places"),
      (call_script, "script_coop_chaos_lords"),
      (call_script, "script_coop_chaos_fiefs"),
      (call_script, "script_coop_chaos_war"),
      (str_store_string, s60, "@[COOP] KAOS: 22 sehir kralligi kuruldu."),
      (call_script, "script_coop_server_log"),
    (else_try),
      # New game only. Native keeps all fiefs, rulers and subsequent diplomacy.
      (eq, ":wanted", 2), (multiplayer_is_server), (multiplayer_is_campaign),
      (call_script, "script_coop_chaos_war"),
      (str_store_string, s60, "@[COOP] KALRADYA: alti krallik savasta basladi."),
      (call_script, "script_coop_server_log"),
    (try_end),
  ]),

  # A town of a king keeps his kingdom, every other town gets a new one. Its lord is the ruler.
  ("coop_chaos_towns", [
    (assign, ":next", _FROM),
    (try_for_range, ":town", towns_begin, towns_end),
      (store_faction_of_party, ":old", ":town"), (party_get_slot, ":lord", ":town", slot_town_lord),
      (assign, ":fac", ":old"),
      (try_begin),
        (neg|faction_slot_eq, ":old", slot_faction_leader, ":lord"), (gt, ":lord", 0), (lt, ":next", _TO),
        (assign, ":fac", ":next"), (val_add, ":next", 1),
        (try_for_range, ":slot", 0, 101), (faction_get_slot, ":value", ":old", ":slot"), (faction_set_slot, ":fac", ":slot", ":value"), (try_end),
  ] + [(faction_set_slot, ":fac", slot, value) for slot, value in _NOT_COPIED] + [
        (faction_set_slot, ":fac", slot_faction_leader, ":lord"),
        (try_for_range, ":other", 0, _FROM), # what the old kingdom thought of bandits and common people
          (neg|is_between, ":other", kingdoms_begin, "fac_kingdoms_end"),
          (store_relation, ":value", ":old", ":other"), (set_relation, ":fac", ":other", ":value"),
        (try_end),
        (try_for_range, ":other", coop_kingdoms_begin, coop_kingdoms_end), (set_relation, ":fac", ":other", 0), (try_end),
        (set_relation, ":fac", kingdoms_begin, 0),
      (try_end),
      (faction_set_slot, ":old", slot_faction_marshall, -1),
      (str_store_party_name, s1, ":town"), (str_store_string, s55, "str_coop_v56_realm"),
      (faction_set_name, ":fac", s55), (faction_set_slot, ":fac", slot_faction_coop_name_set, 1), (faction_set_note_available, ":fac", 1),
      (try_begin),
        (ge, ":fac", _FROM),
        (store_sub, ":k", ":fac", _FROM), (assign, ":color", coop_town_realm_colors[0]),
  ] + [i for k, color in enumerate(coop_town_realm_colors) for i in ((try_begin), (eq, ":k", k), (assign, ":color", color), (try_end))] + [
        (faction_set_color, ":fac", ":color"), (faction_set_slot, ":fac", slot_faction_coop_color, ":color"),
      (try_end),
      (store_add, ":slot", _REALM, ":town"), (troop_set_slot, _T, ":slot", ":fac"),
      (store_add, ":slot", _COUNT, ":fac"), (troop_set_slot, _T, ":slot", 0),
    (try_end),
  ]),

  # A castle goes to the nearest town of its old kingdom, a village goes with its castle or town.
  ("coop_chaos_places", [
    (try_for_range, ":center", castles_begin, castles_end),
      (store_faction_of_party, ":old", ":center"), (assign, ":near", 9999999), (assign, ":fac", ":old"),
      (try_for_range, ":town", towns_begin, towns_end),
        (store_faction_of_party, ":its", ":town"), (eq, ":its", ":old"),
        (store_distance_to_party_from_party, ":far", ":center", ":town"), (lt, ":far", ":near"),
        (assign, ":near", ":far"),
        (store_add, ":slot", _REALM, ":town"), (troop_get_slot, ":fac", _T, ":slot"),
      (try_end),
      (store_add, ":slot", _REALM, ":center"), (troop_set_slot, _T, ":slot", ":fac"),
    (try_end),
    (try_for_range, ":center", villages_begin, villages_end),
      (party_get_slot, ":walls", ":center", slot_village_bound_center),
      (store_faction_of_party, ":fac", ":center"),
      (try_begin), (is_between, ":walls", walled_centers_begin, walled_centers_end), (store_add, ":slot", _REALM, ":walls"), (troop_get_slot, ":fac", _T, ":slot"), (try_end),
      (store_add, ":slot", _REALM, ":center"), (troop_set_slot, _T, ":slot", ":fac"),
    (try_end),
  ]),

  # Lords go where their walls are, else where their village is, the rest to the kingdom with the fewest lords.
  ("coop_chaos_lords", [
    (try_for_range, ":round", 0, 3),
      (try_for_range, ":lord", active_npcs_begin, active_npcs_end),
        (troop_slot_eq, ":lord", slot_troop_occupation, slto_kingdom_hero),
        (store_troop_faction, ":old", ":lord"), (is_between, ":old", npc_kingdoms_begin, "fac_coop_kingdom_1"),
        (store_add, ":done", _COUNT + 1000, ":lord"),
        (try_begin), (eq, ":round", 0), (troop_set_slot, _T, ":done", 0), (try_end),
        (troop_slot_eq, _T, ":done", 0),
        (assign, ":fac", -1),
        (try_begin),
          (eq, ":round", 0), # the ruler of a town first, then castles
          (try_for_range_backwards, ":center", walled_centers_begin, walled_centers_end), # towns have the lower numbers and win
            (party_slot_eq, ":center", slot_town_lord, ":lord"), (store_add, ":slot", _REALM, ":center"), (troop_get_slot, ":fac", _T, ":slot"),
          (try_end),
        (else_try),
          (eq, ":round", 1),
          (try_for_range, ":center", villages_begin, villages_end),
            (party_slot_eq, ":center", slot_town_lord, ":lord"), (store_add, ":slot", _REALM, ":center"), (troop_get_slot, ":fac", _T, ":slot"),
          (try_end),
        (else_try),
          (assign, ":few", 9999),
          (try_for_range, ":town", towns_begin, towns_end),
            (store_faction_of_party, ":its", ":town"), (eq, ":its", ":old"), # the places still have their old colours
            (store_add, ":slot", _REALM, ":town"), (troop_get_slot, ":one", _T, ":slot"),
            (store_add, ":slot", _COUNT, ":one"), (troop_get_slot, ":n", _T, ":slot"), (lt, ":n", ":few"),
            (assign, ":few", ":n"), (assign, ":fac", ":one"),
          (try_end),
        (try_end),
        (gt, ":fac", 0),
        (troop_set_slot, _T, ":done", ":fac"),
        (store_add, ":slot", _COUNT, ":fac"), (troop_get_slot, ":n", _T, ":slot"), (val_add, ":n", 1), (troop_set_slot, _T, ":slot", ":n"),
      (try_end),
    (try_end),
    (try_for_range, ":lord", active_npcs_begin, active_npcs_end),
      (troop_slot_eq, ":lord", slot_troop_occupation, slto_kingdom_hero),
      (store_troop_faction, ":old", ":lord"), (is_between, ":old", npc_kingdoms_begin, "fac_coop_kingdom_1"),
      (store_add, ":done", _COUNT + 1000, ":lord"), (troop_get_slot, ":fac", _T, ":done"), (gt, ":fac", 0),
      (troop_set_faction, ":lord", ":fac"), (troop_set_slot, ":lord", slot_troop_original_faction, ":fac"),
      (troop_get_slot, ":party", ":lord", slot_troop_leaded_party),
      (try_begin), (gt, ":party", 0), (party_is_active, ":party"), (party_set_faction, ":party", ":fac"), (try_end),
      (call_script, "script_troop_set_title_according_to_faction", ":lord", ":fac"),
    (try_end),
    (try_for_range, ":lady", kingdom_ladies_begin, kingdom_ladies_end), # with husband, father or brother
      (assign, ":fac", -1),
  ] + [i for slot in (slot_troop_guardian, slot_troop_father, slot_troop_spouse) for i in (
      (troop_get_slot, ":man", ":lady", slot),
      (try_begin), (is_between, ":man", active_npcs_begin, active_npcs_end), (troop_slot_eq, ":man", slot_troop_occupation, slto_kingdom_hero), (store_troop_faction, ":fac", ":man"), (try_end))] + [
      (gt, ":fac", 0),
      (troop_set_faction, ":lady", ":fac"),
    (try_end),
  ]),

  # Now the places. What lies in the land of somebody else goes to a lord of that land who has nothing, or to its ruler.
  ("coop_chaos_fiefs", [
    (try_for_range, ":center", centers_begin, centers_end),
      (store_add, ":slot", _REALM, ":center"), (troop_get_slot, ":fac", _T, ":slot"),
      (is_between, ":fac", npc_kingdoms_begin, _TO),
      (party_set_faction, ":center", ":fac"),
      (party_set_slot, ":center", slot_center_original_faction, ":fac"), (party_set_slot, ":center", slot_center_ex_faction, ":fac"),
      (try_begin),
        (is_between, ":center", villages_begin, villages_end),
        (party_get_slot, ":farmers", ":center", slot_village_farmer_party), (gt, ":farmers", 0), (party_is_active, ":farmers"), (party_set_faction, ":farmers", ":fac"),
      (try_end),
      (party_get_slot, ":lord", ":center", slot_town_lord), (assign, ":his", -1),
      (try_begin), (gt, ":lord", 0), (store_troop_faction, ":his", ":lord"), (try_end),
      (neq, ":his", ":fac"),
      (faction_get_slot, ":new", ":fac", slot_faction_leader),
      (assign, ":found", 0),
      (try_for_range, ":one", active_npcs_begin, active_npcs_end),
        (eq, ":found", 0), (troop_slot_eq, ":one", slot_troop_occupation, slto_kingdom_hero),
        (store_troop_faction, ":its", ":one"), (eq, ":its", ":fac"),
        (assign, ":has", 0),
        (try_for_range, ":other", centers_begin, centers_end), (party_slot_eq, ":other", slot_town_lord, ":one"), (assign, ":has", 1), (try_end),
        (eq, ":has", 0),
        (assign, ":new", ":one"), (assign, ":found", 1),
      (try_end),
      (party_set_slot, ":center", slot_town_lord, ":new"),
      (is_between, ":center", walled_centers_begin, walled_centers_end),
      (troop_get_slot, ":banner", ":new", slot_troop_banner_scene_prop),
      (is_between, ":banner", banner_scene_props_begin, banner_scene_props_end_minus_one),
      (val_sub, ":banner", banner_scene_props_begin), (val_add, ":banner", banner_map_icons_begin), (party_set_banner_icon, ":center", ":banner"),
    (try_end),
    # Who stands in the castle of a stranger now leaves it.
    (try_for_range, ":lord", active_npcs_begin, active_npcs_end),
      (troop_slot_eq, ":lord", slot_troop_occupation, slto_kingdom_hero),
      (troop_get_slot, ":party", ":lord", slot_troop_leaded_party), (gt, ":party", 0), (party_is_active, ":party"),
      (party_get_attached_to, ":at", ":party"), (is_between, ":at", walled_centers_begin, walled_centers_end),
      (store_faction_of_party, ":mine", ":party"), (store_faction_of_party, ":its", ":at"), (neq, ":mine", ":its"),
      (party_detach, ":party"),
      (faction_get_slot, ":ruler", ":mine", slot_faction_leader), (assign, ":home", -1),
      (try_for_range, ":town", towns_begin, towns_end), (party_slot_eq, ":town", slot_town_lord, ":ruler"), (assign, ":home", ":town"), (try_end),
      (ge, ":home", 0), (party_relocate_near_party, ":party", ":home", 2),
    (try_end),
  ]),

  # Everybody against everybody.
  ("coop_chaos_war", [
    (assign, ":count", 6),
    (try_begin), (eq, "$g_coop_chaos", 1), (assign, ":count", 22), (try_end),
    (try_for_range, ":i", 0, ":count"),
  ] + _fac(":a", ":i") + [
      (try_for_range, ":j", 0, ":count"), (lt, ":i", ":j"),
  ] + _fac(":b", ":j") + [
        (faction_slot_eq, ":a", slot_faction_state, sfs_active), (faction_slot_eq, ":b", slot_faction_state, sfs_active),
        (set_relation, ":a", ":b", -40), (set_relation, ":b", ":a", -40),
  ] + [i for base in (slot_faction_truce_days_with_factions_begin, slot_faction_provocation_days_with_factions_begin, slot_faction_war_damage_inflicted_on_factions_begin) for i in (
        (store_sub, ":slot", ":b", kingdoms_begin), (val_add, ":slot", base), (faction_set_slot, ":a", ":slot", 0),
        (store_sub, ":slot", ":a", kingdoms_begin), (val_add, ":slot", base), (faction_set_slot, ":b", ":slot", 0))] + [
      (try_end),
      (call_script, "script_update_faction_notes", ":a"),
    (try_end),
    (try_for_range, ":center", centers_begin, centers_end), (call_script, "script_update_center_notes", ":center"), (try_end),
  ]),

  # A ruler of a town is no Native king, his title has to be told. Both sides. INPUT: troop, kingdom. OUTPUT: his name is set
  ("coop_chaos_title", [
    (store_script_param, ":troop", 1), (store_script_param, ":fac", 2),
    (try_begin),
      (eq, "$g_coop_chaos", 1), (is_between, ":fac", _FROM, _TO), (faction_slot_eq, ":fac", slot_faction_leader, ":troop"),
      (str_store_troop_name_plural, s0, ":troop"), (troop_get_type, ":woman", ":troop"),
      (str_store_string, s1, "str_coop_v56_king"), (try_begin), (eq, ":woman", 1), (str_store_string, s1, "str_coop_v56_queen"), (try_end),
      (troop_set_name, ":troop", s1),
      (troop_get_slot, ":party", ":troop", slot_troop_leaded_party),
      (multiplayer_is_server), (gt, ":party", 0), (party_is_active, ":party"),
      (str_store_troop_name, s5, ":troop"), (party_set_name, ":party", "str_s5_s_party"),
    (try_end),
  ]),

  # Names and colours of these kingdoms. INPUT: player
  ("coop_chaos_names", [
    (store_script_param, ":player", 1),
    (try_begin),
      (eq, "$g_coop_chaos", 1),
      _all(":k"),
  ] + _fac(":fac", ":k") + [
        (faction_slot_eq, ":fac", slot_faction_coop_name_set, 1),
        (str_store_faction_name, s55, ":fac"), (faction_get_color, ":color", ":fac"),
        (multiplayer_message_init, coop_msg_reg), (multiplayer_message_put_int, coop_msg_reg, 0, coop_bits_wse2_pad),
        (multiplayer_message_put_int, coop_msg_reg, ":fac", 16), (multiplayer_message_put_string, coop_msg_reg, s55), (multiplayer_message_put_int, coop_msg_reg, ":color", 24),
        (multiplayer_send_composite_message_to_player, ":player", coop_ev_s2c_kingdom_name, coop_msg_reg),
      (try_end),
    (try_end),
  ]),

  # Saves up to v55 kept three rows of a faction 25 places apart. 39 kingdoms need more. Runs before anything reads them.
  ("coop_faction_rows_move", [
    (try_begin),
      (faction_slot_eq, "fac_kingdom_1", slot_faction_coop_rows_wide, 0),
      (try_begin),
        (faction_slot_eq, "fac_kingdom_1", slot_faction_coop_arrays_moved, 1), # not a new world
        (try_for_range, ":fac", kingdoms_begin, "fac_kingdoms_end"),
          (try_for_range, ":i", 0, 23),
  ] + [i for old, new in ((220, slot_faction_truce_days_with_factions_begin), (245, slot_faction_provocation_days_with_factions_begin), (270, slot_faction_war_damage_inflicted_on_factions_begin)) for i in (
            (store_add, ":slot", ":i", old), (faction_get_slot, ":value", ":fac", ":slot"), (store_add, ":slot", ":i", new), (faction_set_slot, ":fac", ":slot", ":value"))] + [
          (try_end),
        (try_end),
      (try_end),
      (faction_set_slot, "fac_kingdom_1", slot_faction_coop_rows_wide, 1),
    (try_end),
  ]),
]

coop_v56_strings = [
  ("coop_v56_realm", "Kingdom of {s1}"),
  ("coop_v56_king", "King {s0}"),
  ("coop_v56_queen", "Queen {s0}"),
]
