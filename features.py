
import numpy as np
from statistics import mean
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from scipy.stats import lognorm, norm

def lateral_overlap(ego,leader,v_type):
    if v_type == 'bikes':
        width = 0.8
    elif v_type == 'vehicles':
        width = 1.5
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

def in_standstill(time,standstill_periods):
    in_standstill_bool = False
    for (ps,pe) in standstill_periods:
        if time > ps and time < pe:
            in_standstill_bool = True
            return in_standstill_bool
    return in_standstill_bool

def compute_headways(agents_dict,v_type,look_ahead,standstill,reverse_agents):
    headway = {}
    for id in agents_dict.keys():
        if id in reverse_agents:
            continue
        for i in range(len(agents_dict[id]['time'])):
            ego_time = agents_dict[id]['time'][i]
            if agents_dict[id]['smooth_speed_lon'][i] <= 0:
                continue
            if len(standstill[id]) > 0:
                if in_standstill(ego_time,standstill[id]) == True:
                    continue
            leader = None
            min_spacing = float('inf')
            for other_id in agents_dict.keys():
                if other_id == id:
                    continue
                if other_id in reverse_agents:
                    continue
                if ego_time in agents_dict[other_id]['time']:
                    time_index = agents_dict[other_id]['time'].index(ego_time)
                    other_lon_pos = agents_dict[other_id]['smooth_pos_lon'][time_index]
                    spacing = other_lon_pos - agents_dict[id]['smooth_pos_lon'][i]
                    if spacing > 0 and spacing <= look_ahead:
                        if lateral_overlap(agents_dict[id]['smooth_pos_lat'][i],agents_dict[other_id]['smooth_pos_lat'][time_index],v_type):
                            if leader is None or spacing < min_spacing:
                                min_spacing = spacing
                                leader = other_id
            if leader is None:
                continue
            else:
                if len(standstill[leader]) > 0:
                    if in_standstill(ego_time,standstill[leader]) == True:
                        continue
                hw = min_spacing / agents_dict[id]['smooth_speed_lon'][i]
                headway[id,ego_time] = (leader, hw)
    return headway

def plot_headway_log_survival(values, max_value, bin_size, hw_thres, output_directory):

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
    plt.xlabel("Headway (s)")
    plt.ylabel(r"$\log_{10}(1-\mathrm{CDF})$")
    plt.grid(True, alpha=0.3)
    plt.tight_layout()
    #plt.savefig(output_directory + "headway_log_survival.png")
    plt.show()

def plot_headway_pdf(values, max_value, bin_size, output_directory):

    values = np.asarray(values)

    # Keep values within the specified range
    values = values[(values > 0) & (values <= max_value)]

    # Define bins
    bins = np.arange(0, max_value + bin_size, bin_size)

    # Compute density histogram
    pdf, edges = np.histogram(values, bins=bins, density=True)

    # Bin centers
    x = (edges[:-1] + edges[1:]) / 2

    # fit log normal distribution
    shape, loc, scale = lognorm.fit(values) # , floc=0
    mu = np.log(scale)
    sigma = shape
    x_smooth = np.linspace(0.01, max_value, 500)
    fitted_pdf = lognorm.pdf(x_smooth, shape, loc=loc, scale=scale)

    # Plot
    plt.figure(figsize=(8, 5))
    plt.plot(x, pdf, marker='o', lw=1.5, label="Empirical")
    plt.plot(x_smooth, fitted_pdf, "r--", lw=2, label="Log-normal")
    plt.legend(loc="upper right",fontsize=20)
    plt.xlabel("Headway (s)",fontsize=20)
    plt.ylabel("Probability density",fontsize=20)
    plt.grid(alpha=0.3)
    plt.tight_layout()
    plt.savefig(output_directory + "headway_pdf.png")
    plt.show()

    return mu, sigma

def plot_max_speed_pdf(values, max_value, bin_size, output_directory):
    values = np.asarray(values)

    # Define bins
    bins = np.arange(0, max_value + bin_size, bin_size)

    # Compute histogram
    pdf, edges = np.histogram(values, bins=bins, density=True)

    # Bin centers
    x = (edges[:-1] + edges[1:]) / 2

    # fit log normal distribution
    mu, sigma = norm.fit(values)
    x_smooth = np.linspace(0.01, max_value, 500)
    fitted_pdf = norm.pdf(x_smooth, loc=mu, scale=sigma)

    # Plot
    plt.figure(figsize=(8, 5))
    plt.plot(x, pdf, marker='o', lw=1.5, label="Empirical")
    plt.plot(x_smooth, fitted_pdf, "r--", lw=2, label="Normal")
    plt.legend(loc="upper right",fontsize=20)
    plt.xlabel("Maximum speed (m/s)",fontsize=20)
    plt.ylabel("Probability density",fontsize=20)
    plt.grid(alpha=0.3)
    plt.tight_layout()
    plt.savefig(output_directory + "max_speed_histogram.png")
    plt.show()

    return mu, sigma

