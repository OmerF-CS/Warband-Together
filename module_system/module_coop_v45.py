# -*- coding: utf-8 -*-
# v45. Append only: the order of the scripts must not change.
# Two people and a table: raising a cup together, arm wrestling, a drinking contest. The scene server decides, J is counted here.
from header_common import *
from header_operations import *
from header_presentations import *
from header_troops import *
from header_triggers import *
from module_constants import *
from module_coop_constants import *
from module_coop_v44 import _put, _get, _head, L, _zero

_two = lambda a, b: [(eq, a, b)]
_alive = lambda a: [(ge, a, 0), (agent_is_active, a), (agent_is_alive, a)]

_people = [
  # INPUT: to (player or -1), line, value, two agents. s1 the first, s2 the second. Players go as names, others as troops.
  ("coop_btl_say_two", [
    (store_script_param, ":to", 1), (store_script_param, ":line", 2), (store_script_param, ":value", 3),
    (store_script_param, ":a", 4), (store_script_param, ":b", 5),
    (call_script, "script_coop_btl_agent_name", ":a"), (assign, ":ta", reg0), (str_store_string_reg, s53, s51),
    (call_script, "script_coop_btl_agent_name", ":b"), (assign, ":tb", reg0), (str_store_string_reg, s54, s51),
    (try_for_players, ":player", 1),
      (this_or_next|eq, ":to", -1), (eq, ":to", ":player"),
      (player_is_active, ":player"),
  ] + _head + [
      _put(5, 4), _put(":line", 6), _put(":value", 12), _put(":ta", 16), _put(":tb", 16),
      (multiplayer_message_put_string, coop_msg_reg, s53), (multiplayer_message_put_string, coop_msg_reg, s54),
      (multiplayer_send_composite_message_to_player, ":player", coop_ev_btl_s2c_act, coop_msg_reg),
    (try_end),
  ]),
  # OUTPUT: s51 the name of a player and reg0 = 0, or "-" and reg0 = the troop
  ("coop_btl_agent_name", [
    (store_script_param_1, ":agent"),
    (str_store_string, s51, "@-"), (assign, ":troop", 0),
    (try_begin),
      (ge, ":agent", 0), (agent_is_active, ":agent"),
      (try_begin),
        (agent_is_non_player, ":agent"), (agent_get_troop_id, ":troop", ":agent"),
      (else_try),
        (agent_get_player_id, ":player", ":agent"), (player_get_unique_id, reg22, ":player"),
        (str_store_string, s52, "@pl_{reg22}_name"), (str_store_string, s51, "@?"),
        (dict_get_str, s51, "$g_coop_btl_dict", s52, s51),
      (try_end),
    (try_end),
    (assign, reg0, ":troop"),
  ]),

  # OUTPUT: reg0 = strength
  ("coop_btl_agent_strength", [
    (store_script_param_1, ":agent"),
    (try_begin),
      (agent_is_non_player, ":agent"), (agent_get_troop_id, ":troop", ":agent"), (store_attribute_level, ":str", ":troop", ca_strength),
    (else_try),
      (agent_get_player_id, ":player", ":agent"), (player_get_unique_id, reg22, ":player"),
      (str_store_string, s52, "@pl_{reg22}_str"), (dict_get_int, ":str", "$g_coop_btl_dict", s52, 10),
    (try_end),
    (val_clamp, ":str", 3, 41),
    (assign, reg0, ":str"),
  ]),

  # Who stands nearest and is free for it? INPUT: agent. OUTPUT: reg0 = agent or -1
  ("coop_btl_partner", [
    (store_script_param_1, ":me"),
    (set_fixed_point_multiplier, 100),
    (assign, ":who", -1), (assign, ":near", 250),
    (agent_get_position, pos50, ":me"),
    (try_for_agents, ":other"),
      (neq, ":other", ":me"),
      (agent_is_active, ":other"), (agent_is_alive, ":other"), (agent_is_human, ":other"),
      (agent_slot_eq, ":other", slot_agent_coop_con_kind, 0), (neg|agent_slot_eq, ":other", slot_agent_coop_act, coop_act_role),
      (agent_get_troop_id, ":troop", ":other"),
      (this_or_next|neg|agent_is_non_player, ":other"), (troop_is_hero, ":troop"), # guards stay at their post
      (agent_get_position, pos51, ":other"), (get_distance_between_positions, ":far", pos50, pos51), (lt, ":far", ":near"),
      (position_get_z, ":z", pos50), (position_get_z, ":oz", pos51), (val_sub, ":z", ":oz"), (is_between, ":z", -70, 71),
      (assign, ":near", ":far"), (assign, ":who", ":other"),
    (try_end),
    (assign, reg0, ":who"),
  ]),

  # Both turn to each other, the second one steps up to the first. INPUT: agent, agent, cm. pos51/pos52: their places
  ("coop_btl_face", [
    (store_script_param, ":a", 1), (store_script_param, ":b", 2), (store_script_param, ":far", 3),
    (set_fixed_point_multiplier, 100),
    (call_script, "script_coop_agent_goal", ":b"), (copy_position, pos53, pos50), (call_script, "script_coop_agent_goal", ":a"),
    (position_get_x, ":x", pos50), (position_get_y, ":y", pos50), (position_get_z, ":z", pos50),
    (position_get_x, ":dx", pos53), (position_get_y, ":dy", pos53),
    (val_sub, ":dx", ":x"), (val_sub, ":dy", ":y"),
    (try_begin), (eq, ":dx", 0), (eq, ":dy", 0), (assign, ":dy", 1), (try_end),
    (val_mul, ":dx", -1), (store_atan2, ":rot", ":dx", ":dy"), (val_div, ":rot", 100), # +y is forward
    (init_position, pos51), (position_set_x, pos51, ":x"), (position_set_y, pos51, ":y"), (position_set_z, pos51, ":z"), (position_rotate_z, pos51, ":rot"),
    (copy_position, pos52, pos51), (position_move_y, pos52, ":far"), (position_rotate_z, pos52, 180),
  ]),

  # His place now is the one he goes back to. INPUT: agent
  ("coop_btl_keep_place", [
    (store_script_param_1, ":agent"),
    (set_fixed_point_multiplier, 100),
    (call_script, "script_coop_agent_goal", ":agent"),
    (position_get_x, ":x", pos50), (position_get_y, ":y", pos50), (position_get_z, ":z", pos50), (position_get_rotation_around_z, ":rot", pos50),
    (agent_set_slot, ":agent", slot_agent_coop_back_x, ":x"), (agent_set_slot, ":agent", slot_agent_coop_back_y, ":y"),
    (agent_set_slot, ":agent", slot_agent_coop_back_z, ":z"), (agent_set_slot, ":agent", slot_agent_coop_back_rot, ":rot"),
  ]),
]


