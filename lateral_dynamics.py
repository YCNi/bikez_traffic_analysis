import pickle
from statistics import mean
from matplotlib import pyplot as plt
import json

from overtaking import analyze_max_lat_speed, find_overtakings, analyze_lat_acc
from visualization import plot_lon_pos_overtaking, plot_overtake_behavior
from features import plot_lat_speed_histogram, plot_lat_acc_histogram
from config import v_type, dates, time_slots, segment_role, intersection_type, output_directory

def compute_lateral_dynamics():

    lat_acc_all = []
    max_lat_speed_all = []

    for i in range(len(dates)):

        date = dates[i]

        for j in range(len(time_slots)):

            time_slot = time_slots[j]
            print(date,time_slot)

            with open(output_directory + "agents_segment_dict_" + date + "_" + time_slot + ".pkl", "rb") as f:
                agents_segment_dict = pickle.load(f)

            with open(output_directory + "standstill_" + date + "_" + time_slot + ".pkl", "rb") as f:
                standstill = pickle.load(f)

            with open(output_directory + "reverse_parking_agents_" + date + "_" + time_slot + ".pkl", "rb") as f:
                reverse_parking_agents = pickle.load(f)

            overtakings = find_overtakings(agents_segment_dict,reverse_parking_agents,standstill)
            with open(output_directory + "overtakings_" + date + "_" + time_slot + ".pkl", "wb") as f:
                pickle.dump(overtakings, f)

            #plot_lon_pos_overtaking(agents_segment_dict,overtakings)
            #tid = 20
            #print('number of overtaking events by this id:',len(overtakings[tid]))
            #event_num = 0
            #plot_overtake_behavior(agents_segment_dict,tid,overtakings[tid][event_num])
            lat_acc = analyze_lat_acc(agents_segment_dict,overtakings)
            lat_acc_values = [abs(lat_acc[tid][event_num]) for tid in lat_acc.keys() for event_num in range(len(lat_acc[tid]))]
            lat_acc_all.extend(lat_acc_values)
            max_lat_speed = analyze_max_lat_speed(agents_segment_dict,overtakings)
            max_lat_speed_values = [abs(max_lat_speed[tid][event_num]) for tid in max_lat_speed.keys() for event_num in range(len(max_lat_speed[tid]))]
            max_lat_speed_all.extend(max_lat_speed_values)

    with open(output_directory + "lat_acc_values_all.pkl", "wb") as f:
        pickle.dump(lat_acc_all, f)

    with open(output_directory + "max_lat_speed_values_all.pkl", "wb") as f:
        pickle.dump(max_lat_speed_all, f)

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

    with open(output_directory + "statistics_summary.json", "r", encoding="utf-8") as file:
        summary = json.load(file)

    summary["total lateral acceleration num"] = total_lat_acc_num
    summary["maximum lateral acceleration (m/s2)"] = max_lat_acc
    summary["average lateral acceleration (m/s2)"] = mean_lat_acc
    summary["total maximum lateral speed num"] = total_max_lat_speed_num
    summary["maximum maximum lateral speed (m/s)"] = max_max_lat_speed
    summary["average maximum lateral speed (m/s)"] = mean_max_lat_speed

    with open(output_directory + "statistics_summary.json", "w", encoding="utf-8") as file:
        json.dump(summary, file, indent=4)

if __name__ == "__main__":
    if v_type == 'bikes' and segment_role == 'departure':
        print("Calculating bicycle lateral dynamics attributes...")
        compute_lateral_dynamics()
    else:
        print(" Warning: not bikes or not departure segment")
