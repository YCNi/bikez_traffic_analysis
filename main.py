#%%
import numpy as np
import pandas as pd
import pickle
import math
from statistics import mean
from matplotlib import pyplot as plt

#%%
from read_data import read_data
from visualization import plot_2D, plot_2D_raw, plot_2D_movement, plot_2D_segment, plot_2D_segment_in_bike_lane, plot_2D_individual, plot_pos_lon, plot_pos_lon_cycles, plot_pos_lon_individual, plot_pos_lon_standstill, plot_pos_lon_acc_dec, plot_lon_pos_overtaking, plot_overtake_behavior
from filter import filter_in_bike_lane, filter_in_segment
from detection_functions import detect_standstill, find_cycles, find_passhw_thres, find_reverse, manual_clean_cycles
from features import compute_headways, compute_max_speed, plot_acceleration_histogram, plot_deceleration_histogram, plot_speed_histogram, plot_headway_log_survival, plot_headway_pdf, smooth_pos_speed, find_queues, compute_jam_den, compute_sat_flow, get_decel_profiles, get_accel_profiles
from overtaking import find_overtakings, analyze_lat_acc

#%%
location = 13
v_type = 'vehicles'
date = '2025-09-30'
time_slot = 'PM2'
file_directory = "C:\\Users\\yingni\\Documents\\BikeZ_data_new\\"
file_name = repr(location) + "_" + v_type + "_" + date + "_" + time_slot + "_lane.csv"
df = pd.read_csv(file_directory+file_name)

#%%
movements = df['movement_key'].unique()
print(movements)
segments = df['segment_id'].unique()
print(segments)
agents = read_data(df)
print(len(agents))

#%%
#plot_2D_raw(agents)
plot_2D(agents)
#plot_2D_movement(agents, movements[0])
#plot_2D_individual(agents, 138)

#%%
invert_lon = False
invert_lat = False
segment = 'BaslerstrW_EB'
segment_role = 'approach' # 'approach', 'turn', 'departure'
agents_segment_dict = filter_in_segment(agents,segment,invert_lon,invert_lat)
plot_2D_segment(agents, segment)
#plot_2D_segment_in_bike_lane(agents, segment)
plot_pos_lon(agents_segment_dict)

#%%
reverse_agents = find_reverse(agents_segment_dict)

#%%
agents_segment_dict = smooth_pos_speed(agents_segment_dict, window_size=10)

#%%
stop_line = 190
standstill = detect_standstill(agents_segment_dict, reverse_agents, stop_line, max_queue_length=60, time_thres=2, fluc_thres=0.3, dist_thres=2)
plot_pos_lon_standstill(agents_segment_dict, stop_line, standstill)

#%%
tid = 138
plot_pos_lon_individual(agents_segment_dict, tid, stop_line, standstill)

#%%
if segment_role == 'approach':
    pass_time_dict, pass_hw = find_passhw_thres(agents_segment_dict, stop_line, standstill, plot=False)
    pass_hw_thres = 3
    cycles = find_cycles(pass_time_dict, pass_hw, pass_hw_thres)
    print(cycles)
    plot_pos_lon_cycles(agents_segment_dict, stop_line, standstill, cycles)

#%%
if v_type == 'agents':
    agents_lane_dict = filter_in_bike_lane(agents_segment_dict)
    #plot_pos_lon_cycles(agents_lane_dict, stop_line, standstill, cycles)

#%%
if segment_role == 'departure':
    dist_thres = 25
    headway = compute_headways(agents_segment_dict, dist_thres, standstill,reverse_agents)

#%%
if segment_role == 'departure':
    headways = [hw[1] for hw in headway.values()]
    plot_headway_log_survival(headways, 15, bin_size=0.5, hw_thres=8.0)

#%%
if segment_role == 'departure':
    hw_thres = 8.0
    filtered_headways = [hw for hw in headways if hw <= hw_thres]
    print(mean(filtered_headways))
    plot_headway_pdf(filtered_headways, hw_thres, bin_size=0.1)

#%%
if segment_role == 'departure':
    max_speed = compute_max_speed(agents_segment_dict, headway, hw_thres, standstill,reverse_agents)
    print(mean(max_speed.values()))
    plot_speed_histogram(list(max_speed.values()), bin_size=0.25)

#%%
if segment_role == 'approach':
    queues = find_queues(agents_lane_dict,cycles,standstill,dist_thres=5)

#%%
if segment_role == 'approach':
    lane_width = 2.5
    jam_den = compute_jam_den(queues,lane_width)
    print('jam density per meter width',jam_den,'/km/m')
    sat_flow = compute_sat_flow(queues,pass_time_dict,lane_width,pass_hw_thres)
    print('saturation flow per meter width',sat_flow,'/h/m')

#%%
if segment_role == 'approach':
    d_speed_thres = 0.1
    dec_profiles = get_decel_profiles(agents_lane_dict,queues,standstill,d_speed_thres,window_size=10)
    acc_profiles = get_accel_profiles(agents_lane_dict,queues,standstill,d_speed_thres,window_size=10)
    #plot_pos_lon_acc_dec(agents_lane_dict, stop_line, standstill, cycles, acc_profiles, dec_profiles, x_min=0, x_max=1400, y_min=80, y_max=195)
    dec_values = [dec_profiles[id][t] for id in dec_profiles.keys() if dec_profiles[id] is not None for t in dec_profiles[id].keys()]
    acc_values = [acc_profiles[id][t] for id in acc_profiles.keys() if acc_profiles[id] is not None for t in acc_profiles[id].keys()]
    plot_deceleration_histogram(dec_values,0.1)
    plot_acceleration_histogram(acc_values,0.1)

#%%
# analyze overtakings, but better only applied to uninterrupted segments
overtakings = find_overtakings(agents_segment_dict,reverse_agents,standstill)

#%%
plot_lon_pos_overtaking(agents_segment_dict,overtakings,None,None,None,None)

#%%
tid = 33
plot_overtake_behavior(agents_segment_dict,tid,overtakings[tid][1])

#%%
lat_acc = analyze_lat_acc(agents_segment_dict,overtakings)
