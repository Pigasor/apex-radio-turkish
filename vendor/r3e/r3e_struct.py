"""Généré par tools/r3e_gen.py depuis r3e.h (RaceRoom, domaine public). Ne pas modifier à la main."""

import ctypes as C

R3E_VERSION_MAJOR = 3
R3E_VERSION_MINOR = 6
R3E_NUM_DRIVERS_MAX = 128
R3E_GAMEMODE_UNAVAILABLE = -1
R3E_GAMEMODE_TRACKTEST = 0
R3E_GAMEMODE_LEADERBOARDCHALLENGE = 1
R3E_GAMEMODE_COMPETITION = 2
R3E_GAMEMODE_SINGLERACE = 3
R3E_GAMEMODE_CHAMPIONSHIP = 4
R3E_GAMEMODE_MULTIPLAYER = 5
R3E_GAMEMODE_MULTIPLAYERRANKED = 6
R3E_GAMEMODE_TRYBEFOREYOUBUY = 7
R3E_SESSION_UNAVAILABLE = -1
R3E_SESSION_PRACTICE = 0
R3E_SESSION_QUALIFY = 1
R3E_SESSION_RACE = 2
R3E_SESSION_WARMUP = 3
R3E_SESSION_PHASE_UNAVAILABLE = -1
R3E_SESSION_PHASE_GARAGE = 1
R3E_SESSION_PHASE_GRIDWALK = 2
R3E_SESSION_PHASE_FORMATION = 3
R3E_SESSION_PHASE_COUNTDOWN = 4
R3E_SESSION_PHASE_GREEN = 5
R3E_SESSION_PHASE_CHECKERED = 6
R3E_START_MODE_UNAVAILABLE = -1
R3E_START_MODE_STANDING = 0
R3E_START_MODE_ROLLING = 1
R3E_START_MODE_FORMATION = 2
R3E_START_PHASE_UNAVAILABLE = -1
R3E_START_PHASE_WAITING = 0
R3E_START_PHASE_CORRIDOR = 1
R3E_START_PHASE_GREEN = 2
R3E_CONTROL_UNAVAILABLE = -1
R3E_CONTROL_PLAYER = 0
R3E_CONTROL_AI = 1
R3E_CONTROL_REMOTE = 2
R3E_CONTROL_REPLAY = 3
R3E_PIT_WINDOW_UNAVAILABLE = -1
R3E_PIT_WINDOW_DISABLED = 0
R3E_PIT_WINDOW_CLOSED = 1
R3E_PIT_WINDOW_OPEN = 2
R3E_PIT_WINDOW_STOPPED = 3
R3E_PIT_WINDOW_COMPLETED = 4
R3E_PIT_MENU_UNAVAILABLE = -1
R3E_PIT_MENU_PRESET = 0
R3E_PIT_MENU_PENALTY = 1
R3E_PIT_MENU_DRIVERCHANGE = 2
R3E_PIT_MENU_FUEL = 3
R3E_PIT_MENU_FRONTTIRES = 4
R3E_PIT_MENU_REARTIRES = 5
R3E_PIT_MENU_BODY = 6
R3E_PIT_MENU_FRONTWING = 7
R3E_PIT_MENU_REARWING = 8
R3E_PIT_MENU_SUSPENSION = 9
R3E_PIT_MENU_BUTTON_TOP = 10
R3E_PIT_MENU_BUTTON_BOTTOM = 11
R3E_PIT_MENU_MAX = 12
R3E_TIRE_TYPE_UNAVAILABLE = -1
R3E_TIRE_TYPE_OPTION = 0
R3E_TIRE_TYPE_PRIME = 1
R3E_TIRE_SUBTYPE_UNAVAILABLE = -1
R3E_TIRE_SUBTYPE_PRIMARY = 0
R3E_TIRE_SUBTYPE_ALTERNATE = 1
R3E_TIRE_SUBTYPE_SOFT = 2
R3E_TIRE_SUBTYPE_MEDIUM = 3
R3E_TIRE_SUBTYPE_HARD = 4
R3E_MTRL_TYPE_UNAVAILABLE = -1
R3E_MTRL_TYPE_NONE = 0
R3E_MTRL_TYPE_TARMAC = 1
R3E_MTRL_TYPE_GRASS = 2
R3E_MTRL_TYPE_DIRT = 3
R3E_MTRL_TYPE_GRAVEL = 4
R3E_MTRL_TYPE_RUMBLE = 5
R3E_MTRL_TYPE_CONCRETE = 6
R3E_PITSTOP_STATUS_UNAVAILABLE = -1
R3E_PITSTOP_STATUS_TWO_TYRES_UNSERVED = 0
R3E_PITSTOP_STATUS_FOUR_TYRES_UNSERVED = 1
R3E_PITSTOP_STATUS_SERVED = 2
R3E_TIRE_FRONT_LEFT = 0
R3E_TIRE_FRONT_RIGHT = 1
R3E_TIRE_REAR_LEFT = 2
R3E_TIRE_REAR_RIGHT = 3
R3E_TIRE_INDEX_MAX = 4
R3E_TIRE_TEMP_LEFT = 0
R3E_TIRE_TEMP_CENTER = 1
R3E_TIRE_TEMP_RIGHT = 2
R3E_TIRE_TEMP_INDEX_MAX = 3
R3E_ENGINE_TYPE_COMBUSTION = 0
R3E_ENGINE_TYPE_ELECTRIC = 1
R3E_ENGINE_TYPE_HYBRID = 2
R3E_ENGINE_TYPE_INDEX_MAX = 3
R3E_FINISH_STATUS_UNAVAILABLE = -1
R3E_FINISH_STATUS_NONE = 0
R3E_FINISH_STATUS_FINISHED = 1
R3E_FINISH_STATUS_DNF = 2
R3E_FINISH_STATUS_DNQ = 3
R3E_FINISH_STATUS_DNS = 4
R3E_FINISH_STATUS_DQ = 5
R3E_SESSION_LENGTH_UNAVAILABLE = -1
R3E_SESSION_LENGTH_TIME_BASED = 0
R3E_SESSION_LENGTH_LAP_BASED = 1
R3E_SESSION_LENGTH_TIME_AND_LAP_BASED = 2

