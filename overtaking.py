
import numpy as np
from itertools import combinations

def find_crossings(bikes_dict,standstill,reverse_bikes):
    crossing_events = []
    ids = list(bikes_dict.keys())
    for id1, id2 in combinations(ids, 2):
        if (id1 in reverse_bikes) == True or (id2 in reverse_bikes) == True:
            continue
        t1 = np.asarray(bikes_dict[id1]['time'])
        x1 = np.asarray(bikes_dict[id1]['pos_lon'])
        t2 = np.asarray(bikes_dict[id2]['time'])
        x2 = np.asarray(bikes_dict[id2]['pos_lon'])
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
        if t > standstill[id1][0] and t < standstill[id1][1]:
            continue
        if t > standstill[id2][0] and t < standstill[id2][1]:
            continue
        filtered_overtakes.append(overtake)
    return filtered_overtakes

def find_start_overtakes(overtakes):
    ...

def combine_overtakes():
    ...

# main
def find_overtakings():
    ...