_ask = [
  # Scene server, message 144 with 8, 9 or 10. INPUT: player, agent, what, kind of the scene
  ("coop_btl_ask", [
    (store_script_param, ":player", 1), (store_script_param, ":agent", 2), (store_script_param, ":what", 3), (store_script_param, ":kind", 4),
    (store_application_time, ":now"),
    (assign, ":drinks", 0),
    (try_begin), (neq, ":what", coop_act_wrestle), (assign, ":drinks", 1), (try_end),
    (try_begin), # not in the middle of the ceremony
      (eq, "$g_coop_btl_wedding", 1), (neq, "$g_coop_btl_wed", 6),
    (else_try),
      (eq, ":drinks", 1), (neq, ":kind", coop_scene_tavern), (neq, ":kind", coop_scene_castle), (neq, ":kind", coop_scene_wedding),
      (call_script, "script_coop_btl_say", ":player", L["no_food"], 0),
    (else_try), # he says yes to somebody
      (agent_slot_eq, ":agent", slot_agent_coop_ask_kind, ":what"), (agent_slot_ge, ":agent", slot_agent_coop_ask_till, ":now"),
      (agent_get_slot, ":who", ":agent", slot_agent_coop_ask_who),
  ] + _alive(":who") + [
      (agent_slot_eq, ":who", slot_agent_coop_con_kind, 0), (neg|agent_slot_eq, ":who", slot_agent_coop_act, coop_act_role),
      (set_fixed_point_multiplier, 100),
      (agent_get_position, pos50, ":agent"), (agent_get_position, pos51, ":who"), (get_distance_between_positions, ":far", pos50, pos51), (le, ":far", 350),
      (agent_set_slot, ":agent", slot_agent_coop_ask_kind, 0),
      (call_script, "script_coop_btl_together", ":who", ":agent", ":what"),
    (else_try),
      (call_script, "script_coop_btl_partner", ":agent"), (assign, ":who", reg0),
      (try_begin),
        (lt, ":who", 0), (call_script, "script_coop_btl_say", ":player", L["nobody"], 0),
      (else_try),
        (agent_is_non_player, ":who"),
        (agent_get_troop_id, ":troop", ":who"), (troop_get_type, ":woman", ":troop"), (val_mod, ":woman", 2),
        (try_begin),
          (eq, ":woman", 1), (neq, ":what", coop_act_toast), (call_script, "script_coop_btl_say_two", ":player", L["declined"], 0, ":agent", ":who"),
        (else_try),
          (call_script, "script_coop_btl_together", ":agent", ":who", ":what"),
        (try_end),
      (else_try),
        (agent_set_slot, ":who", slot_agent_coop_ask_kind, ":what"), (agent_set_slot, ":who", slot_agent_coop_ask_who, ":agent"),
        (store_add, ":till", ":now", coop_ask_ms), (agent_set_slot, ":who", slot_agent_coop_ask_till, ":till"),
        (assign, ":line", L["ask_toast"]),
        (try_begin), (eq, ":what", coop_act_wrestle), (assign, ":line", L["ask_wrestle"]), (else_try), (eq, ":what", coop_act_contest), (assign, ":line", L["ask_drink"]), (try_end),
        (agent_get_player_id, ":other", ":who"),
        (call_script, "script_coop_btl_say_two", ":other", ":line", 0, ":agent", ":who"),
        (call_script, "script_coop_btl_say_two", ":player", L["asked"], 0, ":agent", ":who"),
      (try_end),
    (try_end),
  ]),

  # The two have agreed. INPUT: who asked, who said yes, what
  ("coop_btl_together", [
    (store_script_param, ":a", 1), (store_script_param, ":b", 2), (store_script_param, ":what", 3),
    (try_begin),
      (eq, ":what", coop_act_toast),
      (assign, ":sitting", 0),
      (try_begin), (this_or_next|agent_slot_ge, ":a", slot_agent_coop_act_seat, 1), (agent_slot_ge, ":b", slot_agent_coop_act_seat, 1), (assign, ":sitting", 1), (try_end),
      (try_begin), # who stands turns to the other, who sits stays at the table
        (eq, ":sitting", 0), (call_script, "script_coop_btl_face", ":a", ":b", 115), (assign, ":place", 1),
        (call_script, "script_coop_btl_keep_place", ":a"), (call_script, "script_coop_btl_keep_place", ":b"),
        (copy_position, pos57, pos52),
        (call_script, "script_coop_btl_cup", ":a", 1),
        (copy_position, pos51, pos57),
        (call_script, "script_coop_btl_cup", ":b", 1),
      (else_try),
        (call_script, "script_coop_btl_act_do", ":a", coop_act_drink), (call_script, "script_coop_btl_act_do", ":b", coop_act_drink),
      (try_end),
      (call_script, "script_coop_btl_pay_drinks", ":a", 3), (call_script, "script_coop_btl_pay_drinks", ":b", 3),
      (call_script, "script_coop_btl_say_two", -1, L["toast"], 0, ":a", ":b"),
    (else_try),
      (try_begin), (agent_slot_ge, ":a", slot_agent_coop_act_seat, 1), (call_script, "script_coop_btl_act_stop", ":a"), (try_end),
      (try_begin), (agent_slot_ge, ":b", slot_agent_coop_act_seat, 1), (call_script, "script_coop_btl_act_stop", ":b"), (try_end),
      (call_script, "script_coop_btl_keep_place", ":a"), (call_script, "script_coop_btl_keep_place", ":b"),
      (store_application_time, ":from"), (val_add, ":from", coop_con_ready_ms),
      (try_for_range, ":k", 0, 2),
        (assign, ":one", ":a"), (assign, ":other", ":b"), (try_begin), (eq, ":k", 1), (assign, ":one", ":b"), (assign, ":other", ":a"), (try_end),
        (agent_set_slot, ":one", slot_agent_coop_con_kind, ":what"), (agent_set_slot, ":one", slot_agent_coop_con_with, ":other"),
        (store_sub, ":lead", 1, ":k"), (agent_set_slot, ":one", slot_agent_coop_con_lead, ":lead"),
        (agent_set_slot, ":one", slot_agent_coop_con_bar, 0), (agent_set_slot, ":one", slot_agent_coop_con_cups, 0), (agent_set_slot, ":one", slot_agent_coop_con_gulp, 0),
        (agent_set_slot, ":one", slot_agent_coop_con_wait, 0), (agent_set_slot, ":one", slot_agent_coop_con_from, ":from"), (agent_set_slot, ":one", slot_agent_coop_con_last, 0),
        (agent_set_slot, ":one", slot_agent_coop_con_pose, -1), (agent_set_slot, ":one", slot_agent_coop_ask_kind, 0),
        (agent_set_slot, ":one", slot_agent_coop_act_seat, 3), # held for the contest, act_stop brings him back
      (try_end),
      (assign, ":far", coop_con_far), (assign, ":line", L["ready_wrestle"]),
      (try_begin),
        (eq, ":what", coop_act_contest), (assign, ":far", 130), (assign, ":line", L["ready_drink"]),
        (call_script, "script_coop_btl_pay_drinks", ":a", 4), (call_script, "script_coop_btl_pay_drinks", ":b", 4),
      (try_end),
      (call_script, "script_coop_btl_face", ":a", ":b", ":far"), (copy_position, pos57, pos52),
      (call_script, "script_coop_btl_con_pose", ":a", ":what", 2, 1),
      (copy_position, pos51, pos57),
      (call_script, "script_coop_btl_con_pose", ":b", ":what", 2, 1),
      (try_for_range, ":k", 0, 2),
        (assign, ":one", ":a"), (try_begin), (eq, ":k", 1), (assign, ":one", ":b"), (try_end),
        (neg|agent_is_non_player, ":one"), (agent_get_player_id, ":player", ":one"),
        (call_script, "script_coop_btl_say_two", ":player", ":line", 0, ":a", ":b"),
      (try_end),
    (try_end),
  ]),

  # He drinks standing. INPUT: agent, 1 = at pos51
  ("coop_btl_cup", [
    (store_script_param, ":agent", 1), (store_script_param, ":place", 2),
    (call_script, "script_coop_btl_thing_take", "spr_coop_cup"), (assign, ":prop", reg0),
    (agent_set_slot, ":agent", slot_agent_coop_act_seat, 3),
    (call_script, "script_coop_btl_pose", ":agent", coop_act_drink, "anim_coop_stand_drink", 0, 1, ":place", ":prop", 4900),
  ]),

  # Only players pay. INPUT: agent, 3 one cup, 4 a contest
  ("coop_btl_pay_drinks", [
    (store_script_param, ":agent", 1), (store_script_param, ":what", 2),
    (try_begin),
      (neg|agent_is_non_player, ":agent"), (agent_get_player_id, ":player", ":agent"),
      (call_script, "script_coop_btl_tell_campaign", ":player", coop_center_act_meal, ":what"),
    (try_end),
  ]),
]


