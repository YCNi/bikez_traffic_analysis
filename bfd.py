import pickle
from matplotlib import pyplot as plt
import json
import numpy as np
import pandas as pd
from numpy.lib.stride_tricks import sliding_window_view
from scipy.optimize import differential_evolution

from config import v_type, dates, time_slots, output_directory, segment_bound, lane_width, stop_line, lane_id
from id_switch import close_pair_metric, find_id_switch_suspects, plot_standstill_spacetime, is_suspect, suspect_intervals

POS_LON = "smooth_pos_lon"
POS_LAT = "smooth_pos_lat"
SPEED_LON = "smooth_speed_lon"
ACC_LON = "smooth_acc_lon"

# vehicle length / width used for the region (width matches lateral_overlap)
VEH_LENGTH = {'bikes': 1.8, 'vehicles': 0.5*5.0}   # m 
VEH_WIDTH = {'bikes': 0.8, 'vehicles': 0.5*1.8}    # m
LATERAL_CLEARANCE = 0.1                        # m


def pick_bfd_leader(cands, v_type, v_ref):
    """
    Leader selection of determine_bike_leader().

    cands : list of (spacing, d_diff, other_id, idx) for every road user that is
            ahead of the ego within [min_viz_s, max_viz_s].
    Returns ((spacing, d_diff, other_id, idx), problem) or (None, None).

    Problem 1: nearest candidate (smallest spacing) with d_diff <= max_lat_d.
    Problem 2: otherwise, the candidate with minimum e_ij = s/R_s + d/R_d.
    """
    if v_type == 'vehicles':
        if cands:
            return min(cands, key=lambda c: c[0]), 1
        return None, None

    # BIKES
    max_lat_d = 0.5 * VEH_WIDTH[v_type] + LATERAL_CLEARANCE
    if not cands:
        return None, None
    near = [c for c in cands if c[1] <= max_lat_d]  
    # within 60 deg cone
    near = [c for c in near if (c[0] >= max_lat_d/np.tan(np.deg2rad(30))) or (c[0] < max_lat_d/np.tan(np.deg2rad(30)) and c[1] <= c[0]*np.tan(np.deg2rad(30)))]
    if near:
        return min(near, key=lambda c: c[0]), 1
    # within 60 deg cone
    ahead = [c for c in cands if (c[0] >= max_lat_d/np.tan(np.deg2rad(30))) or (c[0] < max_lat_d/np.tan(np.deg2rad(30)) and c[1] <= c[0]*np.tan(np.deg2rad(30)))]
    if not ahead:
        return None, None
    R_s = 1.0 + 0.8 * v_ref
    R_d = 0.5 + 0.06 * v_ref
    return min(ahead, key=lambda c: c[0] / R_s + c[1] / R_d), 2


def extract_all_episodes(agents_dict, v_type, look_ahead, standstill,
                         reverse_agents, dt, min_samples=5, suspect_intervals=None):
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
    sus = suspect_intervals or {}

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

            valid = (ego_speed[i] >= 0) and not is_suspect(sus, id, ego_time)
            if valid:
                cands = []
                for other_id, tmap in t_index.items():
                    if other_id == id or ego_time not in tmap:
                        continue
                    k = tmap[ego_time]
                    spacing = agents_dict[other_id][POS_LON][k] - ego[POS_LON][i]
                    if 0 <= spacing <= look_ahead:
                        d_diff = abs(agents_dict[other_id][POS_LAT][k] - ego[POS_LAT][i])
                        cands.append((spacing, d_diff, other_id, k))
                best, prob = pick_bfd_leader(cands, v_type, v_ref=ego_speed[i])
                if best is not None:
                    min_spacing, d_best, leader, lead_idx = best
                    if is_suspect(sus, leader, ego_time):
                        leader = None
                    # if close_pair_metric(min_spacing, d_best, VEH_LENGTH[v_type], VEH_WIDTH[v_type]) < 1:
                    #     leader = None            # overlapping bikes: not a valid leader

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

            eps.append({
                'leader_id':         leader_id,
                'time':              np.asarray(times)[ii],
                'spacing':           spacing,
                'follower_position': np.asarray(ego[POS_LON], dtype=float)[ii],
                'leader_position':   np.asarray(agents_dict[leader_id][POS_LON], dtype=float)[jj],
                'follower_lat':      np.asarray(ego[POS_LAT], dtype=float)[ii],
                'leader_lat':        np.asarray(agents_dict[leader_id][POS_LAT], dtype=float)[jj],
                'follower_speed':    f_speed,
                'leader_speed':      l_speed,
                'rel_speed':         l_speed - f_speed,
                'follower_acc':      ego_acc[ii],
            })
        episodes[id] = eps

    return episodes


