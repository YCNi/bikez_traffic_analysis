
import numpy as np
from itertools import combinations

def find_crossings(agents_dict,reverse_parking_agents):
    crossing_events = []
    ids = list(agents_dict.keys())
    for id1, id2 in combinations(ids, 2):
        if (id1 in reverse_parking_agents) == True or (id2 in reverse_parking_agents) == True:
            continue
        t1 = np.asarray(agents_dict[id1]['time'])
        x1 = np.asarray(agents_dict[id1]['smooth_pos_lon'])
        t2 = np.asarray(agents_dict[id2]['time'])
        x2 = np.asarray(agents_dict[id2]['smooth_pos_lon'])
        # Common observation interval
        start = max(t1[0], t2[0])
        end = min(t1[-1], t2[-1])
        if start >= end:
            continue
        # Common timeline
        dt = 0.1
        t = np.arange(start, end, dt)
        # Interpolate both trajectories
        p1 = np.interp(t, t1, x1)
        p2 = np.interp(t, t2, x2)
        diff = p1 - p2
        sign = np.sign(diff)
        crossings = np.where(sign[:-1] * sign[1:] < 0)[0]
        for k in crossings:
            if diff[k] < 0:
                overtaker = id1
                overtaken = id2
            else:
                overtaker = id2
                overtaken = id1
            crossing_events.append({
                "time": t[k],
                "overtaker": overtaker,
                "overtaken": overtaken
            })
    return sorted(crossing_events, key=lambda e: e["time"])

def filter_overtakes(crossings):
    '''filter out side-by-side or constant switching'''
    pair_counts = {}
    # Count each unordered pair
    for crossing in crossings:
        key = frozenset((crossing['overtaker'], crossing['overtaken']))
        pair_counts[key] = pair_counts.get(key, 0) + 1
    # Keep only pairs that occur once
    overtakes = [
        crossing
        for crossing in crossings
        if pair_counts[frozenset((crossing['overtaker'], crossing['overtaken']))] == 1
    ]
    return overtakes

def remove_standstill(overtakes, standstill):
    filtered_overtakes = []
    for overtake in overtakes:
        t = overtake['time']
        id1 = overtake['overtaker']
        id2 = overtake['overtaken']
        if len(standstill[id1]) > 0:
            for (ps,pe) in standstill[id1]:
                if ps <= t:
                    continue
        if len(standstill[id2]) > 0:
            for (ps,pe) in standstill[id2]:
                if ps <= t:
                    continue
        filtered_overtakes.append(overtake)
    return filtered_overtakes

def remove_negative_speed(agents_dict,overtakes):
    filtered_overtakes = []
    for overtake in overtakes:
        ot = overtake['time']
        taker = overtake['overtaker']
        taken = overtake['overtaken']
        ot_taken_index = min(range(len(agents_dict[taken]['time'])), key=lambda i: abs(agents_dict[taken]['time'][i]-ot))
        ot_taker_index = min(range(len(agents_dict[taker]['time'])), key=lambda i: abs(agents_dict[taker]['time'][i]-ot))
        if agents_dict[taker]['speed_lon'][ot_taker_index] < 0 or agents_dict[taken]['speed_lon'][ot_taken_index] < 0:
            continue
        else:
            filtered_overtakes.append(overtake)
    return filtered_overtakes

