# -*- coding: utf-8 -*-
# v44. Append only: the order of the scripts must not change.
# What players do together: sitting down, eating, drinking, dancing, and the wedding of a player with everybody in the church.
from header_common import *
from header_operations import *
from header_parties import *
from header_items import *
from header_item_modifiers import *
from header_skills import *
from header_troops import *
from header_triggers import *
from header_music import *
from module_constants import *
from module_coop_constants import *
from module_coop_v46 import own_words

_put = lambda value, bits: (multiplayer_message_put_int, coop_msg_reg, value, bits)
_get = lambda name, bits: (multiplayer_cur_message_get_int, name, bits)
_head = [(multiplayer_message_init, coop_msg_reg), _put(0, coop_bits_wse2_pad)]
_zero = 1000000 # places go over the wire as positive numbers

# ---- Lines the game says. The number goes over the wire, every player reads it in his own language. s1 player, s2 the other one, reg1
_LINES = """keys|F1: sit down, get up. F2: eat. F3: drink. F4: dance. F5: cheer. F6: bow. H: applaud.
no_food|There is nothing to eat or drink here. Go to a tavern or to a castle hall.
no_money|You cannot pay for that.
meal|That did you good: +3 party morale, +10 health.
meal_again|You enjoy it, but you are no longer hungry.
wed_told|{s1} and {s2} are getting married! The church is ready. When everybody is here, leave the hall with Tab and enter it again: {s1} goes first, the others follow.
wed_wait|Everybody waits for {s1}. The ceremony begins when bride and groom are both here.
wed_soon|{s1} is here. The ceremony begins in {reg1} seconds.
wed_bride|All rise! The bride is coming.
wed_vow_1|We are gathered here to join {s1} and {s2}. Is there anybody who objects?
wed_vow_2|Then give each other your word, for good days and for bad days.
wed_done|{s1} and {s2} are husband and wife! May you grow old together.
wed_feast|The feast begins in the castle hall. Leave the church with Tab and enter the hall again. It lasts for two days.
feast|There is a feast in this hall. Eat, drink and dance!
keys_2|With somebody beside you: F7: raise a cup together. F8: arm wrestling. F9: drinking contest. F10: chess.
ask_toast|{s1} raises a cup to you. Press F7 to drink together.
ask_wrestle|{s1} wants to arm wrestle with you. Press F8 to accept.
ask_drink|{s1} challenges you to a drinking contest. Press F9 to accept.
asked|You ask {s2}. Waiting for an answer.
nobody|Nobody is close enough. Walk up to a friend, a lord or a guest.
declined|{s2} laughs and shakes her head.
toast|{s1} and {s2} drink to each other's health!
ready_wrestle|Arm wrestling! When it begins, press J as fast as you can.
ready_drink|Drinking contest! Press J to drink. The first to empty five cups wins. Stop while your cup is filled, or you choke.
won_wrestle|{s1} beats {s2} at arm wrestling!
won_drink|{s1} drinks {s2} under the table!
draw|Neither {s1} nor {s2} gives way. A draw!
respect|{s1} respects you for that. (+1)""".split("\n")
_LINES = [l.split("|", 1) for l in _LINES]
L = dict((l[0], k) for k, l in enumerate(_LINES))
coop_v44_strings = [("coop_v44_" + name, text) for name, text in _LINES] + [
  ("coop_v44_wedding", "[WEDDING] {s55} marries {s56} in {s57}! Everybody is invited: ride there. The ceremony begins when {s55} enters the castle hall, within {reg1} hours."),
  ("coop_v44_ceremony", "[WEDDING] {s55} enters the church in {s57}. The ceremony begins in about a minute: go to the castle hall there now."),
  ("coop_v44_end", "coop_v44_end"),
]

# Benches and chairs of the Native scenes, measured from their models: half of the usable length, height of the seat over the
# origin of the prop, 1 = he always looks away from the back of the chair (cm)
_SEATS = [("spr_bench_tavern", 50, 27, 0), ("spr_bench_tavern_b", 50, 27, 0), ("spr_tavern_chair_a", 0, 28, 0), ("spr_tavern_chair_b", 0, 28, 0),
          ("spr_chair_trunk_a", 110, 59, 0), ("spr_chair_trunk_b", 0, 59, 0), ("spr_chair_trunk_c", 0, 58, 1), ("spr_chair_trestle", 82, 59, 0),
          ("spr_chair_castle_a", 0, 17, 0)]
_TABLES = ["spr_table_tavern", "spr_table_castle_a", "spr_table_round_a", "spr_table_round_b", "spr_tavern_table_a", "spr_tavern_table_b",
           "spr_table_trunk_a", "spr_table_trestle_long", "spr_table_trestle_small", "spr_table_small", "spr_table_small_b"]
_FOOD = ["spr_coop_food_a", "spr_coop_food_b", "spr_coop_food_c"]
_HAND = 19 # item.R of the human skeleton

def _seat_scan():
  out = []
  for prop, half, top, back in _SEATS:
    out += [
      (scene_prop_get_num_instances, ":count", prop),
      (try_for_range, ":k", 0, ":count"),
        (scene_prop_get_instance, ":inst", prop, ":k"), (ge, ":inst", 0),
        (prop_instance_get_position, pos52, ":inst"),
        (get_distance_between_positions, ":far", pos50, pos52), (lt, ":far", coop_seat_reach + 150),
        (position_transform_position_to_local, pos53, pos52, pos50),
        (position_get_x, ":lx", pos53), (position_get_y, ":ly", pos53), (position_get_z, ":lz", pos53),
        (is_between, ":lz", -150, 150),
    ]
    places = [0] if not half else [int(-half + 2 * half * i / float(int(2 * half / 52))) for i in range(int(2 * half / 52) + 1)]
    for x in places:
      out += [
        (store_sub, ":dx", ":lx", x), (val_mul, ":dx", ":dx"), (store_mul, ":dy", ":ly", ":ly"), (val_add, ":dx", ":dy"),
        (try_begin),
          (lt, ":dx", ":best"),
          (copy_position, pos54, pos52), (position_move_x, pos54, x), (position_move_z, pos54, top),
          (call_script, "script_coop_seat_taken", ":agent"), (eq, reg0, 0),
          (assign, ":best", ":dx"), (copy_position, pos51, pos54), (assign, ":back", back), (assign, ":found", 1),
        (try_end),
      ]
    out += [(try_end)]
  return out

def _table_scan():
  out = []
  for prop in _TABLES:
    out += [
      (scene_prop_get_num_instances, ":count", prop),
      (try_for_range, ":k", 0, ":count"),
        (scene_prop_get_instance, ":inst", prop, ":k"), (ge, ":inst", 0),
        (prop_instance_get_position, pos52, ":inst"),
        (get_distance_between_positions, ":far", pos51, pos52), (lt, ":far", ":near"),
        (assign, ":near", ":far"), (copy_position, pos55, pos52),
      (try_end),
    ]
  return out