def episode_pseudostates(ep, follower_id, ep_idx, dt, v_type,
                          time_tol=1e-3):
    L = VEH_LENGTH[v_type]
    W = VEH_WIDTH[v_type]
    t = np.asarray(ep['time'], dtype=float)
    if len(t) < 2:
        return pd.DataFrame()

    spacing = np.asarray(ep['spacing'], dtype=float)
    pos = np.asarray(ep['follower_position'], dtype=float)

    # lateral extent
    dlat = np.abs(np.asarray(ep['follower_lat'], dtype=float)
                - np.asarray(ep['leader_lat'], dtype=float))
    dd = dlat + W + LATERAL_CLEARANCE
    ds = spacing + L

    # only consecutive frames exactly one sampling interval apart
    ok = np.isclose(np.diff(t), dt, atol=time_tol)

    ds0, ds1 = ds[:-1], ds[1:]
    dd0, dd1 = dd[:-1], dd[1:]
    ds_mid, dd_mid = (ds0 + ds1) / 2.0, (dd0 + dd1) / 2.0

    N = 1
    TTT = N * dt
    TTD = np.abs(np.diff(pos))

    volume = dt * (ds0 * dd0 + ds1 * dd1 + 4 * ds_mid * dd_mid) / 6.0
    area = dt * (ds0 + ds1) / 2.0

    if v_type == 'bikes':
        keep = ok & (volume > 0) & np.isfinite(volume) & np.isfinite(TTD)
    elif v_type == 'vehicles':
        keep = ok & (area > 0) & np.isfinite(area) & np.isfinite(TTD)
    if not keep.any():
        return pd.DataFrame()

    if v_type == 'bikes':
        density_si = TTT / volume[keep]
        flow_si = TTD[keep] / volume[keep]
    elif v_type == 'vehicles':
        density_si = TTT / area[keep]
        flow_si = TTD[keep] / area[keep]
    speed_si = flow_si / density_si                # = TTD / TTT

    return pd.DataFrame({
        'follower_id': follower_id,
        'leader_id': ep['leader_id'],
        'episode_idx': ep_idx,
        'time': t[:-1][keep],
        'N': N,
        'TTT_s': TTT,
        'TTD_m': TTD[keep],
        'Volume': volume[keep],
        'Area': area[keep],
        'ds_t0': ds0[keep], 'ds_mid': ds_mid[keep], 'ds_t1': ds1[keep],
        'dd_t0': dd0[keep], 'dd_mid': dd_mid[keep], 'dd_t1': dd1[keep],
        'Density_si': density_si,
        'Flow_si': flow_si,
        'Speed_si': speed_si,
        'Density': density_si * 1000,              # same unit scaling as before
        'Flow': flow_si * 3600,
        'Speed': speed_si * 3.6,                   # km/h
    })


def compute_episode_pseudostates(episodes, dt, v_type, **kw):
    """episodes: {follower_id: [episode, ...]} -> one concatenated DataFrame."""
    frames = []
    for fid, eps in episodes.items():
        for k, ep in enumerate(eps):
            f = episode_pseudostates(ep, fid, k, dt, v_type, **kw)
            if len(f):
                frames.append(f)
    if not frames:
        return pd.DataFrame()
    return pd.concat(frames, ignore_index=True)


def aggregate_fd(df, max_density, delta, min_obs):
    bins = np.arange(0, max_density + delta, delta)
    # bin_centers = np.arange(0, max_density, delta) + delta / 2
    bin_centers = 0.5 * (bins[:-1] + bins[1:])
    df = df.copy()
    df['Density_Bin'] = pd.cut(
        df['Density'], bins=bins, labels=bin_centers, include_lowest=True
    ).astype(float)
    agg = (df.groupby('Density_Bin')[['Flow', 'Speed']]
         .agg(['mean', 'std', 'count'])
         .reset_index())
    agg.columns = ['Density_Bin',
                   'Flow_mean', 'Flow_std', 'Flow_count',
                   'Speed_mean', 'Speed_std', 'Speed_count']
    agg['Flow_sem'] = agg['Flow_std'] / np.sqrt(agg['Flow_count'])
    agg['Speed_sem'] = agg['Speed_std'] / np.sqrt(agg['Speed_count'])
    agg = agg[agg['Flow_count'] >= min_obs]   
    return agg


