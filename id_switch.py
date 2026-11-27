"""
Detection of suspected tracking-ID switches (two agents exchanging positions).

Works on the RAW longitudinal position (pos_lon), before smoothing: the moving
average turns a position jump into a ~1 s ramp that is easy to mistake for motion.

A swap between agents A and B around frame f is accepted when
  1. both agents show a position change of at least `jump_min` metres within a
     window of `window_s` seconds around f (events), and the events of A and B
     lie within `window_s` of each other, and
  2. the positions are exchanged: pos_A(after) ~ pos_B(before) and
     pos_B(after) ~ pos_A(before), within `pair_tol` metres
     (before / after = f -/+ window).
A speed threshold alone cannot do this: normal cycling at 6-7 m/s already gives
0.6-0.7 m per frame, similar to the steps inside a swap.
"""

import numpy as np
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection

def plot_standstill_spacetime(agents_dict, standstill, stop_line=None, title="",
                              ax=None, standstill_only=False, flagged=None):
    """Draw one space-time plot. Returns (ax, n_agents, n_standstill_agents).

    flagged : optional, drawn in magenta instead of red.
              - dict {agent_id: [(t_start, t_end), ...]} as returned by
                suspect_intervals(): only the part of a standstill period that
                lies inside the agent's suspect window is magenta (matches the
                time-local exclusion in extract_all_episodes).
              - any other iterable of agent ids: the agent's whole standstill
                periods are magenta.
    """
    if ax is None:
        _, ax = plt.subplots(figsize=(11, 5))

    windows = flagged if isinstance(flagged, dict) else None
    flagged_ids = set(flagged) if flagged is not None else set()
    grey, red, magenta, sus_traj = [], [], [], []
    standstill_ids = [i for i, p in standstill.items() if len(p) > 0]

    for aid, a in agents_dict.items():
        t = np.asarray(a['time'], dtype=float)
        x = np.asarray(a['smooth_pos_lon'], dtype=float)
        if len(t) < 2:
            continue
        if not standstill_only:
            grey.append(np.column_stack([t, x]))
        # suspect windows of ANY flagged agent (standstill or not): thick
        # translucent magenta band on the trajectory, drawn below the lines
        if windows is not None:
            for (wa, wb) in windows.get(aid, ()):
                mw = (t >= wa) & (t <= wb)
                if mw.sum() >= 2:
                    sus_traj.append(np.column_stack([t[mw], x[mw]]))
        for (ts, te) in standstill.get(aid, []):
            m = (t >= ts) & (t <= te)
            if m.sum() < 2:
                continue
            tm, xm = t[m], x[m]
            if aid not in flagged_ids:
                red.append(np.column_stack([tm, xm]))
            elif windows is None:
                magenta.append(np.column_stack([tm, xm]))
            else:
                # split the period into runs inside / outside the suspect windows
                sus = np.array([is_suspect(windows, aid, tt) for tt in tm])
                cuts = np.flatnonzero(np.diff(sus.astype(int)) != 0) + 1
                for lo, hi in zip(np.r_[0, cuts], np.r_[cuts, len(tm)]):
                    hi_ext = min(hi + 1, len(tm))        # overlap one sample: no gaps
                    if hi_ext - lo >= 2:
                        (magenta if sus[lo] else red).append(
                            np.column_stack([tm[lo:hi_ext], xm[lo:hi_ext]]))

    if grey:
        ax.add_collection(LineCollection(grey, colors='0.7', linewidths=0.6,
                                         label='all agents'))
    if sus_traj:
        ax.add_collection(LineCollection(sus_traj, colors='m', linewidths=5,
                                         alpha=0.3, label='suspect window (ID switch)'))
    if red:
        ax.add_collection(LineCollection(red, colors='red', linewidths=1.6,
                                         label='standstill'))
    if magenta:
        ax.add_collection(LineCollection(magenta, colors='m', linewidths=1.6,
                                         label='standstill, suspected ID switch'))
    if stop_line is not None:
        ax.axhline(stop_line, color='k', ls='--', lw=1, label='stop line')

    ax.autoscale()
    ax.set_xlabel("Time (s)")
    ax.set_ylabel("Longitudinal position (m)")
    n_ss = len([i for i in standstill_ids if i in agents_dict])
    ax.set_title(f"{title}  |  {len(agents_dict)} agents, {n_ss} with standstill")
    ax.legend(loc='upper left', fontsize=8)
    ax.grid(alpha=0.3)
    return ax, len(agents_dict), n_ss


def _full_series(a, dt, key):
    f = np.rint(np.asarray(a['time'], float) / dt).astype(int)
    s = np.asarray(a[key], float)
    full = np.full(f[-1] - f[0] + 1, np.nan)
    full[f - f[0]] = s
    return f[0], full


