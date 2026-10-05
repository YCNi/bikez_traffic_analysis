import pickle
from statistics import mean
from matplotlib import pyplot as plt

from features import compute_max_speed
from main import agents_segment_dict, headway, standstill, reverse_parking_agents
from config import output_directory, location, v_type, date, time_slot
from headway import headway_thres

max_speed = compute_max_speed(agents_segment_dict,headway,headway_thres,standstill,reverse_parking_agents)
print(mean(max_speed.values()))
# plot_max_speed_histogram(list(max_speed.values()),bin_size=0.25)
max_speed_values = [max_speed[id] for id in max_speed.keys() if max_speed[id] is not None]
with open(output_directory + "max_speed_" + repr(location) + "_" + v_type + "_" + date + "_" + time_slot + ".pkl", "wb") as f:
    pickle.dump(max_speed_values, f)