def filter_consistent_states(pfd_df, min_samples=10, max_range=10.0, dt=0.1,
                             col='Density', group_cols=('follower_id', 'episode_idx'),
                             time_tol=1e-3):
    """
    Keep only pseudo-states that belong to a quasi-steady stretch:
    `min_samples` consecutive frames (exactly dt apart) of the same episode in which
    `col` varies by at most `max_range` (max - min within the window).

    A sample is kept if at least one qualifying window contains it.
    Apply it per (date, time slot), i.e. before concatenating slots, or include
    'date' and 'timeslot' in group_cols.

    Returns a filtered copy of pfd_df (original index preserved).
    """
    df = pfd_df.sort_values(list(group_cols) + ['time'])
    keep = pd.Series(False, index=df.index)

    for _, g in df.groupby(list(group_cols), sort=False):
        t = g['time'].to_numpy(dtype=float)
        x = g[col].to_numpy(dtype=float)
        # split the episode wherever consecutive frames are not exactly dt apart
        cuts = np.flatnonzero(np.abs(np.diff(t) - dt) > time_tol) + 1
        covered = np.zeros(len(g), dtype=bool)
        for lo, hi in zip(np.r_[0, cuts], np.r_[cuts, len(g)]):
            n = hi - lo
            if n < min_samples:
                continue
            w = sliding_window_view(x[lo:hi], min_samples)       # (n-W+1, W)
            ok = np.flatnonzero((w.max(axis=1) - w.min(axis=1)) <= max_range)
            for s in ok:                                          # mark all samples in each good window
                covered[lo + s: lo + s + min_samples] = True
        keep.loc[g.index] = covered

    return pfd_df.loc[keep.reindex(pfd_df.index).to_numpy()]


# --------------------------------------------------------------------------- #
# FD calibration: exponential FD   v(k) = v_f * exp(-(k/k_crit)^alpha / alpha)
#                                  q(k) = k * v(k)
# Units follow aggregate_fd: k [veh/km/lane], q [veh/h/lane], v [km/h].
# --------------------------------------------------------------------------- #
def exp_fd(k, v_f, alpha, k_crit):
    """Exponential FD. Returns (q, v). dq/dk = 0 at k = k_crit, so k_crit is the capacity density."""
    k = np.asarray(k, dtype=float)
    v = v_f * np.exp(-np.power(k / k_crit, alpha) / alpha)
    return k * v, v


def _nrmse_exp_fd(p, k, q_obs, v_obs):
    v_f, alpha, k_crit = p
    q_mod, v_mod = exp_fd(k, v_f, alpha, k_crit)
    rmse_q = np.sqrt(np.mean((q_mod - q_obs) ** 2))
    rmse_v = np.sqrt(np.mean((v_mod - v_obs) ** 2))
    return rmse_q / np.mean(q_obs) + rmse_v / np.mean(v_obs)


