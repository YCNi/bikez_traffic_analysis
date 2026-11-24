import pickle
from statistics import mean
from matplotlib import pyplot as plt
import json
import numpy as np
from scipy.signal import detrend, find_peaks

from config import v_type, dates, time_slots, output_directory
from features import lateral_overlap, in_standstill, plot_episode_response_time, plot_response_time_pdf
from features import lag_scores, lagged_score

POS_LON = "smooth_pos_lon"
POS_LAT = "smooth_pos_lat"
SPEED_LON = "smooth_speed_lon"
ACC_LON = "smooth_acc_lon"


def extract_all_episodes(agents_dict, v_type, look_ahead, standstill,
                         reverse_agents, dt, min_samples=40):
    """
    For each follower, find ALL continuous episodes with the same leader.

    An episode breaks when: the leader changes, no valid leader is found,
    the ego/leader is in standstill or ego speed <= 0, or there is a time
    gap larger than 1.5*dt.

    Returns
    -------
    episodes : dict  {follower_id: [episode, episode, ...]}
        Lists are sorted longest-first. Each episode is a dict with:
        leader_id, time, spacing, headway, follower_speed, leader_speed,
        rel_speed (leader - follower), follower_acc
    """
    # time -> index lookup per agent (replaces the O(n) list.index call)
    t_index = {aid: {t: k for k, t in enumerate(a['time'])}
               for aid, a in agents_dict.items() if aid not in reverse_agents}

    episodes = {}

    for id in t_index.keys():
        ego = agents_dict[id]
        times = ego['time']
        ego_speed = np.asarray(ego[SPEED_LON], dtype=float)
        ego_acc = np.asarray(ego[ACC_LON], dtype=float)

        found = []       # list of (leader_id, [(i, j, spacing), ...])
        current = None   # episode being built
        prev_t = None

        def close_current():
            nonlocal current
            if current is not None and len(current[1]) >= min_samples:
                found.append(current)
            current = None

        for i, ego_time in enumerate(times):
            leader, min_spacing, lead_idx = None, float('inf'), None

            valid = ego_speed[i] > 0
            # if valid and len(standstill[id]) > 0 and in_standstill(ego_time, standstill[id]):
            #     valid = False

            if valid:
                for other_id, tmap in t_index.items():
                    if other_id == id or ego_time not in tmap:
                        continue
                    k = tmap[ego_time]
                    spacing = agents_dict[other_id][POS_LON][k] - ego[POS_LON][i]
                    if 0 < spacing <= look_ahead and spacing < min_spacing:
                        if lateral_overlap(ego[POS_LAT][i],
                                           agents_dict[other_id][POS_LAT][k], v_type):
                            leader, min_spacing, lead_idx = other_id, spacing, k

                # this was for headway so as not to divide by zero, but we don't need it for spacing
                # if leader is not None and len(standstill[leader]) > 0:
                #     if in_standstill(ego_time, standstill[leader]):
                #         leader = None

            if leader is None:
                close_current()
                prev_t = ego_time
                continue

            same_pair = current is not None and current[0] == leader
            no_gap = prev_t is not None and (ego_time - prev_t) <= 1.5 * dt
            if not (same_pair and no_gap):
                close_current()
                current = (leader, [])
            current[1].append((i, lead_idx, min_spacing))
            prev_t = ego_time

        close_current()

        if not found:
            continue

        found.sort(key=lambda e: len(e[1]), reverse=True)

        eps = []
        for leader_id, rows in found:
            ii = np.array([r[0] for r in rows])
            jj = np.array([r[1] for r in rows])
            spacing = np.array([r[2] for r in rows])

            f_speed = ego_speed[ii]
            l_speed = np.asarray(agents_dict[leader_id][SPEED_LON], dtype=float)[jj]

            # skip episodes in which neither agent ever moves
            if max(np.abs(f_speed).max(), np.abs(l_speed).max()) <= 0.1:
                continue

            eps.append({
                'leader_id':      leader_id,
                'time':           np.asarray(times)[ii],
                'spacing':        spacing,
                'follower_speed': f_speed,
                'leader_speed':   l_speed,
                'rel_speed':      l_speed - f_speed,
                'follower_acc':   ego_acc[ii],
            })
        episodes[id] = eps

    return episodes


