import numpy as np
import pandas as pd
import pickle
import csv
import math
from matplotlib import pyplot as plt

from read_data import read_data
from visualization import plot_2D, plot_2D_movement, plot_2D_segment, plot_2D_segment_in_bike_lane, plot_2D_individual, plot_pos_lon, plot_pos_lon_cycles, plot_pos_lon_standstill
from filter import filter_in_bike_lane, filter_in_segment
from detection_functions import detect_standstill, find_cycles, find_passhw_thres

location = 13
v_type = 'bikes'
date = '2025-09-30'
time_slot = 'PM1'

file_directory = "C:\\Users\\yingni\\Documents\\BikeZ_data_new\\"
file_name = repr(location) + "_" + v_type + "_" + date + "_" + time_slot + "_lane.csv"
df = pd.read_csv(file_directory+file_name)

movements = df['movement_key'].unique()
#print(movements)
segments = df['segment_id'].unique()
#print(segments)

bikes = read_data(df)
#print(len(bikes))

#plot_2D(bikes)
#plot_2D_movement(bikes, movements[0])
#plot_2D_segment(bikes, segments[0])
#plot_2D_segment_in_bike_lane(bikes, segments[0])
#plot_2D_individual(bikes, list(bikes.keys())[0])

bikes_segment_dict = filter_in_segment(bikes, segments[0])

#plot_pos_lon(bikes_segment_dict)

stop_line = 190

pass_time, pass_hw = find_passhw_thres(bikes_segment_dict, stop_line, plot=False)
cycles = find_cycles(pass_time, pass_hw, 20)

#plot_pos_lon_cycles(bikes_segment_dict, stop_line, cycles)

standstill = detect_standstill(bikes_segment_dict, stop_line, max_queue_length=60, time_thres=2, fluc_thres=0.3, dist_thres=2)
#plot_pos_lon_standstill(bikes_segment_dict, stop_line, cycles, standstill)

bikes_lane_dict = filter_in_bike_lane(bikes_segment_dict)
plot_pos_lon_standstill(bikes_lane_dict, stop_line, cycles, standstill)
