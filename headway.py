import pickle
from statistics import mean
from matplotlib import pyplot as plt

from config import location, v_type, dates, time_slots, output_directory, segment_role
from features import plot_headway_log_survival

headway_values_all = []

for i in range(len(dates)):

    date = dates[i]

    for j in range(len(time_slots)):

        time_slot = time_slots[j]
        print(date,time_slot)

        if segment_role == 'approach':

            with open(output_directory + "headway_" + repr(location) + "_" + v_type + "_" + date + "_" + time_slot + ".pkl", "rb") as f:
                headway_values = pickle.load(f)
            headway_values_all.extend(headway_values)

headway_thres = 8.0

plot_headway_log_survival(headway_values_all, 15, bin_size=0.5, hw_thres=headway_thres)

# filtered_headways = [hw for hw in headway_values_all if hw <= headway_thres]
# print(mean(filtered_headways))
# plot_headway_pdf(filtered_headways, headway_thres, bin_size=0.1)