def calibrate_exp_fd(agg, k_max_fit=None, bounds=None, seed=0, **de_kw):
    """
    Fit the exponential FD to the density-binned FD (output of aggregate_fd) by
    minimising  NRMSE_q + NRMSE_v  (RMSE / mean of the observations) with
    differential evolution.

    Parameters
    ----------
    agg        : DataFrame from aggregate_fd (Density_Bin, Flow_mean, Speed_mean).
    k_max_fit  : optional, only bins with Density_Bin <= k_max_fit are used.
    bounds     : optional dict {'v_f': (lo, hi), 'alpha': (lo, hi), 'k_crit': (lo, hi)}.
                 Defaults: v_f in [1, 1.5*max observed speed] km/h, alpha in [1e-3, 50],
                 k_crit in [1e-2, 350] veh/km/lane.
    de_kw      : forwarded to scipy.optimize.differential_evolution (e.g. maxiter, popsize).

    Returns
    -------
    params : dict with v_f [km/h], alpha [-], k_crit [veh/km/lane], q_cap [veh/h/lane]
             (= capacity, reached at k_crit), v_cap [km/h], nrmse_q, nrmse_v,
             nrmse_total, n_bins, r2_q, r2_v.
    """
    d = agg.dropna(subset=['Flow_mean', 'Speed_mean'])
    if k_max_fit is not None:
        d = d[d['Density_Bin'] <= k_max_fit]
    if len(d) < 4:
        raise ValueError(f"only {len(d)} usable density bins for the exponential FD fit")
    k = d['Density_Bin'].to_numpy(dtype=float)
    q_obs = d['Flow_mean'].to_numpy(dtype=float)
    v_obs = d['Speed_mean'].to_numpy(dtype=float)

    b = {'v_f': (1.0, 1.5 * v_obs.max()), 'alpha': (1e-3, 50.0), 'k_crit': (1e-2, 350.0)}
    if bounds:
        b.update(bounds)
    de_args = dict(seed=seed, tol=1e-8, polish=True)
    de_args.update(de_kw)
    res = differential_evolution(_nrmse_exp_fd, [b['v_f'], b['alpha'], b['k_crit']],
                                 args=(k, q_obs, v_obs), **de_args)
    v_f, alpha, k_crit = res.x

    q_mod, v_mod = exp_fd(k, v_f, alpha, k_crit)
    rmse_q = np.sqrt(np.mean((q_mod - q_obs) ** 2))
    rmse_v = np.sqrt(np.mean((v_mod - v_obs) ** 2))
    r2 = lambda y, yh: 1.0 - np.sum((y - yh) ** 2) / np.sum((y - y.mean()) ** 2)
    return dict(v_f=float(v_f), alpha=float(alpha), k_crit=float(k_crit),
                q_cap=float(k_crit * v_f * np.exp(-1.0 / alpha)),   # q(k_crit)
                v_cap=float(v_f * np.exp(-1.0 / alpha)),
                nrmse_q=float(rmse_q / q_obs.mean()), nrmse_v=float(rmse_v / v_obs.mean()),
                nrmse_total=float(res.fun), r2_q=float(r2(q_obs, q_mod)), r2_v=float(r2(v_obs, v_mod)),
                n_bins=int(len(d)))


def summarize_exp_fd(p, unit='veh', per='lane'):
    print(f"Free-flow speed v_f        : {p['v_f']:.2f} km/h")
    print(f"Shape parameter alpha      : {p['alpha']:.3f}")
    print(f"Critical density k_crit    : {p['k_crit']:.1f} {unit}/km/{per}")
    print(f"Capacity q_cap (at k_crit) : {p['q_cap']:.0f} {unit}/h/{per}")
    print(f"Speed at capacity          : {p['v_cap']:.2f} km/h")
    print(f"NRMSE flow / speed         : {p['nrmse_q']:.3f} / {p['nrmse_v']:.3f}   "
          f"(R2 {p['r2_q']:.3f} / {p['r2_v']:.3f}, {p['n_bins']} bins)")


# --------------------------------------------------------------------------- #
# FD calibration: Wu FD (bikes) - nonlinear free-flow branch + linear congested
# branch, with a possible capacity drop at k_cr.
#   free flow  (k <= k_cr): v = v_f - (v_f - v_cr) * (k/k_cr)^delta,  q = k v
#   congested  (k >  k_cr): q = max(0, w (k_j - k)),                  v = q / k
#   k_j = k_cr + (1-s) k_cr v_cr / w   so that   q_cg(k_cr) = (1-s) k_cr v_cr
# s = relative capacity drop (0 = continuous at k_cr). Units: k [bik/km/m],
# q [bik/h/m], v and w [km/h].
# --------------------------------------------------------------------------- #
def wu_fd(k, v_f, v_cr, k_cr, delta, w, s):
    """Returns (q, v, k_j)."""
    k = np.asarray(k, dtype=float)
    k_j = k_cr + (1.0 - s) * k_cr * v_cr / w
    ff = k <= k_cr
    cg = ~ff
    v = np.zeros_like(k)
    q = np.zeros_like(k)
    v[ff] = v_f - (v_f - v_cr) * (k[ff] / k_cr) ** delta
    q[ff] = k[ff] * v[ff]
    q[cg] = np.maximum(0.0, w * (k_j - k[cg]))
    v[cg] = np.where(k[cg] > 0, q[cg] / k[cg], 0.0)
    return q, v, k_j

def ff_drawdown(v_f, v_cr, k_cr, delta, n=200):
    """Largest relative decrease of the free-flow flow q = k v(k) on [0, k_cr]:
    max_k (running max of q up to k - q(k)) / (running max of q up to k).  0 = q increases monotonically."""
    kk = np.linspace(0.0, k_cr, n)
    q = kk * (v_f - (v_f - v_cr) * (kk / k_cr) ** delta)
    run_max = np.maximum.accumulate(q)
    return float(np.max((run_max[1:] - q[1:]) / run_max[1:]))