def smooth(a_list, window_size):
    smooth_list = []
    for i in range(len(a_list)):
        if i < window_size / 2:
            smooth_list.append(a_list[i])
        elif i > len(a_list) - window_size / 2 - 1:
            smooth_list.append(a_list[i])
        else:
            smooth_list.append(mean([a_list[j] for j in range(int(i-window_size/2),int(i+window_size/2+1))]))
    return smooth_list

def smooth_pos_speed(agents_dict, window_size=10):
    for id in agents_dict.keys():
        agents_dict[id]['smooth_pos_lon'] = agents_dict[id]['pos_lon']
        agents_dict[id]['smooth_pos_lat'] = agents_dict[id]['pos_lat']
        agents_dict[id]['smooth_speed_lon'] = agents_dict[id]['speed_lon']
        agents_dict[id]['smooth_speed_lat'] = agents_dict[id]['speed_lat']
        if len(agents_dict[id]['time']) >= window_size:
            agents_dict[id]['smooth_pos_lon'] = smooth(agents_dict[id]['pos_lon'],window_size)
            agents_dict[id]['smooth_pos_lat'] = smooth(agents_dict[id]['pos_lat'],window_size)
            agents_dict[id]['smooth_speed_lon'] = smooth(agents_dict[id]['speed_lon'],window_size)
            agents_dict[id]['smooth_speed_lat'] = smooth(agents_dict[id]['speed_lat'],window_size)
    return agents_dict

def compute_max_speed(agents_dict,headway,hw_thres,standstill,reverse_agents):
    max_speed = {}
    for id in agents_dict.keys():
        if id in reverse_agents:
            continue
        speeds = []
        for i in range(len(agents_dict[id]['time'])):
            time = agents_dict[id]['time'][i]
            if agents_dict[id]['smooth_speed_lon'][i] <= 0:
                continue
            if len(standstill[id]) > 0:
                if in_standstill(time,standstill[id]) == True:
                    continue
            if (id,time) in headway.keys():
                if headway[id,time][1] <= hw_thres:
                    continue
            speeds.append(agents_dict[id]['smooth_speed_lon'][i])
        if len(speeds) > 0:
            max_speed[id] = max(speeds)
    return max_speed

def overlaps(a, b):
    return max(a[0], b[0]) < min(a[1], b[1])

def find_queues(agents_dict,cycles,standstill,dist_thres):
    queues = {}
    queueing_veh = []
    for i in range(len(cycles)-1):
        cycle_start_end = (cycles[i], cycles[i+1])
        queue_pos = {}
        for id in agents_dict.keys():
            if (id in queueing_veh) == True:
                continue
            if len(standstill[id]) == 0:
                continue
            for (ps,pe) in standstill[id]:
                if overlaps((ps,pe), cycle_start_end) == True:
                    if (ps in agents_dict[id]['time']) == False or (pe in agents_dict[id]['time']) == False:
                        continue
                    start_index = agents_dict[id]['time'].index(ps)
                    end_index = agents_dict[id]['time'].index(pe) + 1
                    queue_pos[id] = mean([agents_dict[id]['smooth_pos_lon'][j] for j in range(start_index,end_index)])
        if len(queue_pos) > 0:
            queue_pos_sort = dict(sorted(queue_pos.items(), key=lambda item: item[1], reverse=True))
            it = iter(queue_pos_sort.items())
            first_id, first_pos = next(it)
            queues[cycles[i]] = {first_id:first_pos}
            current_pos = first_pos
        else:
            continue
        for id, pos in it:
            if pos >= current_pos - dist_thres:
                queues[cycles[i]][id] = pos
                queueing_veh.append(id)
                current_pos = pos
                # remove first remaining standstill from the vehicle
        # continue to find vehicles from the last queueing one by checking if standstill overlaps and within dist_thres
        #for id in agents_dict.keys():
            #if (id in queueing_veh) == True:
                #continue
            #if standstill[id] is None:
                #continue
            #...
            # remove first remaining standstill from the vehicle
        #...
    delete_queues = []
    for i in range(len(queues)-1):
        this_key = list(queues.keys())[i]
        next_key = list(queues.keys())[i+1]
        if all(item in queues[next_key].keys() for item in queues[this_key].keys()) == True:
            delete_queues.append(this_key)
    for i in delete_queues:
        del queues[i]
    return queues

