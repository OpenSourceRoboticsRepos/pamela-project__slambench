---
venue: IROS
year: 2021
repo: pamela-project__slambench
url: https://github.com/pamela-project/slambench
commit: 8a9deea
paper: "Robust SLAM Systems: Are We There Yet?"
languages: C++, C, CMake/Make, Python
ros: none
upstream_docker: "Dockerfile broken (docker/*.docker target Ubuntu 14.04/16.04 and Fedora 24-26 with CMake < 3.10 and python2; see the ICRA 2018 replication of the same commit); not retried"
replication_files: CLAUDE.md, docker/Dockerfile.demo, docker/Dockerfile.demo.dockerignore, docker/Dockerfile.gpu, docker/Dockerfile.gpu.dockerignore, docker/iros2021/run_demo.sh, docker/iros2021/robustness_metrics.py, docker/iros2021/patches/openvins_opencv32.py, docker/iros2021/patches/openvins_xfeatures.sh, docker/iros2021/gpu/efusion_cuda11.sh, docker/iros2021/gpu/efusion_egl.py, docker/iros2021/gpu/efusion_depth_scale.py, docker/iros2021/gpu/refusion_bsymbolic.sh
base_image: "ghcr.io/opensourceroboticsrepos/pamela-project__slambench2:demo (ICRA 2018 CPU image, ubuntu:18.04); GPU image = iros2021 image + CUDA 11.8 toolkit from nvidia/cuda:11.8.0-devel-ubuntu22.04"
gpu_required: "optional (ORB-SLAM2/3 and OpenVINS on CPU; ElasticFusion, ReFusion, kfusion-cuda, InfiniTAM-cuda need an NVIDIA GPU, run on RTX 3090 with sm_86 code; FullFusion unavailable)"
data: "downloaded Bonn RGB-D Dynamic balloon + crowd (244 + 516 MB zips -> 0.8 + 1.7 GB .slam), UZH-FPV indoor_forward_3 snapdragon (845 MB + 4 MB calib -> 1.6 GB .slam); TUM fr1/xyz .slam reused from the ICRA 2018 cache (448 MB tgz)"
demo: "CPU image: ORB-SLAM2/3 (RGB-D) 3x each on TUM fr1/xyz and Bonn balloon/crowd, OpenVINS 3x on UZH-FPV indoor_forward_3; GPU image (docker/Dockerfile.gpu): ElasticFusion, ReFusion, kfusion-cuda, InfiniTAM-cuda 3x each on the same TUM/Bonn sequences; both print per-run and median ATE-RMSE, ATE/length, correct rate of tracking, failures, SLAMBench MeanATE and fps"
run_command: docker build --progress=plain -f docker/Dockerfile.demo -t osrr/pamela-project__slambench:iros2021 . && docker build --progress=plain -f docker/Dockerfile.gpu -t osrr/pamela-project__slambench:iros2021-gpu . && docker run --rm --cpus=3 --gpus all -e NVIDIA_DRIVER_CAPABILITIES=all --name osrr_slambench_iros21_gpu -v <cache>:/data osrr/pamela-project__slambench:iros2021-gpu
result: partial
result_detail: "CPU 21/21 + GPU 36/36 runs completed, 0 crashes; SLAMBench MeanATE (median of 3) ORB2/ORB3/EF/ReF: TUM fr1/xyz 0.017/0.009/0.010/0.014 m, Bonn crowd 0.091/0.090/0.095/0.085 m (paper fig. ~0.079/0.082/0.089/0.079, match), Bonn balloon 0.111/0.068/0.161/0.207 m (paper ~0.028/0.028/0.165/0.165: EF match, ReF 25% worse, ORB worse); global-SE3 ATE on crowd: ReF 0.13 m (CR 0.50) vs EF 1.76 m and ORB 0.96 m (CR 0), as in the paper (ReFusion most robust to dynamics, EF fails); fps on RTX 3090 EF 79-89 (paper 50), ReF 4.0 (paper 10-15); FullFusion repo gone (404); OpenVINS diverges on UZH-FPV; ETHI/OpenLORIS/EuRoC not run"
fixes: base = ICRA 2018 image + make orbslam3 open_vins; second build tree build_iros21 (ORB-SLAM3 Thirdparty g2o/DBoW2 CMake target names clash with ORB-SLAM2); old build/ moved out of /slambench2 during the build (Makefile's unquoted `cmake -U *` picked up its CMakeCache); OpenVINS cv::parallel_for_(lambda) adapter for OpenCV 3.2; dropped unused opencv2/xfeatures2d.hpp include; -Wl,-Bsymbolic so OpenVINS's Eigen 3.2 GEMM does not bind to libpcl's Eigen 3.3 instances (infinite loop in EKFPropagation, found with gdb); BONN.cpp `*file.Sensors.end()` -> last sensor (dataset-generator segfault); UZH-FPV converted step by step (make rule re-downloads the zip; groundtruth.txt has an id column); LD_LIBRARY_PATH for build_iros21/lib; GPU - CUDA 11.8 toolkit copied into the 18.04 image, CUDA_COMPUTE_CAPABILITY=86 (no GPU during docker build); ElasticFusion __shfl_down -> __shfl_down_sync, X11/GLX -> headless EGL, -Wl,-Bsymbolic, depth to mm (4 fixes reused from the ICRA 2018 slambench2 GPU replication); ReFusion -Wl,-Bsymbolic
image_size: 9.29 GB (CPU iros2021), 10.5 GB (GPU iros2021-gpu)
build_minutes: 10 (CPU) + 2 (GPU layer)
work_minutes: 110 + 60 (GPU rerun)
date: "2026-12-10"
---

## Summary

The IROS 2021 study evaluates the robustness of six SLAM systems with SLAMBench (ORB-SLAM2, ORB-SLAM3
and OpenVINS on CPU; ElasticFusion, FullFusion and ReFusion on GPU). It uses six datasets: TUM, ICL-NUIM
and EuRoC as baselines, ETH Illumination, Bonn RGB-D Dynamic and OpenLORIS-Scene. Metrics are
ATE-RMSE/length (median of 10 runs), the correct rate of tracking (CRT) and failures, measured on three
platforms. The repository is the same SLAMBench HEAD (8a9deea) used for the ICRA 2015 and ICRA 2018
replications. The IROS'21 additions are the Bonn, ETHI, OpenLORIS and UZH-FPV converters, the
ORB-SLAM3/OpenVINS/ReFusion/FullFusion wrappers, the `-lifelong` loader mode and `scripts/evaluate.py`
(OpenLORIS metrics).

I layered a new image on the published ICRA 2018 CPU image and added ORB-SLAM3 and OpenVINS, which
needed several fixes (see `fixes`). A headless demo runs each CPU system 3 times per sequence and computes
the paper's metrics:

- **ORB-SLAM2/3:** no crashes in 18 runs. TUM fr1/xyz is accurate (ORB-SLAM3 0.12 % of trajectory
  length, ORB-SLAM2 0.32 %; the paper says both are within 1 %).
- **Bonn crowd:** SLAMBench's MeanATE (the paper's per-pose realigned ATE) matches the paper's
  per-sequence plot, 0.091/0.090 m vs about 0.079/0.082 m. A single global SE3 alignment shows that
  both systems actually lose the trajectory (ATE-RMSE about 0.96 m, CR 0). This fits the paper's
  statement that ORB-SLAM2/3 "fail under severe motion".
