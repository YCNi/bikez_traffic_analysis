"""
Batch runner for bfd.py: runs the fundamental-diagram computation for several
locations / segments / dates without touching config.py or bfd.py.

How it works
------------
config.py computes everything at import time (registry, stop line, output_directory,
lane_width), so each job runs in its own fresh Python process. The worker reads the
text of config.py, replaces ONLY the top-level assignments of the variables listed in
the job (location, v_type, dates, ...), executes it as the module `config`, and then
imports and calls bfd.compute_fundamental_diagram(..., plotting=False) and uses its
returned (pseudo-states, aggregated FD). Variables a job does not list keep
the value they have in config.py. Nothing on disk is modified.

Per job it saves next to the other outputs (config.output_directory):
    bfd_pfd_B{B}.pkl   all pseudo-states (after the consistency filter)
    bfd_agg_B{B}.csv   density-binned flow / speed
    bfd_fit_B{B}.json        calibrated FD parameters (Wu FD for bikes, exponential FD for vehicles)
    bfd_fitcurve_B{B}.csv    the fitted curve (Density, Flow, Speed; Wu has 2 segments: free-flow / congested)
and a log in ./output/overall_bfd/bfd_batch_logs/. A summary table is printed and written to
./output/overall_bfd/bfd_batch_summary.csv.
The FD calibration (bfd.calibrate_fd) is run on the aggregated FD of every job; a failed fit does not fail
the job (the error is stored in the fit_error column). Fit parameters are added to the summary table
(columns fit_*: fit_model, fit_v_f, fit_k_cr, fit_q_cap, fit_alpha, ... - empty where a model has no such
parameter) and the fitted curve is drawn in red over the points in the panel figures.
B is the density band hard-coded in bfd.py (filter_consistent_states); MAX_RANGE below must be
set to the same value, it is only used in file names.

Panel figures
-------------
After the jobs finish, one figure per quantity is drawn with one subplot per successful
job (letters (a), (b), ... follow the order of JOBS) and saved in OUT_DIR
(./output/overall_bfd/):
    bfd_panel_Flow_{vtype}_B{B}.png    flow  vs density
    bfd_panel_Speed_{vtype}_B{B}.png   speed vs density
    bfd_panel_FlowSpeed_{vtype}_B{B}.png  both joined: one column per location, flow (top) and
                                       speed (bottom) share the density axis
The y-axis is shared: label and tick labels only on the first column.
All panel figures are 16 cm wide (single-column A4) with fixed font sizes, independent of
--ncols; only the height changes with the number of rows.
({vtype} = bikes or vehicles; jobs of each type get their own figure, letters restart.)
Legend (Aggregated / fitted FD) is drawn in the first subplot of each figure (flow axis and speed axis).
Subplot title = segment_bound + lane (bikes: 'Bike lane width 2.5 m', vehicles: 'Car lane 1').
Units: bikes bik/km/m and bik/h/m, vehicles veh/km/lane and veh/h/lane.
Not command-line options (edit the script): FIT_KWARGS / K_MAX (calibration options, density range of the curve); FLOW_LIM / SPEED_LIM / DENSITY_LIM (axis limits); OUT_DIR (folder for panels and logs); the subplot order
(order of JOBS); which figures are drawn (the loop in make_panels); FIG_W_IN / FS_* (size and fonts).

Usage
-----
    python overall_bfd.py                     # run every job in JOBS, then draw the panels
    python overall_bfd.py --workers 4         # up to 4 jobs in parallel (no effect on plots)
    python overall_bfd.py --only loc13        # only jobs whose name contains 'loc13'
                                              #   (the panel then shows only those jobs)
    python overall_bfd.py --jobs jobs.json    # jobs from a JSON list instead of JOBS
    python overall_bfd.py --dry-run           # list the jobs and exit

    python overall_bfd.py --panel-only        # skip the runs; redraw the panels from the last
                                              #   output/overall_bfd/bfd_batch_summary.csv
    python overall_bfd.py --ncols 2           # subplot columns of the panel figure (default 3)
    python overall_bfd.py --no-lane-in-title  # subplot title = segment_bound only
    python overall_bfd.py --no-calibrate      # skip the FD calibration (faster, no fit columns / curves)
    python overall_bfd.py --no-fit-curve      # panels without the fitted curve
"""
import argparse
import concurrent.futures as cf
import json
import os
import re
import subprocess
import sys
import time
import traceback
import types
from pathlib import Path