class r3e_vec3_f32(C.Structure):
    _pack_ = 1
    _fields_ = [
        ("x", C.c_float),
        ("y", C.c_float),
        ("z", C.c_float),
    ]


class r3e_vec3_f64(C.Structure):
    _pack_ = 1
    _fields_ = [
        ("x", C.c_double),
        ("y", C.c_double),
        ("z", C.c_double),
    ]


class r3e_ori_f32(C.Structure):
    _pack_ = 1
    _fields_ = [
        ("pitch", C.c_float),
        ("yaw", C.c_float),
        ("roll", C.c_float),
    ]


class r3e_sectorStarts(C.Structure):
    _pack_ = 1
    _fields_ = [
        ("sector1", C.c_float),
        ("sector2", C.c_float),
        ("sector3", C.c_float),
    ]


class r3e_playerdata(C.Structure):
    _pack_ = 1
    _fields_ = [
        ("user_id", C.c_int32),
        ("game_simulation_ticks", C.c_int32),
        ("game_simulation_time", C.c_double),
        ("position", r3e_vec3_f64),
        ("velocity", r3e_vec3_f64),
        ("local_velocity", r3e_vec3_f64),
        ("acceleration", r3e_vec3_f64),
        ("local_acceleration", r3e_vec3_f64),
        ("orientation", r3e_vec3_f64),
        ("rotation", r3e_vec3_f64),
        ("angular_acceleration", r3e_vec3_f64),
        ("angular_velocity", r3e_vec3_f64),
        ("local_angular_velocity", r3e_vec3_f64),
        ("local_g_force", r3e_vec3_f64),
        ("steering_force", C.c_double),
        ("steering_force_percentage", C.c_double),
        ("engine_torque", C.c_double),
        ("current_downforce", C.c_double),
        ("voltage", C.c_double),
        ("ers_level", C.c_double),
        ("power_mgu_h", C.c_double),
        ("power_mgu_k", C.c_double),
        ("torque_mgu_k", C.c_double),
        ("suspension_deflection", (C.c_double * R3E_TIRE_INDEX_MAX)),
        ("suspension_velocity", (C.c_double * R3E_TIRE_INDEX_MAX)),
        ("camber", (C.c_double * R3E_TIRE_INDEX_MAX)),
        ("ride_height", (C.c_double * R3E_TIRE_INDEX_MAX)),
        ("front_wing_height", C.c_double),
        ("front_roll_angle", C.c_double),
        ("rear_roll_angle", C.c_double),
        ("third_spring_suspension_deflection_front", C.c_double),
        ("third_spring_suspension_velocity_front", C.c_double),
        ("third_spring_suspension_deflection_rear", C.c_double),
        ("third_spring_suspension_velocity_rear", C.c_double),
        ("unused1", C.c_double),
        ("unused2", C.c_double),
        ("unused3", C.c_double),
    ]


