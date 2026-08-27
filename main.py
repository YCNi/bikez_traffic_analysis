#%%
import numpy as np
import pandas as pd
import pickle
import math
from statistics import mean
from matplotlib import pyplot as plt

#%%
from read_data import read_data
from tools import find_segment_role
from visualization import plot_2D, plot_2D_raw, plot_2D_movement, plot_2D_segment, plot_2D_segment_in_bike_lane, plot_2D_individual, plot_pos_lon, plot_pos_lon_cycles, plot_pos_lon_individual, plot_pos_lon_standstill, plot_pos_lon_acc_dec, plot_lon_pos_overtaking, plot_overtake_behavior
from filter import filter_in_bike_lane, filter_in_segment, filter_car_lane
from detection_functions import detect_standstill, find_cycles, find_passhw_thres, find_reverse_parking, manual_clean_cycles
from features import compute_headways, compute_max_speed, plot_acceleration_histogram, plot_deceleration_histogram, plot_speed_histogram, plot_headway_log_survival, plot_headway_pdf, smooth_pos_speed, find_queues, compute_jam_spacing, compute_sat_hw, get_decel_profiles, get_accel_profiles
from overtaking import find_overtakings, analyze_lat_acc

#%%
location = 2
v_type = 'bikes' # bikes or vehicles
date = '2025-06-17'
time_slot = 'AM6'
file_directory = "C:\\Users\\yingni\\Documents\\BikeZ_data_new\\"
registry_file_name = 'registry_2025-06-16_D3_E.pkl'

#%%
data_file_name = repr(location) + "_" + v_type + "_" + date + "_" + time_slot + "_lane.csv"
df = pd.read_csv(file_directory + data_file_name)
registry = pickle.load(open(file_directory + registry_file_name, 'rb'))
geometry_store = registry['geometry_store']
segment_registry = registry['segment_registry']
movement_registry = registry['movement_registry']

#%%
movements = df['movement_key'].unique()
segments = df['segment_id'].unique()
agents = read_data(df)
print('In total:',len(agents),'agents')

#%%
print('movements',movements)
print('segments',segments)
print('geometry_store',geometry_store.keys())
print('segment_registry',segment_registry.keys())
print('movement_registry',movement_registry.keys())

#%%
min_x = min([min(agents[id].x_list) for id in agents])
max_x = max([max(agents[id].x_list) for id in agents])
min_y = min([min(agents[id].y_list) for id in agents])
max_y = max([max(agents[id].y_list) for id in agents])
#plot_2D_raw(agents,(min_x,max_x,min_y,max_y))
# plot_2D(agents,(min_x,max_x,min_y,max_y))
#plot_2D_movement(agents,movement,(min_x,max_x,min_y,max_y))
#tid = 1
#plot_2D_individual(agents,tid,(min_x,max_x,min_y,max_y))

#%%
movement = None
segment = 'Lagerstr'
bound = 'EB'
intersection_type = 'signalized' # signalized or unsignalized

#%%
segment_bound = segment + '_' + bound
segment_role = find_segment_role(movement_registry,segment_bound)
print(segment_role)
is_forward = segment_registry[segment_bound]['is_forward']
agents_segment_dict = filter_in_segment(agents,segment_bound,is_forward)
# plot_2D_segment(agents,segment_bound,(min_x,max_x,min_y,max_y))
#plot_2D_segment_in_bike_lane(agents,segment_bound,(min_x,max_x,min_y,max_y))
# plot_pos_lon(agents_segment_dict)

#%%
reverse_parking_agents = find_reverse_parking(agents_segment_dict)

#%%
agents_segment_dict = smooth_pos_speed(agents_segment_dict, window_size=10)

#%%
geom_key = segment_registry[segment_bound]['geometry_key']
if segment_role == 'approach' and intersection_type == 'signalized':
    stop_line = geometry_store[geom_key]['s_stop'] # segment or segment_bound
    if is_forward == False:
        stop_line = -1 * stop_line
elif segment_role == 'approach' and intersection_type == 'unsignalized':
    stop_line = geometry_store[geom_key]['s_yield'] # segment or segment_bound
    if is_forward == False:
        stop_line = -1 * stop_line
else:
    stop_line = max([max(agents_segment_dict[id]['smooth_pos_lon']) for id in agents_segment_dict]) # to be updated