def compute_jam_spacing(queues):
    spacings = []
    if len(queues) == 0:
        # print('no queue')
        return spacings
    for q in queues.keys():
        it = iter(queues[q].items())
        _, current_pos = next(it)
        for _, pos in it:
            spacings.append(current_pos - pos)
            current_pos = pos
    return spacings

def compute_sat_hw(queues,pass_time_dict):
    sat_hws = []
    if len(queues) == 0:
        # print('no queue')
        return sat_hws
    for q in queues.keys():
        pass_time_queue = {}
        for id in queues[q].keys():
            if (id in pass_time_dict) == True:
                pass_time_queue[id] = pass_time_dict[id]
        if len(pass_time_queue) < 2:
            continue
        pass_time_ordered = dict(sorted(pass_time_queue.items(), key=lambda item: item[1], reverse=False))
        it = iter(pass_time_ordered.items())
        _, previous_pass_time = next(it)
        for _, pass_time in it:
            hw = pass_time - previous_pass_time
            sat_hws.append(hw)
            previous_pass_time = pass_time
    return sat_hws

def find_accel_start(times,standstill_end):
    index = None
    for i in range(len(times)):
        if times[i] > standstill_end:
            index = i
            break
    return index

def find_accel_end(speed,start,thres,window_size=10):
    end_index = None
    if start is None:
        return end_index
    if start + window_size < len(speed):
        for i in range(start,len(speed)-window_size):
            if i + window_size >= len(speed) - 1:
                break
            next_d_speed = speed[i+1] - speed[i]
            window_d_speed = speed[i+window_size] - speed[i]
            if next_d_speed < 0 and window_d_speed < thres:
                end_index = i
                break
    return end_index

def get_accel_profiles(agents_dict,standstill,d_speed_thres,window_size=10):
    accel = {}
    for id in agents_dict.keys():
        if len(standstill[id]) > 0:
            accel_start = find_accel_start(agents_dict[id]['time'],standstill[id][-1][1])
            accel_end = find_accel_end(agents_dict[id]['smooth_speed_lon'],accel_start,d_speed_thres,window_size)
            if accel_start is not None and accel_end is not None:
                accel[id] = {agents_dict[id]['time'][i]: agents_dict[id]['acc_lon'][i] for i in range(accel_start,accel_end+1)}
            else:
                accel[id] = None
    return accel

def find_decel_end(times,standstill_start):
    index = None
    for i in range(len(times)):
        if times[i] > standstill_start:
            index = i
            break
    return index

def find_decel_start(speed,end,thres,window_size=10):
    start_index = None
    if end is None:
        return start_index
    if end+1-window_size > 0:
        max_speed = max(speed[0:end+1-window_size])
        start_index = list(speed).index(max_speed)
    #for i in range(end+1-window_size):
        #if speed[i] <= 0:
            #continue
        #if i + window_size >= end:
            #break
        #next_d_speed = speed[i+1] - speed[i]
        #window_d_speed = speed[i+window_size] - speed[i]
        #if next_d_speed < 0 and window_d_speed < -1 * thres:
            #start_index = i
            #break
    return start_index

def get_decel_profiles(agents_dict,standstill,d_speed_thres,window_size=10):
    decel = {}
    for id in agents_dict.keys():
        if len(standstill[id]) > 0:
            decel_end = find_decel_end(agents_dict[id]['time'],standstill[id][0][0])
            decel_start = find_decel_start(agents_dict[id]['smooth_speed_lon'],decel_end,d_speed_thres,window_size)
            if decel_start is not None and decel_end is not None:
                decel[id] = {agents_dict[id]['time'][i]: agents_dict[id]['acc_lon'][i] for i in range(decel_start,decel_end+1)}
            else:
                decel[id] = None
    return decel