def find_start_overtakes(agents_dict,overtake,dist_thres,window_size,rolling_window_size):
    ot = overtake['time']
    taker = overtake['overtaker']
    taken = overtake['overtaken']
    ot_taken_index = min(range(len(agents_dict[taken]['time'])), key=lambda i: abs(agents_dict[taken]['time'][i]-ot))
    ot_taker_index = min(range(len(agents_dict[taker]['time'])), key=lambda i: abs(agents_dict[taker]['time'][i]-ot))
    if agents_dict[taker]['smooth_pos_lat'][ot_taker_index] > agents_dict[taken]['smooth_pos_lat'][ot_taken_index]:
        dir = 'l'
    else:
        dir = 'r'
    retraction_thres = dist_thres
    overtake_start = None
    if len(agents_dict[taker]['index']) > window_size:
        taker_lat_pos = agents_dict[taker]['smooth_pos_lat']
        for i in range(len(taker_lat_pos)-window_size):
            if i + window_size >= ot_taker_index:
                #print('too short to identify')
                break
            next_displace = taker_lat_pos[i+1] - taker_lat_pos[i]
            window_displace = taker_lat_pos[i+window_size] - taker_lat_pos[i]
            rolling_displace = [(taker_lat_pos[i+j+rolling_window_size] - taker_lat_pos[i+j]) for j in range(window_size-rolling_window_size+1)]
            #print(i,dir,agent[taker]['pos_lat_n'][i],agent[taker]['pos_lat_n'][i+window],window_displace)
            if dir == 'l':
                if window_displace > dist_thres and next_displace > 0 and all(d > 0 for d in rolling_displace):
                    max_progress = 0
                    max_retraction = 0
                    for k in range(i, ot_taker_index):
                        progress = taker_lat_pos[k] - taker_lat_pos[i]
                        max_progress = max(max_progress, progress)
                        retraction = max_progress - progress
                        max_retraction = max(max_retraction, retraction)
                    if max_retraction < retraction_thres:
                        overtake_start = i
                        break
            elif dir == 'r':
                if window_displace < (-1) * dist_thres and next_displace < 0 and all(d < 0 for d in rolling_displace):
                    max_progress = 0
                    max_retraction = 0
                    for k in range(i, ot_taker_index):
                        progress = (-1) * (taker_lat_pos[k] - taker_lat_pos[i])
                        max_progress = max(max_progress, progress)
                        retraction = max_progress - progress
                        max_retraction = max(max_retraction, retraction)
                    if max_retraction < retraction_thres:
                        overtake_start = i
                        break
    return (dir,overtake_start,ot_taker_index)

def combine_overtakes(overtakes):
    combined_overtakes = {}
    for id, overtake in overtakes.items():

        if not overtake:
            combined_overtakes[id] = []
            continue

        overtake = sorted(overtake, key=lambda x: x[1])

        combined = []

        cur_dir, cur_start, cur_end, cur_overtaken = overtake[0]
        cur_overtakens = [cur_overtaken]

        for dir, start, end, overtaken in overtake[1:]:

            # Overlap
            if start <= cur_end and dir == cur_dir:
                cur_end = max(cur_end, end)
                cur_overtakens.append(overtaken)

            # No overlap
            else:
                combined.append(
                    (cur_dir, cur_start, cur_end, cur_overtakens)
                )

                cur_dir = dir
                cur_start = start
                cur_end = end
                cur_overtakens = [overtaken]

        # Add the final interval
        combined.append(
            (cur_dir, cur_start, cur_end, cur_overtakens)
        )

        combined_overtakes[id] = combined

    return combined_overtakes

# main
def find_overtakings(agents_dict,reverse_parking_agents,standstill):
    crossings = find_crossings(agents_dict,reverse_parking_agents)
    overtakes = filter_overtakes(crossings)
    filtered_overtakes = remove_standstill(overtakes, standstill)
    filtered_overtakes = remove_negative_speed(agents_dict,filtered_overtakes)
    processed_overtakes = {}
    for i in range(len(filtered_overtakes)):
        dir, start_index, end_index = find_start_overtakes(agents_dict,filtered_overtakes[i],0.125,10,3)
        id = filtered_overtakes[i]['overtaker']
        if start_index == 0:
            pass
            #print(id,'overtakes',filtered_overtakes[i]['overtaken'],'at',agents_dict[id]['time'][end_index],',but start at the beginning')
        elif start_index != None:
            if (id in processed_overtakes) == False:
                processed_overtakes[id] = []
            #print(id,'overtakes',filtered_overtakes[i]['overtaken'],'starting from',agents_dict[id]['time'][start_index],'until',agents_dict[id]['time'][end_index])
            processed_overtakes[id].append((dir,start_index,end_index,filtered_overtakes[i]['overtaken']))
    else:
        pass
        #print(id,'overtakes',filtered_overtakes[i]['overtaken'],'at',agents_dict[id]['time'][end_index],',but no proper lateral movement')
    combined_overtakes = combine_overtakes(processed_overtakes)
    return combined_overtakes