standstill = detect_standstill(agents_segment_dict, reverse_parking_agents, stop_line, max_queue_length=60, time_thres=2, fluc_thres=0.3, dist_thres=2)
# plot_pos_lon_standstill(agents_segment_dict,stop_line,standstill)

#%%
#tid = 242
#plot_pos_lon_individual(agents_segment_dict,tid,stop_line,standstill)

#%%
lane_id = 'b' # 'b' for bike lane or numbers for car lanes
if lane_id == 'b':
    agents_lane_dict = filter_in_bike_lane(agents_segment_dict)
else:
    agents_lane_dict = filter_car_lane(agents_segment_dict,lane_id=lane_id)

#%%
if segment_role == 'approach' and intersection_type == 'signalized':
    pass_time_dict, pass_hw = find_passhw_thres(agents_lane_dict,stop_line,standstill,plot=False)
    pass_hw_thres = 3
    cycles = find_cycles(pass_time_dict,pass_hw,pass_hw_thres)
    print(cycles)
    # plot_pos_lon_cycles(agents_lane_dict,stop_line,standstill,cycles)
else:
    cycles = []

#%%
if segment_role == 'departure':
    dist_thres = 25
    headway = compute_headways(agents_segment_dict, dist_thres, standstill,reverse_parking_agents)

#%%
if segment_role == 'departure':
    headways = [hw[1] for hw in headway.values()]
    # plot_headway_log_survival(headways, 15, bin_size=0.5, hw_thres=8.0)

#%%
if segment_role == 'departure':
    hw_thres = 8.0
    filtered_headways = [hw for hw in headways if hw <= hw_thres]
    print(mean(filtered_headways))
    # plot_headway_pdf(filtered_headways, hw_thres, bin_size=0.1)

#%%
if segment_role == 'departure':
    max_speed = compute_max_speed(agents_segment_dict,headway,hw_thres,standstill,reverse_parking_agents)
    print(mean(max_speed.values()))
    # plot_speed_histogram(list(max_speed.values()),bin_size=0.25)

#%%
if segment_role == 'approach' and intersection_type == 'signalized':
    queues = find_queues(agents_lane_dict,cycles,standstill,dist_thres=5)

#%%
if segment_role == 'approach' and intersection_type == 'signalized':
    if lane_id == 'b':
        lane_width = segment_registry[segment_bound]['bike_lane']['w_bike']
        print('lane width',lane_width,'m')
    else:
        lane_width = 1 # no normalization
    jam_spacings = compute_jam_spacing(queues,lane_width)
    with open(file_directory + "jam_spacing_" + repr(location) + "_" + v_type + "_" + date + "_" + time_slot + ".pkl", "wb") as f:
        pickle.dump(jam_spacings, f)
    sat_hws = compute_sat_hw(queues,pass_time_dict,lane_width,pass_hw_thres)
    with open(file_directory + "sat_hw_" + repr(location) + "_" + v_type + "_" + date + "_" + time_slot + ".pkl", "wb") as f:
        pickle.dump(sat_hws, f)

#%%
if segment_role == 'approach' and intersection_type == 'signalized':
    d_speed_thres = 0.1
    dec_profiles = get_decel_profiles(agents_lane_dict,queues,standstill,d_speed_thres,window_size=10)
    acc_profiles = get_accel_profiles(agents_lane_dict,queues,standstill,d_speed_thres,window_size=10)
    # plot_pos_lon_acc_dec(agents_lane_dict,stop_line,standstill,acc_profiles,dec_profiles)
    dec_values = [dec_profiles[id][t] for id in dec_profiles.keys() if dec_profiles[id] is not None for t in dec_profiles[id].keys()]
    acc_values = [acc_profiles[id][t] for id in acc_profiles.keys() if acc_profiles[id] is not None for t in acc_profiles[id].keys()]
    """if len(dec_values) > 0:
        #print('deceleration values',dec_values)
        plot_deceleration_histogram(dec_values,0.1)
    if len(acc_values) > 0:
        #print('acceleration values',acc_values)
        plot_acceleration_histogram(acc_values,0.1)"""

#%%
#overtakings = find_overtakings(agents_segment_dict,reverse_parking_agents,standstill)
#plot_lon_pos_overtaking(agents_segment_dict,overtakings)

#%%
#tid = 20
#print('number of overtaking events by this id:',len(overtakings[tid]))
#event_num = 0
#plot_overtake_behavior(agents_segment_dict,tid,overtakings[tid][event_num])

#%%
#lat_acc = analyze_lat_acc(agents_segment_dict,overtakings)