# --------------------------------------------------------------------------- #
# EDIT HERE
# --------------------------------------------------------------------------- #
MAX_RANGE = 30.0      # density band B used in bfd.py (hard-coded there); ONLY used in output file names
MIN_SAMPLES = 10      # min_samples passed to compute_fundamental_diagram (as in bfd.py __main__)
DT = 0.1
LOOK_AHEAD = {'bikes': 60, 'vehicles': 100}   # as in bfd.py __main__
K_MAX = {'bikes': 300, 'vehicles': 140}       # max density of the aggregated FD / fitted curve (as in bfd.py)
FIT_KWARGS = {'bikes': {'bounds': {'w': (6, 35)}},                    # passed to bfd.calibrate_fd (Wu FD for bikes)
              'vehicles': {'bounds': {'k_crit': (1, 120)}}}   # exponential FD, as in bfd.py __main__

# Only list the config variables that change; others keep their config.py value.
JOBS = [
    # # BIKES
    # dict(location=13, v_type='bikes', dates=['2025-09-30'], time_slots=['PM1', 'PM2', 'PM3'],
    #      segment='BaslerstrW', bound='EB', intersection_type='signalized', lane_id='b'),
    # dict(location=13, v_type='bikes', dates=['2025-09-30'], time_slots=['PM1', 'PM2', 'PM3'],
    #      segment='BaslerstrE', bound='WB', intersection_type='signalized', lane_id='b'),
    # dict(location=10, v_type='bikes', dates=['2025-09-30'], time_slots=['AM1','AM2','AM3','AM4','AM5','AM6'],
    #      segment='BirmensdorferstrW', bound='EB', intersection_type='signalized', lane_id='b'),
    # dict(location=8, v_type='bikes', dates=['2025-09-29'], time_slots=['PM1','PM2','PM3','PM4','PM5','PM6'],
    #      segment='Duttweilerbr', bound='SB', intersection_type='signalized', lane_id='b'),
    # dict(location=2, v_type='bikes', dates=['2025-06-16','2025-06-17'], 
    #      time_slots=['AM1','AM2','AM3','AM4','AM5','AM6','PM1','PM2','PM3','PM4','PM5','PM6'],
    #      segment='Lagerstr', bound='EB', intersection_type='signalized', lane_id='b'),

    # VEHICLES
    dict(location=10, v_type='vehicles', dates=['2025-09-30'], time_slots=['AM1','AM2','AM3','AM4','AM5','AM6'],
         segment='BirmensdorferstrW', bound='EB', intersection_type='signalized', lane_id=1),
    dict(location=6, v_type='vehicles', dates=['2025-09-29'], time_slots=['AM1','AM2','AM3','AM4','AM5','AM6'],
         segment='Burklipl_Quaibr', bound='WB', intersection_type='signalized', lane_id=2),
    dict(location=6, v_type='vehicles', dates=['2025-09-29'], time_slots=['AM1','AM2','AM3','AM4','AM5','AM6'],
         segment='Burklipl_Quaibr', bound='WB', intersection_type='signalized', lane_id=3),
    dict(location=3, v_type='vehicles', dates=['2025-06-16','2025-06-17'], 
         time_slots=['AM1','AM2','AM3','AM4','AM5','AM6','PM1','PM2','PM3','PM4','PM5','PM6'],
         segment='Gessnerbr', bound='EB', intersection_type='signalized', lane_id=1),
]

CONFIG_KEYS = ['location', 'v_type', 'dates', 'time_slots', 'segment', 'bound',
               'intersection_type', 'lane_id']
MARK = '@@RESULT@@'
OUT_DIR = Path('output') / 'overall_bfd'   # panel figures + logs go here (relative to where you run the script)


def job_name(job):
    return (f"loc{job.get('location', 'cfg')}_{job.get('v_type', 'cfg')}_"
            f"{job.get('segment', 'cfg')}_{job.get('bound', 'cfg')}_lane{job.get('lane_id', 'cfg')}")


# --------------------------------------------------------------------------- #
# WORKER (runs in its own process)
# --------------------------------------------------------------------------- #
def load_patched_config(src_dir, overrides):
    src_path = Path(src_dir) / 'config.py'
    src = src_path.read_text(encoding='utf-8')
    for key, value in overrides.items():
        if key not in CONFIG_KEYS:
            raise ValueError(f"'{key}' is not a config variable this runner overrides: {CONFIG_KEYS}")
        src, n = re.subn(rf'^{key}\s*=(?!=).*$', f'{key} = {value!r}', src, count=1, flags=re.M)
        if n != 1:
            raise ValueError(f"could not find a top-level '{key} = ...' line in config.py")
    cfg = types.ModuleType('config')
    cfg.__file__ = str(src_path)
    exec(compile(src, str(src_path), 'exec'), cfg.__dict__)
    sys.modules['config'] = cfg
    return cfg