_pose = [
  # pos54 is a free seat for this one. Uses pos56. OUTPUT: reg0
  ("coop_seat_taken", [
    (store_script_param_1, ":me"),
    (assign, ":taken", 0),
    (try_for_agents, ":other"),
      (eq, ":taken", 0), (neq, ":other", ":me"),
      (agent_is_active, ":other"), (agent_is_alive, ":other"), (agent_is_human, ":other"),
      (agent_get_position, pos56, ":other"),
      (get_distance_between_positions, ":gap", pos54, pos56), (lt, ":gap", 45),
      (assign, ":taken", 1),
    (try_end),
    (assign, reg0, ":taken"),
  ]),

  # Scene server. INPUT: agent. OUTPUT: reg0 = 1 -> pos51 is where he sits and where he looks.
  ("coop_find_seat", [
    (store_script_param_1, ":agent"),
    (set_fixed_point_multiplier, 100),
    (assign, ":found", 0), (assign, ":back", 0), (assign, ":best", coop_seat_reach * coop_seat_reach),
    (agent_get_position, pos50, ":agent"),
  ] + _seat_scan() + [
    (try_begin),
      (eq, ":found", 1),
      (assign, ":near", 260),
  ] + _table_scan() + [
      (assign, ":turn", 0),
      (try_begin),
        (eq, ":back", 1), (assign, ":turn", 1), # the back of this chair is at +y
      (else_try),
        (lt, ":near", 260), # he looks at the table
        (position_transform_position_to_local, pos53, pos51, pos55), (position_get_y, ":ly", pos53),
        (lt, ":ly", 0), (assign, ":turn", 1),
      (else_try),
        (ge, ":near", 260), # no table: he stays turned the way he came
        (position_transform_position_to_local, pos53, pos51, pos50), (position_get_y, ":ly", pos53),
        (gt, ":ly", 0), # he stands before it, so he turns round
        (assign, ":turn", 0),
      (else_try),
        (ge, ":near", 260), (assign, ":turn", 1),
      (try_end),
      (position_get_x, ":x", pos51), (position_get_y, ":y", pos51), (position_get_z, ":z", pos51),
      (position_get_rotation_around_z, ":rot", pos51),
      (try_begin), (eq, ":turn", 1), (val_add, ":rot", 180), (try_end),
      (init_position, pos51), (position_set_x, pos51, ":x"), (position_set_y, pos51, ":y"), (position_set_z, pos51, ":z"),
      (position_rotate_z, pos51, ":rot"),
      (position_move_y, pos51, 8),
    (try_end),
    (assign, reg0, ":found"),
  ]),

  # Both sides. INPUT: agent, animation, channel (1 = arms only), held in his place, pos51 is his place, thing in his hand + 1
  ("coop_pose_set", [
    (store_script_param, ":agent", 1), (store_script_param, ":anim", 2), (store_script_param, ":chan", 3),
    (store_script_param, ":hold", 4), (store_script_param, ":place", 5), (store_script_param, ":prop", 6),
    # v61b: the server says every three seconds how somebody sits, for those who come later. Who sits like that already
    # is left alone: told once more he stood on his seat for a moment and sat down again.
    (assign, ":again", 0),
    (try_begin),
      (neg|multiplayer_is_server), (agent_is_active, ":agent"), (eq, ":hold", 1), (eq, ":place", 1),
      (agent_slot_eq, ":agent", slot_agent_coop_act_hold, 1), (agent_slot_eq, ":agent", slot_agent_coop_placed, 1),
      (agent_slot_eq, ":agent", slot_agent_coop_act_anim, ":anim"), (agent_slot_eq, ":agent", slot_agent_coop_act_chan, ":chan"),
      (agent_slot_eq, ":agent", slot_agent_coop_act_prop, ":prop"),
      (this_or_next|eq, ":anim", "anim_coop_sit"), (eq, ":anim", "anim_coop_ground"),
      (set_fixed_point_multiplier, 100),
      (agent_get_slot, ":x", ":agent", slot_agent_coop_act_x), (agent_get_slot, ":y", ":agent", slot_agent_coop_act_y), (agent_get_slot, ":z", ":agent", slot_agent_coop_act_z),
      (init_position, pos52), (position_set_x, pos52, ":x"), (position_set_y, pos52, ":y"), (position_set_z, pos52, ":z"),
      (get_distance_between_positions, ":far", pos51, pos52), (lt, ":far", 5),
      (agent_get_bone_position, pos52, ":agent", hb_head, 1), (position_get_z, ":head", pos52), (agent_get_position, pos52, ":agent"), (position_get_z, ":z", pos52),
      (val_sub, ":head", ":z"), (lt, ":head", 148), # he really sits (130), who stands has his head at 155 or more
      (assign, ":again", 1),
    (try_end),
    (try_begin),
      (eq, ":again", 0), (agent_is_active, ":agent"),
      (set_fixed_point_multiplier, 100),
      (assign, ":move", 0),
      (try_begin),
        (neg|agent_slot_eq, ":agent", slot_agent_coop_act_hold, ":hold"),
        (agent_set_slot, ":agent", slot_agent_coop_act_hold, ":hold"),
        (agent_set_no_dynamics, ":agent", ":hold"), # before the place: the engine reads it while it puts him there
        (assign, ":move", 1),
      (else_try),
        (eq, ":place", 1),
        (agent_get_position, pos52, ":agent"), (get_distance_between_positions, ":far", pos51, pos52), (gt, ":far", 5),
        (assign, ":move", 1),
      (try_end),
      (try_begin), (eq, ":place", 1), (call_script, "script_coop_pose_place", ":agent", ":move"), # v48
      (else_try), (eq, ":hold", 0), (agent_slot_eq, ":agent", slot_agent_coop_glide_ms, 0), (agent_set_slot, ":agent", slot_agent_coop_placed, 0), (try_end),
      (try_begin),
        (neg|agent_slot_eq, ":agent", slot_agent_coop_act_prop, ":prop"),
        (agent_set_slot, ":agent", slot_agent_coop_act_prop, ":prop"),
        (store_sub, ":inst", ":prop", 1),
        (agent_set_attached_scene_prop, ":agent", ":inst", 0, _HAND, 0),
      (try_end),
      (try_begin), # the other half of the body forgets what it did
        (neg|agent_slot_eq, ":agent", slot_agent_coop_act_chan, ":chan"),
        (agent_get_slot, ":old", ":agent", slot_agent_coop_act_chan),
        (agent_set_slot, ":agent", slot_agent_coop_act_chan, ":chan"),
        (agent_slot_ge, ":agent", slot_agent_coop_act_anim, 1), (neg|agent_slot_eq, ":agent", slot_agent_coop_act_anim, "anim_coop_rest"),
        (agent_set_animation, ":agent", "anim_coop_rest", ":old"),
      (try_end),
      (agent_set_slot, ":agent", slot_agent_coop_act_anim, ":anim"),
      (agent_get_animation, ":now", ":agent", ":chan"),
      (neq, ":now", ":anim"),
      (agent_set_animation, ":agent", ":anim", ":chan"),
    (try_end),
  ]),

  # v48, both sides. pos51 is his place. A short way he slides, a long one is a new picture. INPUT: agent, 1 = he is not there yet
  ("coop_pose_place", [
    (store_script_param, ":agent", 1), (store_script_param, ":move", 2),
    (position_get_x, ":x", pos51), (position_get_y, ":y", pos51), (position_get_z, ":z", pos51), (position_get_rotation_around_z, ":rot", pos51),
    (agent_set_slot, ":agent", slot_agent_coop_act_x, ":x"), (agent_set_slot, ":agent", slot_agent_coop_act_y, ":y"),
    (agent_set_slot, ":agent", slot_agent_coop_act_z, ":z"), (agent_set_slot, ":agent", slot_agent_coop_act_rot, ":rot"),
    (agent_set_slot, ":agent", slot_agent_coop_placed, 1), (assign, "$g_coop_pose_seen", 1),
    (try_begin),
      (eq, ":move", 1),
      (agent_set_slot, ":agent", slot_agent_coop_glide_ms, 0),
      (agent_get_position, pos52, ":agent"), (get_distance_between_positions, ":far", pos51, pos52),
      (try_begin),
        (is_between, ":far", 6, coop_glide_max), (neg|agent_slot_eq, ":agent", slot_agent_coop_act, coop_act_role),
        (position_get_x, ":x", pos52), (position_get_y, ":y", pos52), (position_get_z, ":z", pos52),
        (agent_set_slot, ":agent", slot_agent_coop_glide_x, ":x"), (agent_set_slot, ":agent", slot_agent_coop_glide_y, ":y"),
        (agent_set_slot, ":agent", slot_agent_coop_glide_z, ":z"),
        (store_application_time, ":now"), (val_max, ":now", 1), (agent_set_slot, ":agent", slot_agent_coop_glide_ms, ":now"),
        (store_mul, ":long", ":far", 2), (val_add, ":long", 150), (agent_set_slot, ":agent", slot_agent_coop_glide_len, ":long"),
      (else_try),
        (agent_set_position, ":agent", pos51),
      (try_end),
    (try_end),
    (try_begin), # he only had to be put there
      (agent_slot_eq, ":agent", slot_agent_coop_act_hold, 0), (agent_slot_eq, ":agent", slot_agent_coop_glide_ms, 0),
      (agent_set_slot, ":agent", slot_agent_coop_placed, 0),
    (try_end),
  ]),

  # v48: where he is, or where he slides to at this moment. INPUT: agent. OUTPUT: pos50
  ("coop_agent_goal", [
    (store_script_param_1, ":agent"),
    (set_fixed_point_multiplier, 100),
    (agent_get_position, pos50, ":agent"),
    (try_begin),
      (agent_slot_eq, ":agent", slot_agent_coop_placed, 1), (agent_slot_ge, ":agent", slot_agent_coop_glide_ms, 1),
      (agent_get_slot, ":x", ":agent", slot_agent_coop_act_x), (agent_get_slot, ":y", ":agent", slot_agent_coop_act_y),
      (agent_get_slot, ":z", ":agent", slot_agent_coop_act_z), (agent_get_slot, ":rot", ":agent", slot_agent_coop_act_rot),
      (init_position, pos50), (position_set_x, pos50, ":x"), (position_set_y, pos50, ":y"), (position_set_z, pos50, ":z"), (position_rotate_z, pos50, ":rot"),
    (try_end),
  ]),

  # v48, both sides, every frame of a visit. Who sits or plays a part in the church stays exactly where he is: the mouse of a player
  # turned him round, and in the church, where the way is in the picture, that threw him through the whole room.
  ("coop_pose_keep", [
    (try_begin),
      (gt, "$g_coop_pose_seen", 0), # somebody took a place in this scene
      (set_fixed_point_multiplier, 100), (store_application_time, ":now"),
      (try_for_agents, ":agent"),
        (agent_slot_eq, ":agent", slot_agent_coop_placed, 1),
        (agent_is_active, ":agent"), (agent_is_alive, ":agent"),
        (agent_get_slot, ":x", ":agent", slot_agent_coop_act_x), (agent_get_slot, ":y", ":agent", slot_agent_coop_act_y),
        (agent_get_slot, ":z", ":agent", slot_agent_coop_act_z), (agent_get_slot, ":rot", ":agent", slot_agent_coop_act_rot),
        (agent_get_slot, ":start", ":agent", slot_agent_coop_glide_ms),
        (assign, ":set", 0), (assign, ":arrived", 0),
        (try_begin),
          (gt, ":start", 0),
          (assign, ":set", 1), (store_sub, ":spent", ":now", ":start"), (agent_get_slot, ":long", ":agent", slot_agent_coop_glide_len), (val_max, ":long", 1),
          (try_begin),
            (is_between, ":spent", 0, ":long"),
            (store_mul, ":part", ":spent", 1000), (val_div, ":part", ":long"),
  ] + sum([[(agent_get_slot, ":from", ":agent", slot), (val_sub, axis, ":from"), (val_mul, axis, ":part"), (val_div, axis, 1000), (val_add, axis, ":from")]
           for axis, slot in ((":x", slot_agent_coop_glide_x), (":y", slot_agent_coop_glide_y), (":z", slot_agent_coop_glide_z))], []) + [
          (else_try),
            (assign, ":arrived", 1), (agent_set_slot, ":agent", slot_agent_coop_glide_ms, 0),
          (try_end),
        (else_try),
          (agent_get_position, pos52, ":agent"), (position_get_rotation_around_z, ":now_rot", pos52),
          (store_sub, ":turned", ":now_rot", ":rot"), (val_add, ":turned", 900), (val_mod, ":turned", 360), (val_sub, ":turned", 180),
          (init_position, pos51), (position_set_x, pos51, ":x"), (position_set_y, pos51, ":y"), (position_set_z, pos51, ":z"),
          (get_distance_between_positions, ":far", pos51, pos52),
          # COOP v54: allow wider deadband (8cm / 12deg) for casual sitting so WSE2 jitter doesn't twitch seated players
          (assign, ":max_far", 8), (assign, ":max_rot", 12),
          (try_begin), (agent_slot_eq, ":agent", slot_agent_coop_act, coop_act_role), (assign, ":max_far", 3), (assign, ":max_rot", 2), (try_end),
          (store_sub, ":min_rot", 0, ":max_rot"), (val_add, ":max_rot", 1),
          (this_or_next|gt, ":far", ":max_far"), (neg|is_between, ":turned", ":min_rot", ":max_rot"),
          (assign, ":set", 1),
        (try_end),
        (try_begin),
          (eq, ":set", 1),
          (init_position, pos51), (position_set_x, pos51, ":x"), (position_set_y, pos51, ":y"), (position_set_z, pos51, ":z"), (position_rotate_z, pos51, ":rot"),
          (agent_set_position, ":agent", pos51),
        (try_end),
        (eq, ":arrived", 1), (agent_slot_eq, ":agent", slot_agent_coop_act_hold, 0), # he stands again and may go
        (agent_set_slot, ":agent", slot_agent_coop_placed, 0),
      (try_end),
    (try_end),
  ]),

  # Scene server: tells it to one player or, with -1, to all of them.
  ("coop_btl_pose_send", [
    (store_script_param, ":agent", 1), (store_script_param, ":to", 2), (store_script_param, ":place", 3),
    (agent_get_slot, ":anim", ":agent", slot_agent_coop_act_anim), (agent_get_slot, ":chan", ":agent", slot_agent_coop_act_chan),
    (agent_get_slot, ":hold", ":agent", slot_agent_coop_act_hold), (agent_get_slot, ":prop", ":agent", slot_agent_coop_act_prop),
    (agent_get_slot, ":act", ":agent", slot_agent_coop_act),
    (agent_get_slot, ":x", ":agent", slot_agent_coop_act_x), (agent_get_slot, ":y", ":agent", slot_agent_coop_act_y),
    (agent_get_slot, ":z", ":agent", slot_agent_coop_act_z), (agent_get_slot, ":rot", ":agent", slot_agent_coop_act_rot),
    (val_add, ":x", _zero), (val_add, ":y", _zero), (val_add, ":z", _zero), (val_mod, ":rot", 360),
    (try_begin), (lt, ":rot", 0), (val_add, ":rot", 360), (try_end),
    (try_for_players, ":player", 1),
      (this_or_next|eq, ":to", -1), (eq, ":to", ":player"),
      (player_is_active, ":player"),
  ] + _head + [
      _put(1, 4), _put(":agent", 16), _put(":act", 4), _put(":anim", 16), _put(":chan", 1), _put(":hold", 1), _put(":place", 1), _put(":prop", 16),
      _put(":x", 24), _put(":y", 24), _put(":z", 24), _put(":rot", 10),
      (multiplayer_send_composite_message_to_player, ":player", coop_ev_btl_s2c_act, coop_msg_reg),
    (try_end),
  ]),

  # Scene server. INPUT: agent, what, animation, channel, held, pos51 is his place, thing + 1, ms (0 = until he gets up)
  ("coop_btl_pose", [
    (store_script_param, ":agent", 1), (store_script_param, ":act", 2), (store_script_param, ":anim", 3), (store_script_param, ":chan", 4),
    (store_script_param, ":hold", 5), (store_script_param, ":place", 6), (store_script_param, ":prop", 7), (store_script_param, ":ms", 8),
    (set_fixed_point_multiplier, 100),
    (try_begin),
      (eq, ":place", 1),
      (position_get_x, ":x", pos51), (position_get_y, ":y", pos51), (position_get_z, ":z", pos51), (position_get_rotation_around_z, ":rot", pos51),
      (agent_set_slot, ":agent", slot_agent_coop_act_x, ":x"), (agent_set_slot, ":agent", slot_agent_coop_act_y, ":y"),
      (agent_set_slot, ":agent", slot_agent_coop_act_z, ":z"), (agent_set_slot, ":agent", slot_agent_coop_act_rot, ":rot"),
    (try_end),
    (agent_get_slot, ":had", ":agent", slot_agent_coop_act_prop),
    (try_begin), (gt, ":had", 0), (neq, ":had", ":prop"), (store_sub, ":inst", ":had", 1), (call_script, "script_coop_btl_thing_back", ":inst"), (try_end),
    (assign, ":end", 0), (assign, ":once", 0),
    (try_begin), (gt, ":ms", 0), (store_application_time, ":end"), (val_add, ":end", ":ms"), (assign, ":once", 1), (try_end),
    (agent_set_slot, ":agent", slot_agent_coop_act, ":act"), (agent_set_slot, ":agent", slot_agent_coop_act_end, ":end"),
    (agent_set_slot, ":agent", slot_agent_coop_act_once, ":once"),
    (call_script, "script_coop_pose_set", ":agent", ":anim", ":chan", ":hold", ":place", ":prop"),
    (call_script, "script_coop_btl_pose_send", ":agent", -1, ":place"),
  ]),

  # Scene server: food and cups are used again and again. OUTPUT: reg0 = the thing + 1, 0 = none
  ("coop_btl_thing_take", [
    (store_script_param_1, ":kind"),
    (assign, ":inst", -1),
    (scene_prop_get_num_instances, ":count", ":kind"),
    (try_for_range, ":k", 0, ":count"),
      (lt, ":inst", 0),
      (scene_prop_get_instance, ":one", ":kind", ":k"), (ge, ":one", 0),
      (scene_prop_slot_eq, ":one", slot_prop_coop_held, 0),
      (assign, ":inst", ":one"),
    (try_end),
    (try_begin),
      (lt, ":inst", 0), (lt, ":count", 24),
      (set_fixed_point_multiplier, 100), (init_position, pos53), (position_set_z, pos53, -5000),
      (set_spawn_position, pos53), (spawn_scene_prop, ":kind"), (assign, ":inst", reg0),
    (try_end),
    (try_begin), (ge, ":inst", 0), (scene_prop_set_slot, ":inst", slot_prop_coop_held, 1), (try_end),
    (store_add, reg0, ":inst", 1),
  ]),
  ("coop_btl_thing_back", [
    (store_script_param_1, ":inst"),
    (try_begin),
      (ge, ":inst", 0), (prop_instance_is_valid, ":inst"),
      (scene_prop_set_slot, ":inst", slot_prop_coop_held, 0),
      (set_fixed_point_multiplier, 100), (init_position, pos53), (position_set_z, pos53, -5000),
      (prop_instance_set_position, ":inst", pos53),
    (try_end),
  ]),
]