def plot_acceleration_histogram(values, max_value, bin_size, output_directory):
    values = np.asarray(values)

    # Define bins
    bins = np.arange(0, max_value + bin_size, bin_size)

    # Compute histogram
    counts, edges = np.histogram(values, bins=bins)

    # Bin centers
    x = (edges[:-1] + edges[1:]) / 2

    # Plot
    plt.figure(figsize=(8, 5))
    plt.bar(x, counts, width=bin_size, facecolor='green', edgecolor='black', alpha=0.7)
    plt.xlabel(r"Acceleration ($\text{m/s}^2$)",fontsize=20)
    plt.ylabel("Count",fontsize=20)
    plt.grid(alpha=0.3)
    plt.tight_layout()
    plt.savefig(output_directory + "acceleration_histogram.png")
    plt.show()

def plot_deceleration_histogram(values, min_value, bin_size, output_directory):
    values = np.asarray(values)

    # Define bins
    bins = np.arange(min_value - bin_size, 0, bin_size)

    # Compute histogram
    counts, edges = np.histogram(values, bins=bins)

    # Bin centers
    x = (edges[:-1] + edges[1:]) / 2

    # Plot
    plt.figure(figsize=(8, 5))
    plt.bar(x, counts, width=bin_size, facecolor='red', edgecolor='black', alpha=0.7)
    plt.xlabel(r"Deceleration ($\text{m/s}^2$)",fontsize=20)
    plt.ylabel("Count",fontsize=20)
    plt.grid(alpha=0.3)
    plt.tight_layout()
    plt.savefig(output_directory + "deceleration_histogram.png")
    plt.show()

def plot_jam_spacing_histogram(values, max_value, bin_size, output_directory):
    values = np.asarray(values)

    # Define bins
    bins = np.arange(0, max_value + bin_size, bin_size)

    # Compute histogram
    counts, edges = np.histogram(values, bins=bins)

    # Bin centers
    x = (edges[:-1] + edges[1:]) / 2

    # Plot
    plt.figure(figsize=(6, 4))
    plt.bar(x, counts, width=bin_size, facecolor='blue', edgecolor='black', alpha=0.7)
    plt.xlabel("Jam_spacing (m)")
    plt.ylabel("Count")
    plt.grid(alpha=0.3)
    plt.tight_layout()
    plt.savefig(output_directory + "jam_spacing_histogram.pdf")
    plt.show()

def plot_sat_hw_histogram(values, max_value, bin_size, output_directory):
    values = np.asarray(values)

    # Define bins
    bins = np.arange(0, max_value + bin_size, bin_size)

    # Compute histogram
    counts, edges = np.histogram(values, bins=bins)

    # Bin centers
    x = (edges[:-1] + edges[1:]) / 2

    # Plot
    plt.figure(figsize=(6, 4))
    plt.bar(x, counts, width=bin_size, facecolor='blue', edgecolor='black', alpha=0.7)
    plt.xlabel("Saturation headway (s)")
    plt.ylabel("Count")
    plt.grid(alpha=0.3)
    plt.tight_layout()
    plt.savefig(output_directory + "sat_hw_histogram.pdf")
    plt.show()

def plot_lat_acc_histogram(values, max_value, bin_size, output_directory):
    values = np.asarray(values)

    # Define bins
    bins = np.arange(0, max_value + bin_size, bin_size)

    # Compute histogram
    counts, edges = np.histogram(values, bins=bins)

    # Bin centers
    x = (edges[:-1] + edges[1:]) / 2

    # Plot
    plt.figure(figsize=(8, 5))
    plt.bar(x, counts, width=bin_size, facecolor='blue', edgecolor='black', alpha=0.7)
    plt.xlabel(r"Lateral acceleration ($\text{m/s}^2$)",fontsize=20)
    plt.ylabel("Count",fontsize=20)
    plt.grid(alpha=0.3)
    plt.tight_layout()
    plt.savefig(output_directory + "lat_acceleration_histogram.png")
    plt.show()

def plot_lat_speed_histogram(values, max_value, bin_size, output_directory):
    values = np.asarray(values)

    # Define bins
    bins = np.arange(0, max_value + bin_size, bin_size)

    # Compute histogram
    counts, edges = np.histogram(values, bins=bins)

    # Bin centers
    x = (edges[:-1] + edges[1:]) / 2

    # Plot
    plt.figure(figsize=(8, 5))
    plt.bar(x, counts, width=bin_size, facecolor='blue', edgecolor='black', alpha=0.7)
    plt.xlabel("Maximum lateral speed (m/s)",fontsize=20)
    plt.ylabel("Count",fontsize=20)
    plt.grid(alpha=0.3)
    plt.tight_layout()
    plt.savefig(output_directory + "lat_speed_histogram.png")
    plt.show()