def worker(payload):
    src_dir = str(Path(payload['src_dir']).resolve())
    os.chdir(src_dir)
    sys.path.insert(0, src_dir)
    os.environ['MPLBACKEND'] = 'Agg'                 # plt.show() becomes a no-op

    cfg = load_patched_config(src_dir, payload['job'])
    import bfd                                        # imports `config` -> our patched module

    t0 = time.time()
    out_ = bfd.compute_fundamental_diagram(look_ahead=payload['look_ahead'][cfg.v_type],
                                           dt=payload['dt'], min_samples=payload['min_samples'],
                                           plotting=False, calibrate=payload['calibrate'],
                                           fit_kwargs=payload['fit_kwargs'][cfg.v_type])
    pfd, agg = out_[:2]
    fit = out_[2] if payload['calibrate'] else None      # fit params, {'error': ...} or None

    tag = f"B{payload['max_range']:g}"
    out = cfg.output_directory                        # same string-concatenation style as bfd.py
    pfd.to_pickle(out + f'bfd_pfd_{tag}.pkl')
    agg.to_csv(out + f'bfd_agg_{tag}.csv', index=False)
    peak = agg.loc[agg['Flow_mean'].idxmax()]
    res = dict(status='ok', out_dir=out, agg_file=out + f'bfd_agg_{tag}.csv',
               segment_bound=cfg.segment_bound, v_type=cfg.v_type, lane_id=str(cfg.lane_id),
               n_pfd=int(len(pfd)), n_bins=int(len(agg)),
               peak_flow=round(float(peak['Flow_mean']), 1), peak_density=float(peak['Density_Bin']),
               lane_width=float(cfg.lane_width))
    res.update(save_fit(bfd, fit, cfg, payload, out, tag))
    res['seconds'] = round(time.time() - t0, 1)
    return res


def save_fit(bfd, p, cfg, payload, out, tag):
    """Save the fit (json + curve csv) and return its `fit_*` summary columns."""
    import pandas as pd
    if p is None:
        return {}
    if 'error' in p:
        return dict(fit_error=p['error'])
    segs = bfd.fd_curve_segments(p, payload['k_max'][cfg.v_type])
    curve = pd.concat([pd.DataFrame(dict(segment=n, Density=k, Flow=q, Speed=v))
                       for n, (k, q, v) in enumerate(segs)], ignore_index=True)
    curve.to_csv(out + f'bfd_fitcurve_{tag}.csv', index=False)
    with open(out + f'bfd_fit_{tag}.json', 'w', encoding='utf-8') as fh:
        json.dump(p, fh, indent=2)
    flat = dict(p)
    if 'k_crit' in flat:                                   # same column for both models
        flat['k_cr'] = flat.pop('k_crit')
    row = {f'fit_{key}': val for key, val in flat.items()}
    row['fit_curve_file'] = out + f'bfd_fitcurve_{tag}.csv'
    return row


# --------------------------------------------------------------------------- #
# PANEL PLOT
# --------------------------------------------------------------------------- #
# Figure size / fonts are fixed for a single-column A4 layout (16 cm text width) and do not
# depend on the number of columns; only the figure height grows with the number of rows.
FIG_W_IN = 18 / 2.54                 # 16 cm
FS_LABEL, FS_TICK, FS_TITLE, FS_LETTER = 7, 6, 6.5, 8
COLORS = {'Flow': 'C0', 'Speed': 'C1'}   # same colour per quantity in all figures
FIT_COLOR = 'C3'                         # fitted FD curve
# # BIKES
# FLOW_LIM = [0, 2500]                     # y-limits of the flow panels  [bik/h/m]
# SPEED_LIM = [0, 30]                      # y-limits of the speed panels [km/h]
# DENSITY_LIM = [0, 300]                   # x-limits of the density panels [bik/km/m]
# VEHICLES
FLOW_LIM = [0, 2000]                     # y-limits of the flow panels  [veh/h/lane]
SPEED_LIM = [0, 50]                      # y-limits of the speed panels [km/h]
DENSITY_LIM = [0, 140]                   # x-limits of the density panels [veh/km/lane]


