import pickle
from statistics import mean
from matplotlib import pyplot as plt

from features import plot_jam_spacing_histogram, plot_lat_speed_histogram, plot_sat_hw_histogram, plot_acceleration_histogram, plot_deceleration_histogram, plot_max_speed_histogram, plot_headway_pdf, plot_lat_acc_histogram
from config import location, v_type, dates, time_slots, output_directory, segment_role
from headway import headway_thres

lane_width = 1.5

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

            if len(jam_spacing_all) == 0:
                print('no jam spacing')
            else:
                print('number of jam spacaings',len(jam_spacing_all))
                plot_jam_spacing_histogram(jam_spacing_all, 0.5, output_directory)

            if len(sat_hw_all) == 0:
                print('no saturation headway')
            else:
                print('number of saturation headways',len(sat_hw_all))
                plot_sat_hw_histogram(sat_hw_all, 0.5, output_directory)

            if len(dec_all) == 0:
                print('no deceleration values')
            else:
                print('number of deceleration values',len(dec_all))
                plot_deceleration_histogram(dec_all, 0.1, output_directory)

            if len(acc_all) == 0:
                print('no acceleration values')
            else:
                print('number of acceleration values',len(acc_all))
                plot_acceleration_histogram(acc_all, 0.1, output_directory)

            jam_spacing_max_thres = 10
            sat_hw_max_thres = 3

            #take the average excluding the outliers
            jam_den = 1000 / mean([x for x in jam_spacing_all if x <= jam_spacing_max_thres]) / lane_width
            sat_flow = 3600 / mean([x for x in sat_hw_all if x <= sat_hw_max_thres]) / lane_width
            print('jam density per meter width',jam_den,'/km/m')
            print('saturation flow per meter width',sat_flow,'/h/m')

            print('average deceleration',mean(dec_all),'m/s^2')
            print('average acceleration',mean(acc_all),'m/s^2')

        elif segment_role == 'departure':

            with open(output_directory + "headway_" + repr(location) + "_" + v_type + "_" + date + "_" + time_slot + ".pkl", "rb") as f:
                headway_values = pickle.load(f)
            headway_all.extend(headway_values)
            filtered_headways = [hw for hw in headway_values if hw <= headway_thres]

            with open(output_directory + "max_speed_" + repr(location) + "_" + v_type + "_" + date + "_" + time_slot + ".pkl", "rb") as f:
                max_speed_values = pickle.load(f)
            max_speed_all.extend(max_speed_values)

            with open(output_directory + "lat_acc_" + repr(location) + "_" + v_type + "_" + date + "_" + time_slot + ".pkl", "rb") as f:
                lat_acc_values = pickle.load(f)
            lat_acc_all.extend(lat_acc_values)

            with open(output_directory + "max_lat_speed_" + repr(location) + "_" + v_type + "_" + date + "_" + time_slot + ".pkl", "rb") as f:
                max_lat_speed_values = pickle.load(f)
            max_lat_speed_all.extend(max_lat_speed_values)

            if len(filtered_headways) == 0:
                print('no headways')
            else:
                print('number of headways',len(filtered_headways))
                plot_headway_pdf(filtered_headways, 0.5, output_directory)

            if len(max_speed_all) == 0:
                print('no maximum speeds')
            else:
                print('number of maximum speeds',len(max_speed_all))
                plot_max_speed_histogram(max_speed_all, 0.25, output_directory)

            if len(lat_acc_all) == 0:
                print('no lateral acceleration values')
            else:
                print('number of lateral acceleration values',len(lat_acc_all))
                plot_lat_acc_histogram(lat_acc_all, 0.1, output_directory)

            if len(max_lat_speed_all) == 0:
                print('no maximum lateral speed values')
            else:
                print('number of maximum lateral speed values',len(max_lat_speed_all))
                plot_lat_speed_histogram(max_lat_speed_all, 0.1, output_directory)

            print('average headway',mean(headway_all),'s')
            print('average maximum speed',mean(max_speed_all),'m/s')
            print('average lateral acceleration',mean(lat_acc_all),'m/s^2')
            print('average maximum lateral speed',mean(max_lat_speed_all),'m/s')