_acts = [
  # Scene server: he stands up, his hands are empty again.
  ("coop_btl_act_stop", [
    (store_script_param_1, ":agent"),
    (set_fixed_point_multiplier, 100),
    (assign, ":place", 0),
    (try_begin),
      (agent_slot_ge, ":agent", slot_agent_coop_act_seat, 1),
      (agent_get_slot, ":x", ":agent", slot_agent_coop_back_x), (agent_get_slot, ":y", ":agent", slot_agent_coop_back_y),
      (agent_get_slot, ":z", ":agent", slot_agent_coop_back_z), (agent_get_slot, ":rot", ":agent", slot_agent_coop_back_rot),
      (init_position, pos51), (position_set_x, pos51, ":x"), (position_set_y, pos51, ":y"), (position_set_z, pos51, ":z"), (position_rotate_z, pos51, ":rot"),
      (assign, ":place", 1),
    (try_end),
    (agent_set_slot, ":agent", slot_agent_coop_act_seat, 0),
    (agent_get_slot, ":chan", ":agent", slot_agent_coop_act_chan),
    (call_script, "script_coop_btl_pose", ":agent", coop_act_none, "anim_coop_rest", ":chan", 0, ":place", 0, 0),
  ]),

  # Scene server. INPUT: agent, coop_act_*
  ("coop_btl_act_do", [
    (store_script_param, ":agent", 1), (store_script_param, ":act", 2),
    (set_fixed_point_multiplier, 100),
    (agent_get_slot, ":seat", ":agent", slot_agent_coop_act_seat),
    (agent_get_troop_id, ":troop", ":agent"), (troop_get_type, ":woman", ":troop"), (val_mod, ":woman", 2),
    (try_begin),
      (eq, ":act", coop_act_sit),
      (try_begin),
        (ge, ":seat", 1), (call_script, "script_coop_btl_act_stop", ":agent"),
      (else_try),
        (call_script, "script_coop_agent_goal", ":agent"),
        (position_get_x, ":x", pos50), (position_get_y, ":y", pos50), (position_get_z, ":z", pos50), (position_get_rotation_around_z, ":rot", pos50),
        (agent_set_slot, ":agent", slot_agent_coop_back_x, ":x"), (agent_set_slot, ":agent", slot_agent_coop_back_y, ":y"),
        (agent_set_slot, ":agent", slot_agent_coop_back_z, ":z"), (agent_set_slot, ":agent", slot_agent_coop_back_rot, ":rot"),
        (call_script, "script_coop_find_seat", ":agent"),
        (try_begin),
          (eq, reg0, 1), (agent_set_slot, ":agent", slot_agent_coop_act_seat, 1), (assign, ":anim", "anim_coop_sit"),
        (else_try),
          (agent_set_slot, ":agent", slot_agent_coop_act_seat, 2), (assign, ":anim", "anim_coop_ground"),
          (init_position, pos51), (position_set_x, pos51, ":x"), (position_set_y, pos51, ":y"), (position_set_z, pos51, ":z"), (position_rotate_z, pos51, ":rot"),
        (try_end),
        (call_script, "script_coop_btl_pose", ":agent", coop_act_sit, ":anim", 0, 1, 1, 0, 0),
      (try_end),
    (else_try),
      (this_or_next|eq, ":act", coop_act_eat), (eq, ":act", coop_act_drink),
      (assign, ":thing", "spr_coop_cup"),
      (try_begin),
        (eq, ":act", coop_act_eat), (store_random_in_range, ":one", 0, len(_FOOD)), (store_add, ":thing", _FOOD[0], ":one"),
      (try_end),
      (call_script, "script_coop_btl_thing_take", ":thing"), (assign, ":prop", reg0),
      (assign, ":chan", 0), (assign, ":hold", 1), (assign, ":ms", 12000),
      (try_begin), (eq, ":seat", 1), (assign, ":anim", "anim_coop_sit_eat"),
      (else_try), (eq, ":seat", 2), (assign, ":anim", "anim_coop_ground_eat"),
      (else_try), (assign, ":anim", "anim_coop_stand_eat"), (assign, ":chan", 1), (assign, ":hold", 0), (assign, ":ms", 10000), (try_end),
      (try_begin), (eq, ":act", coop_act_drink), (val_add, ":anim", 1), (try_end), # the one with the cup follows each of them
      (call_script, "script_coop_btl_pose", ":agent", ":act", ":anim", ":chan", ":hold", 0, ":prop", ":ms"),
    (else_try),
      (eq, ":act", coop_act_clap), # v46: he stays on his seat, and standing he may walk about
      (assign, ":chan", 0), (assign, ":hold", 1),
      (try_begin), (eq, ":seat", 1), (assign, ":anim", "anim_coop_sit_clap"),
      (else_try), (ge, ":seat", 2), (assign, ":anim", "anim_coop_ground_clap"),
      (else_try), (assign, ":anim", "anim_coop_stand_clap"), (assign, ":chan", 1), (assign, ":hold", 0), (try_end),
      (call_script, "script_coop_btl_pose", ":agent", ":act", ":anim", ":chan", ":hold", 0, 0, 3900),
    (else_try),
      (is_between, ":act", coop_act_dance, coop_act_bow + 1),
      (try_begin), (ge, ":seat", 1), (call_script, "script_coop_btl_act_stop", ":agent"), (try_end),
      (try_begin),
        (eq, ":act", coop_act_dance), (store_add, ":anim", "anim_coop_dance_m", ":woman"), (assign, ":ms", 0),
        (try_begin), (agent_is_non_player, ":agent"), (assign, ":ms", 16000), (try_end),
      (else_try), (eq, ":act", coop_act_cheer), (assign, ":anim", "anim_coop_cheer"), (assign, ":ms", 5800),
      (else_try), (assign, ":anim", "anim_coop_bow"), (assign, ":ms", 2900), (try_end),
      (call_script, "script_coop_btl_pose", ":agent", ":act", ":anim", 0, 0, 0, 0, ":ms"),
    (try_end),
  ]),

  # Scene server: his time is over.
  ("coop_btl_act_end", [
    (store_script_param_1, ":agent"),
    (try_begin),
      (eq, "$g_coop_btl_wedding", 1), (agent_is_non_player, ":agent"), (agent_slot_eq, ":agent", slot_agent_coop_act_seat, 0),
      (call_script, "script_coop_btl_guest", ":agent"),
    (else_try),
      (agent_slot_eq, ":agent", slot_agent_coop_act_seat, 1), (call_script, "script_coop_btl_pose", ":agent", coop_act_sit, "anim_coop_sit", 0, 1, 0, 0, 0),
    (else_try),
      (agent_slot_eq, ":agent", slot_agent_coop_act_seat, 2), (call_script, "script_coop_btl_pose", ":agent", coop_act_sit, "anim_coop_ground", 0, 1, 0, 0, 0),
    (else_try),
      (call_script, "script_coop_btl_act_stop", ":agent"),
    (try_end),
  ]),

  # Scene server, message 144. INPUT: player
  ("coop_btl_act_request", [
    (store_script_param_1, ":player"),
    _get(":act", 4), _get(":times", 4),
    (try_begin), (eq, ":act", coop_act_chess), (call_script, "script_coop_btl_chess_recv", ":player", ":times"), (try_end), # v55
    (try_begin),
      (eq, "$g_coop_btl_mode", 1), (eq, "$g_coop_btl_state", 1), (gt, "$g_coop_btl_dict", 0),
      (this_or_next|is_between, ":act", coop_act_toast, coop_act_press + 1), # v45
      (this_or_next|eq, ":act", coop_act_clap), # v46
      (is_between, ":act", coop_act_none, coop_act_role),
      (dict_get_int, ":kind", "$g_coop_btl_dict", "@skind", -1),
      (neq, ":kind", coop_scene_arena), (neq, ":kind", coop_scene_dungeon), (ge, ":kind", 0),
      (player_is_active, ":player"), (player_get_agent_id, ":agent", ":player"),
      (ge, ":agent", 0), (agent_is_active, ":agent"), (agent_is_alive, ":agent"),
      (neg|agent_slot_eq, ":agent", slot_agent_coop_act, coop_act_role), # bride and groom stay where they are
      (agent_get_horse, ":horse", ":agent"), (lt, ":horse", 0),
      (try_begin), # v45: in a contest only J counts
        (this_or_next|eq, ":act", coop_act_press), (agent_slot_ge, ":agent", slot_agent_coop_con_kind, 1),
        (try_begin),
          (eq, ":act", coop_act_press), (store_application_time, ":now"), (agent_get_slot, ":last", ":agent", slot_agent_coop_con_last), (store_sub, ":spent", ":now", ":last"),
          (this_or_next|eq, ":last", 0), (ge, ":spent", 200), # nobody is faster than that with a finger
          (agent_set_slot, ":agent", slot_agent_coop_con_last, ":now"),
          (call_script, "script_coop_btl_con_press", ":agent", ":times"),
        (try_end),
        (assign, ":act", -1),
      (try_end),
      (ge, ":act", 0),
      (store_application_time, ":now"), (agent_get_slot, ":last", ":agent", slot_agent_coop_act_ms), (store_sub, ":spent", ":now", ":last"),
      (this_or_next|eq, ":last", 0), (ge, ":spent", 350),
      (agent_set_slot, ":agent", slot_agent_coop_act_ms, ":now"),
      (try_begin),
        (eq, ":act", coop_act_none),
        (try_begin), (neg|agent_slot_eq, ":agent", slot_agent_coop_act, coop_act_none), (call_script, "script_coop_btl_act_stop", ":agent"), (try_end),
      (else_try),
        (is_between, ":act", coop_act_toast, coop_act_press), # v45
        (call_script, "script_coop_btl_ask", ":player", ":agent", ":act", ":kind"),
      (else_try),
        (this_or_next|eq, ":act", coop_act_eat), (eq, ":act", coop_act_drink),
        (try_begin),
          (this_or_next|eq, ":kind", coop_scene_tavern), (this_or_next|eq, ":kind", coop_scene_castle), (eq, ":kind", coop_scene_wedding),
          (try_begin), # one meal after the other
            (neg|agent_slot_eq, ":agent", slot_agent_coop_act, coop_act_eat), (neg|agent_slot_eq, ":agent", slot_agent_coop_act, coop_act_drink),
            (store_sub, ":what", ":act", 1), # the campaign takes the money first, the answer starts the meal
            (call_script, "script_coop_btl_tell_campaign", ":player", coop_center_act_meal, ":what"),
          (try_end),
        (else_try),
          (call_script, "script_coop_btl_say", ":player", L["no_food"], 0),
        (try_end),
      (else_try),
        (call_script, "script_coop_btl_act_do", ":agent", ":act"),
      (try_end),
    (try_end),
  ]),

  # Scene server. INPUT: player, what, arg
  ("coop_btl_tell_campaign", [
    (store_script_param, ":player", 1), (store_script_param, ":what", 2), (store_script_param, ":arg", 3),
    (player_get_unique_id, ":uid", ":player"), (dict_get_int, ":center", "$g_coop_btl_dict", "@center", -1),
    (try_begin),
      (gt, ":uid", 0), (gt, ":center", 0),
      (store_mul, ":packed", ":what", 65536), (val_add, ":packed", ":arg"),
      (lua_set_top, 0), (lua_push_int, ":uid"), (lua_push_int, ":packed"), (lua_push_int, ":center"),
      (lua_call, "@coop_ipc_battle_send_social", 3), (lua_set_top, 0),
    (try_end),
  ]),

  # Scene server: a line for one player or, with -1, for all of them.
  ("coop_btl_say", [
    (store_script_param, ":to", 1), (store_script_param, ":line", 2), (store_script_param, ":value", 3),
    (assign, ":other", 0),
    (try_begin), (gt, "$g_coop_btl_dict", 0), (dict_get_int, ":other", "$g_coop_btl_dict", "@wed_npc", 0), (try_end),
    (val_max, ":other", 0),
    (str_store_string, s52, "@-"),
    (try_begin), (gt, "$g_coop_btl_dict", 0), (dict_get_str, s52, "$g_coop_btl_dict", "@wed_name", s52), (try_end),
    (try_for_players, ":player", 1),
      (this_or_next|eq, ":to", -1), (eq, ":to", ":player"),
      (player_is_active, ":player"),
  ] + _head + [
      _put(2, 4), _put(":line", 6), _put(":value", 12), _put(":other", 16), (multiplayer_message_put_string, coop_msg_reg, s52),
      (multiplayer_send_composite_message_to_player, ":player", coop_ev_btl_s2c_act, coop_msg_reg),
    (try_end),
  ]),

  # Scene server: the answer of the campaign. INPUT: unique id, what, ok, value
  ("coop_btl_feast_answer", [
    (store_script_param, ":uid", 1), (store_script_param, ":what", 2), (store_script_param, ":ok", 3), (store_script_param, ":value", 4),
    (try_begin),
      (eq, ":what", coop_center_act_wed_told), (call_script, "script_coop_btl_say", -1, L["wed_told"], 0),
    (else_try), # v45: a lord he beat
      (eq, ":what", coop_center_act_contest),
      (try_for_players, ":player", 1),
        (gt, ":value", 0), (player_is_active, ":player"), (player_get_unique_id, ":his", ":player"), (eq, ":his", ":uid"),
        (try_for_agents, ":agent"),
          (agent_is_active, ":agent"), (agent_is_non_player, ":agent"), (agent_get_troop_id, ":troop", ":agent"), (eq, ":troop", ":value"), (gt, ":value", 0),
          (call_script, "script_coop_btl_say_two", ":player", L["respect"], 0, ":agent", ":agent"),
          (assign, ":value", 0),
        (try_end),
      (try_end),
    (else_try),
      (eq, ":what", coop_center_act_meal),
      (try_for_players, ":player", 1),
        (player_is_active, ":player"), (player_get_unique_id, ":his", ":player"), (eq, ":his", ":uid"),
        (try_begin),
          (eq, ":ok", 0), (call_script, "script_coop_btl_say", ":player", L["no_money"], 0),
        (else_try),
          (player_get_agent_id, ":agent", ":player"), (ge, ":agent", 0), (agent_is_active, ":agent"), (agent_is_alive, ":agent"),
          (neg|agent_slot_eq, ":agent", slot_agent_coop_act, coop_act_role),
          (store_mod, ":kind", ":value", 8), (store_div, ":good", ":value", 8), # 1 eat, 2 drink, 3 and 4 only paid for (v45)
          (val_add, ":kind", 1),
          (try_begin),
            (is_between, ":kind", coop_act_eat, coop_act_drink + 1), (agent_slot_eq, ":agent", slot_agent_coop_con_kind, 0),
            (call_script, "script_coop_btl_act_do", ":agent", ":kind"),
          (try_end),
          (assign, ":line", L["meal_again"]), (try_begin), (eq, ":good", 1), (assign, ":line", L["meal"]), (try_end),
          (this_or_next|eq, ":good", 1), (eq, ":kind", coop_act_eat), # a second cup needs no word
          (call_script, "script_coop_btl_say", ":player", ":line", 0),
        (try_end),
      (try_end),
    (try_end),
  ]),

  # Scene server, twice a second in every shared scene.
  ("coop_btl_social_tick", [
    (try_begin),
      (multiplayer_is_server), (neg|multiplayer_is_campaign),
      (eq, "$g_coop_btl_mode", 1), (eq, "$g_coop_btl_state", 1), (gt, "$g_coop_btl_dict", 0),
      (dict_get_int, ":kind", "$g_coop_btl_dict", "@skind", -1), (ge, ":kind", 0),
      # What the players need to know about this place, once each.
      (try_for_players, ":player", 1),
        (player_is_active, ":player"), (player_slot_eq, ":player", slot_player_coop_btl_spawned, 1),
        (neg|player_slot_eq, ":player", slot_player_coop_btl_feast_told, "$g_coop_btl_generation"),
        (player_get_agent_id, ":agent", ":player"), (ge, ":agent", 0),
        (player_set_slot, ":player", slot_player_coop_btl_feast_told, "$g_coop_btl_generation"),
        (dict_get_int, ":feast", "$g_coop_btl_dict", "@feast", 0),
        (call_script, "script_coop_btl_air"), (assign, ":air", reg0), # v48
  ] + _head + [
        _put(0, 4), _put(":kind", 4), _put(":feast", 4), _put(":air", 3),
        (multiplayer_send_composite_message_to_player, ":player", coop_ev_btl_s2c_act, coop_msg_reg),
      (try_end),
      (neq, ":kind", coop_scene_arena), (neq, ":kind", coop_scene_dungeon),
      (store_application_time, ":now"),
      (assign, ":again", 0),
      (store_sub, ":spent", ":now", "$g_coop_btl_pose_ms"),
      (try_begin), (neg|is_between, ":spent", 0, 3000), (assign, "$g_coop_btl_pose_ms", ":now"), (assign, ":again", 1), (try_end),
      (assign, ":busy", 0),
      (try_for_agents, ":agent"),
        (agent_is_active, ":agent"), (agent_slot_ge, ":agent", slot_agent_coop_act, 1),
        (try_begin),
          (neg|agent_is_alive, ":agent"),
          (agent_set_slot, ":agent", slot_agent_coop_act, 0),
          (agent_get_slot, ":prop", ":agent", slot_agent_coop_act_prop), (gt, ":prop", 0), (val_sub, ":prop", 1), (call_script, "script_coop_btl_thing_back", ":prop"),
        (else_try),
          (agent_get_slot, ":end", ":agent", slot_agent_coop_act_end), (gt, ":end", 0), (ge, ":now", ":end"),
          (call_script, "script_coop_btl_act_end", ":agent"),
        (else_try),
          (try_begin), (agent_is_non_player, ":agent"), (gt, ":end", 0), (val_add, ":busy", 1), (try_end),
          (eq, ":again", 1), # who comes later sees it too
          (agent_get_slot, ":hold", ":agent", slot_agent_coop_act_hold),
          (this_or_next|eq, ":hold", 1), (this_or_next|agent_slot_ge, ":agent", slot_agent_coop_act_prop, 1), # his game may not have known the food yet
          (agent_slot_eq, ":agent", slot_agent_coop_act_once, 0),
          (call_script, "script_coop_btl_pose_send", ":agent", -1, ":hold"),
        (try_end),
      (try_end),
      (try_begin),
        (eq, ":kind", coop_scene_wedding), (call_script, "script_coop_btl_wedding_tick", ":now"),
      (else_try),
        (assign, "$g_coop_btl_wedding", 0),
        (dict_get_int, ":feast", "$g_coop_btl_dict", "@feast", 0),
        (this_or_next|gt, ":feast", 0), (eq, ":kind", coop_scene_tavern),
        (store_sub, ":spent", ":now", "$g_coop_btl_guest_ms"), (neg|is_between, ":spent", 0, 7000),
        (assign, "$g_coop_btl_guest_ms", ":now"),
        (lt, ":busy", 4),
        (call_script, "script_coop_btl_guest_fun", ":feast"),
      (try_end),
    (try_end),
  ]),

  # Scene server: one of the guests drinks, claps or dances.
  ("coop_btl_guest_fun", [
    (store_script_param_1, ":feast"),
    (assign, ":count", 0),
    (try_for_agents, ":agent"),
      (agent_is_active, ":agent"), (agent_is_alive, ":agent"), (agent_is_human, ":agent"), (agent_is_non_player, ":agent"),
      (agent_slot_eq, ":agent", slot_agent_coop_act, 0), (agent_get_troop_id, ":troop", ":agent"), (troop_is_hero, ":troop"),
      (val_add, ":count", 1),
    (try_end),
    (try_begin),
      (gt, ":count", 0),
      (store_random_in_range, ":pick", 0, ":count"),
      (store_random_in_range, ":fun", 0, 10),
      (assign, ":act", coop_act_drink),
      (try_begin),
        (gt, ":feast", 0),
        (try_begin), (lt, ":fun", 5), (assign, ":act", coop_act_dance), (else_try), (lt, ":fun", 7), (assign, ":act", coop_act_cheer), (try_end),
      (try_end),
      (try_for_agents, ":agent"),
        (agent_is_active, ":agent"), (agent_is_alive, ":agent"), (agent_is_human, ":agent"), (agent_is_non_player, ":agent"),
        (agent_slot_eq, ":agent", slot_agent_coop_act, 0), (agent_get_troop_id, ":troop", ":agent"), (troop_is_hero, ":troop"),
        (try_begin), (eq, ":pick", 0), (call_script, "script_coop_btl_act_do", ":agent", ":act"), (try_end),
        (val_sub, ":pick", 1),
      (try_end),
    (try_end),
  ]),
]