def panel_title(r, with_lane=True):
    """segment_bound + lane type (Bike lane width .. m / Car lane N), on two lines."""
    if not with_lane:
        return r['segment_bound']
    lane = f"Bike lane width {r['lane_width']:g} m" if r['v_type'] == 'bikes' else f"Car lane {r['lane_id']}"
    return f"{r['segment_bound']}\n{lane}"


def draw_fit(ax, r, quantity, label=None):
    """Fitted FD curve of a job (saved by the worker) in `ax`; silently nothing if there is none."""
    import pandas as pd
    f = r.get('fit_curve_file')
    if not isinstance(f, str) or not Path(f).exists():
        return
    curve = pd.read_csv(f)
    for n, (_, seg) in enumerate(curve.groupby('segment')):  # Wu: free-flow and congested branch
        ax.plot(seg['Density'], seg[quantity], '-', color=FIT_COLOR, lw=1.0,
                label=label if n == 0 else None)


def plot_panel(ax, r, quantity='Flow', with_lane=True, show_title=True, show_xlabel=True,
               show_ylabel=True, show_fit=True, legend=False):
    """One location's FD (density-binned mean) in `ax`; r = one result row of a job."""
    import pandas as pd
    from matplotlib.ticker import MaxNLocator
    agg = pd.read_csv(r['agg_file'])
    bik = r['v_type'] == 'bikes'
    unit = 'bik' if bik else 'veh'
    dens_unit = f'{unit}/km/m' if bik else f'{unit}/km/lane'
    ylab = {'Flow': f'Flow ({unit}/h/m)' if bik else f'Flow ({unit}/h/lane)',
            'Speed': 'Speed (km/h)'}[quantity]

    ax.plot(agg['Density_Bin'], agg[f'{quantity}_mean'], marker='o', ls='none', ms=2.5,
            color=COLORS[quantity], label='Aggregated')
    if show_fit:
        model = r.get('fit_model')
        draw_fit(ax, r, quantity, label=f"{model.capitalize()} FD" if isinstance(model, str) else 'Fitted FD')
        k_cr = r.get('fit_k_cr')
        if pd.notna(k_cr):                           # no line if the fit failed / was skipped
            ax.axvline(k_cr, color='gray', ls='--', lw=0.8)
    if show_xlabel:
        ax.set_xlabel(f'Density ({dens_unit})', fontsize=FS_LABEL)
    if show_ylabel:
        ax.set_ylabel(ylab, fontsize=FS_LABEL)
    ax.set_xlim(DENSITY_LIM)
    ax.set_ylim(FLOW_LIM if quantity == 'Flow' else SPEED_LIM)
    ax.locator_params(axis='y', nbins=5)
    ax.xaxis.set_major_locator(MaxNLocator(nbins=4, steps=[1, 2, 4, 5, 10]))
    ax.tick_params(labelsize=FS_TICK, length=2, pad=1.5)
    ax.grid(alpha=0.3)
    if show_title:
        ax.set_title(panel_title(r, with_lane), fontsize=FS_TITLE, pad=3)
    if legend:
        ax.legend(loc='best', fontsize=FS_TICK, frameon=True, handletextpad=0.3, borderpad=0.2)


def _letter(k):
    return chr(ord('a') + k) if k < 26 else str(k + 1)


def _grid(n, ncols):
    import math
    ncols = min(ncols, n)
    return ncols, math.ceil(n / ncols)


