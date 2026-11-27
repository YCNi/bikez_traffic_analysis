"""
Runs response_time.py for every job in JOBS (prepare_feature.py is NOT re-run, its
pickles must exist) and plots the response-time distributions of bikes and vehicles
(empirical pdf + log-normal fit, one panel per v_type).

Each job runs in its own process: the worker patches the top-level assignments of
config.py in memory (nothing on disk is modified), runs it as the module `config`,
and calls response_time.analyze_response_times(). Its usual outputs (tau_values_all.pkl,
response_time_pdf.png, statistics_summary.json, ...) are written to the job's output folder.

Usage
-----
    python overall_rt.py                 # run all jobs, then plot
    python overall_rt.py --workers 4     # jobs in parallel
    python overall_rt.py --only loc13    # only jobs whose name contains 'loc13'
    python overall_rt.py --plot-only     # skip the runs, plot from the existing tau_values_all.pkl files
    python overall_rt.py --dry-run       # list the jobs and exit
    python overall_rt.py --no-show       # save the figure without opening a window
"""
import argparse
import concurrent.futures as cf
import json
import os
import pickle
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
DT = 0.1
MAX_DELAY_S = 5.0                              # must match response_time.py
MIN_SAMPLES = 40
COEFF_TYPE = "Spearman"
LOOK_AHEAD = {'bikes': 60, 'vehicles': 100}    # as in response_time.py __main__

bin_size = 0.1              # histogram bin width (s), = dt
fix_loc_zero = False        # True: 2-parameter log-normal (floc=0); False: free loc
drop_boundary_bins = True   # do not plot the empty bins at 0 s and max_delay_s

