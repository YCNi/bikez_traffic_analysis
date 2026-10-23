import pickle
from statistics import mean
from matplotlib import pyplot as plt
import json

from features import  plot_jam_spacing_histogram, plot_lat_speed_histogram, plot_sat_hw_histogram, plot_acceleration_histogram, plot_deceleration_histogram, plot_lat_acc_histogram
from config import location, v_type, dates, time_slots, output_directory, segment_role, lane_width

def aggregate_results():

    if v_type == 'bikes':
        jam_spacing_max_thres = 5
    elif v_type == 'vehicles':
        jam_spacing_max_thres = 15
    sat_hw_max_thres = 5

    jam_spacing_all = []
    sat_hw_all = []
    dec_all = []
    acc_all = []

    headway_all = []
    max_speed_all = []
    lat_acc_all = []
    max_lat_speed_all = []

    for i in range(len(dates)):

        date = dates[i]

        for j in range(len(time_slots)):

            time_slot = time_slots[j]
            print(date,time_slot)

            if segment_role == 'approach':

                with open(output_directory + "jam_spacing_" + repr(location) + "_" + v_type + "_" + date + "_" + time_slot + ".pkl", "rb") as f:
                    jam_spacings = pickle.load(f)
                jam_spacing_all.extend(jam_spacings)

                with open(output_directory + "sat_hw_" + repr(location) + "_" + v_type + "_" + date + "_" + time_slot + ".pkl", "rb") as f:
                    sat_hws = pickle.load(f)
                sat_hw_all.extend(sat_hws)

                with open(output_directory + "dec_" + repr(location) + "_" + v_type + "_" + date + "_" + time_slot + ".pkl", "rb") as f:
                    dec_values = pickle.load(f)
                dec_all.extend(dec_values)

                with open(output_directory + "acc_" + repr(location) + "_" + v_type + "_" + date + "_" + time_slot + ".pkl", "rb") as f:
                    acc_values = pickle.load(f)
                acc_all.extend(acc_values)

            elif segment_role == 'departure':

                with open(output_directory + "lat_acc_" + repr(location) + "_" + v_type + "_" + date + "_" + time_slot + ".pkl", "rb") as f:
                    lat_acc_values = pickle.load(f)
                lat_acc_all.extend(lat_acc_values)

                with open(output_directory + "max_lat_speed_" + repr(location) + "_" + v_type + "_" + date + "_" + time_slot + ".pkl", "rb") as f:
                    max_lat_speed_values = pickle.load(f)
                max_lat_speed_all.extend(max_lat_speed_values)

    if segment_role == 'approach':

        total_jam_spacing_num = len(jam_spacing_all)
        if total_jam_spacing_num == 0:
            print('no jam spacing')
            jam_den = None
        else:
            print('number of jam spacaings',total_jam_spacing_num)
            plot_jam_spacing_histogram(jam_spacing_all, 6, 0.25, output_directory)
            jam_den = 1000 / mean([x for x in jam_spacing_all if x <= jam_spacing_max_thres]) / lane_width

        total_sat_hw_num = len(sat_hw_all)
        if total_sat_hw_num == 0:
            print('no saturation headway')
            sat_flow = None
        else:
            print('number of saturation headways',total_sat_hw_num)
            plot_sat_hw_histogram(sat_hw_all, 5, 0.25, output_directory)
            sat_flow = 3600 / mean([x for x in sat_hw_all if x <= sat_hw_max_thres]) / lane_width

        total_dec_num = len(dec_all)
        if total_dec_num == 0:
            print('no deceleration values')
            mean_dec = None
            min_dec = None
        else:
            print('number of deceleration values',total_dec_num)
            plot_deceleration_histogram(dec_all, -3, 0.1, output_directory)
            mean_dec = mean(dec_all)
            min_dec = min(dec_all)

        total_acc_num = len(acc_all)
        if total_acc_num == 0:
            print('no acceleration values')
            mean_acc = None
            max_acc = None
        else:
            print('number of acceleration values',total_acc_num)
            plot_acceleration_histogram(acc_all, 3, 0.1, output_directory)
            mean_acc = mean(acc_all)
            max_acc = max(acc_all)

        #take the average excluding the outliers
        
        print('jam density per meter width',jam_den,'/km/m')
        print('saturation flow per meter width',sat_flow,'/h/m')
        print('average deceleration',mean_dec,'m/s^2')
        print('average acceleration',mean_acc,'m/s^2')

        with open(output_directory + "statistics_summary_" + repr(location) + "_" + v_type + ".json", "r", encoding="utf-8") as file:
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

        with open(output_directory + "statistics_summary_" + repr(location) + "_" + v_type + ".json", "w", encoding="utf-8") as file:
            json.dump(summary, file, indent=4)

    elif segment_role == 'departure':

        total_lat_acc_num = len(lat_acc_all)
        if total_lat_acc_num == 0:
            print('no lateral acceleration values')
            mean_lat_acc = None
            max_lat_acc = None
        else:
            print('number of lateral acceleration values',total_lat_acc_num)
            plot_lat_acc_histogram(lat_acc_all, 2, 0.1, output_directory)
            mean_lat_acc = mean(lat_acc_all)
            max_lat_acc = max(lat_acc_all)

        total_max_lat_speed_num = len(max_lat_speed_all)
        if total_max_lat_speed_num == 0:
            print('no maximum lateral speed values')
            mean_max_lat_speed = None
            max_max_lat_speed = None
        else:
            print('number of maximum lateral speed values',total_max_lat_speed_num)
            plot_lat_speed_histogram(max_lat_speed_all, 2, 0.1, output_directory)
            mean_max_lat_speed = mean(max_lat_speed_all)
            max_max_lat_speed = max(max_lat_speed_all)

        print('average lateral acceleration',mean_lat_acc,'m/s^2')
        print('average maximum lateral speed',mean_max_lat_speed,'m/s')

        with open(output_directory + "statistics_summary_" + repr(location) + "_" + v_type + ".json", "r", encoding="utf-8") as file:
            summary = json.load(file)

        summary["total lateral acceleration num"] = total_lat_acc_num
        summary["maximum lateral acceleration (m/s2)"] = max_lat_acc
        summary["average lateral acceleration (m/s2)"] = mean_lat_acc
        summary["total maximum lateral speed num"] = total_max_lat_speed_num
        summary["maximum maximum lateral speed (m/s)"] = max_max_lat_speed
        summary["average maximum lateral speed (m/s)"] = mean_max_lat_speed

        with open(output_directory + "statistics_summary_" + repr(location) + "_" + v_type + ".json", "w", encoding="utf-8") as file:
            json.dump(summary, file, indent=4)

if __name__ == "__main__":
    print("Aggregating results...")
    aggregate_results()
