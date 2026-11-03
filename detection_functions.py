
import numpy as np
from matplotlib import pyplot as plt

def find_pass_time(agents_dict,id,stop_line):
    pass_time = None
    for i in range(len(agents_dict[id]['time'])-1):
        t = agents_dict[id]['time'][i]
        if agents_dict[id]['smooth_pos_lon'][i] <= stop_line and agents_dict[id]['smooth_pos_lon'][i+1] > stop_line:
            pass_time = t
            break
    return pass_time

def find_pass_interval(agents_dict,stop_line, standstill, plot=True):
    pass_time_dict = {}
    for id in agents_dict.keys():
        if standstill[id] is None:
            continue
        t = find_pass_time(agents_dict,id,stop_line)
        if t is not None:
            pass_time_dict[id] = t
    pass_time_dict_sort = dict(sorted(pass_time_dict.items(), key=lambda item: item[1], reverse=False))
    pass_time_list = list(pass_time_dict_sort.values())
    pass_interval = [pass_time_list[i+1] - pass_time_list[i] for i in range(len(pass_time_list)-1)]
    
    if plot:
        bin_width = 1
        bins = np.arange(min(pass_interval), max(pass_interval) + bin_width, bin_width)
        counts, _, _ = plt.hist(pass_interval, bins=bins, color='red', edgecolor='black')
        plt.yticks(np.arange(0, counts.max() + 1, 5))
        plt.xlabel("pass headway (s)",fontsize='xx-large')
        plt.ylabel("Count",fontsize='xx-large')
        plt.xlim(0,60)
        plt.show()

    return pass_time_dict_sort, pass_interval

def find_cycles(pass_time_dict_sort,pass_interval,thres):
    pass_time = list(pass_time_dict_sort.values())
    cycles = [0]
    for i in range(len(pass_interval)):
        if pass_interval[i] > thres:
            cycles.append(pass_time[i])
    cycles.append(pass_time[-1] + pass_interval[-1])
    return cycles

def manual_clean_cycles(cycles,remove_cycles):
    for i in remove_cycles:
        cycles.remove(i)
    return cycles

def find_reverse_parking(agents_dict):
    reverse_parking_agents = []
    for id in agents_dict.keys():
        if agents_dict[id]['pos_lon'][0] > agents_dict[id]['pos_lon'][-1] or agents_dict[id]['pos_lon'][-1] - agents_dict[id]['pos_lon'][0] < 1.0:
            #print("agent {} is moving in reverse direction or parking.".format(id))
            reverse_parking_agents.append(id)
    return reverse_parking_agents

def monoton_increase(arr):
    for i in range(len(arr)-1):
        if arr[i] > arr[i+1]:
            return False
    return True

def monoton_decrease(arr):
    for i in range(len(arr)-1):
        if arr[i] < arr[i+1]:
            return False
    return True

def large_decrease(arr):
    thres = 5
    for i in range(1,len(arr)):
        if arr[0] - arr[i] > thres:
            return True
    return False

def detect_standstill(agents_dict,reverse_parking_agents,stop_line,max_queue_length,time_thres,fluc_thres,dist_thres):
    standstill = {}
    for id in agents_dict.keys():
        standstill[id] = []

        if (id in reverse_parking_agents) == True:
            continue

        times = agents_dict[id]['time']
        pos_lons = agents_dict[id]['smooth_pos_lon']

        standstill_periods = []
        standstill_start = None

        for i in range(len(times)):
            max_point = max(pos_lons[:i+1])
            window = list(range(max(i-5,0),min(i+5,len(pos_lons))))
            fluc = max([pos_lons[j] for j in window]) - max_point if standstill_start is not None else 0
            if fluc <= fluc_thres and pos_lons[i] <= stop_line and pos_lons[i] > (stop_line - max_queue_length):
                if standstill_start is None:
                    standstill_start = i
                if i == len(times)-1:
                    if times[i] - times[standstill_start] >= time_thres and monoton_increase(pos_lons[standstill_start:(i+1)]) == False and monoton_decrease(pos_lons[standstill_start:(i+1)]) == False and large_decrease(pos_lons[standstill_start:(i+1)]) == False:
                        standstill_periods.append((times[standstill_start], times[i]))
            else:
                if standstill_start is not None:
                    if times[i-1] - times[standstill_start] >= time_thres and monoton_increase(pos_lons[standstill_start:i]) == False and monoton_decrease(pos_lons[standstill_start:i]) == False and large_decrease(pos_lons[standstill_start:i]) == False:
                        standstill_periods.append((times[standstill_start], times[i-1]))
                    standstill_start = None

        if len(standstill_periods) > 0:
            standstill[id].append(standstill_periods[0])
            if len(standstill_periods) > 1:
                for i in range(1,len(standstill_periods)):
                    if standstill_periods[i][0] - standstill[id][-1][1] <= dist_thres:
                        standstill[id][-1] = (standstill[id][-1][0],standstill_periods[i][1])
                    else:
                        standstill[id].append(standstill_periods[i])
        """if len(standstill_periods) == 1:
            standstill[id] = standstill_periods[0]
        elif len(standstill_periods) > 1:
            # how to include standstills at different times
            for i in range(len(standstill_periods)-1):
                if standstill_periods[i+1][0] - standstill_periods[i][1] <= dist_thres:
                    ps = standstill_periods[i][0]
                    pe = standstill_periods[i+1][1]
                else:
                    ps = standstill_periods[i+1][0]
                    pe = standstill_periods[i+1][1]
            standstill[id] = (ps, pe)"""

    return standstill