# Functions needed for response time computation
from scipy.stats import spearmanr, kendalltau
from scipy.signal import detrend
from scipy.ndimage import shift

def smooth_accel(agents_dict, window_size=10):
    for id in agents_dict.keys():
        agents_dict[id]['smooth_acc_lon'] = agents_dict[id]['acc_lon']
        # agents_dict[id]['smooth_acc_lat'] = agents_dict[id]['acc_lat']
        if len(agents_dict[id]['time']) >= window_size:
            agents_dict[id]['smooth_acc_lon'] = smooth(agents_dict[id]['acc_lon'],window_size)
            # agents_dict[id]['smooth_acc_lat'] = smooth(agents_dict[id]['acc_lat'],window_size)
    return agents_dict

def lagged_score(a, dv, k, coeff_type="Spearman", min_overlap=30):
    """
    Correlation of a(t) with dv(t - k), using ONLY the samples where both exist.
    k >= 0: dv delayed by k samples -> a[k:] vs dv[:n-k]
    k <  0: dv advanced (diagnosis only) -> a[:n+k] vs dv[-k:]
    Returns nan if the overlap is shorter than min_overlap or a signal is constant.
    Means are removed inside the overlap window (true correlation coefficient),
    so scores are comparable across lags.
    """
    n = len(a)
    if min_overlap == 0:
        x = a
        y = shift(dv, int(k), order=0) # mode='nearest'
    else:
        if k >= 0:
            x, y = a[k:], dv[:n - k]
        else:
            x, y = a[:n + k], dv[-k:]
        if len(x) < min_overlap:
            return np.nan
    if np.std(x) == 0 or np.std(y) == 0:
        return np.nan
    if coeff_type == "Pearson":
        s = np.corrcoef(x, y)[0, 1]
    elif coeff_type == "Spearman":
        s = spearmanr(x, y).statistic
    elif coeff_type == "Kendall":
        s = kendalltau(x, y).statistic
    else:
        raise NotImplementedError(coeff_type)
    return float(s) if np.isfinite(s) else np.nan


def lag_scores(dv, a, max_lag, coeff_type="Spearman", min_overlap=30):
    """Scores for lags -max_lag..+max_lag (samples), overlap-only. nan where undefined."""
    dv = np.asarray(dv, dtype=float)
    a = np.asarray(a, dtype=float)

    # dv = detrend(dv, type="linear")
    # a  = detrend(a,  type="linear")

    lags = np.arange(-max_lag, max_lag + 1)
    scores = np.array([lagged_score(a, dv, int(k), coeff_type, min_overlap) for k in lags])
    return lags, scores


def plot_response_time_pdf(values, max_value, bin_size, output_directory, filename="response_time_pdf.png"):

    values = np.asarray(values, dtype=float)
    values = values[np.isfinite(values)]

    # Keep values within the specified range (strictly positive for log-normal fit)
    values = values[(values > 0) & (values <= max_value)]

    # Define bins
    bins = np.arange(0, max_value + bin_size, bin_size)

    # Compute density histogram
    pdf, edges = np.histogram(values, bins=bins, density=True)

    # Bin centers
    x = (edges[:-1] + edges[1:]) / 2

    # Fit log-normal distribution
    shape, loc, scale = lognorm.fit(values)  # , floc=0
    mu = np.log(scale)
    sigma = shape
    print('mean of lognormal fit: ', loc + np.exp(mu + sigma**2/2), 'std of lognormal fit: ', np.sqrt((np.exp(sigma**2) - 1) * np.exp(2 * mu + sigma**2)))
    x_smooth = np.linspace(0.01, max_value, 500)
    fitted_pdf = lognorm.pdf(x_smooth, shape, loc=loc, scale=scale)

    # Plot
    plt.figure(figsize=(8, 5))
    plt.plot(x, pdf, marker='o', lw=1.5, label="Empirical")
    plt.plot(x_smooth, fitted_pdf, "r--", lw=2, label="Log-normal")
    plt.legend(loc="upper right", fontsize=20)
    plt.xlabel("Response time (s)", fontsize=20)
    plt.ylabel("Probability density", fontsize=20)
    plt.grid(alpha=0.3)
    plt.tight_layout()
    plt.savefig(output_directory + filename)
    plt.show()

    return mu, sigma

