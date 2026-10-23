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
from filter import filter_in_bike_lane, filter_in_segment, filter_car_lane
from detection_functions import detect_standstill, find_cycles, find_passhw_thres, find_reverse_parking, manual_clean_cycles
from features import compute_headways, plot_headway_log_survival, smooth_pos_speed, find_queues, compute_jam_spacing, compute_sat_hw, get_decel_profiles, get_accel_profiles
from overtaking import analyze_max_lat_speed, find_overtakings, analyze_lat_acc
from config import location, v_type, dates, time_slots, segment_bound, segment_role, file_directory, intersection_type, geometry_store, segment_registry, movement_registry, is_forward, lane_id, lane_width, output_directory

def prepare_feature():

    print('Location:',location)
    print('Vehicle type:',v_type)
    print('Segment:',segment_bound)
    print('lane width',lane_width,'m')

    #%%
    for d in dates:

        print(d)

        for ts in time_slots:

            print(ts)

            #%%
            date = d
            time_slot = ts

            #%%
            data_file_name = repr(location) + "_" + v_type + "_" + date + "_" + time_slot + "_lane.csv"
            df = pd.read_csv(file_directory + "location_" + repr(location) + "\\" + data_file_name)

            #%%
            agents = read_data(df)

            #%%
            min_x = min([min(agents[id].x_list) for id in agents])
            max_x = max([max(agents[id].x_list) for id in agents])
            min_y = min([min(agents[id].y_list) for id in agents])
            max_y = max([max(agents[id].y_list) for id in agents])
            # plot_2D_raw(agents,(min_x,max_x,min_y,max_y))
            #plot_2D(agents,(min_x,max_x,min_y,max_y))
            # plot_2D_movement(agents,movement,(min_x,max_x,min_y,max_y))
            # tid = 1
            # plot_2D_individual(agents,tid,(min_x,max_x,min_y,max_y))

            #%%
            agents_segment_dict = filter_in_segment(agents,segment_bound,is_forward)
            # plot_2D_segment(agents,segment_bound,(min_x,max_x,min_y,max_y))
            #plot_2D_segment_in_bike_lane(agents,segment_bound,(min_x,max_x,min_y,max_y))
            # plot_pos_lon(agents_segment_dict)

            #%%
            reverse_parking_agents = find_reverse_parking(agents_segment_dict)
            with open(output_directory + "reverse_parking_agents_" + repr(location) + "_" + v_type + "_" + date + "_" + time_slot + ".pkl", "wb") as f:
                pickle.dump(reverse_parking_agents, f)

            #%%
            agents_segment_dict = smooth_pos_speed(agents_segment_dict, window_size=10)
            #with open(output_directory + "agents_segment_dict_" + repr(location) + "_" + v_type + "_" + date + "_" + time_slot + ".pkl", "wb") as f:
                #pickle.dump(agents_segment_dict, f)

            #%%
            geom_key = segment_registry[segment_bound]['geometry_key']
            if segment_role == 'approach' and intersection_type == 'signalized':
                stop_line = geometry_store[geom_key]['s_stop'] # 's_stop' or 's_change'
                if is_forward == False:
                    stop_line = -1 * stop_line
            elif segment_role == 'approach' and intersection_type == 'unsignalized':
                stop_line = geometry_store[geom_key]['s_yield']
                if is_forward == False:
                    stop_line = -1 * stop_line
            else:
                stop_line = max([max(agents_segment_dict[id]['smooth_pos_lon']) for id in agents_segment_dict]) # to be updated
            standstill = detect_standstill(agents_segment_dict, reverse_parking_agents, stop_line, max_queue_length=60, time_thres=2, fluc_thres=0.3, dist_thres=2)
            #plot_pos_lon_standstill(agents_segment_dict,stop_line,standstill)
            with open(output_directory + "standstill_" + repr(location) + "_" + v_type + "_" + date + "_" + time_slot + ".pkl", "wb") as f:
                pickle.dump(standstill, f)

            #%%
            #tid = 242
            #plot_pos_lon_individual(agents_segment_dict,tid,stop_line,standstill)

            #%%
            if lane_id == 'b':
                agents_lane_dict = filter_in_bike_lane(agents_segment_dict)
            else:
                agents_lane_dict = filter_car_lane(agents_segment_dict,lane_id=lane_id)
            print('In total:',len(agents_lane_dict),'agents in lane')
            with open(output_directory + "agents_lane_dict_" + repr(location) + "_" + v_type + "_" + date + "_" + time_slot + ".pkl", "wb") as f:
                pickle.dump(agents_lane_dict, f)
            
            #%%
            if segment_role == 'approach' and intersection_type == 'signalized':
                pass_time_dict, pass_hw = find_passhw_thres(agents_lane_dict,stop_line,standstill,plot=False)
                pass_hw_thres = 5
                cycles = find_cycles(pass_time_dict,pass_hw,pass_hw_thres)
                # print(cycles)
                #plot_pos_lon_cycles(agents_lane_dict,stop_line,standstill,cycles)
            else:
                cycles = []

            #%%
            dist_thres = 25
            headway = compute_headways(agents_lane_dict, dist_thres, standstill, reverse_parking_agents)
            with open(output_directory + "headway_" + repr(location) + "_" + v_type + "_" + date + "_" + time_slot + ".pkl", "wb") as f:
                pickle.dump(headway, f)

            #%%
            if segment_role == 'approach' and intersection_type == 'signalized':
                if v_type == 'bikes':
                    queues = find_queues(agents_lane_dict,cycles,standstill,dist_thres=5)
                elif v_type == 'vehicles':
                    queues = find_queues(agents_lane_dict,cycles,standstill,dist_thres=15)

            #%%
            if segment_role == 'approach' and intersection_type == 'signalized':
                jam_spacings = compute_jam_spacing(queues,lane_width)
                with open(output_directory + "jam_spacing_" + repr(location) + "_" + v_type + "_" + date + "_" + time_slot + ".pkl", "wb") as f:
                    pickle.dump(jam_spacings, f)
                sat_hws = compute_sat_hw(queues,pass_time_dict,lane_width,pass_hw_thres)
                with open(output_directory + "sat_hw_" + repr(location) + "_" + v_type + "_" + date + "_" + time_slot + ".pkl", "wb") as f:
                    pickle.dump(sat_hws, f)

            #%%
            if segment_role == 'approach' and intersection_type == 'signalized':
                d_speed_thres = 0.1
                dec_profiles = get_decel_profiles(agents_lane_dict,queues,standstill,d_speed_thres,window_size=10)
                acc_profiles = get_accel_profiles(agents_lane_dict,queues,standstill,d_speed_thres,window_size=10)
                #plot_pos_lon_acc_dec(agents_lane_dict,stop_line,standstill,acc_profiles,dec_profiles)
                dec = [dec_profiles[id][t] for id in dec_profiles.keys() if dec_profiles[id] is not None for t in dec_profiles[id].keys()]
                with open(output_directory + "dec_" + repr(location) + "_" + v_type + "_" + date + "_" + time_slot + ".pkl", "wb") as f:
                    pickle.dump(dec, f)
                acc = [acc_profiles[id][t] for id in acc_profiles.keys() if acc_profiles[id] is not None for t in acc_profiles[id].keys()]
                with open(output_directory + "acc_" + repr(location) + "_" + v_type + "_" + date + "_" + time_slot + ".pkl", "wb") as f:
                    pickle.dump(acc, f)
                """if len(dec) > 0:
                    #print('deceleration values',dec)
                    plot_deceleration_histogram(dec,0.1)
                if len(acc) > 0:
                    #print('acceleration values',acc)
                    plot_acceleration_histogram(acc,0.1)"""

            #%%
            if segment_role == 'departure':
                overtakings = find_overtakings(agents_segment_dict,reverse_parking_agents,standstill)
                #plot_lon_pos_overtaking(agents_segment_dict,overtakings)
                #tid = 20
                #print('number of overtaking events by this id:',len(overtakings[tid]))
                #event_num = 0
                #plot_overtake_behavior(agents_segment_dict,tid,overtakings[tid][event_num])
                lat_acc = analyze_lat_acc(agents_segment_dict,overtakings)
                lat_acc_values = [abs(lat_acc[tid][event_num]) for tid in lat_acc.keys() for event_num in range(len(lat_acc[tid]))]
                with open(output_directory + "lat_acc_" + repr(location) + "_" + v_type + "_" + date + "_" + time_slot + ".pkl", "wb") as f:
                    pickle.dump(lat_acc_values, f)
                max_lat_speed = analyze_max_lat_speed(agents_segment_dict,overtakings)
                max_lat_speed_values = [abs(max_lat_speed[tid][event_num]) for tid in max_lat_speed.keys() for event_num in range(len(max_lat_speed[tid]))]
                with open(output_directory + "max_lat_speed_" + repr(location) + "_" + v_type + "_" + date + "_" + time_slot + ".pkl", "wb") as f:
                    pickle.dump(max_lat_speed_values, f)

if __name__ == "__main__":
    print("Preparing feature...")
    prepare_feature()