_contest = [
  # INPUT: agent, contest, 0..4 how well he does (2 = even), 1 = pos51 is his place
  ("coop_btl_con_pose", [
    (store_script_param, ":agent", 1), (store_script_param, ":what", 2), (store_script_param, ":level", 3), (store_script_param, ":place", 4),
    (try_begin),
      (neg|agent_slot_eq, ":agent", slot_agent_coop_con_pose, ":level"),
      (agent_set_slot, ":agent", slot_agent_coop_con_pose, ":level"),
      (assign, ":prop", 0),
      (try_begin),
        (eq, ":what", coop_act_wrestle), (store_add, ":anim", "anim_coop_wrestle_0", ":level"),
      (else_try),
        (assign, ":anim", "anim_coop_stand_drink"),
        (agent_get_slot, ":prop", ":agent", slot_agent_coop_act_prop),
        (try_begin), (eq, ":prop", 0), (call_script, "script_coop_btl_thing_take", "spr_coop_cup"), (assign, ":prop", reg0), (try_end),
      (try_end),
      (call_script, "script_coop_btl_pose", ":agent", coop_act_contest, ":anim", 0, 1, ":place", ":prop", 0),
    (try_end),
  ]),

  # He pressed J. INPUT: agent, how often
  ("coop_btl_con_press", [
    (store_script_param, ":agent", 1), (store_script_param, ":times", 2),
    (store_application_time, ":now"),
    (try_begin),
      (agent_get_slot, ":what", ":agent", slot_agent_coop_con_kind), (gt, ":what", 0),
      (agent_get_slot, ":from", ":agent", slot_agent_coop_con_from), (ge, ":now", ":from"),
      (agent_get_slot, ":other", ":agent", slot_agent_coop_con_with),
  ] + _alive(":other") + [
      (val_clamp, ":times", 0, 4), (gt, ":times", 0),
      (call_script, "script_coop_btl_agent_strength", ":agent"), (assign, ":str", reg0),
      (try_begin),
        (eq, ":what", coop_act_wrestle),
        (store_div, ":push", ":str", 2), (val_add, ":push", 30), (val_mul, ":push", ":times"), # 10 strength: 35, 30 strength: 45 for each press
        (store_sub, ":spent", ":now", ":from"),
        (try_begin), (ge, ":spent", 8000), (val_mul, ":push", 2), (try_end), # it does not last for ever
        (assign, ":lead", ":agent"),
        (try_begin), (agent_slot_eq, ":agent", slot_agent_coop_con_lead, 0), (assign, ":lead", ":other"), (val_mul, ":push", -1), (try_end),
        (agent_get_slot, ":bar", ":lead", slot_agent_coop_con_bar), (val_add, ":bar", ":push"), (val_clamp, ":bar", -1000, 1001),
        (agent_set_slot, ":lead", slot_agent_coop_con_bar, ":bar"),
      (else_try),
        (agent_get_slot, ":gulp", ":agent", slot_agent_coop_con_gulp),
        (try_begin),
          (neg|agent_slot_ge, ":agent", slot_agent_coop_con_wait, ":now"),
          (store_div, ":push", ":str", 5), (val_add, ":push", 8), (val_mul, ":push", ":times"), (val_add, ":gulp", ":push"),
          (try_begin),
            (ge, ":gulp", 100), (assign, ":gulp", 0),
            (agent_get_slot, ":cups", ":agent", slot_agent_coop_con_cups), (val_add, ":cups", 1), (val_min, ":cups", coop_con_cups), (agent_set_slot, ":agent", slot_agent_coop_con_cups, ":cups"),
            (store_add, ":wait", ":now", coop_con_fill_ms), (agent_set_slot, ":agent", slot_agent_coop_con_wait, ":wait"),
          (try_end),
        (else_try), # he does not wait for the jug
          (store_mul, ":push", ":times", 5), (val_sub, ":gulp", ":push"), (val_max, ":gulp", -30),
        (try_end),
        (agent_set_slot, ":agent", slot_agent_coop_con_gulp, ":gulp"),
      (try_end),
    (try_end),
  ]),

  # Four times a second
  ("coop_btl_con_tick", [
    (try_begin),
      (multiplayer_is_server), (neg|multiplayer_is_campaign), (eq, "$g_coop_btl_mode", 1), (gt, "$g_coop_btl_dict", 0),
      (store_application_time, ":now"),
      (try_for_agents, ":a"),
        (agent_is_active, ":a"), (agent_slot_ge, ":a", slot_agent_coop_con_kind, 1),
        (agent_get_slot, ":what", ":a", slot_agent_coop_con_kind), (agent_get_slot, ":b", ":a", slot_agent_coop_con_with),
        (assign, ":there", 0),
        (try_begin),
  ] + _alive(":a") + _alive(":b") + [
          (neg|agent_slot_eq, ":a", slot_agent_coop_act, coop_act_role), (neg|agent_slot_eq, ":b", slot_agent_coop_act, coop_act_role),
          (agent_slot_eq, ":b", slot_agent_coop_con_kind, ":what"), (agent_slot_eq, ":b", slot_agent_coop_con_with, ":a"), (assign, ":there", 1),
        (try_end),
        (try_begin), # the other one is gone
          (eq, ":there", 0),
          (agent_set_slot, ":a", slot_agent_coop_con_kind, 0),
          (try_begin), (agent_is_alive, ":a"), (call_script, "script_coop_btl_con_screen", ":a", 0, 0, 0, 0), (neg|agent_slot_eq, ":a", slot_agent_coop_act, coop_act_role), (call_script, "script_coop_btl_act_stop", ":a"), (try_end),
        (else_try),
          (agent_slot_eq, ":a", slot_agent_coop_con_lead, 1),
          (agent_get_slot, ":from", ":a", slot_agent_coop_con_from), (store_sub, ":spent", ":now", ":from"),
          (try_begin), # those who are not players
            (ge, ":spent", 0),
            (try_for_range, ":k", 0, 2),
              (assign, ":one", ":a"), (try_begin), (eq, ":k", 1), (assign, ":one", ":b"), (try_end),
              (agent_is_non_player, ":one"),
              (store_random_in_range, ":times", 1, 3),
              (try_begin), (eq, ":what", coop_act_contest), (agent_slot_ge, ":one", slot_agent_coop_con_wait, ":now"), (assign, ":times", 0), (try_end),
              (call_script, "script_coop_btl_con_press", ":one", ":times"),
            (try_end),
          (try_end),
          (agent_get_slot, ":bar", ":a", slot_agent_coop_con_bar),
          (assign, ":won", -1), # 0 a, 1 b, 2 draw
          (try_begin),
            (eq, ":what", coop_act_wrestle),
            (store_sub, ":left", coop_con_wrestle_ms, ":spent"),
            (try_begin), (ge, ":bar", 1000), (assign, ":won", 0), (else_try), (le, ":bar", -1000), (assign, ":won", 1),
            (else_try),
              (le, ":left", 0),
              (try_begin), (gt, ":bar", 60), (assign, ":won", 0), (else_try), (lt, ":bar", -60), (assign, ":won", 1), (else_try), (assign, ":won", 2), (try_end),
            (try_end),
            (store_add, ":level", ":bar", 1000), (val_mul, ":level", 5), (val_div, ":level", 2001),
            (call_script, "script_coop_btl_con_pose", ":a", ":what", ":level", 0),
            (store_sub, ":level", 4, ":level"), (call_script, "script_coop_btl_con_pose", ":b", ":what", ":level", 0),
            (store_add, ":mine", ":bar", 1000), (store_sub, ":theirs", 2000, ":mine"),
          (else_try),
            (store_sub, ":left", coop_con_drink_ms, ":spent"),
            (agent_get_slot, ":mine", ":a", slot_agent_coop_con_cups), (agent_get_slot, ":theirs", ":b", slot_agent_coop_con_cups),
            (val_mul, ":mine", 100), (val_mul, ":theirs", 100),
            (agent_get_slot, ":gulp", ":a", slot_agent_coop_con_gulp), (val_max, ":gulp", 0), (val_add, ":mine", ":gulp"),
            (agent_get_slot, ":gulp", ":b", slot_agent_coop_con_gulp), (val_max, ":gulp", 0), (val_add, ":theirs", ":gulp"),
            (store_mul, ":goal", coop_con_cups, 100),
            (try_begin), (ge, ":mine", ":goal"), (ge, ":theirs", ":goal"), (assign, ":won", 2),
            (else_try), (ge, ":mine", ":goal"), (assign, ":won", 0), (else_try), (ge, ":theirs", ":goal"), (assign, ":won", 1),
            (else_try),
              (le, ":left", 0),
              (try_begin), (gt, ":mine", ":theirs"), (assign, ":won", 0), (else_try), (gt, ":theirs", ":mine"), (assign, ":won", 1), (else_try), (assign, ":won", 2), (try_end),
            (try_end),
          (try_end),
          (try_begin),
            (ge, ":won", 0), (call_script, "script_coop_btl_con_end", ":a", ":b", ":what", ":won"),
          (else_try),
            (assign, ":phase", 2), (assign, ":clock", ":left"),
            (try_begin), (lt, ":spent", 0), (assign, ":phase", 1), (store_mul, ":clock", ":spent", -1), (try_end),
            (val_add, ":clock", 999), (val_div, ":clock", 1000), (val_clamp, ":clock", 0, 100), (val_mul, ":what", 16), (val_add, ":phase", ":what"),
            (call_script, "script_coop_btl_con_screen", ":a", ":phase", ":mine", ":theirs", ":clock"),
            (call_script, "script_coop_btl_con_screen", ":b", ":phase", ":theirs", ":mine", ":clock"),
          (try_end),
        (try_end),
      (try_end),
    (try_end),
  ]),

  # What he sees of it. INPUT: agent, phase + 16 * contest (0 = off), his, theirs, seconds
  ("coop_btl_con_screen", [
    (store_script_param, ":agent", 1), (store_script_param, ":phase", 2), (store_script_param, ":mine", 3), (store_script_param, ":theirs", 4), (store_script_param, ":clock", 5),
    (try_begin),
      (neg|agent_is_non_player, ":agent"), (agent_get_player_id, ":player", ":agent"), (ge, ":player", 0), (player_is_active, ":player"),
      (assign, ":fill", 0),
      (try_begin), (store_application_time, ":now"), (agent_slot_ge, ":agent", slot_agent_coop_con_wait, ":now"), (assign, ":fill", 1), (try_end),
  ] + _head + [
      _put(4, 4), _put(":phase", 8), _put(":mine", 11), _put(":theirs", 11), _put(":clock", 8), _put(":fill", 1),
      (multiplayer_send_composite_message_to_player, ":player", coop_ev_btl_s2c_act, coop_msg_reg),
    (try_end),
  ]),

  # INPUT: two agents, contest, 0 the first won, 1 the second, 2 nobody
  ("coop_btl_con_end", [
    (store_script_param, ":a", 1), (store_script_param, ":b", 2), (store_script_param, ":what", 3), (store_script_param, ":won", 4),
    (try_for_range, ":k", 0, 2),
      (assign, ":one", ":a"), (try_begin), (eq, ":k", 1), (assign, ":one", ":b"), (try_end),
      (agent_set_slot, ":one", slot_agent_coop_con_kind, 0),
      (call_script, "script_coop_btl_con_screen", ":one", 0, 0, 0, 0),
      (call_script, "script_coop_btl_act_stop", ":one"),
    (try_end),
    (assign, ":winner", ":a"), (assign, ":loser", ":b"),
    (try_begin), (eq, ":won", 1), (assign, ":winner", ":b"), (assign, ":loser", ":a"), (try_end),
    (try_begin),
      (eq, ":won", 2),
      (call_script, "script_coop_btl_act_do", ":a", coop_act_bow), (call_script, "script_coop_btl_act_do", ":b", coop_act_bow),
      (call_script, "script_coop_btl_say_two", -1, L["draw"], 0, ":a", ":b"),
    (else_try),
      (call_script, "script_coop_btl_act_do", ":winner", coop_act_cheer),
      (call_script, "script_coop_btl_applause", ":winner", ":loser"), # v46
      (try_begin),
        (eq, ":what", coop_act_contest), # he slides to the floor and stays there until he feels like getting up
        (call_script, "script_coop_btl_keep_place", ":loser"), (agent_get_position, pos51, ":loser"),
        (agent_set_slot, ":loser", slot_agent_coop_act_seat, 2),
        (try_begin), (agent_is_non_player, ":loser"), (agent_set_slot, ":loser", slot_agent_coop_act_seat, 3), (try_end), # a lord does not sit there all night
        (call_script, "script_coop_btl_pose", ":loser", coop_act_sit, "anim_coop_slump", 0, 1, 1, 0, 8000),
        (call_script, "script_coop_btl_say_two", -1, L["won_drink"], 0, ":winner", ":loser"),
      (else_try),
        (call_script, "script_coop_btl_act_do", ":loser", coop_act_bow),
        (call_script, "script_coop_btl_say_two", -1, L["won_wrestle"], 0, ":winner", ":loser"),
      (try_end),
      (neg|agent_is_non_player, ":winner"), (agent_get_player_id, ":player", ":winner"),
      (assign, ":lord", 0), (try_begin), (agent_is_non_player, ":loser"), (agent_get_troop_id, ":lord", ":loser"), (try_end),
      (call_script, "script_coop_btl_tell_campaign", ":player", coop_center_act_contest, ":lord"),
    (try_end),
  ]),
]