def _twin_plot(ax, t_dv, dv, t_a, a, xlim, ylim_dv, ylim_a):
    ax.plot(t_dv, dv, color="black")
    ax.set_xlabel("Time (s)")
    ax.set_ylabel("Speed diff.\n(m/s)")
    ax.set_xlim(xlim)
    ax.set_ylim(ylim_dv)
    ax2 = ax.twinx()
    ax2.plot(t_a, a, color="#D95F02")
    ax2.set_ylabel("Acc. follower\n(m/s$^2$)", color="#D95F02")
    ax2.tick_params(axis="y", colors="#D95F02")
    ax2.set_ylim(ylim_a)
    return ax2

def plot_episode_response_time(episodes, follower_id, ep_idx=0, dt=0.1, max_delay=5.0,
                               coeff_type="Spearman", save_path=None):
    if follower_id not in episodes:
        raise KeyError(f"Follower {follower_id} not in episodes "
                       f"(available: {list(episodes.keys())[:10]}...)")
    eps = episodes[follower_id]
    if not (0 <= ep_idx < len(eps)):
        raise IndexError(f"Follower {follower_id} has {len(eps)} episode(s); got ep_idx={ep_idx}")
    ep = eps[ep_idx]

    t = np.asarray(ep["time"], dtype=float)
    t = t - t[0]
    dv = np.asarray(ep["rel_speed"], dtype=float)        # leader - follower
    a = np.asarray(ep["follower_acc"], dtype=float)

    max_lag = int(round(max_delay / dt))
    lags, scores = lag_scores(dv, a, max_lag, coeff_type)

    sc_pos = np.where(lags >= 0, scores, np.nan)
    k_star = lags[np.nanargmax(sc_pos)]
    tau = k_star * dt
    k_glob = lags[np.nanargmax(scores)]

    pad = lambda x: (np.nanmin(x) - 0.15 * np.ptp(x), np.nanmax(x) + 0.15 * np.ptp(x))
    xlim = (t[0], t[-1] + tau)
    ylim_dv, ylim_a = pad(dv), pad(a)

    # Scaled signals (same scaling as the estimator: max absolute value)
    from scipy.signal import detrend
    dv_s = detrend(dv, type="linear")
    a_s = detrend(a,  type="linear")

    fig = plt.figure(figsize=(10, 8))
    gs = fig.add_gridspec(3, 2)
    ax_meas = fig.add_subplot(gs[0, :])
    ax_cc = fig.add_subplot(gs[1, :])
    ax_scaled = fig.add_subplot(gs[2, 0])
    ax_shift = fig.add_subplot(gs[2, 1])

    # 1) measured signals
    _twin_plot(ax_meas, t, dv, t, a, xlim, ylim_dv, ylim_a)
    ax_meas.set_title("Signals measured")

    # 2) cross-correlation
    ax_cc.plot(lags, scores, color="black")
    ax_cc.axvline(k_star, color="r", ls="--", lw=1)
    ax_cc.set_title(f"Cross-correlation between signals (max. at {tau:.1f} s, {coeff_type})")
    ax_cc.set_xlabel(f"Lag between time series ({dt} s)")
    ax_cc.set_ylabel("Correlation")

    # 3a) left: shifted and scaled (both signals in [-1, 1], single axis)
    ax_scaled.plot(t + tau, dv_s, color="black", label="Speed diff.")
    ax_scaled.plot(t, a_s, color="#D95F02", label="Acc. follower")
    ax_scaled.set_xlim(xlim)
    ax_scaled.set_ylim(-1.15, 1.15)
    ax_scaled.set_title("Signals shifted and scaled")
    ax_scaled.set_xlabel("Time (s)")
    ax_scaled.set_ylabel("Scaled signal (-)")
    ax_scaled.legend(fontsize=7, loc="best")

    # 3b) right: shifted, original units
    _twin_plot(ax_shift, t + tau, dv, t, a, xlim, ylim_dv, ylim_a)
    ax_shift.set_title("Signals shifted")

    fig.suptitle(f"Follower {follower_id}, leader {ep['leader_id']}, episode {ep_idx} "
                 f"(stored tau = {ep.get('tau_s', np.nan):.1f} s, "
                 f"global peak at {k_glob*dt:.1f} s)", fontsize=9, y=0.995)
    fig.tight_layout()
    if save_path:
        fig.savefig(save_path, dpi=200)
    plt.show()
    return tau