# ---- The church. Native mt_wedding shows it as a film to one player. Here everybody stands in it, the pictures of the film are the
# same animations at the same place, and the camera of the film runs only for the one who marries.
_wed_lines = lambda line: [(call_script, "script_coop_btl_say", -1, L[line], 0)]

def _role(name, anim):  # all of them stand at one place, the way is in the animation
  return [(try_begin), (ge, name, 0), (agent_is_active, name), (agent_is_alive, name),
           (init_position, pos51), (position_move_x, pos51, 175), (position_move_z, pos51, 10), (position_rotate_z, pos51, 180),
           (call_script, "script_coop_btl_pose", name, coop_act_role, anim, 0, 1, 1, 0, 0), (try_end)]
def _final(name, x, y, rot):
  return [(try_begin), (ge, name, 0), (agent_is_active, name), (agent_is_alive, name),
           (init_position, pos51), (position_set_x, pos51, x), (position_set_y, pos51, y), (position_set_z, pos51, 6), (position_rotate_z, pos51, rot),
           (call_script, "script_coop_btl_pose", name, coop_act_none, "anim_coop_rest_now", 0, 0, 1, 0, 0), (try_end)]

_wedding = [
  ("coop_btl_guest", [
    (store_script_param_1, ":agent"),
    (agent_get_troop_id, ":troop", ":agent"), (troop_get_type, ":woman", ":troop"), (val_mod, ":woman", 2),
    (store_random_in_range, ":one", 0, 3),
    (assign, ":anim", "anim_wedding_guest"),
    (try_begin), (eq, ":woman", 1), (assign, ":anim", "anim_wedding_guest_woman"), (else_try), (eq, ":one", 0), (assign, ":anim", "anim_wedding_guest_notr"), (try_end),
    (call_script, "script_coop_btl_pose", ":agent", coop_act_sit, ":anim", 0, 0, 0, 0, 0), # he only stands and looks on
  ]),

  # OUTPUT: reg0 bride, reg1 groom, reg2 father of the bride, reg3 the one who joins them, reg4 the player who marries. -1 = not here
  ("coop_btl_wedding_roles", [
    (assign, ":bride", -1), (assign, ":groom", -1), (assign, ":dad", -1), (assign, ":bishop", -1), (assign, ":player", -1),
    (dict_get_int, ":uid", "$g_coop_btl_dict", "@wed_uid", 0), (dict_get_int, ":he_is_bride", "$g_coop_btl_dict", "@wed_pl_bride", 0),
    (dict_get_int, ":npc", "$g_coop_btl_dict", "@wed_npc", -1), (dict_get_int, ":dad_t", "$g_coop_btl_dict", "@wed_dad", -1),
    (dict_get_int, ":bishop_t", "$g_coop_btl_dict", "@wed_bishop", -1),
    (try_for_players, ":p", 1),
      (player_is_active, ":p"), (player_get_unique_id, ":his", ":p"), (eq, ":his", ":uid"),
      (player_get_agent_id, ":agent", ":p"), (ge, ":agent", 0), (agent_is_active, ":agent"), (agent_is_alive, ":agent"),
      (assign, ":player", ":p"),
      (try_begin), (eq, ":he_is_bride", 1), (assign, ":bride", ":agent"), (else_try), (assign, ":groom", ":agent"), (try_end),
    (try_end),
    (try_for_agents, ":agent"),
      (agent_is_active, ":agent"), (agent_is_alive, ":agent"), (agent_is_human, ":agent"), (agent_is_non_player, ":agent"),
      (agent_get_troop_id, ":troop", ":agent"),
      (try_begin), (eq, ":troop", ":npc"), (try_begin), (eq, ":he_is_bride", 1), (assign, ":groom", ":agent"), (else_try), (assign, ":bride", ":agent"), (try_end),
      (else_try), (eq, ":troop", ":dad_t"), (assign, ":dad", ":agent"),
      (else_try), (eq, ":troop", ":bishop_t"), (assign, ":bishop", ":agent"), (try_end),
    (try_end),
    (assign, reg0, ":bride"), (assign, reg1, ":groom"), (assign, reg2, ":dad"), (assign, reg3, ":bishop"), (assign, reg4, ":player"),
  ]),

  # $g_coop_btl_wed: 0 set up, 1 waits for the pair, 2 counts down, 3 stairs, 4 aisle, 5 altar, 6 over. $g_coop_btl_wed_ms: since when
  ("coop_btl_wedding_tick", [
    (store_script_param_1, ":now"),
    (set_fixed_point_multiplier, 100),
    (assign, "$g_coop_btl_wedding", 1),
    (try_begin), # another wedding was here before this one
      (neq, "$g_coop_btl_wed_id", "$g_coop_btl_generation"),
      (assign, "$g_coop_btl_wed_id", "$g_coop_btl_generation"), (assign, "$g_coop_btl_wed", 0), (assign, "$g_coop_btl_wed_ms", ":now"),
    (try_end),
    (store_sub, ":spent", ":now", "$g_coop_btl_wed_ms"),
    (call_script, "script_coop_btl_wedding_roles"),
    (assign, ":bride", reg0), (assign, ":groom", reg1), (assign, ":dad", reg2), (assign, ":bishop", reg3), (assign, ":player", reg4),
    (try_begin),
      (eq, "$g_coop_btl_wed", 0),
      (try_for_agents, ":agent"),
        (agent_is_active, ":agent"), (agent_is_alive, ":agent"), (agent_is_human, ":agent"), (agent_is_non_player, ":agent"),
        (neq, ":agent", ":bishop"),
        (try_begin),
          (this_or_next|eq, ":agent", ":bride"), (eq, ":agent", ":dad"), # they wait outside
          (init_position, pos51), (position_set_z, pos51, -1000),
          (call_script, "script_coop_btl_pose", ":agent", coop_act_role, "anim_coop_rest", 0, 1, 1, 0, 0),
        (else_try),
          (eq, ":agent", ":groom"),
          (init_position, pos51), (position_move_x, pos51, 175), (position_move_z, pos51, 10), (position_rotate_z, pos51, 180),
          (call_script, "script_coop_btl_pose", ":agent", coop_act_role, "anim_wedding_groom_wait", 0, 1, 1, 0, 0),
        (else_try),
          (call_script, "script_coop_btl_guest", ":agent"),
        (try_end),
      (try_end),
      (assign, "$g_coop_btl_wed", 1), (assign, "$g_coop_btl_wed_ms", ":now"),
    (else_try),
      (eq, "$g_coop_btl_wed", 1),
      (try_begin),
        (ge, ":player", 0), (ge, ":bride", 0), (ge, ":groom", 0),
        (assign, "$g_coop_btl_wed", 2), (assign, "$g_coop_btl_wed_ms", ":now"),
        (call_script, "script_coop_btl_say", -1, L["wed_soon"], coop_wed_count),
      (else_try),
        (gt, ":spent", 25000), (assign, "$g_coop_btl_wed_ms", ":now"),
  ] + _wed_lines("wed_wait") + [
      (try_end),
    (else_try),
      (is_between, "$g_coop_btl_wed", 2, 6), # somebody left in the middle of it: it begins again when he is back
      (this_or_next|lt, ":player", 0), (this_or_next|lt, ":bride", 0), (lt, ":groom", 0),
      (assign, "$g_coop_btl_wed", 0), (assign, "$g_coop_btl_wed_ms", ":now"),
    (else_try),
      (eq, "$g_coop_btl_wed", 2), (ge, ":spent", coop_wed_count * 1000),
      (assign, "$g_coop_btl_wed", 3), (assign, "$g_coop_btl_wed_ms", ":now"),
  ] + _wed_lines("wed_bride") + _role(":bride", "anim_wedding_bride_stairs") + _role(":dad", "anim_wedding_dad_stairs") + _role(":groom", "anim_wedding_groom_wait") + [
      (call_script, "script_coop_btl_wedding_film", ":player", 1),
    (else_try),
      (eq, "$g_coop_btl_wed", 3), (ge, ":spent", 9800),
      (assign, "$g_coop_btl_wed", 4), (assign, "$g_coop_btl_wed_ms", ":now"),
  ] + _role(":bride", "anim_wedding_bride_walk") + _role(":dad", "anim_wedding_dad_walk") + [
      (call_script, "script_coop_btl_wedding_film", ":player", 2),
    (else_try),
      (eq, "$g_coop_btl_wed", 4), (ge, ":spent", 4300),
      (assign, "$g_coop_btl_wed", 5), (assign, "$g_coop_btl_wed_ms", ":now"),
  ] + _wed_lines("wed_vow_1") + _role(":bride", "anim_wedding_bride_last") + _role(":dad", "anim_wedding_dad_last") + _role(":groom", "anim_wedding_groom_last") + [
      (assign, "$g_coop_btl_wed_vow", 0),
      (call_script, "script_coop_btl_wedding_film", ":player", 3),
    (else_try),
      (eq, "$g_coop_btl_wed", 5), (ge, ":spent", 5000), (eq, "$g_coop_btl_wed_vow", 0),
      (assign, "$g_coop_btl_wed_vow", 1),
  ] + _wed_lines("wed_vow_2") + [
    (else_try),
      (eq, "$g_coop_btl_wed", 5), (ge, ":spent", 9800),
      (assign, "$g_coop_btl_wed", 6), (assign, "$g_coop_btl_wed_ms", ":now"), (assign, "$g_coop_btl_wed_vow", 0),
  ] + _wed_lines("wed_done") + _final(":bride", -588, -618, 270) + _final(":groom", -513, -623, 90) + _final(":dad", -762, -396, 220) + [
      (call_script, "script_coop_btl_wedding_film", ":player", 0),
      (init_position, pos51), (position_set_x, pos51, -550), (position_set_y, pos51, -625), (position_set_z, pos51, 1500),
      (particle_system_burst, "psys_wedding_rose", pos51, 750),
      (try_for_agents, ":agent"),
        (agent_is_active, ":agent"), (agent_is_alive, ":agent"), (agent_is_human, ":agent"), (agent_is_non_player, ":agent"),
        (neq, ":agent", ":bride"), (neq, ":agent", ":groom"), (neq, ":agent", ":bishop"),
        (call_script, "script_coop_btl_act_do", ":agent", coop_act_cheer),
      (try_end),
      (try_for_players, ":p", 1),
        (player_is_active, ":p"), (player_slot_eq, ":p", slot_player_coop_btl_spawned, 1),
        (call_script, "script_coop_btl_tell_campaign", ":p", coop_center_act_wed_done, 0),
      (try_end),
    (else_try),
      (eq, "$g_coop_btl_wed", 6), (ge, ":spent", 7000), (eq, "$g_coop_btl_wed_vow", 0),
      (assign, "$g_coop_btl_wed_vow", 1),
  ] + _wed_lines("wed_feast") + [
    (try_end),
  ]),

  # Scene server: which picture of the film the one who marries sees, 0 = his own eyes again
  ("coop_btl_wedding_film", [
    (store_script_param, ":player", 1), (store_script_param, ":shot", 2),
    (try_begin),
      (ge, ":player", 0), (player_is_active, ":player"),
  ] + _head + [
      _put(3, 4), _put(":shot", 4),
      (multiplayer_send_composite_message_to_player, ":player", coop_ev_btl_s2c_act, coop_msg_reg),
    (try_end),
  ]),
]


