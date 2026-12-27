# -*- coding: utf-8 -*-
# Warband Co-op Campaign - v56b, chess at a real table.
#
# The board and the men stand in the scene (module_files/Resource/coop_chess.brf, written by tools/make_chess_brf.py), so
# everybody in the tavern sees the game. The scene server puts them there and moves them; both players sit on the two
# stools and look down at the board with their own eyes. The rules stay in lua/coop/chess.lua, the talk with the server and
# the window in module_coop_v55.py. The marks on the squares are things of the scene as well: every client puts its own.
from header_common import *
from header_operations import *
from header_presentations import *
from header_triggers import *
from module_constants import *
from module_coop_constants import *

SQUARE, TOP, SEAT, STOOL = 6, 80, 52, 66 # cm (position_move_x counts in cm, whatever the multiplier), as in tools/make_chess_brf.py
_SET, _MAN = "spr_coop_chess_set", "spr_coop_chess_w_pawn" # the men follow each other: 1..6 white, 7..12 black
_DOT, _MARK = "spr_coop_chess_dot", "spr_coop_chess_mark"
_DOTS, _MARKS = 28, 3 # a queen has at most 27 squares; from, last move
# Slots of a board: man + 1 on each square, which man, what lies beside it, how much, players, when it goes
_ON, _KIND, _OUT = 100, 170, 240
_SIDE = 16 + 8 # original pieces plus a replacement for every promoted pawn
_OUTS = _OUT + 2 * _SIDE
_P1, _TILL = _OUTS + 2, _OUTS + 4
_T = "trp_temp_array_b" # server: the new board, the new places. Nobody keeps anything here between two steps
_NEW, _PUT = 31000, 31100