# Only list the config variables that change; others keep their config.py value.
JOBS = [
    # BIKES
    dict(location=13, v_type='bikes', dates=['2025-09-30'], time_slots=['PM1', 'PM2', 'PM3'],
         segment='BaslerstrW', bound='EB', intersection_type='signalized', lane_id='b'),
    dict(location=13, v_type='bikes', dates=['2025-09-30'], time_slots=['PM1', 'PM2', 'PM3'],
         segment='BaslerstrE', bound='WB', intersection_type='signalized', lane_id='b'),
    dict(location=10, v_type='bikes', dates=['2025-09-30'], time_slots=['AM1','AM2','AM3','AM4','AM5','AM6'],
         segment='BirmensdorferstrW', bound='EB', intersection_type='signalized', lane_id='b'),
    dict(location=8, v_type='bikes', dates=['2025-09-29'], time_slots=['PM1','PM2','PM3','PM4','PM5','PM6'],
         segment='Duttweilerbr', bound='SB', intersection_type='signalized', lane_id='b'),
    dict(location=2, v_type='bikes', dates=['2025-06-16','2025-06-17'],
         time_slots=['AM1','AM2','AM3','AM4','AM5','AM6','PM1','PM2','PM3','PM4','PM5','PM6'],
         segment='Lagerstr', bound='EB', intersection_type='signalized', lane_id='b'),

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
OUT_DIR = Path('output') / 'overall_response_time'   # figure + logs (relative to where you run the script)


def job_name(job):
    return (f"loc{job.get('location', 'cfg')}_{job.get('v_type', 'cfg')}_"
            f"{job.get('segment', 'cfg')}_{job.get('bound', 'cfg')}_lane{job.get('lane_id', 'cfg')}")


def tau_file(job, src_dir):
    """Where config.py's output_directory puts tau_values_all.pkl for this job."""
    lane = 'b' if job['lane_id'] == 'b' else repr(job['lane_id'])
    return (Path(src_dir) / 'output' / f"location{job['location']}" / job['v_type'] /
            f"{job['segment']}_{job['bound']}" / f"lane_{lane}" / 'tau_values_all.pkl')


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


def ensure_statistics_summary(cfg):
    """response_time.py reads statistics_summary.json; create it like config.py's __main__ if missing."""
    path = cfg.output_directory + "statistics_summary.json"
    if os.path.isfile(path):
        return
    os.makedirs(cfg.output_directory, exist_ok=True)
    summary = {"location": repr(cfg.location), "vtype": cfg.v_type, "segment": cfg.segment_bound,
               "role": cfg.segment_role, "lane id": cfg.lane_id, "lane width": cfg.lane_width,
               "stop line adjustment": cfg.s_stop_adjust, "dates": cfg.dates,
               "time slots": cfg.time_slots}
    with open(path, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=4)


def worker(payload):
    src_dir = str(Path(payload['src_dir']).resolve())
    os.chdir(src_dir)
    sys.path.insert(0, src_dir)
    os.environ['MPLBACKEND'] = 'Agg'                 # plt.show() becomes a no-op

    cfg = load_patched_config(src_dir, payload['job'])
    ensure_statistics_summary(cfg)
    import response_time                              # imports `config` -> our patched module

    response_time.analyze_response_times(look_ahead=payload['look_ahead'][cfg.v_type],
                                         coeff_type=payload['coeff_type'], dt=payload['dt'],
                                         max_delay_s=payload['max_delay_s'],
                                         min_samples=payload['min_samples'], show_plots=False)
    return dict(status='ok')


# --------------------------------------------------------------------------- #
# PLOT
# --------------------------------------------------------------------------- #
def load_taus(jobs, src_dir):
    import numpy as np
    taus = {}
    for j in jobs:
        f = tau_file(j, src_dir)
        if not f.is_file():
            print(f"  [skip] no tau_values_all.pkl for {job_name(j)}")
            continue
        with open(f, 'rb') as fh:
            t = np.asarray(pickle.load(fh), dtype=float)
        taus.setdefault(j['v_type'], []).append(t[np.isfinite(t)])
    pooled = {vt: np.concatenate(v) for vt, v in taus.items() if sum(len(x) for x in v) > 0}
    n_seg = {vt: sum(len(x) > 0 for x in taus[vt]) for vt in pooled}   # segments/lanes with data
    return pooled, n_seg


def print_report(v_type, values, n_seg, shape, loc, scale):
    from scipy.stats import lognorm
    import numpy as np
    mu, sigma = np.log(scale), shape
    mean, var = lognorm.stats(shape, loc=loc, scale=scale, moments='mv')
    print(f"\n{v_type}: n = {len(values)} response times from {n_seg} segment(s)/lane(s)")
    print(f"  sample mean = {values.mean():.3f} s | std = {values.std():.3f} s | "
          f"median = {np.median(values):.3f} s")
    print(f"  log-normal fit: mu = {mu:.3f} | sigma = {sigma:.3f} | loc = {loc:.3f} s")
    print(f"  fitted mean = {float(mean):.3f} s | fitted std = {float(np.sqrt(var)):.3f} s "
          f"| fitted median = {loc + scale:.3f} s")


def plot_panel(ax, values, letter):
    import numpy as np
    from scipy.stats import lognorm
    shape, loc, scale = lognorm.fit(values, floc=0) if fix_loc_zero else lognorm.fit(values)

    # Bins are centred on the lag grid (0, dt, 2dt, ...)
    bins = np.arange(-bin_size / 2, MAX_DELAY_S + bin_size, bin_size)
    pdf, edges = np.histogram(values, bins=bins, density=True)
    x = (edges[:-1] + edges[1:]) / 2
    if drop_boundary_bins:
        keep = (x > bin_size / 2) & (x < MAX_DELAY_S - bin_size / 2)
        x, pdf = x[keep], pdf[keep]
    x_smooth = np.linspace(0.01, MAX_DELAY_S, 500)

    ax.plot(x, pdf, marker='o', lw=1.5, label="Empirical")
    ax.plot(x_smooth, lognorm.pdf(x_smooth, shape, loc=loc, scale=scale), "r--", lw=2, label="Log-normal")
    ax.set_xlabel("Response time (s)", fontsize=16)
    ax.set_ylabel("Probability density", fontsize=16)
    ax.set_xlim(0, MAX_DELAY_S)
    ax.set_ylim(bottom=0)
    ax.text(-0.16, 0.96, f"({letter})", transform=ax.transAxes, fontsize=16, ha="left", va="bottom")
    ax.grid(alpha=0.3)
    ax.legend(loc="upper right", fontsize=16)
    return shape, loc, scale


def plot_distributions(jobs, src_dir, show=True):
    import numpy as np
    import matplotlib
    if not show:
        matplotlib.use('Agg')
    import matplotlib.pyplot as plt

    taus, n_seg = load_taus(jobs, src_dir)
    if not taus:
        print("No response times found.")
        return
    fig, axes = plt.subplots(1, len(taus), figsize=(8 * len(taus), 5), squeeze=False)
    for ax, letter, vt in zip(axes[0], "abcdef", taus):
        values = taus[vt][(taus[vt] > 0) & (taus[vt] <= MAX_DELAY_S)]
        shape, loc, scale = plot_panel(ax, values, letter)
        print_report(vt, values, n_seg[vt], shape, loc, scale)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT_DIR / "rt.pdf", bbox_inches="tight", pad_inches=0.1)
    fig.savefig(OUT_DIR / "rt.png", dpi=200, bbox_inches="tight", pad_inches=0.1)
    print("figure saved to", OUT_DIR)
    if show:
        plt.show()


