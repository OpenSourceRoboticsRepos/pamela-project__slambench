#!/usr/bin/env python3
"""Robustness metrics of Bujanca et al. (IROS 2021) computed from SLAMBench logs.

usage: robustness_metrics.py [--ate-threshold M] [--max-pose-interval S] GROUNDTRUTH.txt LOG [LOG ...]

For every SLAMBench log (one run of one algorithm on one sequence) it reads the raw per-frame
Timestamp/X/Y/Z columns and the framework's own final MeanATE (the paper's metric: realigned at every
new pose), and computes, against the TUM-format ground truth (timestamp tx ty tz qx qy qz qw):
  * ATE RMSE after one global SE3 Umeyama alignment (TUM definition),
  * ATE RMSE / ground-truth trajectory length (%), the paper's normalised accuracy,
  * fps (1 / mean Duration_Frame) and peak CPU_Memory reported by the framework,
  * CR (correct rate of tracking, OpenLORIS / scripts/evaluate.py definition): time with pose error
    <= threshold (each pose covers min(max_pose_interval, gap to next pose)) divided by the evaluated
    time span (first..last input frame, clipped to the ground-truth span),
and then aggregates the runs of each (algorithm, sequence) pair: median ATE RMSE, median ATE/length,
median CR and the number of failed runs (crash / no trajectory). Run logs are named
<prefix>_<algo>_<sequence>_run<k>.log; a run with an empty or missing log counts as a failure.
"""
import argparse
import collections
import os
import re
import sys

import numpy as np


def load_gt(path):
    rows = []
    for line in open(path):
        if line.startswith("#") or not line.strip():
            continue
        v = line.replace(",", " ").split()
        rows.append([float(x) for x in v[:4]])
    return np.array(rows)


def load_log(path):
    header, ts, xyz, mean_ate, dur, mem = None, [], [], float("nan"), [], []
    if not os.path.exists(path):
        return np.zeros(0), np.zeros((0, 3)), mean_ate, float("nan"), float("nan")
    for line in open(path, errors="replace"):
        line = line.rstrip("\n")
        if line.startswith("Frame Number"):
            header = line.split("\t")
            ix, iy, iz, it = (header.index(k) for k in ("X", "Y", "Z", "Timestamp"))
            ia = next((i for i, h in enumerate(header) if h.endswith("MeanATE")), None)
            idur = header.index("Duration_Frame") if "Duration_Frame" in header else None
            imem = header.index("CPU_Memory") if "CPU_Memory" in header else None
            continue
        if header is None or not line or not line[0].isdigit():
            continue
        p = line.split("\t")
        if len(p) < len(header):
            continue
        try:
            ts.append(float(p[it]))
            xyz.append([float(p[ix]), float(p[iy]), float(p[iz])])
            if ia is not None:
                mean_ate = float(p[ia])
            if idur is not None:
                dur.append(float(p[idur]))
            if imem is not None:
                mem.append(float(p[imem]))
        except ValueError:
            pass
    fps = 1.0 / np.mean(dur) if dur and np.mean(dur) > 0 else float("nan")
    return np.array(ts), np.array(xyz).reshape(-1, 3), mean_ate, fps, (max(mem) / 1e6 if mem else float("nan"))


def umeyama_se3(model, data):
    mu_m, mu_d = model.mean(0), data.mean(0)
    m, d = model - mu_m, data - mu_d
    U, _, Vt = np.linalg.svd(d.T @ m / len(m))
    S = np.eye(3)
    if np.linalg.det(U) * np.linalg.det(Vt) < 0:
        S[2, 2] = -1
    R = U @ S @ Vt
    return (R @ model.T).T + (mu_d - R @ mu_m)


