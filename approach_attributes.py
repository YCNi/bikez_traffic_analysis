import pickle
from statistics import mean
from matplotlib import pyplot as plt
import json

from features import find_queues, compute_jam_spacing, compute_sat_hw, get_decel_profiles, get_accel_profiles, plot_jam_spacing_histogram, plot_sat_hw_histogram, plot_acceleration_histogram, plot_deceleration_histogram
from visualization import plot_pos_lon_acc_dec
from config import v_type, dates, time_slots, segment_role, intersection_type, output_directory, lane_width

def compute_approach_attributes(d_speed_thres = 0.1):

    if v_type == 'bikes':
        jam_spacing_min_thres = 0
        jam_spacing_max_thres = 5
    elif v_type == 'vehicles':
        jam_spacing_min_thres = 5
        jam_spacing_max_thres = 15
    sat_hw_max_thres = 5
    dec_min_threshold = -5
    acc_max_threshold = 5

    jam_spacing_all = []
    sat_hw_all = []
    dec_all = []
    acc_all = []

    for i in range(len(dates)):

        date = dates[i]

        for j in range(len(time_slots)):

            time_slot = time_slots[j]
            print(date,time_slot)

            with open(output_directory + "agents_lane_dict_" + date + "_" + time_slot + ".pkl", "rb") as f:
                agents_lane_dict = pickle.load(f)

            with open(output_directory + "standstill_" + date + "_" + time_slot + ".pkl", "rb") as f:
                standstill = pickle.load(f)

            with open(output_directory + "pass_time_dict_" + date + "_" + time_slot + ".pkl", "rb") as f:
                pass_time_dict = pickle.load(f)

            with open(output_directory + "cycles_" + date + "_" + time_slot + ".pkl", "rb") as f:
                cycles = pickle.load(f)

            if v_type == 'bikes':
                queues = find_queues(agents_lane_dict,cycles,standstill,dist_thres=5)
            elif v_type == 'vehicles':
                queues = find_queues(agents_lane_dict,cycles,standstill,dist_thres=15)

            jam_spacings = compute_jam_spacing(queues)
            with open(output_directory + "jam_spacing_" + date + "_" + time_slot + ".pkl", "wb") as f:
                pickle.dump(jam_spacings, f)
            jam_spacing_all.extend(jam_spacings)
            sat_hws = compute_sat_hw(queues,pass_time_dict)
            with open(output_directory + "sat_hw_" + date + "_" + time_slot + ".pkl", "wb") as f:
                pickle.dump(sat_hws, f)
            sat_hw_all.extend(sat_hws)

            dec_profiles = get_decel_profiles(agents_lane_dict,standstill,d_speed_thres,window_size=10)
            acc_profiles = get_accel_profiles(agents_lane_dict,standstill,d_speed_thres,window_size=10)
            #plot_pos_lon_acc_dec(agents_lane_dict,stop_line,standstill,acc_profiles,dec_profiles)
            dec = [dec_profiles[id][t] for id in dec_profiles.keys() if dec_profiles[id] is not None for t in dec_profiles[id].keys()]
            with open(output_directory + "dec_" + date + "_" + time_slot + ".pkl", "wb") as f:
                pickle.dump(dec, f)
            dec_all.extend(dec)
            acc = [acc_profiles[id][t] for id in acc_profiles.keys() if acc_profiles[id] is not None for t in acc_profiles[id].keys()]
            with open(output_directory + "acc_" + date + "_" + time_slot + ".pkl", "wb") as f:
                pickle.dump(acc, f)
            acc_all.extend(acc)

    total_jam_spacing_num = len(jam_spacing_all)
    if total_jam_spacing_num == 0:
        print('no jam spacing')
        jam_den = None
    else:
        print('number of jam spacaings',total_jam_spacing_num)
        plot_jam_spacing_histogram(jam_spacing_all, jam_spacing_max_thres, 0.25, output_directory)
        jam_den = 1000 / mean([x for x in jam_spacing_all if x <= jam_spacing_max_thres and x >= jam_spacing_min_thres]) / lane_width

    total_sat_hw_num = len(sat_hw_all)
    if total_sat_hw_num == 0:
        print('no saturation headway')
        sat_flow = None
    else:
        print('number of saturation headways',total_sat_hw_num)
        plot_sat_hw_histogram(sat_hw_all, sat_hw_max_thres, 0.25, output_directory)
        sat_flow = 3600 / mean([x for x in sat_hw_all if x <= sat_hw_max_thres]) / lane_width

    total_dec_num = len(dec_all)
    if total_dec_num == 0:
        print('no deceleration values')
        mean_dec = None
        min_dec = None
    else:
        print('number of deceleration values',total_dec_num)
        plot_deceleration_histogram(dec_all, dec_min_threshold, 0.1, output_directory)
        mean_dec = mean(dec_all)
        min_dec = min(dec_all)

    total_acc_num = len(acc_all)
    if total_acc_num == 0:
        print('no acceleration values')
        mean_acc = None
        max_acc = None
    else:
        print('number of acceleration values',total_acc_num)
        plot_acceleration_histogram(acc_all, acc_max_threshold, 0.1, output_directory)
        mean_acc = mean(acc_all)
        max_acc = max(acc_all)
    
    print('jam density per meter width',jam_den,'/km/m')
    print('saturation flow per meter width',sat_flow,'/h/m')
    print('average deceleration',mean_dec,'m/s^2')
    print('average acceleration',mean_acc,'m/s^2')

    with open(output_directory + "statistics_summary.json", "r", encoding="utf-8") as file:
        summary = json.load(file)

    summary["total jam spacing num"] = total_jam_spacing_num
    summary["jam density (/km/m)"] = jam_den
    summary["total saturation headway num"] = total_sat_hw_num
    summary["saturation flow (/h/m)"] = sat_flow
    summary["total decceleration num"] = total_dec_num
    summary["minimum deceleration (m/s2)"] = min_dec
    summary["average deceleration (m/s2)"] = mean_dec
    summary["total acceleration num"] = total_acc_num
    summary["maximum acceleration (m/s2)"] = max_acc
    summary["average acceleration (m/s2)"] = mean_acc

    with open(output_directory + "statistics_summary.json", "w", encoding="utf-8") as file:
        json.dump(summary, file, indent=4)

if __name__ == "__main__":
    if segment_role == 'approach' and intersection_type == 'signalized':
        print("Calculating approach attributes...")
        compute_approach_attributes(d_speed_thres = 0.1)
    else:
        print(" Warning: not approach segment or not signalized")