# ---- What people wear. Native lets nobody into a hall with weapons, helmet and mail (af_castle_lord): civil things only.
_SAVE = 1200 # like _kit_save of v43, in coop_layout_scratch
_dress = [
  # Scene server, before he is born. INPUT: troop, kind of the scene. OUTPUT: reg0 = 1 -> undress him again
  ("coop_dress_on", [
    (store_script_param, ":troop", 1), (store_script_param, ":kind", 2),
    (assign, ":done", 0),
    (try_begin),
      (this_or_next|eq, ":kind", coop_scene_castle), (eq, ":kind", coop_scene_wedding),
      (gt, ":troop", 0), (troop_is_hero, ":troop"),
      (assign, ":bride", -1), (assign, ":bishop", -1),
      (dict_get_int, ":player_bride", "$g_coop_btl_dict", "@wed_pl_bride", 0),
      (try_begin), (eq, ":player_bride", 0), (dict_get_int, ":bride", "$g_coop_btl_dict", "@wed_npc", -1), (try_end),
      (try_begin), (eq, ":kind", coop_scene_wedding), (dict_get_int, ":bishop", "$g_coop_btl_dict", "@wed_bishop", -1), (try_end),
      # v46: the campaign says what he wears; otherwise the best he has here. reg20 is his number in the scene.
      (str_store_string, s51, "@npc_{reg20}_b"), (dict_get_int, ":body", "$g_coop_btl_dict", s51, -1),
      (try_begin),
        (gt, ":body", 0),
        (str_store_string, s51, "@npc_{reg20}_h"), (dict_get_int, ":head", "$g_coop_btl_dict", s51, -1),
        (str_store_string, s51, "@npc_{reg20}_f"), (dict_get_int, ":foot", "$g_coop_btl_dict", s51, -1),
        (str_store_string, s51, "@npc_{reg20}_g"), (dict_get_int, ":hand", "$g_coop_btl_dict", s51, -1),
      (else_try),
        (call_script, "script_coop_civil_things", ":troop"),
        (assign, ":head", reg0), (assign, ":body", reg1), (assign, ":foot", reg2), (assign, ":hand", reg3),
      (try_end),
      (troop_get_inventory_capacity, ":cap", ":troop"),
      (try_begin),
        (eq, ":troop", ":bride"), (assign, ":head", "itm_bride_crown"), (assign, ":body", "itm_bride_dress"), (assign, ":foot", "itm_bride_shoes"), (assign, ":hand", -1),
      (else_try),
        (eq, ":troop", ":bishop"), (assign, ":head", -1), (assign, ":body", "itm_courtly_outfit"), (assign, ":foot", "itm_blue_hose"), (assign, ":hand", -1),
      (try_end),
      (gt, ":body", 0), # nobody stands there without clothes
      (try_for_range, ":k", 0, ":cap"),
        (troop_get_inventory_slot, ":item", ":troop", ":k"),
        (assign, ":mod", 0), (try_begin), (gt, ":item", 0), (troop_get_inventory_slot_modifier, ":mod", ":troop", ":k"), (try_end),
        (store_mul, ":s", ":k", 2), (val_add, ":s", _SAVE), (troop_set_slot, coop_layout_scratch, ":s", ":item"),
        (val_add, ":s", 1), (troop_set_slot, coop_layout_scratch, ":s", ":mod"),
        (troop_set_inventory_slot, ":troop", ":k", -1),
      (try_end),
      (try_begin), (gt, ":head", 0), (troop_set_inventory_slot, ":troop", ek_head, ":head"), (try_end),
      (troop_set_inventory_slot, ":troop", ek_body, ":body"),
      (try_begin), (gt, ":foot", 0), (troop_set_inventory_slot, ":troop", ek_foot, ":foot"), (try_end),
      (try_begin), (gt, ":hand", 0), (troop_set_inventory_slot, ":troop", ek_gloves, ":hand"), (try_end),
      (assign, ":done", 1),
    (try_end),
    (assign, reg0, ":done"),
  ]),
  ("coop_dress_off", [
    (store_script_param_1, ":troop"),
    (troop_get_inventory_capacity, ":cap", ":troop"),
    (try_for_range, ":k", 0, ":cap"),
      (store_mul, ":s", ":k", 2), (val_add, ":s", _SAVE), (troop_get_slot, ":item", coop_layout_scratch, ":s"),
      (val_add, ":s", 1), (troop_get_slot, ":mod", coop_layout_scratch, ":s"),
      (troop_set_inventory_slot, ":troop", ":k", ":item"),
      (gt, ":item", 0), (troop_set_inventory_slot_modifier, ":troop", ":k", ":mod"),
    (try_end),
  ]),
]


