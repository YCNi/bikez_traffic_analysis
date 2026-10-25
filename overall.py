import pickle
from statistics import mean
from matplotlib import pyplot as plt
import json

from features import plot_headway_log_survival, plot_headway_pdf, plot_lat_speed_histogram, plot_acceleration_histogram, plot_deceleration_histogram, plot_lat_acc_histogram, plot_max_speed_pdf

v_type = 'bikes'
lanes = ['b']

output_directory = "C:\\Users\\yingni\\Documents\\BikeZ_data_output\\overall\\" + v_type + "\\"

strings_overall = {2:{'Lagerstr_EB':{'2025-06-16':['AM1','AM2','AM3','AM4','AM5','AM6','PM1','PM2','PM3','PM4','PM5','PM6'],'2025-06-17':['AM1','AM2','AM3','AM4','AM5','AM6','PM1','PM2','PM3','PM4','PM5','PM6']},
                      'KasernenstrS_NB':{'2025-06-16':['AM1','AM2','AM3','AM4','AM5','AM6','PM1','PM2','PM3','PM4','PM5','PM6'],'2025-06-17':['AM1','AM2','AM3','AM4','AM5','AM6','PM1','PM2','PM3','PM4','PM5','PM6']},
                      'Lagerstr_WB':{'2025-06-16':['AM1','AM2','AM3','AM4','AM5','AM6','PM1','PM2','PM3','PM4','PM5','PM6'],'2025-06-17':['AM1','AM2','AM3','AM4','AM5','AM6','PM1','PM2','PM3','PM4','PM5','PM6']}},
                   9:{'Baslerstr_WB':{'2025-09-29':['PM1','PM2','PM3','PM4','PM5','PM6']}},
                   12:{'BaslerstrW_WB':{'2025-09-30':['PM1','PM2','PM3']}},
                   13:{'BaslerstrE_WB':{'2025-09-30':['PM1','PM2','PM3']},
                       'BaslerstrW_EB':{'2025-09-30':['PM1','PM2','PM3']},
                       'BaslerstrE_EB':{'2025-09-30':['PM1','PM2','PM3']}}}

headway_values_all = []

for location in strings_overall.keys():
    for segment_bound in strings_overall[location].keys():
        for lane_id in lanes:
            for date in strings_overall[location][segment_bound].keys():
                for time_slot in strings_overall[location][segment_bound][date]:
                    with open("C:\\Users\\yingni\\Documents\\BikeZ_data_output\\location" + repr(location) + "\\" + v_type + "\\" + segment_bound + "\\lane_" + repr(lane_id) + "\\" + "headway_values_" + date + "_" + time_slot + ".pkl", "rb") as f:
                        headway_values = pickle.load(f)
                    headway_values_all.extend(headway_values)

headway_thres = 8

total_hw_num = len(headway_values_all)
print('total number of headways',total_hw_num)
plot_headway_log_survival(headway_values_all, 8, 0.25, headway_thres, output_directory)

filtered_headways = [hw for hw in headway_values_all if hw <= headway_thres]
mean_filtered_headway = mean(filtered_headways)
print('mean headway:',mean_filtered_headway)
mu, sigma = plot_headway_pdf(filtered_headways, headway_thres, 0.25, output_directory)
print('mu', mu, 'sigma', sigma)

strings_approach = {2:{'Lagerstr_EB':{'2025-06-16':['AM1','AM2','AM3','AM4','AM5','AM6','PM1','PM2','PM3','PM4','PM5','PM6'],'2025-06-17':['AM1','AM2','AM3','AM4','AM5','AM6','PM1','PM2','PM3','PM4','PM5','PM6']},
                               'KasernenstrS_NB':{'2025-06-16':['AM1','AM2','AM3','AM4','AM5','AM6','PM1','PM2','PM3','PM4','PM5','PM6'],'2025-06-17':['AM1','AM2','AM3','AM4','AM5','AM6','PM1','PM2','PM3','PM4','PM5','PM6']}},
                            13:{'BaslerstrE_WB':{'2025-09-30':['PM1','PM2','PM3']},
                                'BaslerstrW_EB':{'2025-09-30':['PM1','PM2','PM3']}}}

acc_all = []
dec_all = []