def _nrmse_wu(p, k, q_obs, v_obs, mono_tol=None):
    v_f, v_cr, k_cr, delta, w, s = p
    if v_cr > v_f:                                   # free-flow branch must not increase with k
        return 1e3
    q_mod, v_mod, _ = wu_fd(k, v_f, v_cr, k_cr, delta, w, s)
    rmse_q = np.sqrt(np.mean((q_mod - q_obs) ** 2))
    rmse_v = np.sqrt(np.mean((v_mod - v_obs) ** 2))
    obj = rmse_q / np.mean(q_obs) + rmse_v / np.mean(v_obs)
    if mono_tol is not None:                         # free-flow flow must increase up to k_cr (up to mono_tol)
        obj += 100.0 * max(0.0, ff_drawdown(v_f, v_cr, k_cr, delta) - mono_tol)
    return obj


def calibrate_wu(agg, k_max_fit=None, bounds=None, mono_tol=0.05, seed=0, **de_kw):
    """
    Fit the Wu FD to the density-binned FD (output of aggregate_fd) by minimising
    NRMSE_q + NRMSE_v (RMSE / mean of the observations; same objective as
    calibrate_exp_fd) with differential evolution over all six parameters.

    Parameters
    ----------
    agg       : DataFrame from aggregate_fd (Density_Bin, Flow_mean, Speed_mean).
    k_max_fit : optional, only bins with Density_Bin <= k_max_fit are used.
    bounds    : optional dict {'v_f','v_cr','k_cr','delta','w','s': (lo, hi)} overriding the defaults:
                v_f [0.8, 1.5]*max observed speed, v_cr [0.5, max observed speed] km/h,
                k_cr (k.min()+5, k.max()) bik/km/m, delta [0.2, 8], w [0.5, 100] km/h, s [0, 1].
                (v_cr > v_f is rejected.)
    mono_tol  : the free-flow flow q = k v(k) has to increase up to k_cr, i.e. k_cr is the capacity point of
                the free-flow branch. A relative decrease of up to `mono_tol` (default 2 %, tolerates noise)
                below the running maximum is allowed; larger decreases are penalised (100 x excess).
                None switches the constraint off.
    de_kw     : forwarded to scipy.optimize.differential_evolution (e.g. maxiter, popsize).

    Returns params dict (v_f, v_cr, k_cr, delta, w, s, k_j, q_cap, k_at_cap,
    q_ff_at_kcr, q_cg_at_kcr, ff_drawdown, nrmse_q, nrmse_v, nrmse_total, r2_q, r2_v, n_bins).
    """
    d = agg.dropna(subset=['Flow_mean', 'Speed_mean'])
    if k_max_fit is not None:
        d = d[d['Density_Bin'] <= k_max_fit]
    if len(d) < 8:
        raise ValueError(f"only {len(d)} usable density bins for the Wu FD fit")
    k = d['Density_Bin'].to_numpy(dtype=float)
    q_obs = d['Flow_mean'].to_numpy(dtype=float)
    v_obs = d['Speed_mean'].to_numpy(dtype=float)

    names = ['v_f', 'v_cr', 'k_cr', 'delta', 'w', 's']
    b = {'v_f': (0.8 * v_obs.max(), 1.5 * v_obs.max()), 'v_cr': (0.5, v_obs.max()),
         'k_cr': (k.min() + 5, k.max()), 'delta': (0.2, 8.0), 'w': (0.5, 100.0), 's': (0.0, 1.0)}
    if bounds:
        b.update(bounds)
    de_args = dict(seed=seed, tol=1e-8, polish=True)
    de_args.update(de_kw)
    res = differential_evolution(_nrmse_wu, [b[n] for n in names], args=(k, q_obs, v_obs, mono_tol), **de_args)
    v_f, v_cr, k_cr, delta, w, s = res.x

    q_mod, v_mod, k_j = wu_fd(k, v_f, v_cr, k_cr, delta, w, s)
    kk = np.linspace(0, k_j, 5001)
    q_fine = wu_fd(kk, v_f, v_cr, k_cr, delta, w, s)[0]
    i_max = int(np.argmax(q_fine))
    rmse_q = np.sqrt(np.mean((q_mod - q_obs) ** 2))
    rmse_v = np.sqrt(np.mean((v_mod - v_obs) ** 2))
    r2 = lambda y, yh: 1.0 - np.sum((y - yh) ** 2) / np.sum((y - y.mean()) ** 2)
    return dict(v_f=float(v_f), v_cr=float(v_cr), k_cr=float(k_cr), delta=float(delta),
                w=float(w), s=float(s), k_j=float(k_j),
                q_cap=float(q_fine[i_max]), k_at_cap=float(kk[i_max]),
                q_ff_at_kcr=float(k_cr * v_cr), q_cg_at_kcr=float((1 - s) * k_cr * v_cr),
                ff_drawdown=ff_drawdown(v_f, v_cr, k_cr, delta),
                nrmse_q=float(rmse_q / q_obs.mean()), nrmse_v=float(rmse_v / v_obs.mean()),
                nrmse_total=float(res.fun), r2_q=float(r2(q_obs, q_mod)), r2_v=float(r2(v_obs, v_mod)),
                n_bins=int(len(d)))