def _spot(pos, base, sq, z=TOP):
  """pos = the middle of a square on the board of base"""
  return [(store_mod, ":sx", sq, 8), (store_div, ":sy", sq, 8),
          (val_mul, ":sx", 2), (val_sub, ":sx", 7), (val_mul, ":sx", SQUARE // 2), (val_mul, ":sy", 2), (val_sub, ":sy", 7), (val_mul, ":sy", SQUARE // 2),
          (copy_position, pos, base), (position_move_x, pos, ":sx"), (position_move_y, pos, ":sy"), (position_move_z, pos, z)]


_server = [
  # A thing of the pool. More than two games at a time need more than 24 pawns. INPUT: kind. OUTPUT: reg0 = thing + 1, 0 none
  ("coop_btl_chess_take", [
    (store_script_param_1, ":kind"),
    (assign, ":inst", -1),
    (scene_prop_get_num_instances, ":count", ":kind"),
    (try_for_range, ":k", 0, ":count"),
      (lt, ":inst", 0),
      (scene_prop_get_instance, ":one", ":kind", ":k"), (ge, ":one", 0), (scene_prop_slot_eq, ":one", slot_prop_coop_held, 0),
      (assign, ":inst", ":one"),
    (try_end),
    (try_begin),
      (lt, ":inst", 0), (lt, ":count", 80),
      (set_fixed_point_multiplier, 100), (init_position, pos53), (position_set_z, pos53, -5000),
      (set_spawn_position, pos53), (spawn_scene_prop, ":kind"), (assign, ":inst", reg0),
    (try_end),
    (try_begin), (ge, ":inst", 0), (scene_prop_set_slot, ":inst", slot_prop_coop_held, 1), (try_end),
    (store_add, reg0, ":inst", 1),
  ]),

  # Where is room for a table? INPUT: agent. OUTPUT: pos51 = the middle of it on the floor
  ("coop_btl_chess_room", [
    (store_script_param_1, ":agent"),
    (set_fixed_point_multiplier, 100),
    (agent_get_position, pos50, ":agent"),
    (try_begin), # he sits: the place where he stood before
      (agent_slot_ge, ":agent", slot_agent_coop_act_seat, 1),
      (agent_get_slot, ":x", ":agent", slot_agent_coop_back_x), (agent_get_slot, ":y", ":agent", slot_agent_coop_back_y), (agent_get_slot, ":z", ":agent", slot_agent_coop_back_z),
      (init_position, pos50), (position_set_x, pos50, ":x"), (position_set_y, pos50, ":y"), (position_set_z, pos50, ":z"),
    (try_end),
    (assign, ":best", -1), (copy_position, pos51, pos50),
    (try_for_range, ":try", 0, 33), # here, then in rings of 1.0, 1.8, 2.6 and 3.4 m
      (copy_position, pos52, pos50),
      (try_begin),
        (gt, ":try", 0),
        (store_sub, ":ring", ":try", 1), (store_mod, ":turn", ":ring", 8), (val_div, ":ring", 8),
        (val_mul, ":turn", 45), (position_rotate_z, pos52, ":turn"), (val_mul, ":ring", 80), (val_add, ":ring", 100), (position_move_y, pos52, ":ring"),
      (try_end),
      (assign, ":free", 0),
      (copy_position, pos54, pos50), (position_move_z, pos54, 110), (copy_position, pos55, pos52), (position_move_z, pos55, 110),
      (try_begin), # not through a wall
        (this_or_next|eq, ":try", 0), (position_has_line_of_sight_to_position, pos54, pos55), (val_add, ":free", 20),
      (try_end),
      (try_for_range, ":side", 0, 8), # benches, tables and walls round the middle, the floor is as high
        (copy_position, pos54, pos52), (store_mul, ":turn", ":side", 45), (position_rotate_z, pos54, ":turn"),
        (position_move_y, pos54, 95), (position_move_z, pos54, 30), (copy_position, pos55, pos52), (position_move_z, pos55, 30),
        (position_has_line_of_sight_to_position, pos55, pos54), (val_add, ":free", 2),
        (copy_position, pos55, pos54), (position_move_z, pos55, -60), (neg|position_has_line_of_sight_to_position, pos54, pos55), (val_add, ":free", 1),
      (try_end),
      (try_for_agents, ":one"),
        (agent_is_active, ":one"), (agent_is_human, ":one"), (agent_is_alive, ":one"), (agent_is_non_player, ":one"),
        (agent_get_position, pos55, ":one"), (get_distance_between_positions, ":far", pos52, pos55), (lt, ":far", 130), (val_sub, ":free", 6),
      (try_end),
      (gt, ":free", ":best"), (assign, ":best", ":free"), (copy_position, pos51, pos52),
    (try_end),
  ]),

  # A game begins: the table stands, both sit down. INPUT: white, black
  ("coop_btl_chess_set_up", [
    (store_script_param, ":a", 1), (store_script_param, ":b", 2),
    (call_script, "script_coop_btl_chess_away", ":a"), (call_script, "script_coop_btl_chess_away", ":b"),
    (player_get_agent_id, ":white", ":a"), (player_get_agent_id, ":black", ":b"),
    (call_script, "script_coop_btl_chess_room", ":black"),
    (copy_position, pos49, pos51),
    (call_script, "script_coop_btl_chess_take", _SET), (assign, ":set", reg0),
    (player_set_slot, ":a", slot_player_coop_ch_board, ":set"), (player_set_slot, ":b", slot_player_coop_ch_board, ":set"),
    (try_begin),
      (gt, ":set", 0), (val_sub, ":set", 1),
      (try_for_range, ":s", _ON, _TILL + 1), (scene_prop_set_slot, ":set", ":s", 0), (try_end),
      (set_fixed_point_multiplier, 100),
      (prop_instance_set_position, ":set", pos49),
      (scene_prop_set_slot, ":set", _P1, ":a"),
      (try_for_range, ":side", 0, 2),
        (assign, ":agent", ":white"), (try_begin), (eq, ":side", 1), (assign, ":agent", ":black"), (try_end),
        (try_begin), # where he gets up again
          (agent_slot_eq, ":agent", slot_agent_coop_act_seat, 0),
          (agent_get_position, pos50, ":agent"),
          (position_get_x, ":x", pos50), (position_get_y, ":y", pos50), (position_get_z, ":z", pos50), (position_get_rotation_around_z, ":rot", pos50),
          (agent_set_slot, ":agent", slot_agent_coop_back_x, ":x"), (agent_set_slot, ":agent", slot_agent_coop_back_y, ":y"),
          (agent_set_slot, ":agent", slot_agent_coop_back_z, ":z"), (agent_set_slot, ":agent", slot_agent_coop_back_rot, ":rot"),
        (try_end),
        (agent_set_slot, ":agent", slot_agent_coop_act_seat, 1),
        (copy_position, pos50, pos49), (try_begin), (eq, ":side", 1), (position_rotate_z, pos50, 180), (try_end),
        (position_move_y, pos50, 6 - STOOL), (position_move_z, pos50, SEAT),
        (position_get_x, ":x", pos50), (position_get_y, ":y", pos50), (position_get_z, ":z", pos50), (position_get_rotation_around_z, ":rot", pos50),
        (init_position, pos51), (position_set_x, pos51, ":x"), (position_set_y, pos51, ":y"), (position_set_z, pos51, ":z"), (position_rotate_z, pos51, ":rot"),
        (call_script, "script_coop_btl_pose", ":agent", coop_act_sit, "anim_coop_sit", 0, 1, 1, 0, 0),
      (try_end),
      (position_get_x, reg1, pos49), (position_get_y, reg2, pos49), (position_get_z, reg3, pos49),
      (str_store_string, s60, "@[COOP] SATRANC MASASI: x={reg1} y={reg2} z={reg3}"), (call_script, "script_coop_server_log"),
    (try_end),
    # Marks for the clients: they lie under the scene, every client puts them on its own board.
    (scene_prop_get_num_instances, ":have", _DOT),
    (try_for_range, ":k", ":have", _DOTS), (call_script, "script_coop_btl_chess_take", _DOT), (try_end),
    (scene_prop_get_num_instances, ":have", _MARK),
    (try_for_range, ":k", ":have", _MARKS), (call_script, "script_coop_btl_chess_take", _MARK), (try_end),
  ]),

  # The men go where the board of the game says. INPUT: one of the two, table of lua
  ("coop_btl_chess_men", [
    (store_script_param, ":player", 1), (store_script_param, ":table", 2),
    (player_get_slot, ":set", ":player", slot_player_coop_ch_board), (val_sub, ":set", 1),
    (try_begin),
      (ge, ":set", 0), (prop_instance_is_valid, ":set"), (scene_prop_slot_eq, ":set", slot_prop_coop_held, 1),
      (try_for_range, ":k", 0, 11),
        (lua_set_top, 0), (lua_push_int, ":table"), (lua_push_int, ":k"), (lua_call, "@coop_chess_word", 2), (lua_to_int, ":v", 1), (lua_set_top, 0),
        (try_for_range, ":j", 0, 6),
          (store_mul, ":sq", ":k", 6), (val_add, ":sq", ":j"), (store_mod, ":man", ":v", 16), (val_div, ":v", 16),
          (lt, ":sq", 64),
          (store_add, ":s", ":sq", _NEW), (troop_set_slot, _T, ":s", ":man"), (store_add, ":s", ":sq", _PUT), (troop_set_slot, _T, ":s", 0),
        (try_end),
      (try_end),
      (set_fixed_point_multiplier, 1000), (prop_instance_get_position, pos49, ":set"),
      (try_for_range, ":sq", 0, 64), # who stays
        (store_add, ":s", ":sq", _NEW), (troop_get_slot, ":man", _T, ":s"), (gt, ":man", 0),
        (store_add, ":k", ":sq", _KIND), (scene_prop_slot_eq, ":set", ":k", ":man"),
        (store_add, ":o", ":sq", _ON), (scene_prop_get_slot, ":inst", ":set", ":o"), (gt, ":inst", 0),
        (store_add, ":p", ":sq", _PUT), (troop_set_slot, _T, ":p", ":inst"),
        (scene_prop_set_slot, ":set", ":k", 0), (scene_prop_set_slot, ":set", ":o", 0),
      (try_end),
      (try_for_range, ":sq", 0, 64), # who comes: the same man from another square, else a new one (the start, a pawn that became a queen)
        (store_add, ":s", ":sq", _NEW), (troop_get_slot, ":man", _T, ":s"), (gt, ":man", 0),
        (store_add, ":p", ":sq", _PUT), (troop_slot_eq, _T, ":p", 0),
        (assign, ":inst", 0), (assign, ":slides", 0),
        (try_for_range, ":from", 0, 64),
          (eq, ":inst", 0),
          (store_add, ":k", ":from", _KIND), (scene_prop_slot_eq, ":set", ":k", ":man"),
          (store_add, ":o", ":from", _ON), (scene_prop_get_slot, ":inst", ":set", ":o"),
          (scene_prop_set_slot, ":set", ":k", 0), (scene_prop_set_slot, ":set", ":o", 0), (assign, ":slides", 1),
        (try_end),
        (try_begin), (eq, ":inst", 0), (store_add, ":kind", _MAN, ":man"), (val_sub, ":kind", 1), (call_script, "script_coop_btl_chess_take", ":kind"), (assign, ":inst", reg0), (try_end),
        (gt, ":inst", 0), (troop_set_slot, _T, ":p", ":inst"), (val_sub, ":inst", 1),
        (set_fixed_point_multiplier, 1000),
] + _spot(pos50, pos49, ":sq") + [
        (try_begin), (is_between, ":man", 7, 13), (position_rotate_z, pos50, 180), (try_end),
        (try_begin), (this_or_next|eq, ":man", 2), (eq, ":man", 8), (position_rotate_z, pos50, 35), (try_end), # the heads of the horses
        (try_begin), (eq, ":slides", 1), (prop_instance_animate_to_position, ":inst", pos50, 45), (else_try), (prop_instance_set_position, ":inst", pos50), (try_end),
      (try_end),
      (try_for_range, ":sq", 0, 64), # who is taken lies beside the board, on the right hand of the other side
        (store_add, ":o", ":sq", _ON), (scene_prop_get_slot, ":inst", ":set", ":o"),
        (store_add, ":k", ":sq", _KIND), (scene_prop_get_slot, ":man", ":set", ":k"),
        (try_begin),
          (gt, ":inst", 0), (gt, ":man", 0),
          (store_sub, ":c", ":man", 1), (val_div, ":c", 6), (store_add, ":s", ":c", _OUTS), (scene_prop_get_slot, ":n", ":set", ":s"),
          (try_begin), (ge, ":n", _SIDE), (store_sub, ":extra", ":inst", 1), (call_script, "script_coop_btl_thing_back", ":extra"), (try_end),
          (lt, ":n", _SIDE),
          (store_add, ":m", ":n", 1), (scene_prop_set_slot, ":set", ":s", ":m"),
          (store_mul, ":s", ":c", _SIDE), (val_add, ":s", ":n"), (val_add, ":s", _OUT), (scene_prop_set_slot, ":set", ":s", ":inst"),
          (val_sub, ":inst", 1),
          (set_fixed_point_multiplier, 1000), (copy_position, pos50, pos49), (try_begin), (eq, ":c", 1), (position_rotate_z, pos50, 180), (try_end),
          (store_mod, ":y", ":n", 8), (store_div, ":x", ":n", 8), (val_mul, ":y", 6), (val_sub, ":y", 21), (val_mul, ":x", 4), (val_add, ":x", 4 * SQUARE + 4),
          (position_move_x, pos50, ":x"), (position_move_y, pos50, ":y"), (position_move_z, pos50, TOP - 2),
          (prop_instance_animate_to_position, ":inst", pos50, 60),
        (try_end),
        (store_add, ":s", ":sq", _NEW), (troop_get_slot, ":man", _T, ":s"), (scene_prop_set_slot, ":set", ":k", ":man"),
        (store_add, ":s", ":sq", _PUT), (troop_get_slot, ":inst", _T, ":s"), (scene_prop_set_slot, ":set", ":o", ":inst"),
      (try_end),
    (try_end),
  ]),

  # A table goes back into the pool with all its men. INPUT: board
  ("coop_btl_chess_clear", [
    (store_script_param_1, ":set"),
    (try_begin),
      (ge, ":set", 0), (prop_instance_is_valid, ":set"), (scene_prop_slot_eq, ":set", slot_prop_coop_held, 1),
      (try_for_range, ":s", _ON, _OUTS + 2),
        (this_or_next|is_between, ":s", _ON, _ON + 64), (is_between, ":s", _OUT, _OUTS),
        (scene_prop_get_slot, ":inst", ":set", ":s"), (gt, ":inst", 0), (val_sub, ":inst", 1), (call_script, "script_coop_btl_thing_back", ":inst"),
      (try_end),
      (try_for_range, ":s", _ON, _TILL + 1), (scene_prop_set_slot, ":set", ":s", 0), (try_end),
      (set_fixed_point_multiplier, 100), (prop_instance_get_position, pos49, ":set"),
      (call_script, "script_coop_btl_thing_back", ":set"),
      (store_add, ":mark", ":set", 1),
      (try_for_players, ":one", 1),
        (player_is_active, ":one"), (player_slot_eq, ":one", slot_player_coop_ch_board, ":mark"), (player_set_slot, ":one", slot_player_coop_ch_board, 0),
        (player_get_agent_id, ":agent", ":one"), (ge, ":agent", 0), (agent_is_active, ":agent"), (agent_is_alive, ":agent"),
        (agent_slot_eq, ":agent", slot_agent_coop_act_seat, 1),
        (agent_get_position, pos50, ":agent"), (get_distance_between_positions, ":far", pos49, pos50), (lt, ":far", 120), # he still sits there
        (call_script, "script_coop_btl_act_stop", ":agent"),
      (try_end),
    (try_end),
  ]),
  ("coop_btl_chess_away", [
    (store_script_param_1, ":player"),
    (player_get_slot, ":set", ":player", slot_player_coop_ch_board), (val_sub, ":set", 1),
    (try_begin), (ge, ":set", 0), (call_script, "script_coop_btl_chess_clear", ":set"), (try_end),
    (player_set_slot, ":player", slot_player_coop_ch_board, 0),
  ]),
  # The game is over: the last board stays for a while. INPUT: one of the two
  ("coop_btl_chess_over", [
    (store_script_param_1, ":player"),
    (player_get_slot, ":set", ":player", slot_player_coop_ch_board), (val_sub, ":set", 1),
    (try_begin), (ge, ":set", 0), (prop_instance_is_valid, ":set"), (store_application_time, ":till"), (val_add, ":till", coop_ch_board_ms), (scene_prop_set_slot, ":set", _TILL, ":till"), (try_end),
  ]),
  ("coop_btl_chess_boards", [ # twice a second
    (store_application_time, ":now"),
    (scene_prop_get_num_instances, ":count", _SET),
    (try_for_range, ":k", 0, ":count"),
      (scene_prop_get_instance, ":set", _SET, ":k"), (ge, ":set", 0), (scene_prop_slot_eq, ":set", slot_prop_coop_held, 1),
      (scene_prop_get_slot, ":till", ":set", _TILL), (gt, ":till", 0), (gt, ":now", ":till"),
      (call_script, "script_coop_btl_chess_clear", ":set"),
    (try_end),
  ]),
]

_client = [
  # The board he plays or looks at: the nearest one. OUTPUT: reg0 = board or -1
  ("coop_client_chess_find", [
    (assign, ":set", -1), (assign, ":near", 600),
    (set_fixed_point_multiplier, 100),
    (try_begin),
      (get_player_agent_no, ":me"), (ge, ":me", 0), (agent_is_active, ":me"), (agent_get_position, pos47, ":me"),
      (scene_prop_get_num_instances, ":count", _SET),
      (try_for_range, ":k", 0, ":count"),
        (scene_prop_get_instance, ":one", _SET, ":k"), (ge, ":one", 0),
        (prop_instance_get_position, pos48, ":one"), (get_distance_between_positions, ":far", pos47, pos48), (lt, ":far", ":near"),
        (assign, ":near", ":far"), (assign, ":set", ":one"),
      (try_end),
    (try_end),
    (assign, reg0, ":set"), (assign, "$g_coop_ch_board", ":set"),
  ]),

  # He looks down at the board from his seat.
  ("coop_client_chess_eyes", [
    (try_begin),
      (call_script, "script_coop_client_chess_find"), (ge, reg0, 0),
      (set_fixed_point_multiplier, 1000), (prop_instance_get_position, pos48, "$g_coop_ch_board"),
      (try_begin), (eq, "$g_coop_ch_you", 1), (position_rotate_z, pos48, 180), (try_end),
      (position_move_x, pos48, coop_ch_eye[0]), (position_move_y, pos48, coop_ch_eye[1]), (position_move_z, pos48, coop_ch_eye[2]),
      (position_rotate_x, pos48, coop_ch_eye[3]),
      (try_begin), (eq, "$g_coop_ch_cam", 0), (mission_cam_set_mode, 1, 0, 0), (assign, "$g_coop_ch_cam", 1), (try_end),
      (mission_cam_set_position, pos48),
    (try_end),
  ]),
  ("coop_client_chess_eyes_off", [
    (try_begin), (eq, "$g_coop_ch_cam", 1), (assign, "$g_coop_ch_cam", 0), (mission_cam_set_mode, 0, 0, 0), (call_script, "script_coop_client_chess_marks", 1), (try_end),
  ]),

  # Marks on the squares, only on this computer. INPUT: 1 = all away
  ("coop_client_chess_marks", [
    (store_script_param_1, ":away"),
    (try_begin),
      (ge, "$g_coop_ch_board", 0), (prop_instance_is_valid, "$g_coop_ch_board"),
      (set_fixed_point_multiplier, 1000), (prop_instance_get_position, pos48, "$g_coop_ch_board"),
      (init_position, pos46), (position_set_z, pos46, -50000),
      (assign, ":dots", 0), (assign, ":marks", 0),
      (scene_prop_get_num_instances, ":have", _DOT), (scene_prop_get_num_instances, ":have_marks", _MARK),
      (try_begin),
        (eq, ":away", 0),
        (try_for_range, ":k", 0, 3),
          (assign, ":sq", "$g_coop_ch_from"),
          (try_begin), (eq, ":k", 1), (assign, ":sq", "$g_coop_ch_last_from"), (else_try), (eq, ":k", 2), (assign, ":sq", "$g_coop_ch_last_to"), (try_end),
          (is_between, ":sq", 0, 64), (lt, ":marks", ":have_marks"),
] + _spot(pos47, pos48, ":sq") + [
          (scene_prop_get_instance, ":inst", _MARK, ":marks"), (prop_instance_set_position, ":inst", pos47), (val_add, ":marks", 1),
        (try_end),
        (ge, "$g_coop_ch_from", 0),
        (try_for_range, ":sq", 0, 64),
          (lt, ":dots", ":have"), (call_script, "script_coop_client_chess_may", "$g_coop_ch_from", ":sq"), (eq, reg0, 1),
] + _spot(pos47, pos48, ":sq") + [
          (scene_prop_get_instance, ":inst", _DOT, ":dots"), (prop_instance_set_position, ":inst", pos47), (val_add, ":dots", 1),
        (try_end),
      (try_end),
      (try_for_range, ":k", ":marks", ":have_marks"), (scene_prop_get_instance, ":inst", _MARK, ":k"), (prop_instance_set_position, ":inst", pos46), (try_end),
      (try_for_range, ":k", ":dots", ":have"), (scene_prop_get_instance, ":inst", _DOT, ":k"), (prop_instance_set_position, ":inst", pos46), (try_end),
    (try_end),
  ]),

  # Which square is under the mouse? A man covers the square behind him, so his body counts as well. INPUT: x, y (1000 x 750). OUTPUT: reg0 = square or -1
  ("coop_client_chess_hit", [
    (store_script_param, ":mx", 1), (store_script_param, ":my", 2),
    (assign, ":best", 45 * 45), (assign, ":hit", -1),
    (try_begin),
      (ge, "$g_coop_ch_board", 0), (prop_instance_is_valid, "$g_coop_ch_board"),
      (set_fixed_point_multiplier, 1000), (prop_instance_get_position, pos48, "$g_coop_ch_board"),
      (try_for_range, ":sq", 0, 64),
        (store_add, ":s", ":sq", coop_ch_cells), (troop_get_slot, ":man", "trp_temp_array_a", ":s"),
        (assign, ":ends", 1), (try_begin), (gt, ":man", 0), (assign, ":ends", 2), (try_end),
        (try_for_range, ":end", 0, ":ends"),
] + _spot(pos47, pos48, ":sq") + [
          (try_begin), (eq, ":end", 1), (position_move_z, pos47, 4), (try_end),
          (position_get_screen_projection, pos46, pos47), (position_get_x, ":x", pos46), (position_get_y, ":y", pos46),
          (val_sub, ":x", ":mx"), (val_sub, ":y", ":my"), (val_mul, ":x", ":x"), (val_mul, ":y", ":y"), (val_add, ":x", ":y"),
          (lt, ":x", ":best"), (assign, ":best", ":x"), (assign, ":hit", ":sq"),
        (try_end),
      (try_end),
    (try_end),
    (assign, reg0, ":hit"),
  ]),
]

_arena = [
  # Scene server, during a bout: the man of a player gets the colour of his side. The engine makes him some frames after he was asked for.
  ("coop_ar_colours", [
    (try_for_players, ":p", 1),
      (player_is_active, ":p"), (player_slot_eq, ":p", slot_player_coop_btl_spawned, 1),
      (player_slot_eq, ":p", slot_player_coop_ar_in, 1), (player_slot_eq, ":p", slot_player_coop_ar_out, 0),
      (player_get_agent_id, ":agent", ":p"), (ge, ":agent", 0), (agent_is_active, ":agent"), (agent_is_alive, ":agent"),
      (player_get_slot, ":team", ":p", slot_player_coop_ar_team), (agent_get_team, ":now", ":agent"), (neq, ":team", ":now"),
      (agent_set_team, ":agent", ":team"), (agent_set_slot, ":agent", slot_agent_coop_side, ":team"),
    (try_end),
  ]),
]

_log = [
  # Scene server: somebody is gone. The log said nothing about a guest whose game ended while the battle was loading. INPUT: player
  ("coop_btl_exit_log", [
    (store_script_param_1, reg1),
    (player_get_slot, reg2, reg1, slot_player_coop_btl_admitted), (player_get_slot, reg3, reg1, slot_player_coop_btl_spawned),
    (player_get_slot, reg4, reg1, slot_player_coop_btl_bye), (player_get_slot, reg5, reg1, slot_player_coop_btl_retreated),
    (player_get_ping, reg6, reg1),
    (assign, reg7, "$g_coop_btl_id"), (assign, reg8, "$g_coop_btl_state"),
    (str_store_string, s60, "@[COOP-BTL] SAHNEDEN CIKTI: oyuncu={reg1} id=#{reg7} durum={reg8} kabul={reg2} dogdu={reg3} geri gonderildi={reg4} cekildi={reg5} ping={reg6}ms"),
    (call_script, "script_coop_server_log"),
  ]),
]

coop_v56b_scripts = _server + _client + _arena + _log