- **Bonn balloon:** our ATE is 2.5-4x higher than the paper's (0.111/0.068 vs about 0.028 m).
- **OpenVINS:** builds and runs the repository's own `demo-droneflight` (UZH-FPV indoor_forward_3) at
  17.5 fps. Its results are identical across runs, as the paper notes, but it diverges after take-off:
  it warns "No IMU measurements to propagate with ... IMU-CAMERA are likely messed up" and the online
  camera-IMU time offset drifts.
- **Not run:**
  - ETH Illumination: the cvg.ethz.ch download URLs now return 404.
  - OpenLORIS: needs a registration form.
  - EuRoC: the ETH server timed out. The paper's OpenVINS/stereo baseline therefore could not be run.
  - The three GPU systems.

Rerun 2026-12-10 (GPU): a GPU variant image (`docker/Dockerfile.gpu`, tag `:iros2021-gpu`, CUDA 11.8 with
sm_86 code, layered on the CPU image) adds ElasticFusion and ReFusion, plus kfusion-cuda and InfiniTAM-cuda.
ElasticFusion needed the four fixes already found for the ICRA 2018 slambench2 replication; ReFusion only
needed `-Wl,-Bsymbolic`. FullFusion cannot be built: its fork (github.com/mihaibujanca/fullfusion-jetson) is
gone. All 36 GPU runs (4 systems x 3 sequences x 3 runs) completed:

