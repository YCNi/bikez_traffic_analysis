import pickle
from statistics import mean
from matplotlib import pyplot as plt
import json

from config import location, v_type, dates, time_slots, output_directory, segment_bound, segment_role, lane_width
from features import plot_headway_log_survival, plot_headway_pdf

headway_thres = 8

def determine_headway_thres():

    headway_values_all = []

    for i in range(len(dates)):

        date = dates[i]

        for j in range(len(time_slots)):

            time_slot = time_slots[j]
            print(date,time_slot)

            with open(output_directory + "headway_" + repr(location) + "_" + v_type + "_" + date + "_" + time_slot + ".pkl", "rb") as f:
                headway = pickle.load(f)
            headway_values = [hw[1] for hw in headway.values() if hw is not None]

            with open(output_directory + "headway_values_" + repr(location) + "_" + v_type + "_" + date + "_" + time_slot + ".pkl", "wb") as f:
                pickle.dump(headway_values, f)

            headway_values_all.extend(headway_values)

    total_hw_num = len(headway_values_all)
    print('total number of headways',total_hw_num)
    plot_headway_log_survival(headway_values_all, 8, 0.25, headway_thres, output_directory)

    filtered_headways = [hw for hw in headway_values_all if hw <= headway_thres]
    mean_filtered_headway = mean(filtered_headways)
    print('mean headway:',mean_filtered_headway)
    mu, sigma = plot_headway_pdf(filtered_headways, headway_thres, 0.25, output_directory)

    summary = {
        "location": repr(location),
        "vtype": v_type,
        "segment": segment_bound,
        "role": segment_role,
        "lane width": lane_width,
        "dates": dates,
        "time slots": time_slots,
        "total headway num": total_hw_num,
        "mean headway (s)": mean_filtered_headway,
        "headway log-normal mu": mu,
        "headway log-normal sigma": sigma
    }

    with open(output_directory + "statistics_summary_" + repr(location) + "_" + v_type + ".json", "w", encoding="utf-8") as file:
        json.dump(summary, file, indent=4)

if __name__ == "__main__":
    print("Determining headway threshold...")
    determine_headway_thres()