def _events(f0, full, w, jump_min):
    """Clustered jump events: list of (frame, displacement over the window)."""
    if len(full) <= w:
        return []
    with np.errstate(invalid='ignore'):
        D = full[w:] - full[:-w]
        idx = np.flatnonzero(np.abs(D) >= jump_min)
    out = []
    if len(idx) == 0:
        return out
    groups = np.split(idx, np.flatnonzero(np.diff(idx) > w) + 1)
    for g in groups:
        k = g[np.argmax(np.abs(D[g]))]
        out.append((f0 + k + w // 2, float(D[k])))
    return out


def _at(f0, full, frame):
    i = frame - f0
    if 0 <= i < len(full):
        return full[i]
    return np.nan


def find_id_switch_suspects(agents_dict, dt=0.1, window_s=0.5, jump_min=1.0,
                            pair_tol=0.5, pos_key='pos_lon'):
    """
    Returns
    -------
    suspects : dict {agent_id: [(t_event_seconds, partner_id), ...]}
        Only agents with at least one confirmed swap.
    """
    w = int(round(window_s / dt))
    series, events = {}, []
    for aid, a in agents_dict.items():
        if len(a['time']) < 2 * w + 2:
            continue
        f0, full = _full_series(a, dt, pos_key)
        series[aid] = (f0, full)
        for fe, d in _events(f0, full, w, jump_min):
            events.append((fe, aid, d))
    events.sort()

    suspects = {}
    for n, (fa, A, dA) in enumerate(events):
        for fb, B, dB in events[n + 1:]:
            if fb - fa > w:
                break
            if B == A or dA * dB >= 0:
                continue
            f_mid = (fa + fb) // 2
            before, after = f_mid - w, f_mid + w
            sA0, sA1 = _at(*series[A], before), _at(*series[A], after)
            sB0, sB1 = _at(*series[B], before), _at(*series[B], after)
            if np.isnan([sA0, sA1, sB0, sB1]).any():
                continue
            if abs(sA1 - sB0) <= pair_tol and abs(sB1 - sA0) <= pair_tol:
                t = f_mid * dt
                suspects.setdefault(A, []).append((t, B))
                suspects.setdefault(B, []).append((t, A))
    return suspects


def suspect_intervals(suspects, margin_s=2.0, merge_gap_s=5.0):
    """
    Time windows in which an agent's identity is unreliable.

    Swap events of one agent that are closer than `merge_gap_s` are merged into
    one window; every window is padded by `margin_s` on both sides.

    Returns {agent_id: [(t_start, t_end), ...]} (sorted, non-overlapping).
    """
    out = {}
    for aid, ev in suspects.items():
        ts = sorted(t for t, _ in ev)
        wins = [[ts[0], ts[0]]]
        for t in ts[1:]:
            if t - wins[-1][1] <= merge_gap_s:
                wins[-1][1] = t
            else:
                wins.append([t, t])
        out[aid] = [(a - margin_s, b + margin_s) for a, b in wins]
    return out


def is_suspect(intervals, aid, t):
    """True if agent `aid` is inside one of its suspect windows at time t."""
    for a, b in intervals.get(aid, ()):
        if a <= t <= b:
            return True
    return False


def close_pair_metric(s, d, l_b=1.8, w_b=0.8):
    """|s|/(0.5*l_b) + |d|/(0.5*w_b); a pair is 'too close' (overlapping bikes) when < 1."""
    return np.abs(s) / (0.5 * l_b) + np.abs(d) / (0.5 * w_b)


def find_close_pairs(agents_dict, dt=0.1, l_b=1.8, w_b=0.8, thresh=1.0,
                     pos_key='smooth_pos_lon', lat_key='smooth_pos_lat',
                     min_duration_s=0.0):
    """
    Flag pairs of agents whose centres are so close that the bikes would overlap:
        |s|/(0.5*l_b) + |d|/(0.5*w_b) < thresh     (s: longitudinal gap, d: lateral offset)

    Returns
    -------
    events : list of dicts {a, b, t_start, t_end, min_metric}
        one entry per continuous episode of closeness of the pair (a < b).
    windows : dict {agent_id: [(t_start, t_end), ...]}   same format as
        suspect_intervals(), so is_suspect() can be used with it.
    """
    series = {}
    for aid, a in agents_dict.items():
        t = np.asarray(a['time'], float)
        if len(t) < 2:
            continue
        f = np.rint(t / dt).astype(int)
        n = f[-1] - f[0] + 1
        s = np.full(n, np.nan); l = np.full(n, np.nan)
        s[f - f[0]] = np.asarray(a[pos_key], float)
        l[f - f[0]] = np.asarray(a[lat_key], float)
        series[aid] = (f[0], f[-1], s, l)

    ids = sorted(series, key=lambda k: series[k][0])
    events, windows = [], {}
    for ii, A in enumerate(ids):
        fa0, fa1, sa, la = series[A]
        for B in ids[ii + 1:]:
            fb0, fb1, sb, lb = series[B]
            if fb0 > fa1:
                break                      # sorted by start: no later agent overlaps A
            lo, hi = max(fa0, fb0), min(fa1, fb1)
            if hi < lo:
                continue
            ds = sb[lo - fb0:hi - fb0 + 1] - sa[lo - fa0:hi - fa0 + 1]
            dl = lb[lo - fb0:hi - fb0 + 1] - la[lo - fa0:hi - fa0 + 1]
            with np.errstate(invalid='ignore'):
                met = close_pair_metric(ds, dl, l_b, w_b)
                close = met < thresh
            if not close.any():
                continue
            idx = np.flatnonzero(close)
            for g in np.split(idx, np.flatnonzero(np.diff(idx) > 1) + 1):
                t0, t1 = (lo + g[0]) * dt, (lo + g[-1]) * dt
                if t1 - t0 < min_duration_s:
                    continue
                a_, b_ = (A, B) if A < B else (B, A)
                events.append(dict(a=a_, b=b_, t_start=t0, t_end=t1,
                                   min_metric=float(np.nanmin(met[g]))))
                windows.setdefault(A, []).append((t0, t1))
                windows.setdefault(B, []).append((t0, t1))
    return events, windows