def main_lat_acc_period(agent,overtake,dt,acc_thres):
    lat_pos = agent['smooth_pos_lat']
    lat_speed = agent['smooth_speed_lat']
    dir = overtake[0]
    # trim lat speed list
    #window_size = 10
    #warm_up = 10
    start_index = overtake[1] #max(overtake[1] - warm_up , int(window_size/2))
    end_index = overtake[2] #min(overtake[2] , len(lat_speed) - 1 - int(window_size/2))
    # print(start_index,end_index)
    if dir == 'l':
        lat_speed_trim = [lat_speed[i] for i in range(start_index,end_index+1)]
    else:
        lat_speed_trim = [-1 * lat_speed[i] for i in range(start_index,end_index+1)]

    # Preprocess: interpolate negative speeds
    v = np.asarray(lat_speed_trim, dtype=float).copy()
    neg = v < 0
    if np.any(neg):
        idx = np.arange(len(v))
        v[neg] = np.interp(idx[neg], idx[~neg], v[~neg])

    # Instantaneous acceleration
    acc = np.diff(v) / dt

    periods = []
    start = None

    # Find consecutive positive-acceleration intervals
    for i, ai in enumerate(acc):
        if ai > acc_thres:
            if start is None:
                start = i
        else:
            if start is not None:
                periods.append((start, i))
                start = None

    # Handle case where signal ends during an acceleration phase
    if start is not None:
        periods.append((start, len(acc)))

    if not periods:
        return None

    results = []

    for s, e in periods:
        # velocity indices
        v_start = s
        v_end = e

        speed_gain = abs(v[v_end] - v[v_start])
        duration = (v_end - v_start) * dt
        movement_dist = abs(lat_pos[v_end + start_index] - lat_pos[v_start + start_index])
        #mean_acc = speed_gain / duration if duration > 0 else np.nan
        mean_acc = 2 * (movement_dist - v[v_start] * duration) / duration / duration if duration > 0 else np.nan

        results.append({
            "start_index": v_start + start_index,
            "end_index": v_end + start_index,
            "speed_gain": speed_gain,
            "duration": duration,
            "max_lat_speed": v[v_end],
            "movement_dist": movement_dist,
            "mean_acceleration": mean_acc
        })

    # Select the episode with the largest speed gain
    best = max(results, key=lambda x: x["speed_gain"])

    return best, results

def lat_accel_to_max(lat_speed):
    acc = None
    max_value = max(lat_speed)
    max_index = lat_speed.index(max_value)
    if max_index != 0:
        if max_value < 0: #but what if another direction
            pass
            #print('max lat speed < 0')
        else:
            acc = (max_value - max(lat_speed[0] , 0)) / (max_index * 0.1)
    else:
        pass
        #print('max happens before the bahavior')
    return acc

def analyze_lat_acc(agents_dict,combined_overtakes):
    best_lat_acc = {}
    for id in combined_overtakes:
        for overtake in combined_overtakes[id]:
            acc1 = None
            #acc2 = None
            if len(agents_dict[id]['smooth_speed_lat']) > 0:
                best_period, _ = main_lat_acc_period(agents_dict[id],overtake,0.1,-0.1)
                acc1 = best_period['mean_acceleration']
                #print(id,best_period)
                #acc2 = lat_accel_to_max(agents_dict[id]['smooth_speed_lat'])
            if acc1 is not None:
                if id not in best_lat_acc:
                    best_lat_acc[id] = []
                best_lat_acc[id].append(acc1)
            """if acc1 is not None or acc2 is not None:
                best_lat_acc[id] = []
            if acc1 is None:
                best_lat_acc[id].append(acc2)
            elif acc2 is None:
                best_lat_acc[id].append(acc1)
            else:
                best_lat_acc[id].append(min(acc1, acc2))"""
    return best_lat_acc

def analyze_max_lat_speed(agents_dict,combined_overtakes):
    max_lat_speed = {}
    for id in combined_overtakes:
        for overtake in combined_overtakes[id]:
            v1 = None
            #v2 = None
            if len(agents_dict[id]['smooth_speed_lat']) > 0:
                best_period, _ = main_lat_acc_period(agents_dict[id],overtake,0.1,-0.1)
                v1 = best_period['max_lat_speed']
                #v2 = max(agents_dict[id]['smooth_speed_lat'])
            if v1 is not None:
                if id not in max_lat_speed:
                    max_lat_speed[id] = []
                max_lat_speed[id].append(v1)
            """if v1 is not None or v2 is not None:
                max_lat_speed[id] = []
            if v1 is None:
                max_lat_speed[id].append(v2)
            elif v2 is None:
                max_lat_speed[id].append(v1)
            else:
                max_lat_speed[id].append(min(v1,v2))"""
    return max_lat_speed
