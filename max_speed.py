import pickle
from statistics import mean
from matplotlib import pyplot as plt

from features import compute_max_speed, plot_max_speed_histogram
from config import output_directory, location, v_type, dates, time_slots

def compute_max_speed_for_all(headway_thres):

    max_speed_values_all = []

    for i in range(len(dates)):

        date = dates[i]

        for j in range(len(time_slots)):

            time_slot = time_slots[j]
            print(date,time_slot)

            with open(output_directory + "agents_segment_dict_" + repr(location) + "_" + v_type + "_" + date + "_" + time_slot + ".pkl", "rb") as f:
                agents_segment_dict = pickle.load(f)

            with open(output_directory + "headway_" + repr(location) + "_" + v_type + "_" + date + "_" + time_slot + ".pkl", "rb") as f:
                headway = pickle.load(f)

            with open(output_directory + "standstill_" + repr(location) + "_" + v_type + "_" + date + "_" + time_slot + ".pkl", "rb") as f:
                standstill = pickle.load(f)

            with open(output_directory + "reverse_parking_agents_" + repr(location) + "_" + v_type + "_" + date + "_" + time_slot + ".pkl", "rb") as f:
                reverse_parking_agents = pickle.load(f)

            max_speed = compute_max_speed(agents_segment_dict,headway,headway_thres,standstill,reverse_parking_agents)

            max_speed_values = [max_speed[id] for id in max_speed.keys() if max_speed[id] is not None]
            with open(output_directory + "max_speed_" + repr(location) + "_" + v_type + "_" + date + "_" + time_slot + ".pkl", "wb") as f:
                pickle.dump(max_speed_values, f)
            max_speed_values_all.extend(max_speed_values)

    print('number of maximum speeds',len(max_speed_values_all))
    print('mean maximum speed:',mean(max_speed_values_all))
    plot_max_speed_histogram(max_speed_values_all, 0.25, output_directory)

if __name__ == "__main__":
    print("Computing maximum speeds...")
    compute_max_speed_for_all(headway_thres=8)
