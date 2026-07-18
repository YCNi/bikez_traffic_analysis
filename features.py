
import numpy as np
import matplotlib.pyplot as plt
from detection_functions import find_reverse

def lateral_overlap(ego,leader):
    width = 0.8
    if ego >= leader:
        if ego - width/2 < leader + width/2:
            return True
        else:
            return False
    else:
        if ego + width/2 > leader - width/2:
            return True
        else:
            return False

def compute_headways(bikes_dict,dist_thres,standstill):
    headway = {}
    reverse_bikes = find_reverse(bikes_dict)
    for id in bikes_dict.keys():
        if id in reverse_bikes:
            continue
        for i in range(len(bikes_dict[id]['time'])):
            ego_time = bikes_dict[id]['time'][i]
            if bikes_dict[id]['speed_lon'][i] <= 0:
                continue
            if standstill[id] is not None:
                if ego_time > standstill[id][0] and ego_time < standstill[id][1]:
                    continue
            leader = None
            min_spacing = float('inf')
            for other_id in bikes_dict.keys():
                if other_id == id:
                    continue
                if other_id in reverse_bikes:
                    continue
                if ego_time in bikes_dict[other_id]['time']:
                    time_index = bikes_dict[other_id]['time'].index(ego_time)
                    other_lon_pos = bikes_dict[other_id]['pos_lon'][time_index]
                    spacing = other_lon_pos - bikes_dict[id]['pos_lon'][i]
                    if spacing > 0 and spacing <= dist_thres:
                        if lateral_overlap(bikes_dict[id]['pos_lat'][i],bikes_dict[other_id]['pos_lat'][time_index]):
                            if leader is None or spacing < min_spacing:
                                min_spacing = spacing
                                leader = other_id
            if leader is None:
                continue
            else:
                if standstill[leader] is not None:
                    if ego_time > standstill[leader][0] and ego_time < standstill[leader][1]:
                        continue
                hw = min_spacing / bikes_dict[id]['speed_lon'][i]
                headway[id,ego_time] = (leader, hw)
    return headway

def plot_log_survival(values, max_value, bin_size, hw_thres=5):

    values = np.asarray(values)

    # Keep only values within range
    values = values[(values >= 0) & (values <= max_value)]

    # Histogram
    bins = np.arange(0, max_value + bin_size, bin_size)
    counts, edges = np.histogram(values, bins=bins)

    # Probability mass in each bin
    pdf = counts / counts.sum()

    # Cumulative distribution
    cdf = np.cumsum(pdf)

    # Survival function
    survival = 1 - cdf

    # Avoid log10(0)
    survival[survival <= 0] = np.nan

    # Bin centers
    x = (edges[:-1] + edges[1:]) / 2

    plt.figure(figsize=(6,4))
    plt.plot(x, np.log10(survival), marker='o')
    plt.vlines(hw_thres, ymin=np.nanmin(np.log10(survival)), ymax=np.nanmax(np.log10(survival)), colors='r', linestyles='dashed', label=f'Headway Threshold = {hw_thres}s')
    plt.xlabel("Value")
    plt.ylabel(r"$\log_{10}(1-\mathrm{CDF})$")
    plt.grid(True, alpha=0.3)
    plt.tight_layout()
    plt.show()

def plot_pdf(values, max_value, bin_size):

    values = np.asarray(values)

    # Keep values within the specified range
    values = values[(values >= 0) & (values <= max_value)]

    # Define bins
    bins = np.arange(0, max_value + bin_size, bin_size)

    # Compute density histogram
    pdf, edges = np.histogram(values, bins=bins, density=True)

    # Bin centers
    x = (edges[:-1] + edges[1:]) / 2

    # Plot
    plt.figure(figsize=(6, 4))
    plt.plot(x, pdf, marker='o', lw=1.5)
    plt.xlabel("Value")
    plt.ylabel("Probability Density")
    plt.grid(alpha=0.3)
    plt.tight_layout()
    plt.show()

def plot_histogram(values, bin_size):
    values = np.asarray(values)
    max_value = np.max(values)

    # Define bins
    bins = np.arange(0, max_value + bin_size, bin_size)

    # Compute histogram
    counts, edges = np.histogram(values, bins=bins)

    # Bin centers
    x = (edges[:-1] + edges[1:]) / 2

    # Plot
    plt.figure(figsize=(6, 4))
    plt.bar(x, counts, width=bin_size, edgecolor='black', alpha=0.7)
    plt.xlabel("Value")
    plt.ylabel("Count")
    plt.grid(alpha=0.3)
    plt.tight_layout()
    plt.show()

def smooth_speed_lon(bikes_dict, window_size=10):
    for id in bikes_dict.keys():
        speed_lon = np.array(bikes_dict[id]['speed_lon'])
        smoothed_speed = np.convolve(speed_lon, np.ones(window_size)/window_size, mode='same')
        bikes_dict[id]['smooth_speed_lon'] = smoothed_speed.tolist()
    return bikes_dict

def compute_max_speed(bikes_dict,headway,hw_thres,standstill):
    max_speed = {}
    reverse_bikes = find_reverse(bikes_dict)
    for id in bikes_dict.keys():
        if id in reverse_bikes:
            continue
        speeds = []
        for i in range(len(bikes_dict[id]['time'])):
            time = bikes_dict[id]['time'][i]
            if bikes_dict[id]['smooth_speed_lon'][i] <= 0:
                continue
            if standstill[id] is not None:
                if bikes_dict[id]['time'][i] > standstill[id][0] and bikes_dict[id]['time'][i] < standstill[id][1]:
                    continue
            if (id,time) in headway.keys():
                if headway[id,time][1] <= hw_thres:
                    continue
            speeds.append(bikes_dict[id]['smooth_speed_lon'][i])
        if len(speeds) > 0:
            max_speed[id] = max(speeds)
    return max_speed