def summarize_wu(p, unit='bik', per='m'):
    print(f"Free-flow speed v_f        : {p['v_f']:.2f} km/h")
    print(f"Speed at k_cr v_cr         : {p['v_cr']:.2f} km/h")
    print(f"Free-flow shape delta      : {p['delta']:.3f}")
    print(f"Critical density k_cr      : {p['k_cr']:.1f} {unit}/km/{per}")
    print(f"Backward wave speed w      : {p['w']:.2f} km/h")
    print(f"Jam density k_j            : {p['k_j']:.1f} {unit}/km/{per}")
    print(f"Capacity q_cap (at k={p['k_at_cap']:.1f}) : {p['q_cap']:.0f} {unit}/h/{per}")
    print(f"Free-flow q at k_cr        : {p['q_ff_at_kcr']:.0f} {unit}/h/{per}")
    print(f"Congested q at k_cr        : {p['q_cg_at_kcr']:.0f} {unit}/h/{per}")
    print(f"Capacity drop s            : {100 * p['s']:.1f} %")
    print(f"NRMSE flow / speed         : {p['nrmse_q']:.3f} / {p['nrmse_v']:.3f}   "
          f"(R2 {p['r2_q']:.3f} / {p['r2_v']:.3f}, {p['n_bins']} bins)")


# --------------------------------------------------------------------------- #
# Model dispatch: bikes -> Wu FD, vehicles -> exponential FD
# --------------------------------------------------------------------------- #
FD_MODEL = {'bikes': 'wu', 'vehicles': 'exp'}


def calibrate_fd(agg, model, **kw):
    if model == 'wu':
        p = calibrate_wu(agg, **kw)
    elif model == 'exp':
        p = calibrate_exp_fd(agg, **kw)
    else:
        raise ValueError(f"unknown FD model '{model}' (use 'wu' or 'exp')")
    p['model'] = model
    return p


def fd_curve_segments(p, k_max):
    """[(k, q, v), ...] of the fitted FD up to k_max; Wu is split at k_cr so a capacity drop shows."""
    if p['model'] == 'wu':
        k_ff = np.linspace(0, p['k_cr'], 200)
        k_cg = np.linspace(p['k_cr'] + 1e-6, min(k_max, p['k_j']), 200)
        segs = []
        for kk in (k_ff, k_cg):
            q, v, _ = wu_fd(kk, p['v_f'], p['v_cr'], p['k_cr'], p['delta'], p['w'], p['s'])
            segs.append((kk, q, v))
        return segs
    kk = np.linspace(0, k_max, 300)
    q, v = exp_fd(kk, p['v_f'], p['alpha'], p['k_crit'])
    return [(kk, q, v)]


def summarize_fd(p, v_type):
    if p['model'] == 'wu':
        summarize_wu(p, 'bik', 'm')
    else:
        summarize_exp_fd(p, 'veh', 'lane')