def compute_episode_response_times(episodes, dt, max_delay=5.0, coeff_type="Pearson",
                           min_samples=40, min_overlap=0):
    """
    Cross-correlation response time for every episode, added in place.

    Signals (per episode):
        dv(t) = rel_speed    (leader - follower speed)
        a(t)  = follower_acc
    Both are scaled by their max absolute value (no mean removal).
    dv is delayed by T = 0, dt, 2*dt, ..., max_delay (zero-filled), so a(t)
    is compared with dv(t - T). score(T) is the dot product ("Pearson"),
    Spearman or Kendall, and response time = argmax_T score(T).

    Adds to each episode dict:
        tau_s           response time in seconds (nan if not computable)
        score_max       score at the peak
        tau_at_boundary True if the peak is at T=0 or T=max_delay (no clear peak)
        full_range      True if the episode is longer than max_delay

    Returns the same `episodes` dict {follower_id: [episode, ...]}.
    """
    n_lags = int(round(max_delay / dt)) + 1

    for fid, eps in episodes.items():
        for ep in eps:
            dv = np.asarray(ep['rel_speed'], dtype=float)
            a = np.asarray(ep['follower_acc'], dtype=float)

            tau, smax, at_boundary = np.nan, np.nan, False

            valid = (len(a) >= min_samples
                     and not (np.isnan(dv).any() or np.isnan(a).any())
                     and np.max(np.abs(dv)) > 0 and np.max(np.abs(a)) > 0)

            if valid:
                # dv = detrend(dv, type="linear")
                # a  = detrend(a,  type="linear")
                scores = np.array([lagged_score(a, dv, k, coeff_type, min_overlap)
                                   for k in range(n_lags)])
                finite = np.flatnonzero(np.isfinite(scores))
                if len(finite) > 0:
                    k_star = int(np.nanargmax(scores))
                    tau, smax = k_star * dt, scores[k_star]
                    at_boundary = k_star in (0, int(finite[-1]))
            ep['tau_s'] = tau
            ep['score_max'] = smax
            ep['tau_at_boundary'] = at_boundary
            # ep['full_range'] = len(a) > n_lags - 1
            ep['full_range'] = len(a) >= (n_lags - 1) + min_overlap

    return episodes