# ---- The campaign
_camp = [
  # INPUT: the player's character, the other one. He is married now; the church is where they stand. OUTPUT: reg0 = 1 -> s57, reg1
  ("coop_wedding_set", [
    (store_script_param, ":actor", 1), (store_script_param, ":spouse", 2),
    (assign, ":done", 0),
    (store_sub, ":party", ":actor", "trp_coop_player_00"),
    (try_begin),
      (is_between, ":party", 0, coop_max_players), (val_add, ":party", "p_coop_player_00"), (party_is_active, ":party"),
      (assign, ":place", -1), (assign, ":near", 4),
      (try_for_range, ":center", walled_centers_begin, walled_centers_end),
        (party_slot_eq, ":center", slot_center_is_besieged_by, -1),
        (store_distance_to_party_from_party, ":far", ":party", ":center"), (lt, ":far", ":near"),
        (assign, ":near", ":far"), (assign, ":place", ":center"),
      (try_end),
      (gt, ":place", 0),
      (store_add, ":mark", ":place", 1), (store_current_hours, ":until"), (val_add, ":until", coop_wed_wait_hours),
      (party_set_slot, ":party", slot_party_coop_wed_center, ":mark"), (party_set_slot, ":party", slot_party_coop_wed_until, ":until"),
      (party_set_slot, ":party", slot_party_coop_wed_state, 1), (party_set_slot, ":party", slot_party_coop_wed_spouse, ":spouse"),
      (assign, ":done", 1),
      (party_get_slot, ":slot", ":party", slot_party_coop_battle), (gt, ":slot", 0), (val_sub, ":slot", 1), # who stands in that hall reads it there
      (party_get_slot, ":uid", ":party", slot_party_coop_owner_uid),
      (lua_set_top, 0), (lua_push_int, ":slot"), (lua_push_int, ":uid"), (lua_push_int, coop_center_act_wed_told * 10 + 1), (lua_push_int, 0),
      (lua_call, "@coop_ipc_campaign_send_social_res", 4), (lua_set_top, 0),
    (try_end),
    (try_begin), (eq, ":done", 1), (str_store_party_name, s57, ":place"), (assign, reg1, coop_wed_wait_hours), (try_end),
    (assign, reg0, ":done"),
  ]),

  # INPUT: center. OUTPUT: reg0 = party of the one who marries here (or -1), reg1 = 1 the church waits, 2 the feast
  ("coop_wedding_here", [
    (store_script_param_1, ":center"),
    (assign, ":who", -1), (assign, ":state", 0), (store_add, ":mark", ":center", 1), (store_current_hours, ":now"),
    (store_add, ":end", "p_coop_player_00", coop_max_players),
    (try_for_range, ":party", "p_coop_player_00", ":end"),
      (party_slot_eq, ":party", slot_party_coop_wed_center, ":mark"),
      (try_begin),
        (party_get_slot, ":until", ":party", slot_party_coop_wed_until), (ge, ":now", ":until"),
        (try_begin), # nobody came to the church: the feast is held all the same
          (party_slot_eq, ":party", slot_party_coop_wed_state, 1),
          (party_set_slot, ":party", slot_party_coop_wed_state, 2), (val_add, ":until", coop_wed_feast_hours), (party_set_slot, ":party", slot_party_coop_wed_until, ":until"),
        (try_end),
        (ge, ":now", ":until"),
        (party_set_slot, ":party", slot_party_coop_wed_center, 0), (party_set_slot, ":party", slot_party_coop_wed_state, 0),
      (try_end),
      (party_slot_eq, ":party", slot_party_coop_wed_center, ":mark"),
      (party_get_slot, ":his", ":party", slot_party_coop_wed_state),
      (this_or_next|eq, ":who", -1), (eq, ":his", 1), # the church goes first
      (neq, ":state", 1),
      (assign, ":who", ":party"), (assign, ":state", ":his"),
    (try_end),
    (assign, reg0, ":who"), (assign, reg1, ":state"),
  ]),

  # The door of the hall. The church opens for the one who marries and, while he is in it, for everybody. Until then the hall is a hall.
  # INPUT: kind he asks for, center, his party. OUTPUT: reg0 = the kind that opens
  ("coop_wedding_door", [
    (store_script_param, ":kind", 1), (store_script_param, ":center", 2), (store_script_param, ":party", 3),
    (try_begin),
      (eq, ":kind", coop_scene_wedding), (assign, ":kind", coop_scene_castle), # nobody asks for it by name
    (try_end),
    (try_begin),
      (eq, ":kind", coop_scene_castle), (is_between, ":center", walled_centers_begin, walled_centers_end),
      (call_script, "script_coop_wedding_here", ":center"), (assign, ":pair", reg0), (ge, ":pair", 0), (eq, reg1, 1),
      (assign, ":open", 0),
      (try_begin), (eq, ":pair", ":party"), (assign, ":open", 1), (try_end),
      (try_for_range, ":slot", 0, coop_battle_max_slots),
        (store_add, ":meta", "p_coop_player_00", ":slot"),
        (party_slot_eq, ":meta", slot_battle_meta_active, 1), (party_slot_eq, ":meta", slot_battle_meta_mode, 1),
        (party_slot_eq, ":meta", slot_battle_meta_center, ":center"), (party_slot_eq, ":meta", slot_battle_meta_skind, coop_scene_wedding),
        (assign, ":open", 1),
      (try_end),
      (eq, ":open", 1),
      (assign, ":kind", coop_scene_wedding),
    (try_end),
    (assign, reg0, ":kind"),
  ]),

  # One more person in the file of the scene. INPUT: file, number, troop, entry. OUTPUT: reg0 = the next number
  ("coop_scene_person", [
    (store_script_param, ":d", 1), (store_script_param, ":n", 2), (store_script_param, ":troop", 3), (store_script_param, ":entry", 4),
    (try_begin),
      (gt, ":troop", 0), (lt, ":n", 24),
      (assign, reg20, ":n"),
      (str_store_string, s51, "@npc_{reg20}_t"), (dict_set_int, ":d", s51, ":troop"),
      (str_store_string, s51, "@npc_{reg20}_ep"), (dict_set_int, ":d", s51, ":entry"),
      (val_add, ":n", 1),
    (try_end),
    (assign, reg0, ":n"),
  ]),

  # The names and roles, for the church and for the hall. INPUT: file, center, number of people so far, kind. OUTPUT: reg0 = people
  ("coop_feast_people", [
    (store_script_param, ":d", 1), (store_script_param, ":center", 2), (store_script_param, ":n", 3), (store_script_param, ":kind", 4),
    (assign, ":feast", coop_feast_none),
    (try_begin),
      (this_or_next|eq, ":kind", coop_scene_castle), (eq, ":kind", coop_scene_wedding),
      (store_faction_of_party, ":fac", ":center"),
      (try_begin), # coop_feast_door of v41 looks at the same slots
        (is_between, ":fac", kingdoms_begin, kingdoms_end),
        (faction_slot_eq, ":fac", slot_faction_ai_state, sfai_feast), (faction_slot_eq, ":fac", slot_faction_ai_object, ":center"),
        (assign, ":feast", coop_feast_lord),
      (try_end),
      (call_script, "script_coop_wedding_here", ":center"), (assign, ":party", reg0), (assign, ":state", reg1),
      (ge, ":party", 0),
      (this_or_next|eq, ":state", 2), (eq, ":kind", coop_scene_wedding),
      (assign, ":feast", coop_feast_wedding),
      (party_get_slot, ":spouse", ":party", slot_party_coop_wed_spouse), (party_get_slot, ":uid", ":party", slot_party_coop_owner_uid),
      (store_sub, ":actor", ":party", "p_coop_player_00"), (val_add, ":actor", "trp_coop_player_00"),
      (troop_get_type, ":woman", ":actor"), (val_mod, ":woman", 2),
      (dict_set_int, ":d", "@wed_npc", ":spouse"), (dict_set_int, ":d", "@wed_uid", ":uid"), (dict_set_int, ":d", "@wed_pl_bride", ":woman"),
      (str_store_troop_name, s52, ":actor"), (dict_set_str, ":d", "@wed_name", s52),
      (try_begin),
        (eq, ":kind", coop_scene_castle),
        (assign, ":there", 0),
        (try_for_range, ":k", 0, ":n"),
          (assign, reg20, ":k"), (str_store_string, s51, "@npc_{reg20}_t"), (dict_get_int, ":troop", ":d", s51, 0), (eq, ":troop", ":spouse"), (assign, ":there", 1),
        (try_end),
        (eq, ":there", 0),
        (store_add, ":entry", 14, ":n"), (val_min, ":entry", 31), (val_max, ":entry", 16),
        (call_script, "script_coop_scene_person", ":d", ":n", ":spouse", ":entry"), (assign, ":n", reg0),
      (else_try),
        (eq, ":kind", coop_scene_wedding),
        # Native start_wedding_cutscene: the king joins them, the father or guardian leads the bride, the lords and ladies look on.
        (assign, ":bishop", "trp_temporary_minister"),
        (assign, ":dad", -1),
        (assign, ":bride", ":spouse"), (try_begin), (eq, ":woman", 1), (assign, ":bride", ":actor"), (try_end),
        (troop_get_slot, ":father", ":bride", slot_troop_father), (troop_get_slot, ":guardian", ":bride", slot_troop_guardian),
        (try_begin), (is_between, ":father", active_npcs_begin, kingdom_ladies_begin), (troop_slot_eq, ":father", slot_troop_occupation, slto_kingdom_hero), (neq, ":father", ":spouse"), (assign, ":dad", ":father"),
        (else_try), (is_between, ":guardian", active_npcs_begin, kingdom_ladies_begin), (troop_slot_eq, ":guardian", slot_troop_occupation, slto_kingdom_hero), (neq, ":guardian", ":spouse"), (assign, ":dad", ":guardian"), (try_end),
        (try_begin),
          (is_between, ":fac", kingdoms_begin, kingdoms_end), (faction_get_slot, ":king", ":fac", slot_faction_leader),
          (is_between, ":king", active_npcs_begin, active_npcs_end), (neq, ":king", ":dad"), (neq, ":king", ":spouse"),
          (assign, ":bishop", ":king"),
        (try_end),
        (try_begin), (eq, ":dad", -1), (neq, ":bishop", "trp_temporary_minister"), (assign, ":dad", "trp_temporary_minister"), (try_end),
        (dict_set_int, ":d", "@wed_dad", ":dad"), (dict_set_int, ":d", "@wed_bishop", ":bishop"),
        (call_script, "script_coop_scene_person", ":d", 0, ":spouse", 1), (assign, ":n", reg0),
        (call_script, "script_coop_scene_person", ":d", ":n", ":dad", 2), (assign, ":n", reg0),
        (call_script, "script_coop_scene_person", ":d", ":n", ":bishop", 3), (assign, ":n", reg0),
        (assign, ":entry", 4),
        (try_for_range, ":pass", 0, 2), # first who is really in this place, then the rest of the kingdom
          (try_for_range, ":guest", active_npcs_begin, kingdom_ladies_end),
            (lt, ":n", 22), (lt, ":entry", 28),
            (neq, ":guest", ":spouse"), (neq, ":guest", ":dad"), (neq, ":guest", ":bishop"),
            (this_or_next|troop_slot_eq, ":guest", slot_troop_occupation, slto_kingdom_hero), (troop_slot_eq, ":guest", slot_troop_occupation, slto_kingdom_lady),
            (store_troop_faction, ":his", ":guest"), (eq, ":his", ":fac"),
            (neg|troop_slot_ge, ":guest", slot_troop_prisoner_of_party, 0),
            (assign, ":here", 0),
            (try_begin),
              (troop_slot_eq, ":guest", slot_troop_cur_center, ":center"), (assign, ":here", 1),
            (else_try),
              (troop_get_slot, ":led", ":guest", slot_troop_leaded_party), (gt, ":led", 0), (party_is_active, ":led"),
              (party_get_attached_to, ":at", ":led"), (eq, ":at", ":center"), (assign, ":here", 1),
            (try_end),
            (store_sub, ":want", 1, ":pass"), (eq, ":here", ":want"),
            (call_script, "script_coop_scene_person", ":d", ":n", ":guest", ":entry"), (assign, ":n", reg0), (val_add, ":entry", 1),
          (try_end),
        (try_end),
      (try_end),
    (try_end),
    (dict_set_int, ":d", "@feast", ":feast"),
    (assign, reg0, ":n"),
  ]),

  # The bride is a player: she wears the dress, whoever opens the scene. INPUT: file, unique id, center, kind
  ("coop_wedding_dress", [
    (store_script_param, ":d", 1), (store_script_param, ":uid", 2), (store_script_param, ":center", 3), (store_script_param, ":kind", 4),
    (try_begin),
      (this_or_next|eq, ":kind", coop_scene_castle), (eq, ":kind", coop_scene_wedding),
      (call_script, "script_coop_wedding_here", ":center"), (assign, ":party", reg0), (assign, ":state", reg1),
      (ge, ":party", 0), (party_slot_eq, ":party", slot_party_coop_owner_uid, ":uid"),
      (try_begin), # everybody on the map hears that it is about to begin
        (eq, ":state", 1), (eq, ":kind", coop_scene_wedding),
        (store_sub, ":actor", ":party", "p_coop_player_00"), (val_add, ":actor", "trp_coop_player_00"),
        (str_store_troop_name, s55, ":actor"), (str_store_party_name, s57, ":center"),
        (str_store_string, s61, "str_coop_v44_ceremony"),
        (try_for_players, ":p", 1), (player_is_active, ":p"), (call_script, "script_coop_server_notice", ":p"), (try_end),
      (try_end),
      (store_sub, ":actor", ":party", "p_coop_player_00"), (val_add, ":actor", "trp_coop_player_00"),
      (troop_get_type, ":woman", ":actor"), (val_mod, ":woman", 2), (eq, ":woman", 1),
      (assign, reg22, ":uid"),
      (try_for_range, ":ek", 0, 9),
        (assign, ":item", -1),
        (try_begin), (eq, ":ek", ek_head), (assign, ":item", "itm_bride_crown"),
        (else_try), (eq, ":ek", ek_body), (assign, ":item", "itm_bride_dress"),
        (else_try), (eq, ":ek", ek_foot), (assign, ":item", "itm_bride_shoes"), (try_end),
        (this_or_next|ge, ":item", 0), (is_between, ":ek", ek_head, ek_horse + 1),
        (assign, reg23, ":ek"), (str_store_string, s51, "@pl_{reg22}_eq{reg23}"), (dict_set_int, ":d", s51, ":item"),
      (try_end),
    (try_end),
  ]),

  # What the scene reports. INPUT: party, troop, center, what, arg. OUTPUT: reg0 = 1 fine, reg1 = value for the scene
  ("coop_feast_told", [
    (store_script_param, ":party", 1), (store_script_param, ":troop", 2), (store_script_param, ":center", 3),
    (store_script_param, ":what", 4), (store_script_param, ":arg", 5),
    (assign, ":ok", 0), (assign, ":value", 0), (store_current_hours, ":now"),
    (try_begin),
      (eq, ":what", coop_center_act_meal), (is_between, ":arg", 1, 5),
      (assign, ":price", 0),
      (try_begin), # in the hall he is a guest
        (party_get_slot, ":slot", ":party", slot_party_coop_battle), (gt, ":slot", 0),
        (store_add, ":meta", "p_coop_player_00", ":slot"), (val_sub, ":meta", 1), (party_slot_eq, ":meta", slot_battle_meta_skind, coop_scene_tavern),
        (assign, ":price", coop_price_drink), (try_begin), (eq, ":arg", 1), (assign, ":price", coop_price_food), (try_end),
        (try_begin), (eq, ":arg", 4), (store_mul, ":price", coop_price_drink, coop_con_cups), (try_end),
      (try_end),
      (store_troop_gold, ":gold", ":troop"), (assign, ":value", ":arg"),
      (try_begin), (ge, ":arg", 3), (val_min, ":price", ":gold"), (val_max, ":price", 0), (try_end), # the round is on the house if his purse is empty
      (ge, ":gold", ":price"),
      (try_begin), (gt, ":price", 0), (troop_remove_gold, ":troop", ":price"), (try_end),
      (assign, ":ok", 1),
      (party_get_slot, ":last", ":party", slot_party_coop_meal_hour), (store_sub, ":spent", ":now", ":last"),
      (this_or_next|le, ":last", 0), (this_or_next|lt, ":spent", 0), (ge, ":spent", coop_meal_hours),
      (store_add, ":at", ":now", 0), (val_max, ":at", 1), (party_set_slot, ":party", slot_party_coop_meal_hour, ":at"),
      (call_script, "script_coop_party_cheer", ":party", coop_meal_morale),
      (store_troop_health, ":health", ":troop"), (val_add, ":health", coop_meal_health), (val_min, ":health", 100), (troop_set_health, ":troop", ":health"),
      (val_add, ":value", 8),
    (else_try),
      (eq, ":what", coop_center_act_contest), # v45
      (call_script, "script_coop_contest_told", ":party", ":troop", ":arg"),
      (assign, ":ok", reg0), (assign, ":value", reg1),
    (else_try),
      (eq, ":what", coop_center_act_wed_done),
      (call_script, "script_coop_wedding_here", ":center"), (assign, ":pair", reg0), (assign, ":state", reg1),
      (ge, ":pair", 0), (gt, ":state", 0),
      (try_begin),
        (eq, ":state", 1),
        (party_set_slot, ":pair", slot_party_coop_wed_state, 2),
        (store_add, ":until", ":now", coop_wed_feast_hours), (party_set_slot, ":pair", slot_party_coop_wed_until, ":until"),
      (try_end),
      (call_script, "script_coop_party_cheer", ":party", 5),
      (assign, ":ok", 1),
    (try_end),
    (assign, reg0, ":ok"), (assign, reg1, ":value"),
  ]),

  # Test worlds only: married in one step, the old marriage is forgotten. INPUT: character, castle or town
  ("cf_coop_test_marry", [
    (store_script_param, ":actor", 1), (store_script_param, ":center", 2),
    (is_between, ":center", walled_centers_begin, walled_centers_end),
    (store_faction_of_party, ":fac", ":center"),
    (troop_get_type, ":woman", ":actor"), (val_mod, ":woman", 2),
    (assign, ":spouse", -1),
    (try_for_range, ":one", active_npcs_begin, kingdom_ladies_end),
      (eq, ":spouse", -1),
      (store_troop_faction, ":his", ":one"), (eq, ":his", ":fac"),
      (troop_get_type, ":type", ":one"), (val_mod, ":type", 2), (neq, ":type", ":woman"),
      (try_begin), (eq, ":woman", 0), (assign, ":want", slto_kingdom_lady), (else_try), (assign, ":want", slto_kingdom_hero), (try_end),
      (troop_slot_eq, ":one", slot_troop_occupation, ":want"),
      (neg|troop_slot_ge, ":one", slot_troop_spouse, 1), (neg|troop_slot_ge, ":one", slot_troop_betrothed, 1),
      (neg|faction_slot_eq, ":fac", slot_faction_leader, ":one"),
      (assign, ":spouse", ":one"),
    (try_end),
    (gt, ":spouse", 0),
    (try_begin),
      (troop_get_slot, ":old", ":actor", slot_troop_spouse), (gt, ":old", 0), (troop_set_slot, ":old", slot_troop_spouse, -1),
    (try_end),
    (troop_set_slot, ":actor", slot_troop_spouse, -1), (troop_set_slot, ":actor", slot_troop_betrothed, -1),
    (call_script, "script_coop_server_complete_wedding", ":actor", ":spouse"),
    (troop_slot_eq, ":actor", slot_troop_spouse, ":spouse"),
  ]),

  ("coop_party_cheer", [
    (store_script_param, ":party", 1), (store_script_param, ":more", 2),
    (party_get_morale, ":morale", ":party"), (val_add, ":morale", ":more"), (val_clamp, ":morale", 0, 101),
    (party_set_morale, ":party", ":morale"), (party_set_slot, ":party", slot_party_coop_morale, ":morale"),
  ]),
]


