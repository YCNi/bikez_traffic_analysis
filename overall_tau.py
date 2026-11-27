import os
import json
import pickle

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

from scipy.stats import lognorm

# --------------------------------------------------------------------------
# User settings
# --------------------------------------------------------------------------
# NEEDS EACH SEGMENT RESULTS TO BE RUN AND DONE. ---> GO TO overall_rt.py INSTEAD!

# Entries are (location, segment_bound) or (location, segment_bound, lane_id).
# Bicycles use the bike lane ('b') by default; vehicles need an explicit lane.
# Leave a list empty to leave that panel out of the figure.
SEGMENTS = {
    'bikes': [
        (2, 'Lagerstr_EB'),
        (8, 'Duttweilerbr_SB'),
        (10, 'BirmensdorferstrW_EB'),
        (13, 'BaslerstrW_EB'),
        (13, 'BaslerstrE_WB'),
    ],
    'vehicles': [
        (3, 'Gessnerbr_EB', 1),
        (6, 'Burklipl_Quaibr_WB', 2),
        (6, 'Burklipl_Quaibr_WB', 3),
        (10, 'BirmensdorferstrW_EB', 1),
    ],
}
default_lane_id = {'bikes': 'b', 'vehicles': None}

max_delay_s = 5.0           # must match response_time.py
bin_size = 0.1              # histogram bin width (s), = dt
fix_loc_zero = False        # True: 2-parameter log-normal (floc=0); False: free loc
drop_boundary_bins = True   # do not plot the empty bins at 0 s and max_delay_s
                            # (those values are excluded by response_time.py)

root_output_directory = "./output/"
OVERALL_OUTPUT_DIRECTORY = os.path.join(root_output_directory, "overall_response_time")

PANEL_TITLES = {'bikes': 'Bicycles', 'vehicles': 'Vehicles'}
# --------------------------------------------------------------------------


def segment_directory(v_type, location, segment_bound, lane_id):
    """Same folder layout that config.py produces."""
    lane = 'b' if lane_id == 'b' else repr(lane_id)
    return os.path.join(root_output_directory, "location" + repr(location), v_type,
                        segment_bound, "lane_" + lane)


def load_segment(v_type, location, segment_bound, lane_id):
    """Return (tau_values, summary_dict), or (None, None) if the file is missing."""
    d = segment_directory(v_type, location, segment_bound, lane_id)
    tau_file = os.path.join(d, "tau_values_all.pkl")
    if not os.path.isfile(tau_file):
        print(f"  [skip] no tau_values_all.pkl in {d} (run response_time.py first)")
        return None, None
    with open(tau_file, "rb") as f:
        tau = np.asarray(pickle.load(f), dtype=float)
    tau = tau[np.isfinite(tau)]

    summary = {}
    summary_file = os.path.join(d, "statistics_summary.json")
    if os.path.isfile(summary_file):
        with open(summary_file, "r", encoding="utf-8") as f:
            summary = json.load(f)
    return tau, summary


def collect(v_type, segments):
    """Load and pool all segments of one mode. Returns (pooled array or None, rows)."""
    tau_list, rows = [], []
    for entry in segments:
        location, segment_bound = entry[0], entry[1]
        lane_id = entry[2] if len(entry) > 2 else default_lane_id[v_type]
        if lane_id is None:
            print(f"  [skip] {segment_bound}: {v_type} entries need a lane id")
            continue
        print(f"{v_type}: loc{location}_{segment_bound}_lane{lane_id}")
        tau, summary = load_segment(v_type, location, segment_bound, lane_id)
        if tau is None or len(tau) == 0:
            continue
        tau_list.append(tau)
        rows.append({
            "v_type": v_type,
            "location": location,
            "segment": segment_bound,
            "lane": lane_id,
            "role": summary.get("role"),
            "n": len(tau),
            "mean_s": float(np.mean(tau)),
            "std_s": float(np.std(tau)),
            "median_s": float(np.median(tau)),
        })
    if not tau_list:
        return None, rows
    return np.concatenate(tau_list), rows


def fit_lognormal(values):
    """MLE log-normal fit; returns the parameters and the fitted mean / std."""
    shape, loc, scale = lognorm.fit(values, floc=0) if fix_loc_zero else lognorm.fit(values)
    mean, var = lognorm.stats(shape, loc=loc, scale=scale, moments='mv')
    return {
        "shape": float(shape), "loc": float(loc), "scale": float(scale),
        "mu": float(np.log(scale)), "sigma": float(shape),
        "fit_mean_s": float(mean), "fit_std_s": float(np.sqrt(var)),
        "fit_median_s": float(loc + scale),
    }