# --------------------------------------------------------------------------- #
# ENTRY POINT
# --------------------------------------------------------------------------- #
def compute_fundamental_diagram(look_ahead, dt, min_samples=5, plotting=False, calibrate=False, fit_kwargs=None):
    pfd_df_all = None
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
            
            if v_type == 'bikes':
                suspects = find_id_switch_suspects(agents_lane_dict, dt=dt, window_s=0.5, jump_min=1.0, pair_tol=0.5, pos_key="pos_lon")
                siv = suspect_intervals(suspects, margin_s=1.0, merge_gap_s=5.0)
            else:
                siv = None
            episodes = extract_all_episodes(agents_lane_dict, v_type, look_ahead, standstill, reverse_parking_agents, dt, min_samples, suspect_intervals=siv)
            pfd_df = compute_episode_pseudostates(episodes, dt, v_type)
            if v_type == 'bikes':
                pfd_df = filter_consistent_states(pfd_df, min_samples=10, max_range=30.0, dt=dt)
            else:
                pfd_df = filter_consistent_states(pfd_df, min_samples=20, max_range=30.0, dt=dt)
            pfd_df['date'] = date
            pfd_df['timeslot'] = time_slot
            if pfd_df_all is None:
                pfd_df_all = pfd_df.copy()
            else:
                pfd_df_all = pd.concat([pfd_df_all, pfd_df], ignore_index=True)

            
            # title = f"{segment_bound}, lane width {lane_width}, {date} {time_slot}"
            # fig, ax = plt.subplots(figsize=(11, 5))
            # plot_standstill_spacetime(agents_lane_dict, standstill, stop_line, title, ax, flagged=siv)
            # fig.tight_layout()

    if v_type == 'bikes':
        agg_df = aggregate_fd(pfd_df_all, 300, 2.0, 50)
    elif v_type == 'vehicles':
        agg_df = aggregate_fd(pfd_df_all, 140, 2.0, 100)

    fd_params = None
    if calibrate:
        model = FD_MODEL[v_type]
        try:
            fd_params = calibrate_fd(agg_df, model, **(fit_kwargs or {}))
            print(f"{model.upper()} FD calibration ({segment_bound}, {v_type}):")
            summarize_fd(fd_params, v_type)
        except Exception as e:                      # keep pfd_df_all / agg_df even if the fit fails
            fd_params = {'model': model, 'error': f"{type(e).__name__}: {e}"}
            print(f"{model.upper()} FD calibration failed ({segment_bound}, {v_type}): {fd_params['error']}")
    fit_ok = fd_params is not None and 'error' not in fd_params

    if plotting:
        bik = v_type == 'bikes'
        unit, per = ('bik', 'm') if bik else ('veh', 'lane')
        fig, axs = plt.subplots(1, 2, figsize=(8, 4))
        axs[0].scatter(agg_df['Density_Bin'], agg_df['Flow_mean'], label="Aggregated")
        axs[0].set(xlabel=f'Density ({unit}/km/{per})', ylabel=f'Flow ({unit}/h/{per})',
                   ylim=[0, 2500 if bik else 2000], xlim=[0, 300 if bik else 140])
        axs[1].scatter(agg_df['Density_Bin'], agg_df['Speed_mean'], label="Aggregated")
        axs[1].set(xlabel=f'Density ({unit}/km/{per})', ylabel='Speed (km/h)',
                   ylim=[0, 30 if bik else 50], xlim=[0, 300 if bik else 140])
        if fd_params is not None and fit_ok:
            p = fd_params
            k_ref = p['k_cr'] if p['model'] == 'wu' else p['k_crit']
            for n, (kk, q_fit, v_fit) in enumerate(fd_curve_segments(p, 300 if bik else 140)):
                axs[0].plot(kk, q_fit, 'r-', lw=1.5, label=f"{p['model'].capitalize()} FD" if n == 0 else None)
                axs[1].plot(kk, v_fit, 'r-', lw=1.5, label=f"{p['model'].capitalize()} FD" if n == 0 else None)
            for ax in axs:
                ax.axvline(k_ref, color='gray', ls='--', lw=1)
                ax.legend()
            # axs[0].legend()
        fig.suptitle(segment_bound + (f", Bike Lane Width = {lane_width} m" if bik else f", Car lane {lane_id}"))
        fig.tight_layout()
        plt.show()

    if calibrate:
        return pfd_df_all, agg_df, fd_params
    return pfd_df_all, agg_df


if __name__ == "__main__":
    print("Computing fundamental diagram...")
    if v_type == 'bikes':
        compute_fundamental_diagram(look_ahead=60, dt=0.1, min_samples=10, plotting=True, calibrate=True)
    elif v_type == 'vehicles':
        compute_fundamental_diagram(look_ahead=100, dt=0.1, min_samples=10, plotting=True, calibrate=True, fit_kwargs={'bounds': {'k_crit': (1, 120)}})