# ---- The game of the player
def _shot(rot_z, rot_x, x, y, z):
  return [(init_position, pos51), (position_rotate_z, pos51, rot_z), (position_rotate_x, pos51, rot_x),
          (position_set_x, pos51, x), (position_set_y, pos51, y), (position_set_z, pos51, z)]

_client = [
  # Message 145
  ("coop_client_act", [
    (set_fixed_point_multiplier, 100),
    _get(":type", 4),
    (try_begin),
      (eq, ":type", 0),
      _get(":kind", 4), _get(":feast", 4), _get(":air", 3), (call_script, "script_coop_client_air_begins", ":air"), # v48
      (call_script, "script_coop_client_music", ":kind", ":feast"),
      (try_begin), (eq, ":kind", coop_scene_castle), (gt, ":feast", 0), (call_script, "script_coop_client_line", L["feast"]), (try_end),
      (try_begin), (neq, ":kind", coop_scene_arena), (neq, ":kind", coop_scene_dungeon), (call_script, "script_coop_client_line", L["keys"]), (call_script, "script_coop_client_line", L["keys_2"]),
      (else_try), # v49
        (eq, ":kind", coop_scene_arena), (str_store_string, s61, "str_coop_v49_arena_keys"),
        (call_script, "script_coop_client_show_text", 300), (display_message, s61, 0xFFFFCC66), (call_script, "script_coop_client_show_tick"),
      (try_end),
    (else_try),
      (eq, ":type", 1),
      _get(":agent", 16), _get(":act", 4), _get(":anim", 16), _get(":chan", 1), _get(":hold", 1), _get(":place", 1), _get(":prop", 16),
      _get(":x", 24), _get(":y", 24), _get(":z", 24), _get(":rot", 10),
      (val_sub, ":x", _zero), (val_sub, ":y", _zero), (val_sub, ":z", _zero),
      (agent_is_active, ":agent"),
      (init_position, pos51), (position_set_x, pos51, ":x"), (position_set_y, pos51, ":y"), (position_set_z, pos51, ":z"), (position_rotate_z, pos51, ":rot"),
      (agent_set_slot, ":agent", slot_agent_coop_act, ":act"),
      (try_begin), (gt, ":prop", 0), (store_sub, ":inst", ":prop", 1), (neg|prop_instance_is_valid, ":inst"), (assign, ":prop", 0), (try_end),
      (call_script, "script_coop_pose_set", ":agent", ":anim", ":chan", ":hold", ":place", ":prop"),
      (try_begin), (eq, ":act", coop_act_clap), (agent_play_sound, ":agent", "snd_coop_clap"), (try_end), # v46
    (else_try),
      (eq, ":type", 2),
      _get(":line", 6), _get(reg1, 12), _get(":other", 16), (multiplayer_cur_message_get_string, s1),
    ] + own_words(s1) + [
      (str_clear, s2), (try_begin), (gt, ":other", 0), (str_store_troop_name, s2, ":other"), (try_end),
      (is_between, ":line", 0, len(_LINES)),
      (call_script, "script_coop_client_line", ":line"),
    (else_try),
      (ge, ":type", 4), (call_script, "script_coop_client_act_more", ":type"), # v45
    (else_try),
      (eq, ":type", 3),
      _get(":shot", 4),
      (assign, "$g_coop_film", ":shot"),
      (try_begin),
        (eq, ":shot", 0), (mission_cam_set_mode, 0, 0, 0),
      (else_try),
        (mission_cam_set_mode, 1, 0, 0),
        (try_begin),
          (eq, ":shot", 1),
  ] + _shot(-90, 0, 300, 950, 420) + [(mission_cam_set_position, pos51)] + _shot(-90, 0, 175, 950, 320) + [(mission_cam_animate_to_position, pos51, 4000, 0),
        (else_try),
          (eq, ":shot", 2),
  ] + _shot(-140, -15, -625, -530, 180) + [(mission_cam_set_position, pos51),
        (else_try),
  ] + _shot(-45, -10, -900, -850, 230) + [(mission_cam_set_position, pos51),
        (try_end),
      (try_end),
    (try_end),
  ]),

  # INPUT: number of the line. s1, s2 and reg1 are filled in.
  ("coop_client_line", [
    (store_script_param_1, ":line"),
    (val_add, ":line", "str_coop_v44_" + _LINES[0][0]),
    (str_store_string, s61, ":line"),
    (call_script, "script_coop_client_show_text", 300),
    (display_message, s61, 0xFFFFCC66),
    (call_script, "script_coop_client_show_tick"),
  ]),

  # Every frame of a shared scene.
  ("coop_client_act_keys", [
    # v57: here they sit, eat, dance. The menu of orders opens when the key comes up, omit_key_once hides only that it went down.
    (try_for_range, ":key", gk_order_1, gk_order_6 + 1), (game_key_set_disabled, ":key", 1), (try_end),
    (game_key_set_disabled, gk_order_7, 1), (game_key_set_disabled, gk_order_8, 1),
    (try_begin),
      (eq, "$g_coop_btl_returning", 0), (eq, "$g_coop_film", 0), (eq, "$g_coop_con_phase", 0),
      (eq, "$g_coop_ch_window", 0), # v55
      (neg|is_presentation_active, "prsnt_coop_dialog"), (neg|is_presentation_active, "prsnt_coop_loading"),
      (assign, ":act", -1),
      (try_begin), (key_clicked, key_f1), (assign, ":act", coop_act_sit),
      (else_try), (key_clicked, key_f2), (assign, ":act", coop_act_eat),
      (else_try), (key_clicked, key_f3), (assign, ":act", coop_act_drink),
      (else_try), (key_clicked, key_f4), (assign, ":act", coop_act_dance),
      (else_try), (key_clicked, key_f5), (assign, ":act", coop_act_cheer),
      (else_try), (key_clicked, key_f6), (assign, ":act", coop_act_bow),
      (else_try), (key_clicked, key_f7), (assign, ":act", coop_act_toast), # v45
      (else_try), (key_clicked, key_f8), (assign, ":act", coop_act_wrestle),
      (else_try), (key_clicked, key_f9), (assign, ":act", coop_act_contest),
      (else_try), (key_clicked, key_h), (assign, ":act", coop_act_clap), # v46
      (else_try), (key_clicked, key_f10), (call_script, "script_coop_client_chess_send", 0, 0, 0, 0), # v55
      (else_try), # he walks away: he gets up first
        (this_or_next|game_key_clicked, gk_move_forward), (this_or_next|game_key_clicked, gk_move_backward),
        (this_or_next|game_key_clicked, gk_move_left), (this_or_next|game_key_clicked, gk_move_right), (game_key_clicked, gk_jump),
        (multiplayer_get_my_player, ":me"), (ge, ":me", 0), (player_get_agent_id, ":mine", ":me"), (ge, ":mine", 0), (agent_is_active, ":mine"),
        (agent_slot_ge, ":mine", slot_agent_coop_act, 1), (neg|agent_slot_eq, ":mine", slot_agent_coop_act, coop_act_role),
        (agent_slot_eq, ":mine", slot_agent_coop_act_chan, 0), # with food in his hand he may walk about
        (assign, ":act", coop_act_none),
      (try_end),
      (ge, ":act", 0),
  ] + _head + [
      _put(":act", 4), _put(0, 4),
      (multiplayer_send_composite_message_to_server, coop_ev_btl_c2s_act, coop_msg_reg),
    (try_end),
  ]),

  # The music of Native for this place. INPUT: kind of the scene (-1 a battle, -2 a siege, -3 the map), feast
  ("coop_client_music", [
    (store_script_param, ":kind", 1), (store_script_param, ":feast", 2),
    (assign, ":sit", mtf_sit_town),
    (try_begin), (eq, ":kind", -3), (assign, ":sit", mtf_sit_travel),
    (else_try), (eq, ":kind", -2), (assign, ":sit", mtf_sit_siege),
    (else_try), (eq, ":kind", -1), (assign, ":sit", mtf_sit_fight),
    (else_try), (eq, ":kind", coop_scene_tavern), (assign, ":sit", mtf_sit_tavern),
    (else_try), (eq, ":kind", coop_scene_arena), (assign, ":sit", mtf_sit_arena),
    (else_try), (eq, ":kind", coop_scene_castle), (gt, ":feast", 0), (assign, ":sit", mtf_sit_feast),
    (try_end),
    (try_begin),
      (eq, ":kind", coop_scene_wedding), (play_track, "track_wedding", 2),
    (else_try),
      (music_set_situation, ":sit"), (music_set_culture, mtf_culture_all),
    (try_end),
    (assign, "$g_coop_music", ":kind"),
  ]),
]