def plot_all_panel(results, quantity='Flow', ncols=3, with_lane=True, tag='B30', save_dir=OUT_DIR,
                   show_fit=True):
    """Successful jobs of ONE v_type, one quantity ('Flow'/'Speed'), one subplot per job.
    quantity='both' -> joint figure: every location is a column with flow on top and speed
    below, sharing the density axis, so the two plots of a location are visibly paired."""
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    ok = [r for r in results if r.get('status') == 'ok']
    if not ok:
        print('no successful jobs to plot'); return None
    vtype = ok[0]['v_type']
    assert all(r['v_type'] == vtype for r in ok), 'plot_all_panel: one v_type per figure'
    ncols, nrows = _grid(len(ok), ncols)
    col_w = FIG_W_IN / ncols                       # approx. width of one column [in]
    n_lines = 2 if with_lane else 1               # title lines

    letters = []                                   # (axes, letter) pairs, placed after layout
    if quantity != 'both':
        row_h = 0.78 * col_w + 0.35 + 0.12 * n_lines   # axes + xlabel/ticks + title
        fig, axs = plt.subplots(nrows, ncols, figsize=(FIG_W_IN, nrows * row_h),
                                squeeze=False, layout='constrained', sharey=True)
        for k, (ax, r) in enumerate(zip(axs.ravel(), ok)):
            plot_panel(ax, r, quantity, with_lane, show_ylabel=(k % ncols == 0), show_fit=show_fit,
                       legend=(k == 0))
            letters.append((ax, _letter(k)))
        for ax in axs.ravel()[len(ok):]:
            ax.set_visible(False)
    else:
        blk_h = 2 * 0.62 * col_w + 0.40 + 0.12 * n_lines + 0.10
        fig, axs = plt.subplots(2 * nrows, ncols, figsize=(FIG_W_IN, nrows * blk_h),
                                squeeze=False, layout='constrained', sharey='row')
        for k, r in enumerate(ok):
            br, c = divmod(k, ncols)
            top, bot = axs[2 * br, c], axs[2 * br + 1, c]
            top.sharex(bot)                        # same density axis for the pair
            plot_panel(top, r, 'Flow', with_lane, show_title=True, show_xlabel=False,
                       show_ylabel=(c == 0), show_fit=show_fit, legend=(k == 0))
            letters.append((top, _letter(k)))
            plot_panel(bot, r, 'Speed', with_lane, show_title=False, show_xlabel=True,
                       show_ylabel=(c == 0), show_fit=show_fit, legend=(k == 0))
            top.tick_params(labelbottom=False)
        for k in range(len(ok), nrows * ncols):    # unused cells
            br, c = divmod(k, ncols)
            axs[2 * br, c].set_visible(False); axs[2 * br + 1, c].set_visible(False)

    fig.get_layout_engine().set(w_pad=0.03, h_pad=0.05)   # small pads: gaps are only as wide as needed
    # panel letters, original style: plain text, at the top (y = 0.96) and to the LEFT of the
    # y-axis decoration of each axes (tick labels + y-label in the first column, just the
    # axes edge in the others), outside the frame. The layout then makes room for them.
    fig.canvas.draw()
    rend = fig.canvas.get_renderer()
    dpi = fig.dpi
    for ax, letter in letters:
        bb = ax.yaxis.get_tightbbox(rend)
        left_px = max(0.0, ax.bbox.x0 - bb.x0) if bb is not None else 0.0   # tick labels + y-label
        off_pt = left_px / dpi * 72 + 10            # was 3 originally
        ax.annotate(f"({letter})", xy=(0, 0.96), xycoords='axes fraction', xytext=(-off_pt, 0),
                    textcoords='offset points', fontsize=FS_LETTER, ha='right', va='bottom')
    # titles can be wider than their (narrow) axes: reserve room at the right edge so the last
    # column's title is not cut off
    fig.canvas.draw()
    right = max((ax.title.get_window_extent(rend).x1 for ax in fig.axes
                 if ax.get_visible() and ax.title.get_text()), default=0)
    overflow = max(0.0, right - fig.bbox.x1) / fig.bbox.width
    if overflow > 0:
        fig.get_layout_engine().set(rect=(0, 0, 1 - overflow - 0.01, 1))
    Path(save_dir).mkdir(parents=True, exist_ok=True)
    name = {'Flow': 'Flow', 'Speed': 'Speed', 'both': 'FlowSpeed'}[quantity]
    # png
    fname = str(Path(save_dir) / f'bfd_panel_{name}_{vtype}_{tag}.png')
    fig.savefig(fname, dpi=300)
    # pdf
    fname = str(Path(save_dir) / f'bfd_panel_{name}_{vtype}_{tag}.pdf')
    fig.savefig(fname, dpi=300)
    plt.close(fig)
    return fname


# --------------------------------------------------------------------------- #
# DRIVER
# --------------------------------------------------------------------------- #
def run_job(job, args):
    name = job_name(job)
    payload = dict(job=job, src_dir=args.src_dir, max_range=MAX_RANGE, dt=DT,
                   min_samples=MIN_SAMPLES, look_ahead=LOOK_AHEAD, k_max=K_MAX,
                   calibrate=not args.no_calibrate, fit_kwargs=FIT_KWARGS)
    log_dir = OUT_DIR / 'bfd_batch_logs'; log_dir.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    proc = subprocess.run([sys.executable, str(Path(__file__).resolve()), '--worker'],
                          input=json.dumps(payload), capture_output=True, text=True)
    (log_dir / f'{name}.log').write_text(proc.stdout + '\n--- stderr ---\n' + proc.stderr, encoding='utf-8')
    result = None
    for line in proc.stdout.splitlines():
        if line.startswith(MARK):
            result = json.loads(line[len(MARK):])
    if proc.returncode != 0 or result is None:
        err = (proc.stderr.strip().splitlines() or ['unknown error'])[-1]
        result = dict(status='FAILED', error=err)
    result.update(job=name, wall_s=round(time.time() - t0, 1))
    return result