# --------------------------------------------------------------------------- #
# DRIVER
# --------------------------------------------------------------------------- #
def run_job(job, args):
    name = job_name(job)
    payload = dict(job=job, src_dir=args.src_dir, dt=DT, max_delay_s=MAX_DELAY_S,
                   min_samples=MIN_SAMPLES, coeff_type=COEFF_TYPE, look_ahead=LOOK_AHEAD)
    log_dir = OUT_DIR / 'rt_batch_logs'; log_dir.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    proc = subprocess.run([sys.executable, str(Path(__file__).resolve()), '--worker'],
                          input=json.dumps(payload), capture_output=True, text=True)
    (log_dir / f'{name}.log').write_text(proc.stdout + '\n--- stderr ---\n' + proc.stderr, encoding='utf-8')
    ok = proc.returncode == 0 and MARK in proc.stdout
    err = '' if ok else (proc.stderr.strip().splitlines() or ['unknown error'])[-1]
    print(f"  {name}: {'ok' if ok else 'FAILED - ' + err} ({time.time() - t0:.0f} s)", flush=True)
    return ok


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--worker', action='store_true', help=argparse.SUPPRESS)
    ap.add_argument('--src-dir', default=str(Path(__file__).resolve().parent),
                    help="folder with config.py, response_time.py, features.py, id_switch.py "
                         "(default: this script's folder)")
    ap.add_argument('--only', help='only jobs whose name contains this text')
    ap.add_argument('--workers', type=int, default=1, help='jobs to run in parallel')
    ap.add_argument('--dry-run', action='store_true')
    ap.add_argument('--plot-only', action='store_true', help='skip the runs, only plot')
    ap.add_argument('--no-show', action='store_true', help='do not open the figure window')
    args = ap.parse_args()

    if args.worker:                                   # child process
        payload = json.loads(sys.stdin.read())
        try:
            print(MARK + json.dumps(worker(payload)))
        except Exception:
            traceback.print_exc()
            sys.exit(1)
        return

    jobs = JOBS
    if args.only:
        jobs = [j for j in jobs if args.only in job_name(j)]
    print(f'{len(jobs)} job(s), workers = {args.workers}')
    for j in jobs:
        print('  ', job_name(j))
    if args.dry_run or not jobs:
        return

    if not args.plot_only:
        with cf.ThreadPoolExecutor(max_workers=args.workers) as ex:
            oks = list(ex.map(lambda j: run_job(j, args), jobs))
        if not all(oks):
            print(f'\n{oks.count(False)} job(s) failed - see {OUT_DIR}/rt_batch_logs/<job>.log')

    plot_distributions(jobs, args.src_dir, show=not args.no_show)


if __name__ == '__main__':
    main()