- **Bonn MeanATE matches the paper's plots for the GPU systems:** ElasticFusion balloon 0.161 vs about
  0.165 m, crowd 0.095 vs 0.089 m; ReFusion crowd 0.085 vs 0.079 m. ReFusion balloon is 0.207 vs about
  0.165 m (25 % worse).
- **The paper's qualitative findings hold:** with one global SE3 alignment, ReFusion is the only system that
  keeps the crowd trajectory (ATE 0.13 m, CR 0.50; ElasticFusion 1.76 m and ORB-SLAM2/3 0.96 m, all CR 0).
  ElasticFusion is accurate on TUM fr1/xyz (0.12 % of length) but loses track as soon as people move
  (balloon CR 0.005).
- **Speed:** ElasticFusion runs at 79-89 fps on the RTX 3090 (paper 50 fps). ReFusion runs at only 4.0 fps
  (paper 10-15 fps on laptop/workstation): not reproduced.

The result stays `partial`: the GPU systems are now covered, but FullFusion, the ETHI/OpenLORIS/EuRoC
experiments and the ORB-SLAM balloon accuracy still are not reproduced.

## Repository

- `framework/` core (SLAMFile I/O, metrics ATE/RPE/duration/memory, `slambench` loader with
  `-lifelong`), `framework/tools/dataset-tools/{BONN,ETHI,OpenLORIS,UZHFPV}.cpp` (IROS'21 converters),
  `framework/makefiles/dataset-utils.makefile` (download + conversion rules).
- `benchmarks/benchmarks.json`: forks incl. `orbslam3` (mihaibujanca/ORB_SLAM3), `open_vins`
  (mihaibujanca/open_vins rpng-master), `refusion`, `fullfusion`, `efusion`.
- `scripts/evaluate.py` (python2 + ROS tf): OpenLORIS ATE / correct-rate / relocalisation-score.
- `Makefile` target `demo-droneflight` = OpenVINS on UZH-FPV indoor_forward_3.

## Steps

1. Read the paper (arXiv 2109.13160) and the project page (robustslam.github.io/evaluation). Systems,
   datasets and metrics are summarised above. The per-sequence results are only on the website, as
   violin plots of FPS, ATE and memory; I used the Bonn balloon and crowd plots. The paper has no
   frame-drop or noise-injection experiments: its "perturbations" are the datasets.
2. Data availability:
   - Bonn sequences: freely downloadable.
   - UZH-FPV: downloadable after a redirect to download.ifi.uzh.ch.
   - ETHI `https://cvg.ethz.ch/research/illumination-change-robust-dslam/*.zip`: 404.
   - EuRoC `robotics.ethz.ch/~asl-datasets`: no answer.
   - OpenLORIS: registration form, not used.
   - Bonn's 676 MB reference point cloud is only needed for the reconstruction metric. The converter
     is called without `-ply`.
3. Base: pulled `ghcr.io/opensourceroboticsrepos/pamela-project__slambench2:demo` (no local copy left)
   and tagged it as `osrr/pamela-project__slambench2:demo`. `docker/Dockerfile.demo` runs
   `make orbslam3 open_vins`, which uses the repo's clone rules.
4. `make slambench APPS=...,orbslam3,open_vins` failed with `add_library cannot create target "g2o"
   because another target with the same name already exists` (ORB-SLAM3 vendors the same Thirdparty
   g2o/DBoW2 as ORB-SLAM2). Fix: build ORB-SLAM3 and OpenVINS in a separate tree `build_iros21`.
   Renaming `build/` inside `/slambench2` then broke CMake (`CMakeCache.txt directory
   /slambench2/build_icra2018 is different`), because the Makefile's unquoted `cmake -U *` expands to
   directory names. Fix: move the old tree to /tmp during the build.
5. OpenVINS compile errors on Ubuntu 18.04's OpenCV 3.2:
   - `invalid initialization of reference of type 'const cv::ParallelLoopBody&'` from a lambda: the
     lambda overload was added in OpenCV 3.3. Fix: a small adapter patch.
   - `opencv2/xfeatures2d.hpp: No such file`: the header is unused (TrackDescriptor uses ORB), so the
     include is dropped. `aruco` is in libopencv-contrib-dev.
6. ORB-SLAM3 RGB-D on TUM fr1/xyz worked at once (the library is `libORB_SLAM3-original-library.so`).
7. OpenVINS hung at 100 % CPU at frame 324 (the first propagation after IMU initialisation), with
   `OMP_NUM_THREADS=1` as well. gdb in a `--cap-add SYS_PTRACE` container showed the cause:
   `ov_msckf::StateHelper::EKFPropagation` -> `general_matrix_matrix_product::run` resolved from
   `/usr/lib/x86_64-linux-gnu/libpcl_recognition...`. The loader is linked `-rdynamic` with PCL (system
   Eigen 3.3), and OpenVINS is compiled against SLAMBench's Eigen 3.2.10. The ODR-violating weak
   template symbols bound to the Eigen 3.3 code and spun forever. Fix: link the new libraries with
   `-Wl,-Bsymbolic`. After that OpenVINS processes the whole sequence in about 140 s.
8. Bonn conversion: `dataset-generator -d bonn` segfaulted on the first depth line. BONN.cpp sets every
   frame's sensor to `*file.Sensors.end()` (dereferences the end iterator). Fixed with sed in the
   image copy (the last-added sensor) and rebuilt the generator.
9. UZH-FPV: the make rule chain re-downloads the 845 MB zip at every call, because its prerequisite
   `calib/getdatasets` is never created. The demo fetches the calibration zip through make and replays
   the `.dir`/`.slam` steps. The ground truth has an extra `id` column, which is stripped to TUM format.
10. Metrics (`docker/iros2021/robustness_metrics.py`), per run:
    - ATE-RMSE after one global SE3 Umeyama alignment against the raw `groundtruth.txt` (Bonn says to
      use the TUM tools on it directly).
    - ATE-RMSE divided by the ground-truth length: the paper's normalised accuracy.
    - CR following `scripts/evaluate.py` `calculate_correctness`: 0.1 m threshold, 1 s maximum pose
      interval, over the input-frame span.
    - SLAMBench's own final MeanATE, which realigns at every new pose: the metric in the paper's plots.
    - fps (1/mean Duration_Frame) and CPU memory.
    - Failures: a crash or no trajectory.

    Aggregates are medians over runs.
11. A first OpenVINS tuning attempt (`--calib_cam_timeoffset false --calib_cam_intrinsics false`)
    segfaulted and was not pursued.

Build: the ORB-SLAM3 + OpenVINS layer takes about 8 min with -j3 (`#9 DONE 487.5s`; host load 15-25). The
clone layer takes about 2 min.

## Result

Final default-style run (`DEMO_DATASETS="tum_fr1_xyz bonn_balloon bonn_crowd uzh_if3"`, `--cpus=3`,
`OMP_NUM_THREADS=3`, DEMO_RUNS=3; host load average 13.2 at start, 7.7-26 during, 10.7 at the end):

```
[demo] host: 3 cpus visible, load: 9.89 11.40 13.17, OMP_NUM_THREADS=3, runs=3
[demo] orbslam2 tum_fr1_xyz run 1: exit=0 wall=60s ...   (all 21 runs exit=0)
== tum_fr1_xyz   (GT length 9.16 m)
algorithm_sequence                                          fail  ATE_RMSE ATE/len%      CR  fw_MeanATE    fps
rob_orbslam2_tum_fr1_xyz                                    0/3     0.0290     0.32   1.000      0.0169   15.1
rob_orbslam3_tum_fr1_xyz                                    0/3     0.0106     0.12   1.000      0.0086   13.2
== bonn_balloon  (GT length 2.78 m)
rob_orbslam2_bonn_balloon                                   0/3     0.1811     6.52   0.329      0.1112   21.7
rob_orbslam3_bonn_balloon                                   0/3     0.0790     2.85   0.816      0.0676   19.2
== bonn_crowd    (GT length 2.32 m)
rob_orbslam2_bonn_crowd                                     0/3     0.9584    41.38   0.000      0.0913    9.1
rob_orbslam3_bonn_crowd                                     0/3     0.9593    41.42   0.000      0.0896    3.8
== uzh_if3       (GT length 274.88 m)
rob_open_vins_uzh_if3                                       0/3   132.0706    48.05   0.000      5.6345   17.5
[demo] RESULT: PASS
```
Per-run spread: ORB-SLAM2 balloon MeanATE 0.103-0.112, ORB-SLAM3 balloon 0.063-0.080, crowd 0.087-0.093
for both. OpenVINS gives bit-identical results in all 3 runs. CPU memory on balloon: ORB-SLAM2 75 MB,
ORB-SLAM3 89-103 MB (paper plot: about 63 and 83 MB).

Comparison with the paper and the project page:

| item | paper | ours |
|---|---|---|
| Baseline RGB-D accuracy (TUM) | ORB-SLAM2/3 within 1 % of length; ORB-SLAM3 most accurate | fr1/xyz 0.32 % / 0.12 %, ORB-SLAM3 best: consistent |
| Bonn balloon ATE (website plot, workstation) | ORB2 about 0.028, ORB3 about 0.028 m | MeanATE 0.111 / 0.068 m: not reproduced (2.5-4x worse) |
| Bonn crowd ATE | ORB2 about 0.079 (0.064-0.082), ORB3 about 0.082 m | MeanATE 0.091 / 0.090 m: close |
| ORB-SLAM2/3 under severe motion | "fail under severe motion" | crowd: global ATE about 0.96 m, CR 0 (tracking lost / map reset), hidden by the per-pose realigned MeanATE |
| FPS (Table III workstation: ORB2 10, ORB3 12, OVINS 20; balloon plot about 14/11; crowd about 8/6.5) | | TUM 15.1/13.2; balloon 21.7/19.2; crowd 9.1/3.8; OpenVINS 17.5 (3 CPUs, loaded host) |
| ORB-SLAM2/3 hard crashes > 10 % of runs | | 0 / 18 crashes |
| OpenVINS consistency | "almost identical across all runs" | identical across 3 runs |
| OpenVINS accuracy | EuRoC within 0.5 % (EuRoC not downloadable now) | UZH-FPV indoor_forward_3 (not in the paper): diverges, 48 % of length |

## How to reproduce

```bash
git clone -b osrr-replication-iros2021 https://github.com/OpenSourceRoboticsRepos/pamela-project__slambench.git
cd pamela-project__slambench
# base = published ICRA 2018 CPU image (pulled automatically by FROM)
docker build --progress=plain -f docker/Dockerfile.demo -t osrr/pamela-project__slambench:iros2021 .
mkdir -p <cache>
# ORB-SLAM2/3 x3 on TUM fr1/xyz + Bonn balloon + Bonn crowd (downloads ~1.2 GB into <cache>, ~35 min on 3 CPUs)
docker run --rm --cpus=3 --name osrr_slambench_iros21 -v <cache>:/data osrr/pamela-project__slambench:iros2021
# add OpenVINS on UZH-FPV indoor_forward_3 (the repo's demo-droneflight; +850 MB)
docker run --rm --cpus=3 --name osrr_slambench_iros21 -e DEMO_DATASETS="tum_fr1_xyz bonn_balloon bonn_crowd uzh_if3" \
    -v <cache>:/data osrr/pamela-project__slambench:iros2021
```
Env: `DEMO_RUNS` (3; the paper used 10), `DEMO_ALGOS` (orbslam2 orbslam3; kfusion-openmp, infinitam and
lsdslam from the base image also work), `DEMO_CR_THRESHOLD` (0.1 m), `DEMO_OUT` (/data/out). Logs:
`<cache>/out/rob_<algo>_<seq>_run<k>.log` (SLAMBench format), `metrics_<seq>.txt`. Build logs are in
`/data/ecervera/replication_scratch/pamela-project__slambench_iros2021/build*.log` on the replication host.
The image is tagged `:iros2021`, not `:demo`, because `osrr/pamela-project__slambench:demo` is the ICRA 2015
(CUDA) image of the same repository.

## Limitations / notes

- CPU only: ElasticFusion, FullFusion, ReFusion (and BundleFusion, SemanticFusion, kfusion-cuda) were not built
  because the GPU is down. Their columns in the paper's plots and Table III/IV are not reproduced.
- Datasets: only 3 of the paper's sequences (TUM fr1/xyz, Bonn balloon, Bonn crowd) out of about 70.
  - ETH Illumination: download URLs dead (404).
  - EuRoC: server unreachable.
  - OpenLORIS: needs registration; not attempted.

  So the illumination, fast-motion and lifelong experiments and Table IV are not reproduced.
- The Bonn balloon discrepancy was not resolved. Possible causes:
  - the ORB-SLAM fork versions or parameters (default wrapper settings);
  - OpenCV 3.2 instead of the paper's version;
  - the marker-vs-camera offset of Bonn's ground truth, which the converter does not correct (it
    would affect crowd too, which matches);
  - the paper aggregating a different statistic.

  ORB-SLAM2 is nondeterministic, and 3 runs (vs 10) give a rough median.