for location in strings_approach.keys():
    for segment_bound in strings_approach[location].keys():
        for lane_id in lanes:
            for date in strings_approach[location][segment_bound].keys():
                for time_slot in strings_approach[location][segment_bound][date]:
                    with open("C:\\Users\\yingni\\Documents\\BikeZ_data_output\\location" + repr(location) + "\\" + v_type + "\\" + segment_bound + "\\lane_" + repr(lane_id) + "\\" + "dec_" + date + "_" + time_slot + ".pkl", "rb") as f:
                        dec = pickle.load(f)
                    dec_all.extend(dec)
                    with open("C:\\Users\\yingni\\Documents\\BikeZ_data_output\\location" + repr(location) + "\\" + v_type + "\\" + segment_bound + "\\lane_" + repr(lane_id) + "\\" + "acc_" + date + "_" + time_slot + ".pkl", "rb") as f:
                        acc = pickle.load(f)
                    acc_all.extend(acc)

total_dec_num = len(dec_all)
print('number of deceleration values',total_dec_num)
plot_deceleration_histogram(dec_all, -3, 0.1, output_directory)
mean_dec = mean(dec_all)
min_dec = min(dec_all)
print('mean deceleration',mean_dec)
print('minimum deceleration',min_dec)

total_acc_num = len(acc_all)
print('number of acceleration values',total_acc_num)
plot_acceleration_histogram(acc_all, 3, 0.1, output_directory)
mean_acc = mean(acc_all)
max_acc = max(acc_all)
print('mean acceleration',mean_acc)
print('maximum acceleration',max_acc)

strings_departure = {2:{'Lagerstr_WB':{'2025-06-16':['AM1','AM2','AM3','AM4','AM5','AM6','PM1','PM2','PM3','PM4','PM5','PM6'],'2025-06-17':['AM1','AM2','AM3','AM4','AM5','AM6','PM1','PM2','PM3','PM4','PM5','PM6']}},
                   9:{'Baslerstr_WB':{'2025-09-29':['PM1','PM2','PM3','PM4','PM5','PM6']}},
                   12:{'BaslerstrW_WB':{'2025-09-30':['PM1','PM2','PM3']}},
                   13:{'BaslerstrE_EB':{'2025-09-30':['PM1','PM2','PM3']}}}

max_speed_all = []
lat_acc_all = []
max_lat_speed_all = []

for location in strings_departure.keys():
    for segment_bound in strings_departure[location].keys():
        for lane_id in lanes:
            for date in strings_departure[location][segment_bound].keys():
                for time_slot in strings_departure[location][segment_bound][date]:
                    with open("C:\\Users\\yingni\\Documents\\BikeZ_data_output\\location" + repr(location) + "\\" + v_type + "\\" + segment_bound + "\\lane_" + repr(lane_id) + "\\" + "max_speed_" + date + "_" + time_slot + ".pkl", "rb") as f:
                        max_speed = pickle.load(f)
                    max_speed_all.extend(max_speed)
                    with open("C:\\Users\\yingni\\Documents\\BikeZ_data_output\\location" + repr(location) + "\\" + v_type + "\\" + segment_bound + "\\lane_" + repr(lane_id) + "\\" + "lat_acc_" + date + "_" + time_slot + ".pkl", "rb") as f:
                        lat_acc = pickle.load(f)
                    lat_acc_all.extend(lat_acc)
                    with open("C:\\Users\\yingni\\Documents\\BikeZ_data_output\\location" + repr(location) + "\\" + v_type + "\\" + segment_bound + "\\lane_" + repr(lane_id) + "\\" + "max_lat_speed_" + date + "_" + time_slot + ".pkl", "rb") as f:
                        max_lat_speed = pickle.load(f)
                    max_lat_speed_all.extend(max_lat_speed)

total_max_speed_num = len(max_speed_all)
print('number of maximum speeds',total_max_speed_num)
mean_max_speed = mean(max_speed_all)
print('mean maximum speed:',mean_max_speed)
_, sigma = plot_max_speed_pdf(max_speed_all, 12.5, 0.25, output_directory)
print('sigma', sigma)

total_lat_acc_num = len(lat_acc_all)
print('number of lateral acceleration values',total_lat_acc_num)
plot_lat_acc_histogram(lat_acc_all, 2, 0.1, output_directory)
mean_lat_acc = mean(lat_acc_all)
max_lat_acc = max(lat_acc_all)
print('average lateral acceleration',mean_lat_acc,'m/s^2')
print('maximum lateral acceleration',max_lat_acc,'m/s^2')

total_max_lat_speed_num = len(max_lat_speed_all)
print('number of maximum lateral speed values',total_max_lat_speed_num)
plot_lat_speed_histogram(max_lat_speed_all, 2, 0.1, output_directory)
mean_max_lat_speed = mean(max_lat_speed_all)
max_max_lat_speed = max(max_lat_speed_all)
print('average maximum lateral speed',mean_max_lat_speed,'m/s')
print('maximum maximum lateral speed',max_max_lat_speed,'m/s')