def analyze_response_times(look_ahead, coeff_type="Pearson", dt=0.1, max_delay_s=5.0, min_samples=40):
    tau_values_all = []
    episodes_all = {}   # keyed by (date, time_slot, follower_id)
    for i in range(len(dates)):
            date = dates[i]
            for j in range(len(time_slots)):
                time_slot = time_slots[j]
                print(date,time_slot)
                with open(output_directory + "agents_lane_dict_" + date + "_" + time_slot + ".pkl", "rb") as f:
                    agents_lane_dict = pickle.load(f)
                with open(output_directory + "standstill_" + date + "_" + time_slot + ".pkl", "rb") as f:
                    standstill = pickle.load(f)
                with open(output_directory + "reverse_parking_agents_" + date + "_" + time_slot + ".pkl", "rb") as f:
                    reverse_parking_agents = pickle.load(f)
    
                episodes = extract_all_episodes(agents_lane_dict, v_type, look_ahead, standstill, reverse_parking_agents, dt, min_samples)
                episodes = compute_episode_response_times(episodes, dt, max_delay_s, coeff_type, min_samples)
                episodes_all.update({(date, time_slot, fid): eps for fid, eps in episodes.items()})
                
                with open(output_directory + "LFepisodes_" + date + "_" + time_slot + ".pkl", "wb") as f:
                    pickle.dump(episodes, f)

                # Reliable estimates only: valid, clear peak (not at 0 or max_delay), full lag range covered
                tau_values = [ep['tau_s'] for eps in episodes.values() for ep in eps
                              if not np.isnan(ep['tau_s'])
                              and not ep['tau_at_boundary']
                              and ep['full_range']]

                tau_values_all.extend(tau_values)

    with open(output_directory + "tau_values_all.pkl", "wb") as f:
            pickle.dump(tau_values_all, f)

    total_tau_num = len(tau_values_all)
    print('total number of tau values',total_tau_num)
    if total_tau_num == 0:
        print('no reliable episodes (try a smaller max_delay_s or min_overlap)')
        return

    mean_tau = mean(tau_values_all)
    print('mean response time:', mean_tau, '| std:', np.std(tau_values_all), '| median:', np.median(tau_values_all))
    mu, sigma = plot_response_time_pdf(tau_values_all, max_delay_s, bin_size=dt, output_directory=output_directory)

    with open(output_directory + "statistics_summary.json", "r", encoding="utf-8") as file:
        summary = json.load(file)

    summary["total response time num"] = total_tau_num
    summary["mean response time (s)"] = mean_tau
    summary["std response time (s)"] = np.std(tau_values_all)
    summary["response time log-normal mu"] = mu
    summary["response time log-normal sigma"] = sigma

    with open(output_directory + "statistics_summary.json", "w", encoding="utf-8") as file:
            json.dump(summary, file, indent=4)

    # import pandas as pd
    # rows = []
    # for (d, ts, fid), eps in episodes_all.items():
    #     for i, ep in enumerate(eps):
    #         if np.isnan(ep["tau_s"]) or ep["tau_at_boundary"] or not ep["full_range"]:
    #             continue
    #         rows.append((d, ts, fid, i, ep["tau_s"], ep["score_max"], has_events(ep)))
    # df = pd.DataFrame(rows, columns=["date", "slot", "fid", "i", "tau", "score", "events"])
    # print(df.groupby("events")["tau"].agg(["count", "mean", "median", "std"]))

    # fig, ax = plt.subplots(figsize=(6, 3.5))
    # bins = np.arange(0, max_delay_s + 0.1, 0.25)
    # ax.hist(df.tau[df.events], bins=bins, alpha=0.6, label="peaks in dv and a")
    # ax.hist(df.tau[~df.events], bins=bins, alpha=0.6, label="no peaks")
    # ax.set_xlabel("tau (s)"); ax.legend(); plt.show()

    # Plot one candidate episode for visual inspection
    cands = [(key, i, len(ep["time"])) for key, eps in episodes_all.items()
             for i, ep in enumerate(eps)
             if not np.isnan(ep["tau_s"]) and not ep["tau_at_boundary"] and ep["full_range"]
             and abs(ep["tau_s"] - 1.5) < 0.5]
    
    # Option A: deterministic, take the longest candidate
    key, i, n = max(cands, key=lambda c: c[2])

    # Option B: random, with probability proportional to length (longer = more likely)
    # rng = np.random.default_rng(0)
    # lengths = np.array([c[2] for c in cands], dtype=float)
    # key, i, n = cands[rng.choice(len(cands), p=lengths / lengths.sum())]
    # print(f"Follower {key}, episode {i}, {n} samples ({n * dt:.1f} s)")

    plot_episode_response_time(episodes_all, key, i, dt=dt, max_delay=max_delay_s, coeff_type=coeff_type)

    return


def n_events(x, min_prom):
    """Number of prominent interior extrema (peaks + troughs)."""
    x = np.asarray(x, dtype=float)
    p, _ = find_peaks(x, prominence=min_prom)
    q, _ = find_peaks(-x, prominence=min_prom)
    return len(p) + len(q)

def has_events(ep, dv_prom=0.3, a_prom=0.1):
    # dv_prom in m/s, a_prom in m/s^2: guesses, set them from the data
    return (n_events(ep["rel_speed"], dv_prom) > 0 and
            n_events(ep["follower_acc"], a_prom) > 0)


if __name__ == "__main__":
    print("Analyzing response times...")
    if v_type == 'bikes':
        analyze_response_times(look_ahead = 60, coeff_type="Spearman", max_delay_s=5.0, min_samples=40)
    elif v_type == 'vehicles':
        analyze_response_times(look_ahead = 100, coeff_type="Spearman", max_delay_s=5.0, min_samples=40)