class r3e_flags(C.Structure):
    _pack_ = 1
    _fields_ = [
        ("yellow", C.c_int32),
        ("yellowCausedIt", C.c_int32),
        ("yellowOvertake", C.c_int32),
        ("yellowPositionsGained", C.c_int32),
        ("sector_yellow", (C.c_int32 * 3)),
        ("closest_yellow_distance_into_track", C.c_float),
        ("blue", C.c_int32),
        ("black", C.c_int32),
        ("green", C.c_int32),
        ("checkered", C.c_int32),
        ("white", C.c_int32),
        ("black_and_white", C.c_int32),
    ]


class r3e_car_damage(C.Structure):
    _pack_ = 1
    _fields_ = [
        ("engine", C.c_float),
        ("transmission", C.c_float),
        ("aerodynamics", C.c_float),
        ("suspension", C.c_float),
        ("unused1", C.c_float),
        ("unused2", C.c_float),
    ]


class r3e_cut_track_penalties(C.Structure):
    _pack_ = 1
    _fields_ = [
        ("drive_through", C.c_float),
        ("stop_and_go", C.c_float),
        ("pit_stop", C.c_float),
        ("time_deduction", C.c_float),
        ("slow_down", C.c_float),
    ]


class r3e_drs(C.Structure):
    _pack_ = 1
    _fields_ = [
        ("equipped", C.c_int32),
        ("available", C.c_int32),
        ("numActivationsLeft", C.c_int32),
        ("engaged", C.c_int32),
    ]


class r3e_push_to_pass(C.Structure):
    _pack_ = 1
    _fields_ = [
        ("available", C.c_int32),
        ("engaged", C.c_int32),
        ("amount_left", C.c_int32),
        ("engaged_time_left", C.c_float),
        ("wait_time_left", C.c_float),
    ]


class r3e_tire_temp(C.Structure):
    _pack_ = 1
    _fields_ = [
        ("current_temp", (C.c_float * R3E_TIRE_TEMP_INDEX_MAX)),
        ("optimal_temp", C.c_float),
        ("cold_temp", C.c_float),
        ("hot_temp", C.c_float),
    ]


class r3e_brake_temp(C.Structure):
    _pack_ = 1
    _fields_ = [
        ("current_temp", C.c_float),
        ("optimal_temp", C.c_float),
        ("cold_temp", C.c_float),
        ("hot_temp", C.c_float),
    ]


class r3e_aid_settings(C.Structure):
    _pack_ = 1
    _fields_ = [
        ("abs", C.c_int32),
        ("tc", C.c_int32),
        ("esp", C.c_int32),
        ("countersteer", C.c_int32),
        ("cornering", C.c_int32),
    ]


class r3e_driver_info(C.Structure):
    _pack_ = 1
    _fields_ = [
        ("name", (C.c_uint8 * 64)),
        ("car_number", C.c_int32),
        ("class_id", C.c_int32),
        ("model_id", C.c_int32),
        ("team_id", C.c_int32),
        ("livery_id", C.c_int32),
        ("manufacturer_id", C.c_int32),
        ("user_id", C.c_int32),
        ("slot_id", C.c_int32),
        ("class_performance_index", C.c_int32),
        ("engine_type", C.c_int32),
        ("car_width", C.c_float),
        ("car_length", C.c_float),
        ("rating", C.c_float),
        ("reputation", C.c_float),
        ("unused1", C.c_float),
        ("unused2", C.c_float),
    ]


class r3e_driver_data(C.Structure):
    _pack_ = 1
    _fields_ = [
        ("driver_info", r3e_driver_info),
        ("finish_status", C.c_int32),
        ("place", C.c_int32),
        ("place_class", C.c_int32),
        ("lap_distance", C.c_float),
        ("lap_distance_fraction", C.c_float),
        ("position", r3e_vec3_f32),
        ("track_sector", C.c_int32),
        ("completed_laps", C.c_int32),
        ("current_lap_valid", C.c_int32),
        ("lap_time_current_self", C.c_float),
        ("sector_time_current_self", (C.c_float * 3)),
        ("sector_time_previous_self", (C.c_float * 3)),
        ("sector_time_best_self", (C.c_float * 3)),
        ("time_delta_front", C.c_float),
        ("time_delta_behind", C.c_float),
        ("pitstop_status", C.c_int32),
        ("in_pitlane", C.c_int32),
        ("num_pitstops", C.c_int32),
        ("penalties", r3e_cut_track_penalties),
        ("car_speed", C.c_float),
        ("tire_type_front", C.c_int32),
        ("tire_type_rear", C.c_int32),
        ("tire_subtype_front", C.c_int32),
        ("tire_subtype_rear", C.c_int32),
        ("base_penalty_weight", C.c_float),
        ("aid_penalty_weight", C.c_float),
        ("drs_state", C.c_int32),
        ("ptp_state", C.c_int32),
        ("virtual_energy", C.c_float),
        ("penaltyType", C.c_int32),
        ("penaltyReason", C.c_int32),
        ("engineState", C.c_int32),
        ("orientation", r3e_vec3_f32),
        ("start_group", C.c_int32),
        ("start_phase", C.c_int32),
        ("formation_slot", C.c_int32),
    ]