# ---- What the comparison with the engine of Native found (docs/NATIVE_DENETIMI_V43.md)
_rules = [
  # mbItem::getDifficulty: the quality of a thing changes what it asks for. INPUT: item, what its kind asks for, quality. OUTPUT: reg0
  ("coop_item_need", [
    (store_script_param, ":item", 1), (store_script_param, ":need", 2), (store_script_param, ":mod", 3),
    (try_begin),
      (gt, ":need", 0), (item_get_type, ":type", ":item"),
      (try_begin),
        (eq, ":type", itp_type_horse),
        (try_begin), (eq, ":mod", imod_stubborn), (val_add, ":need", 1), (else_try), (eq, ":mod", imod_timid), (val_sub, ":need", 1),
        (else_try), (eq, ":mod", imod_champion), (val_add, ":need", 2), (try_end),
      (else_try),
        (try_begin), (eq, ":mod", imod_masterwork), (val_add, ":need", 4), (else_try), (eq, ":mod", imod_heavy), (val_add, ":need", 1),
        (else_try), (eq, ":mod", imod_strong), (val_add, ":need", 2), (try_end),
      (try_end),
    (try_end),
    (assign, reg0, ":need"),
  ]),

  # mbParty::getSkill gives the reference books (+1 surgery, wound treatment) only to trp_player. Here every leader is a player.
  # INPUT: party, skill. OUTPUT: reg0
  ("coop_party_skill_read", [
    (store_script_param, ":party", 1), (store_script_param, ":skill", 2),
    (party_get_skill_level, ":now", ":party", ":skill"),
    (try_begin),
      (party_slot_ge, ":party", slot_party_coop_player, 1),
      (assign, ":book", -1),
      (try_begin), (eq, ":skill", "skl_surgery"), (assign, ":book", "itm_book_surgery_reference"),
      (else_try), (eq, ":skill", "skl_wound_treatment"), (assign, ":book", "itm_book_wound_treatment_reference"), (try_end),
      (gt, ":book", 0),
      (party_stack_get_troop_id, ":leader", ":party", 0), (gt, ":leader", 0), (troop_is_hero, ":leader"),
      (store_troop_health, ":health", ":leader"), (ge, ":health", 15), # the engine leaves out who is wounded
      (call_script, "script_get_troop_item_amount", ":leader", ":book"), (gt, reg0, 0),
      (store_skill_level, ":his", ":skill", ":leader"), # with the book
      (store_sub, ":bare", ":his", 1),
      # the bonus of the leader: +1 at 2, 5, 8 and 10
      (assign, ":old", 0), (assign, ":new", 0),
      (try_for_range, ":step", 0, 4),
        (store_mul, ":at", ":step", 3), (val_add, ":at", 2), (val_min, ":at", 10),
        (try_begin), (ge, ":bare", ":at"), (val_add, ":old", 1), (try_end),
        (try_begin), (ge, ":his", ":at"), (val_add, ":new", 1), (try_end),
      (try_end),
      (val_sub, ":now", ":old"), (val_max, ":now", ":his"), (val_add, ":now", ":new"),
    (try_end),
    (assign, reg0, ":now"),
  ]),

  # mbParty::updateHour heals the lame horses of the main party only: skill * 0.1 % each hour, half as much again while it rests.
  # Every six hours. INPUT: party, wound treatment, 2 = he rests
  ("coop_horses_heal", [
    (store_script_param, ":party", 1), (store_script_param, ":skill", 2), (store_script_param, ":rest", 3),
    (try_begin),
      (gt, ":skill", 0), (party_slot_ge, ":party", slot_party_coop_player, 1),
      (party_stack_get_troop_id, ":leader", ":party", 0), (gt, ":leader", 0), (troop_is_hero, ":leader"),
      (store_mul, ":chance", ":skill", 6), (try_begin), (eq, ":rest", 2), (val_mul, ":chance", 3), (val_div, ":chance", 2), (try_end),
      (troop_get_inventory_capacity, ":cap", ":leader"),
      (try_for_range, ":k", 0, ":cap"),
        (troop_get_inventory_slot, ":item", ":leader", ":k"), (gt, ":item", 0),
        (item_get_type, ":type", ":item"), (eq, ":type", itp_type_horse),
        (troop_get_inventory_slot_modifier, ":mod", ":leader", ":k"), (eq, ":mod", imod_lame),
        (store_random_in_range, ":luck", 0, 1000), (lt, ":luck", ":chance"),
        (troop_set_inventory_slot_modifier, ":leader", ":k", imod_plain),
      (try_end),
    (try_end),
  ]),

  # The training grounds are not needed: off the map, in old worlds as well. Both sides.
  ("coop_close_grounds", [
    (try_begin),
      (neq, "$g_coop_training_grounds", 1),
      (try_for_range, ":place", training_grounds_begin, training_grounds_end),
        (party_is_active, ":place"), (disable_party, ":place"),
      (try_end),
    (try_end),
  ]),
]

coop_v44_scripts = _pose + _acts + _wedding + _dress + _camp + _client + _rules