def plot_panel(ax, values, fit, letter):
    # Bins are centred on the lag grid (0, dt, 2dt, ...), so every response time
    # (a multiple of dt) falls in the middle of a bin.
    bins = np.arange(-bin_size / 2, max_delay_s + bin_size, bin_size)
    pdf, edges = np.histogram(values, bins=bins, density=True)
    x = (edges[:-1] + edges[1:]) / 2
    if drop_boundary_bins:
        keep = (x > bin_size / 2) & (x < max_delay_s - bin_size / 2)
        x, pdf = x[keep], pdf[keep]

    x_smooth = np.linspace(0.01, max_delay_s, 500)
    fitted = lognorm.pdf(x_smooth, fit["shape"], loc=fit["loc"], scale=fit["scale"])

    # same styling as plot_response_time_pdf in features.py
    ax.plot(x, pdf, marker='o', lw=1.5, label="Empirical")
    ax.plot(x_smooth, fitted, "r--", lw=2, label="Log-normal")
    ax.set_xlabel("Response time (s)", fontsize=16)
    ax.set_ylabel("Probability density", fontsize=16)
    ax.set_xlim(0, max_delay_s)
    ax.set_ylim(bottom=0)
    # panel letter: plain text, above and to the left of the axes (outside the frame)
    ax.text(-0.16, 0.96, f"({letter})", transform=ax.transAxes, fontsize=16,
            ha="left", va="bottom")
    ax.grid(alpha=0.3)
    ax.legend(loc="upper right", fontsize=16)


def main():
    os.makedirs(OVERALL_OUTPUT_DIRECTORY, exist_ok=True)

    pooled, all_rows = {}, []
    for v_type, segments in SEGMENTS.items():
        if not segments:
            continue
        tau, rows = collect(v_type, segments)
        all_rows.extend(rows)
        if tau is None:
            print(f"No response times found for {v_type}; panel left out.")
            continue
        pooled[v_type] = tau
        with open(os.path.join(OVERALL_OUTPUT_DIRECTORY,
                               f"tau_values_pooled_{v_type}.pkl"), "wb") as f:
            pickle.dump(tau.tolist(), f)

    if not pooled:
        print("No data found at all.")
        return None

    pd.DataFrame(all_rows).to_csv(
        os.path.join(OVERALL_OUTPUT_DIRECTORY, "tau_by_segment.csv"), index=False)

    fig, axes = plt.subplots(1, len(pooled), figsize=(8 * len(pooled), 5), squeeze=False)
    summary = {}
    for ax, (letter, (v_type, tau)) in zip(axes[0], zip("abcdef", pooled.items())):
        # same selection as the original fit: strictly positive, within range
        values = tau[(tau > 0) & (tau <= max_delay_s)]
        fit = fit_lognormal(values)
        plot_panel(ax, values, fit, letter)

        print(f"\n{v_type}: n = {len(values)} response times from "
              f"{sum(r['v_type'] == v_type for r in all_rows)} segment(s)/lane(s)")
        print(f"  sample mean = {values.mean():.3f} s | std = {values.std():.3f} s | "
              f"median = {np.median(values):.3f} s")
        print(f"  log-normal fit: mu = {fit['mu']:.3f} | sigma = {fit['sigma']:.3f} | "
              f"loc = {fit['loc']:.3f} s")
        print(f"  fitted mean = {fit['fit_mean_s']:.3f} s | fitted std = {fit['fit_std_s']:.3f} s "
              f"| fitted median = {fit['fit_median_s']:.3f} s")

        summary[v_type] = {
            "total response time num": int(len(values)),
            "sample mean (s)": float(values.mean()),
            "sample std (s)": float(values.std()),
            "sample median (s)": float(np.median(values)),
            **{f"log-normal {k}": v for k, v in fit.items()},
        }

    # fig.tight_layout()
    fig.savefig(os.path.join(OVERALL_OUTPUT_DIRECTORY, "response_time_distributions.pdf"),
                bbox_inches="tight", pad_inches=0.1)
    fig.savefig(os.path.join(OVERALL_OUTPUT_DIRECTORY, "response_time_distributions.png"),
                dpi=200, bbox_inches="tight", pad_inches=0.1)
    plt.show()

    with open(os.path.join(OVERALL_OUTPUT_DIRECTORY, "overall_summary.json"), "w",
              encoding="utf-8") as f:
        json.dump(summary, f, indent=4)
    return pooled


if __name__ == "__main__":
    print("Aggregating response times...")
    main()