def make_panels(results, args):
    ok = [r for r in results if r.get('status') == 'ok']
    for vt in dict.fromkeys(r['v_type'] for r in ok):          # one figure set per v_type
        group = [r for r in ok if r['v_type'] == vt]
        for q in ('Flow', 'Speed', 'both'):
            f = plot_all_panel(group, q, args.ncols, not args.no_lane_in_title,
                               tag=f'B{MAX_RANGE:g}', show_fit=not args.no_fit_curve)
            if f:
                print('panel saved:', f)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--worker', action='store_true', help=argparse.SUPPRESS)
    ap.add_argument('--src-dir', default=str(Path(__file__).resolve().parent),
                    help='folder with config.py, bfd.py, id_switch.py (default: this script\'s folder)')
    ap.add_argument('--jobs', help='JSON file with a list of job dicts (replaces JOBS)')
    ap.add_argument('--only', help='run only jobs whose name contains this text')
    ap.add_argument('--workers', type=int, default=1, help='jobs to run in parallel')
    ap.add_argument('--dry-run', action='store_true')
    ap.add_argument('--panel-only', action='store_true',
                    help='skip the runs; rebuild the panels from output/overall_bfd/bfd_batch_summary.csv')
    ap.add_argument('--ncols', type=int, default=3, help='subplot columns of the panel figure')
    ap.add_argument('--no-lane-in-title', action='store_true', help='subplot title = segment_bound only')
    ap.add_argument('--no-calibrate', action='store_true', help='skip the FD calibration of every job')
    ap.add_argument('--no-fit-curve', action='store_true', help='panels without the fitted FD curve')
    args = ap.parse_args()

    if args.worker:                                   # child process
        payload = json.loads(sys.stdin.read())
        try:
            print(MARK + json.dumps(worker(payload)))
        except Exception:
            traceback.print_exc()
            sys.exit(1)
        return

    if args.panel_only:
        import pandas as pd
        results = pd.read_csv(OUT_DIR / 'bfd_batch_summary.csv', dtype={'lane_id': str}).to_dict('records')
        make_panels(results, args)
        return

    jobs = json.load(open(args.jobs)) if args.jobs else JOBS
    if args.only:
        jobs = [j for j in jobs if args.only in job_name(j)]
    print(f'{len(jobs)} job(s), B = {MAX_RANGE:g}, workers = {args.workers}')
    for j in jobs:
        print('  ', job_name(j))
    if args.dry_run or not jobs:
        return

    with cf.ThreadPoolExecutor(max_workers=args.workers) as ex:
        results = list(ex.map(lambda j: run_job(j, args), jobs))

    import pandas as pd
    df = pd.DataFrame(results)
    fit_cols = ['fit_model', 'fit_v_f', 'fit_k_cr', 'fit_q_cap', 'fit_k_at_cap', 'fit_alpha', 'fit_v_cr', 'fit_delta',
                'fit_w', 'fit_s', 'fit_k_j', 'fit_v_cap', 'fit_q_ff_at_kcr', 'fit_q_cg_at_kcr',
                'fit_nrmse_q', 'fit_nrmse_v', 'fit_r2_q', 'fit_r2_v', 'fit_n_bins', 'fit_error', 'fit_curve_file']
    cols = [c for c in ['job', 'status', 'segment_bound', 'v_type', 'lane_id', 'agg_file', 'n_pfd', 'n_bins', 'peak_flow', 'peak_density', 'lane_width']
            + fit_cols + ['wall_s', 'out_dir', 'error'] if c in df.columns]
    df = df[cols]
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT_DIR / 'bfd_batch_summary.csv', index=False)
    print('\n' + df.drop(columns=[c for c in ['agg_file', 'out_dir', 'fit_curve_file'] if c in df.columns]).to_string(index=False))
    make_panels(results, args)
    n_fail = int((df['status'] != 'ok').sum())
    if n_fail:
        print(f'\n{n_fail} job(s) failed - see {OUT_DIR}/bfd_batch_logs/<job>.log')
        sys.exit(1)


if __name__ == '__main__':
    main()