_camp = [
  # Campaign: he won. INPUT: party, character, the one he beat (0 = a player). OUTPUT: reg0 = 1, reg1 = the lord who respects him now
  ("coop_contest_told", [
    (store_script_param, ":party", 1), (store_script_param, ":actor", 2), (store_script_param, ":lord", 3),
    (assign, ":respect", 0),
    (store_current_hours, ":day"), (val_div, ":day", 24), (val_add, ":day", 1),
    (try_begin), # once a day, nobody becomes a friend of every lord in one evening
      (neg|party_slot_eq, ":party", slot_party_coop_contest_day, ":day"),
      (party_set_slot, ":party", slot_party_coop_contest_day, ":day"),
      (call_script, "script_coop_party_cheer", ":party", 3),
      (is_between, ":lord", active_npcs_begin, active_npcs_end), (troop_slot_eq, ":lord", slot_troop_occupation, slto_kingdom_hero),
      (call_script, "script_troop_change_relation_with_troop", ":lord", ":actor", 1),
      (assign, ":respect", ":lord"),
    (try_end),
    (assign, reg0, 1), (assign, reg1, ":respect"),
  ]),
]


_client = [
  # The rest of message 145. INPUT: type
  ("coop_client_act_more", [
    (store_script_param_1, ":type"),
    (try_begin),
      (eq, ":type", 4),
      _get("$g_coop_con_phase", 8), _get("$g_coop_con_mine", 11), _get("$g_coop_con_theirs", 11), _get("$g_coop_con_clock", 8), _get("$g_coop_con_fill", 1),
      (try_begin),
        (gt, "$g_coop_con_phase", 0), (neg|is_presentation_active, "prsnt_coop_contest"), (start_presentation, "prsnt_coop_contest"),
      (try_end),
    (else_try),
      (eq, ":type", 5),
      _get(":line", 6), _get(reg1, 12), _get(":ta", 16), _get(":tb", 16), (multiplayer_cur_message_get_string, s53), (multiplayer_cur_message_get_string, s54),
      (try_begin), (gt, ":ta", 0), (str_store_troop_name, s1, ":ta"), (else_try), (str_store_string_reg, s1, s53), (try_end),
      (try_begin), (gt, ":tb", 0), (str_store_troop_name, s2, ":tb"), (else_try), (str_store_string_reg, s2, s54), (try_end),
      (is_between, ":line", 0, len(L)),
      (call_script, "script_coop_client_line", ":line"),
    (else_try),
      (eq, ":type", 6), (call_script, "script_coop_client_chess_recv"), # v55
    (try_end),
  ]),

  # Every frame of a shared scene: J is counted and told four times a second.
  ("coop_client_con_keys", [
    (try_begin),
      (gt, "$g_coop_con_phase", 0),
      (try_begin), (key_clicked, key_j), (val_add, "$g_coop_con_hits", 1), (try_end),
      (store_application_time, ":now"), (store_sub, ":spent", ":now", "$g_coop_con_ms"),
      (neg|is_between, ":spent", 0, 250),
      (assign, "$g_coop_con_ms", ":now"),
      (gt, "$g_coop_con_hits", 0),
      (val_min, "$g_coop_con_hits", 3),
  ] + _head + [
      _put(coop_act_press, 4), _put("$g_coop_con_hits", 4),
      (multiplayer_send_composite_message_to_server, coop_ev_btl_c2s_act, coop_msg_reg),
      (assign, "$g_coop_con_hits", 0),
    (try_end),
  ]),
]