class r3e_shared(C.Structure):
    _pack_ = 1
    _fields_ = [
        ("version_major", C.c_int32),
        ("version_minor", C.c_int32),
        ("all_drivers_offset", C.c_int32),
        ("driver_data_size", C.c_int32),
        ("game_mode", C.c_int32),
        ("game_paused", C.c_int32),
        ("game_in_menus", C.c_int32),
        ("game_in_replay", C.c_int32),
        ("game_using_vr", C.c_int32),
        ("game_player_in_garage", C.c_int32),
        ("player", r3e_playerdata),
        ("track_name", (C.c_uint8 * 64)),
        ("layout_name", (C.c_uint8 * 64)),
        ("track_id", C.c_int32),
        ("layout_id", C.c_int32),
        ("layout_length", C.c_float),
        ("sector_start_factors", r3e_sectorStarts),
        ("race_session_laps", (C.c_int32 * 3)),
        ("race_session_minutes", (C.c_int32 * 3)),
        ("event_index", C.c_int32),
        ("session_type", C.c_int32),
        ("session_iteration", C.c_int32),
        ("session_length_format", C.c_int32),
        ("session_pit_speed_limit", C.c_float),
        ("session_phase", C.c_int32),
        ("start_lights", C.c_int32),
        ("tire_wear_active", C.c_int32),
        ("fuel_use_active", C.c_int32),
        ("number_of_laps", C.c_int32),
        ("session_time_duration", C.c_float),
        ("session_time_remaining", C.c_float),
        ("max_incident_points", C.c_int32),
        ("start_mode", C.c_int32),
        ("start_group_count", C.c_int32),
        ("pit_window_status", C.c_int32),
        ("pit_window_start", C.c_int32),
        ("pit_window_end", C.c_int32),
        ("in_pitlane", C.c_int32),
        ("pit_menu_selection", C.c_int32),
        ("pit_menu_state", (C.c_int32 * R3E_PIT_MENU_MAX)),
        ("pit_state", C.c_int32),
        ("pit_total_duration", C.c_float),
        ("pit_elapsed_time", C.c_float),
        ("pit_action", C.c_int32),
        ("num_pitstops", C.c_int32),
        ("pit_min_duration_total", C.c_float),
        ("pit_min_duration_left", C.c_float),
        ("flags", r3e_flags),
        ("position", C.c_int32),
        ("position_class", C.c_int32),
        ("finish_status", C.c_int32),
        ("cut_track_warnings", C.c_int32),
        ("penalties", r3e_cut_track_penalties),
        ("num_penalties", C.c_int32),
        ("completed_laps", C.c_int32),
        ("current_lap_valid", C.c_int32),
        ("track_sector", C.c_int32),
        ("lap_distance", C.c_float),
        ("lap_distance_fraction", C.c_float),
        ("lap_time_best_leader", C.c_float),
        ("lap_time_best_leader_class", C.c_float),
        ("session_best_lap_sector_times", (C.c_float * 3)),
        ("lap_time_best_self", C.c_float),
        ("sector_time_best_self", (C.c_float * 3)),
        ("lap_time_previous_self", C.c_float),
        ("sector_time_previous_self", (C.c_float * 3)),
        ("lap_time_current_self", C.c_float),
        ("sector_time_current_self", (C.c_float * 3)),
        ("lap_time_delta_leader", C.c_float),
        ("lap_time_delta_leader_class", C.c_float),
        ("time_delta_front", C.c_float),
        ("time_delta_behind", C.c_float),
        ("time_delta_best_self", C.c_float),
        ("best_individual_sector_time_self", (C.c_float * 3)),
        ("best_individual_sector_time_leader", (C.c_float * 3)),
        ("best_individual_sector_time_leader_class", (C.c_float * 3)),
        ("incident_points", C.c_int32),
        ("lap_valid_state", C.c_int32),
        ("prev_lap_valid", C.c_int32),
        ("discharge_rate", C.c_float),
        ("brake_regen", C.c_float),
        ("unused1", C.c_float),
        ("vehicle_info", r3e_driver_info),
        ("player_name", (C.c_uint8 * 64)),
        ("control_type", C.c_int32),
        ("car_speed", C.c_float),
        ("engine_rps", C.c_float),
        ("max_engine_rps", C.c_float),
        ("upshift_rps", C.c_float),
        ("gear", C.c_int32),
        ("num_gears", C.c_int32),
        ("car_cg_location", r3e_vec3_f32),
        ("car_orientation", r3e_ori_f32),
        ("local_acceleration", r3e_vec3_f32),
        ("total_mass", C.c_float),
        ("fuel_left", C.c_float),
        ("fuel_capacity", C.c_float),
        ("fuel_per_lap", C.c_float),
        ("virtual_energy_left", C.c_float),
        ("virtual_energy_capacity", C.c_float),
        ("virtual_energy_per_lap", C.c_float),
        ("engine_temp", C.c_float),
        ("engine_oil_temp", C.c_float),
        ("fuel_pressure", C.c_float),
        ("engine_oil_pressure", C.c_float),
        ("turbo_pressure", C.c_float),
        ("throttle", C.c_float),
        ("throttle_raw", C.c_float),
        ("brake", C.c_float),
        ("brake_raw", C.c_float),
        ("clutch", C.c_float),
        ("clutch_raw", C.c_float),
        ("steer_input_raw", C.c_float),
        ("steer_lock_degrees", C.c_int32),
        ("steer_wheel_range_degrees", C.c_int32),
        ("aid_settings", r3e_aid_settings),
        ("drs", r3e_drs),
        ("pit_limiter", C.c_int32),
        ("push_to_pass", r3e_push_to_pass),
        ("brake_bias", C.c_float),
        ("drs_numActivationsTotal", C.c_int32),
        ("ptp_numActivationsTotal", C.c_int32),
        ("battery_soc", C.c_float),
        ("water_left", C.c_float),
        ("abs_setting", C.c_int32),
        ("headlights", C.c_int32),
        ("steer_wheel_max_rotation", C.c_int32),
        ("tire_type", C.c_int32),
        ("tire_rps", (C.c_float * R3E_TIRE_INDEX_MAX)),
        ("tire_speed", (C.c_float * R3E_TIRE_INDEX_MAX)),
        ("tire_grip", (C.c_float * R3E_TIRE_INDEX_MAX)),
        ("tire_wear", (C.c_float * R3E_TIRE_INDEX_MAX)),
        ("tire_flatspot", (C.c_int32 * R3E_TIRE_INDEX_MAX)),
        ("tire_pressure", (C.c_float * R3E_TIRE_INDEX_MAX)),
        ("tire_dirt", (C.c_float * R3E_TIRE_INDEX_MAX)),
        ("tire_temp", (r3e_tire_temp * R3E_TIRE_INDEX_MAX)),
        ("tire_type_front", C.c_int32),
        ("tire_type_rear", C.c_int32),
        ("tire_subtype_front", C.c_int32),
        ("tire_subtype_rear", C.c_int32),
        ("brake_temp", (r3e_brake_temp * R3E_TIRE_INDEX_MAX)),
        ("brake_pressure", (C.c_float * R3E_TIRE_INDEX_MAX)),
        ("traction_control_setting", C.c_int32),
        ("engine_map_setting", C.c_int32),
        ("engine_brake_setting", C.c_int32),
        ("traction_control_percent", C.c_float),
        ("tire_on_mtrl", (C.c_int32 * R3E_TIRE_INDEX_MAX)),
        ("tire_load", (C.c_float * R3E_TIRE_INDEX_MAX)),
        ("car_damage", r3e_car_damage),
        ("num_cars", C.c_int32),
        ("all_drivers_data_1", (r3e_driver_data * R3E_NUM_DRIVERS_MAX)),
        ("formation_speed_limit", C.c_float),
        ("formation_pace_floor", C.c_float),
        ("start_corridor_lap_distance", C.c_float),
        ("formation_side", C.c_int32),
        ("formation_follow_slot_id", C.c_int32),
        ("pitlane_start_delay_remaining", C.c_float),
        ("start_penalty_pending", C.c_int32),
    ]
