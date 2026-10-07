import pickle
from statistics import mean
from matplotlib import pyplot as plt
import json

from features import compute_max_speed, plot_max_speed_pdf
from config import output_directory, location, v_type, dates, time_slots

def compute_max_speed_for_all(headway_thres):

    max_speed_values_all = []

    for i in range(len(dates)):

        date = dates[i]

        for j in range(len(time_slots)):

            time_slot = time_slots[j]
            print(date,time_slot)

            with open(output_directory + "agents_lane_dict_" + repr(location) + "_" + v_type + "_" + date + "_" + time_slot + ".pkl", "rb") as f:
                agents_lane_dict = pickle.load(f)

            with open(output_directory + "headway_" + repr(location) + "_" + v_type + "_" + date + "_" + time_slot + ".pkl", "rb") as f:
                headway = pickle.load(f)

            with open(output_directory + "standstill_" + repr(location) + "_" + v_type + "_" + date + "_" + time_slot + ".pkl", "rb") as f:
                standstill = pickle.load(f)

            with open(output_directory + "reverse_parking_agents_" + repr(location) + "_" + v_type + "_" + date + "_" + time_slot + ".pkl", "rb") as f:
                reverse_parking_agents = pickle.load(f)

            max_speed = compute_max_speed(agents_lane_dict,headway,headway_thres,standstill,reverse_parking_agents)

            max_speed_values = [max_speed[id] for id in max_speed.keys() if max_speed[id] is not None]
            with open(output_directory + "max_speed_" + repr(location) + "_" + v_type + "_" + date + "_" + time_slot + ".pkl", "wb") as f:
                pickle.dump(max_speed_values, f)
            max_speed_values_all.extend(max_speed_values)

    total_max_speed_num = len(max_speed_values_all)
    print('number of maximum speeds',total_max_speed_num)
    mean_max_speed = mean(max_speed_values_all)
    print('mean maximum speed:',mean_max_speed)
    mu, sigma = plot_max_speed_pdf(max_speed_values_all, 12.5, 0.25, output_directory)

    with open(output_directory + "statistics_summary_" + repr(location) + "_" + v_type + ".json", "r", encoding="utf-8") as file:
        summary = json.load(file)

    summary["total max speed num"] = total_max_speed_num
    summary["mean maximum speed (m/s)"] = mean_max_speed
    summary["maximum speed normal sigma"] = sigma

    with open(output_directory + "statistics_summary_" + repr(location) + "_" + v_type + ".json", "w", encoding="utf-8") as file:
        json.dump(summary, file, indent=4)

if __name__ == "__main__":
    print("Computing maximum speeds...")
    compute_max_speed_for_all(headway_thres=8)