coop_v45_scripts = _people + _ask + _contest + _camp + _client


# ---- The bars on the screen
def _plane(var, x, y, w, h, color, alpha=0xFF): # mesh_white_plane is 20 units of size for one of the screen
  return [(create_mesh_overlay, var, "mesh_white_plane"), (overlay_set_color, var, color), (overlay_set_alpha, var, alpha),
          (position_set_x, pos1, w * 50), (position_set_y, pos1, h * 50), (overlay_set_size, var, pos1),
          (position_set_x, pos1, x), (position_set_y, pos1, y), (overlay_set_position, var, pos1)]
def _text(var, text, x, y, size=1000, color=0xFFFFFF, flags=tf_center_justify | tf_with_outline):
  return [(create_text_overlay, var, text, flags), (overlay_set_color, var, color),
          (position_set_x, pos1, size), (position_set_y, pos1, size), (overlay_set_size, var, pos1),
          (position_set_x, pos1, x), (position_set_y, pos1, y), (overlay_set_position, var, pos1)]
_W, _X, _Y = 400, 300, 170

coop_v45_presentations = [
  ("coop_contest", prsntf_read_only | prsntf_manual_end_only, 0, [
    (ti_on_presentation_load, [
      (set_fixed_point_multiplier, 1000),
      (assign, "$g_coop_con_hits", 0),
    ] + _plane(reg0, _X - 6, _Y - 34, _W + 12, 80, 0x000000, 0x90) + _plane(reg0, _X, _Y, _W, 14, 0x5A2A22) + _plane(reg0, _X, _Y - 22, _W, 14, 0x5A2A22)
    + _plane("$g_coop_con_bar_a", _X, _Y, _W, 14, 0x6FBF4F) + _plane("$g_coop_con_bar_b", _X, _Y - 22, _W, 14, 0xC9A23F)
    + _text("$g_coop_con_text", "str_empty_string", _X + _W / 2, _Y + 18) + [
      (presentation_set_duration, 999999),
    ]),
    (ti_on_presentation_run, [
      (set_fixed_point_multiplier, 1000),
      (try_begin),
        (this_or_next|eq, "$g_coop_con_phase", 0), (eq, "$g_coop_btl_returning", 1),
        (assign, "$g_coop_con_phase", 0),
        (presentation_set_duration, 0),
      (else_try),
        (store_mod, ":phase", "$g_coop_con_phase", 16), (store_div, ":what", "$g_coop_con_phase", 16),
        (assign, ":full", 2000), (assign, reg1, "$g_coop_con_clock"),
        (try_begin), (eq, ":what", coop_act_contest), (store_mul, ":full", coop_con_cups, 100), (try_end),
        (store_mul, ":a", "$g_coop_con_mine", _W), (val_div, ":a", ":full"), (val_clamp, ":a", 1, _W + 1),
        (store_mul, ":b", "$g_coop_con_theirs", _W), (val_div, ":b", ":full"), (val_clamp, ":b", 1, _W + 1),
        (val_mul, ":a", 50), (val_mul, ":b", 50),
        (position_set_y, pos1, 14 * 50),
        (position_set_x, pos1, ":a"), (overlay_set_size, "$g_coop_con_bar_a", pos1),
        (position_set_x, pos1, ":b"), (overlay_set_size, "$g_coop_con_bar_b", pos1),
        (try_begin),
          (eq, ":phase", 1), (overlay_set_text, "$g_coop_con_text", "str_coop_v45_ready"),
        (else_try),
          (eq, "$g_coop_con_fill", 1), (overlay_set_text, "$g_coop_con_text", "str_coop_v45_fill"),
        (else_try),
          (overlay_set_text, "$g_coop_con_text", "str_coop_v45_go"),
        (try_end),
      (try_end),
    ]),
  ]),
]

coop_v45_strings = [
  ("coop_v45_ready", "Get ready... {reg1}"),
  ("coop_v45_go", "Press J! {reg1}"),
  ("coop_v45_fill", "Your cup is being filled. Wait!"),
]