- OpenVINS on UZH-FPV diverges with the fork's dataset-derived parameters, and its online time-offset
  estimate drifts. The paper says OpenVINS "is highly sensitive to correct initial parameters". The
  Bsymbolic fix was needed for it to run at all on this build. Its EuRoC baseline (the paper's dataset)
  could not be tested.
- Timings were taken with `--cpus=3` on a shared host (load average 8-26), not the paper's i9-9940X
  workstation.
- The ICRA 2018 base keeps the KinectFusion depth-scale patch and the other fixes listed in that
  replication's log.

## Rerun (2026-12-10): GPU systems (ElasticFusion, ReFusion, kfusion-cuda, InfiniTAM-cuda) on RTX 3090

Goal: build and run the GPU systems that the first run skipped because the GPU was down, on the same
sequences (TUM fr1/xyz, Bonn balloon, Bonn crowd), and compare them with the paper.

Steps:
1. GPU check: RTX 3090 idle (37-40 C), no other user's compute process. Host load about 0.2-1.
2. FullFusion: `benchmarks.json` points to `github.com/mihaibujanca/fullfusion-jetson`, which now returns
   404. The repository is not among the author's public repos, GitHub search finds no copy, and the Wayback
   Machine has no snapshot. It cannot be built. ReFusion (`mihaibujanca/refusion`, HEAD db8aea5) is still
   available.
3. `docker/Dockerfile.gpu` (`FROM osrr/pamela-project__slambench:iros2021`, so the CPU image and its demo stay
   unchanged). It follows the ICRA 2018 slambench2 `docker/Dockerfile.gpu`:
   - copies the CUDA 11.8 toolkit from `nvidia/cuda:11.8.0-devel-ubuntu22.04`, without the math libraries
     and `compat/`;
   - runs `make efusion refusion`;
   - applies the ElasticFusion patches, copied unchanged into `docker/iros2021/gpu/`: `__shfl_down` ->
     `__shfl_down_sync`; a headless EGL context instead of GLX; `-Wl,-Bsymbolic` (Eigen 3.2/3.3 JacobiSVD
     clash); depth rescaled to mm, because the .slam stores 0.0002 m/unit (the Bonn converter uses the same
     factor);
   - for ReFusion, adds `docker/iros2021/gpu/refusion_bsymbolic.sh`, which appends `-Wl,-Bsymbolic` to its
     three libraries. This is the same Eigen interposition guard that OpenVINS and ElasticFusion needed.
     ReFusion's default `depthFactor` of 5000 already matches the .slam depth unit;
   - reconfigures the ICRA 2018 `build/` tree with
     `-DAPPS=kfusion,orbslam2,lsdslam,infinitam,efusion,refusion -DCUDA_COMPUTE_CAPABILITY=86` and sm_86 SASS
     plus compute_86 PTX, because no GPU is visible during `docker build`.

   Everything compiled on the first attempt (GPU layer about 1.5 min with -j3; image 10.5 GB).
4. `docker/iros2021/run_demo.sh` now also knows `efusion` (with the paper_run.sh arguments
   `--textureDim 512 --nodeTextureDim 2048`), `refusion`, `kfusion-cuda` and `infinitam-cuda`. It prints the
   `nvidia-smi` state after each GPU run. The CPU defaults are unchanged. The GPU image defaults to the four
   GPU systems and writes to `DEMO_OUT=/data/out_gpu`.
5. A 1-run TUM test passed. Then the full run: 3 runs x 3 sequences x 4 systems, `--cpus=3 --gpus all`, with
   `nvidia-smi` sampled every 10 s (`gpu_monitor.log`): at most 57 C, no other user's process on the GPU.
   Wall time per run: ElasticFusion 5-12 s, ReFusion 111-233 s, kfusion-cuda and InfiniTAM-cuda 1-3 s.

Result (`docker run --rm --cpus=3 --gpus all -e NVIDIA_DRIVER_CAPABILITIES=all -v <cache>:/data osrr/pamela-project__slambench:iros2021-gpu`, host load 1-7):

```
[demo] efusion tum_fr1_xyz run 1: exit=0 wall=11s ...      (all 36 runs exit=0)
[demo] gpu: NVIDIA GeForce RTX 3090, 54, 100 %, 97 MiB
== tum_fr1_xyz  (GT length 9.16 m)
algorithm_sequence                                          fail  ATE_RMSE ATE/len%      CR  fw_MeanATE    fps
rob_efusion_tum_fr1_xyz                                     0/3     0.0112     0.12   1.000      0.0100   78.9
rob_refusion_tum_fr1_xyz                                    0/3     0.0165     0.18   1.000      0.0142    4.1
rob_kfusion-cuda_tum_fr1_xyz                                0/3     0.0310     0.34   1.000      0.0239  316.4
rob_infinitam-cuda_tum_fr1_xyz                              0/3     0.0320     0.35   1.000      0.0243  871.6
== bonn_balloon (GT length 2.78 m)
rob_efusion_bonn_balloon                                    0/3     0.6132    22.10   0.005      0.1614   88.7
rob_refusion_bonn_balloon                                   0/3     0.2412     8.69   0.242      0.2067    4.0
rob_kfusion-cuda_bonn_balloon                               0/3     0.4651    16.76   0.119      0.2553  308.7
rob_infinitam-cuda_bonn_balloon                             0/3     0.2012     7.25   0.371      0.1683  797.3
== bonn_crowd   (GT length 2.32 m)
rob_efusion_bonn_crowd                                      0/3     1.7622    76.08   0.000      0.0950   81.9
rob_refusion_bonn_crowd                                     0/3     0.1298     5.60   0.496      0.0853    4.0
rob_kfusion-cuda_bonn_crowd                                 0/3     0.5224    22.55   0.028      0.0739  277.2
rob_infinitam-cuda_bonn_crowd                               0/3     1.3140    56.73   0.000      0.0937  509.3
[demo] RESULT: PASS
```
ElasticFusion and kfusion-cuda give bit-identical results in all 3 runs. ReFusion varies by about 0.1 mm.
InfiniTAM-cuda varies (crowd global ATE 1.17-1.48 m).

Comparison with the paper (text, Table III, and the project-page Bonn violin plots, workstation):

| item | paper | ours |
|---|---|---|
| Baseline TUM accuracy | ElasticFusion within 1 % of length; ReFusion < 3 %, worse than ORB-SLAM2/3 and EF | EF 0.12 %, ReF 0.18 % (ORB3 0.12 %, ORB2 0.32 %): consistent, ReF slightly worse than EF/ORB3 |
| Bonn balloon ATE | EF about 0.165, ReF about 0.165, FullFusion about 0.151 m | MeanATE EF 0.161 (match), ReF 0.207 m (25 % worse); FullFusion unavailable |
| Bonn crowd ATE | EF about 0.089, ReF about 0.079, FullFusion about 0.084 m | MeanATE EF 0.095, ReF 0.085 m: match |
| ReFusion most robust to dynamic objects | "ReFusion performs best in the presence of dynamic elements" | crowd: ReF is the only system that keeps the trajectory under one global alignment (ATE 0.13 m, CR 0.50; EF 1.76 m, ORB2/3 0.96 m, all CR 0); balloon: ReF CR 0.24 vs EF 0.005 |
| ElasticFusion under dynamics | "noticeable drop in accuracy as soon as a dynamic object enters, without recovery; fails entirely on highly dynamic scenes" | balloon CR 0.005, crowd CR 0 (global ATE 0.61 / 1.76 m) |
| EF fps (Table III: 50 laptop/workstation, 40 Jetson; plots about 49) | | 79-89 fps on RTX 3090 |
| ReF fps (Table III: 10 laptop, 15 workstation; plots about 9-10) | | 4.0-4.1 fps on RTX 3090 (GPU 85-100 % busy): not reproduced |

Notes:
- `result` stays `partial`. The GPU columns are now covered for ElasticFusion and ReFusion, but FullFusion
  (code gone), the ETHI/OpenLORIS/EuRoC experiments and the ORB-SLAM balloon accuracy are still not
  reproduced. The "CPU only" limitation above is superseded for ElasticFusion and ReFusion.
- The paper's balloon plot shows the same value (about 0.165 m) for ReFusion and ElasticFusion, with no
  spread. Our ReFusion MeanATE is higher, but its global-alignment ATE and CR are much better than
  ElasticFusion's.
- ReFusion's low frame rate was not investigated further. Render outputs are inactive in the headless
  loader, so it is not drawing. The fork's default parameters (1 cm voxels, 500k blocks, 6/3/2 iterations)
  were used, built with CUDA 11.8 for sm_86. The paper's machines used older CUDA/GPU stacks.
- kfusion-cuda and InfiniTAM-cuda are not in the IROS 2021 paper. They were added because they are cheap
  (same build tree), and they reproduce the ICRA 2018 GPU numbers on TUM.

How to reproduce (GPU):
```bash
git clone -b osrr-replication-iros2021 https://github.com/OpenSourceRoboticsRepos/pamela-project__slambench.git
cd pamela-project__slambench
docker build --progress=plain -f docker/Dockerfile.demo -t osrr/pamela-project__slambench:iros2021 .
docker build --progress=plain -f docker/Dockerfile.gpu  -t osrr/pamela-project__slambench:iros2021-gpu .
mkdir -p <cache>
# ElasticFusion, ReFusion, kfusion-cuda, InfiniTAM-cuda x3 on TUM fr1/xyz + Bonn balloon/crowd (~35 min, mostly ReFusion)
docker run --rm --cpus=3 --gpus all -e NVIDIA_DRIVER_CAPABILITIES=all --name osrr_slambench_iros21_gpu \
    -v <cache>:/data osrr/pamela-project__slambench:iros2021-gpu
```
This needs an NVIDIA GPU with a driver that supports CUDA 11.8, and EGL (`graphics` capability) for
ElasticFusion. On another GPU architecture, change `CUDA_COMPUTE_CAPABILITY` and `-gencode` in
`docker/Dockerfile.gpu`. The CPU-only path is still the `:iros2021` image (run with `-e NVIDIA_VISIBLE_DEVICES=void`
on hosts whose default runtime is nvidia). Logs on the replication host:
`/data/ecervera/replication_scratch/pamela-project__slambench/{build_gpu1.log,run_gpu_test1.log,run_gpu.log,gpu_monitor.log}`.