def interp_gt(gt, ts, max_dt=0.5):
    """Linear interpolation of the ground-truth position (scripts/tum_evaluate_tools associate_with_interpolation)."""
    j = np.searchsorted(gt[:, 0], ts)
    ok = (j > 0) & (j < len(gt))
    j = j.clip(1, len(gt) - 1)
    t0, t1 = gt[j - 1, 0], gt[j, 0]
    ok &= (t1 - t0) < max_dt
    w = ((ts - t0) / np.where(t1 > t0, t1 - t0, 1))[:, None]
    return gt[j - 1, 1:4] * (1 - w) + gt[j, 1:4] * w, ok


def evaluate(gt, path, thr, max_pose_interval):
    ts, est, fw_ate, fps, mem = load_log(path)
    if len(ts) == 0:
        return None
    # evaluated time span: frames fed to the algorithm that are covered by ground truth
    tmin, tmax = max(gt[0, 0], ts.min()), min(gt[-1, 0], ts.max())
    ok = np.isfinite(est).all(1) if len(est) else np.zeros(0, bool)
    ts, est = ts[ok], est[ok]
    if len(ts) < 3:
        return None
    g, good = interp_gt(gt, ts)
    ts, e, g = ts[good], est[good], g[good]
    if len(ts) < 3:
        return None
    err = np.linalg.norm(umeyama_se3(e, g) - g, axis=1)
    length = np.linalg.norm(np.diff(gt[:, 1:4], axis=0), axis=1).sum()
    rmse = float(np.sqrt((err ** 2).mean()))
    # correct rate of tracking (scripts/evaluate.py: calculate_correctness)
    nxt = np.append(ts[1:], tmax)
    tracked = np.minimum(max_pose_interval, np.clip(np.minimum(nxt, tmax) - ts, 0, None))[err <= thr].sum()
    return dict(n=len(ts), rmse=rmse, rel=100.0 * rmse / length, cr=tracked / (tmax - tmin),
                fw=fw_ate, length=length, fps=fps, mem=mem)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ate-threshold", type=float, default=0.1)
    ap.add_argument("--max-pose-interval", type=float, default=1.0)
    ap.add_argument("gt")
    ap.add_argument("logs", nargs="+")
    a = ap.parse_args()
    gt = load_gt(a.gt)
    groups = collections.OrderedDict()
    print("%-58s %5s %9s %8s %7s %11s %6s %7s" % ("run log", "poses", "ATE_RMSE", "ATE/len%", "CR", "fw_MeanATE", "fps", "mem_MB"))
    for p in a.logs:
        r = evaluate(gt, p, a.ate_threshold, a.max_pose_interval)
        key = re.sub(r"_run\d+\.log$", "", os.path.basename(p))
        groups.setdefault(key, []).append(r)
        if r is None:
            print("%-58s  FAILED (no trajectory)" % os.path.basename(p)[:58])
        else:
            print("%-58s %5d %9.4f %8.2f %7.3f %11.4f %6.1f %7.1f" % (os.path.basename(p)[:58], r["n"], r["rmse"], r["rel"], r["cr"], r["fw"], r["fps"], r["mem"]))
    print("AGGREGATE (median over runs; CR threshold %.2f m; GT length %.2f m)" % (a.ate_threshold,
          np.linalg.norm(np.diff(gt[:, 1:4], axis=0), axis=1).sum()))
    print("%-58s %5s %9s %8s %7s %11s %6s" % ("algorithm_sequence", "fail", "ATE_RMSE", "ATE/len%", "CR", "fw_MeanATE", "fps"))
    for k, rs in groups.items():
        okr = [r for r in rs if r is not None]
        fails = len(rs) - len(okr)
        if okr:
            med = lambda f: float(np.median([r[f] for r in okr]))
            print("%-58s %2d/%-2d %9.4f %8.2f %7.3f %11.4f %6.1f" % (k[:58], fails, len(rs), med("rmse"), med("rel"), med("cr"), med("fw"), med("fps")))
        else:
            print("%-58s %2d/%-2d %9s %8s %7s %11s" % (k[:58], fails, len(rs), "-", "-", "0.000", "-"))


if __name__ == "__main__":
    sys.exit(main())
