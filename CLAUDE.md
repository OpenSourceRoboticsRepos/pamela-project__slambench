# CLAUDE.md

## What this is

SLAMBench (pamela-project/slambench, HEAD 8a9deea, "SLAMBench 3/4"): a C++ framework that loads SLAM
algorithms as shared libraries (`lib<algo>-<impl>-library.so`) and runs them on datasets stored in a single
`.slam` file, measuring accuracy (ATE/RPE), per-frame time, memory and power. This clone is used to replicate
the IROS 2021 study "Robust SLAM Systems: Are We There Yet?" (Bujanca et al.), which uses SLAMBench to
evaluate 6 SLAM systems (ORB-SLAM2, ORB-SLAM3, OpenVINS on CPU; ElasticFusion, FullFusion, ReFusion on GPU)
under perturbations: illumination change (ETH Illumination), dynamic objects (Bonn RGB-D Dynamic, TUM fr3
dynamic), fast motion (EuRoC difficult) and lifelong operation (OpenLORIS-Scene), with ATE/length, correct
rate of tracking (CR) and failures over 10 runs. Project page: robustslam.github.io/evaluation.

## Build (native, Ubuntu 18.04)

```
make deps                       # or individual: make eigen3 toon suitesparse g2o pangolin
make orbslam2 orbslam3 open_vins    # clones the algorithm forks listed in benchmarks/benchmarks.json
make slambench APPS=orbslam2,orbslam3,open_vins
```
Requires CMake >= 3.13 in practice (the Makefile's `cmake -U * -Bbuild -H. ..` misparses with 3.10),
python3, PCL (accuracy-tools), and `LDFLAGS=-rdynamic` so the dlopen'ed libraries resolve framework typeinfo.

## Run

```
./build/bin/dataset-generator -d bonn -i <seq_dir> -o seq.slam -grey true -rgb true -gt true -depth true
./build/bin/slambench -i seq.slam -load build/lib/liborbslam3-original-library.so -o run.log
```
Dataset rules (download + conversion) are in `framework/makefiles/dataset-utils.makefile`
(OpenLORIS, EuRoC, ICL-NUIM, TUM, Bonn, UZH-FPV, ETH Illumination). `make demo-droneflight` = OpenVINS on
UZH-FPV indoor_forward_3. `scripts/evaluate.py` (python2) is the OpenLORIS metric script (ATE, CR, reloc score).

## Architecture

- `framework/shared`: SLAMFile I/O, sensors, parameters, metrics (`ATEMetric`, `RPEMetric`, duration, memory).
- `framework/tools/loaders/slambench_app.cpp`: the `slambench` loader (headless; `-gui` optional, `-lifelong`
  for multi-sequence OpenLORIS runs).
- `framework/tools/dataset-tools`: converters (`BONN.cpp`, `ETHI.cpp`, `OpenLORIS.cpp`, `UZHFPV.cpp`, ...).
- `benchmarks/benchmarks.json`: algorithm forks; each has `<algo>_library.cpp` implementing `sb_*` hooks.

## Docker (replication, IROS 2021)

- `docker/Dockerfile.demo`: layered on the ICRA 2018 CPU image
  (`ghcr.io/opensourceroboticsrepos/pamela-project__slambench2:demo`: Ubuntu 18.04, framework + kfusion,
  ORB-SLAM2, LSD-SLAM-cpp, InfiniTAM-cpp); adds ORB-SLAM3 and OpenVINS in a second build tree
  `build_iros21/` (their vendored g2o/DBoW2 targets clash with ORB-SLAM2's), linked with `-Wl,-Bsymbolic`
  (otherwise OpenVINS' Eigen 3.2 GEMM binds to libpcl's Eigen 3.3 instances exported by the loader and
  hangs), patches OpenVINS for OpenCV 3.2 (`docker/iros2021/patches/`) and fixes the Bonn converter
  (`*file.Sensors.end()` dereference in BONN.cpp segfaults) in the image copy.
- `docker/iros2021/run_demo.sh`: downloads/converts TUM fr1/xyz, Bonn balloon + crowd (and optionally
  UZH-FPV indoor_forward_3), runs each algorithm `DEMO_RUNS` times, prints per-run and median metrics and
  `[demo] RESULT: PASS|FAIL`. `docker/iros2021/robustness_metrics.py`: ATE RMSE, ATE/length, CR, failures.
- Build: `docker build --progress=plain -f docker/Dockerfile.demo -t osrr/pamela-project__slambench:iros2021 .`
- Run: `docker run --rm --cpus=3 --name osrr_slambench_iros21 -v <cache>:/data osrr/pamela-project__slambench:iros2021`
  (`-e DEMO_DATASETS=uzh_if3` for OpenVINS).
- GPU variant `docker/Dockerfile.gpu` (tag `:iros2021-gpu`, FROM the `:iros2021` image): copies the CUDA 11.8
  toolkit from `nvidia/cuda:11.8.0-devel-ubuntu22.04`, clones ElasticFusion (`make efusion`) and ReFusion
  (`make refusion`), applies `docker/iros2021/gpu/` patches (ElasticFusion: `__shfl_down_sync`, headless EGL
  context, `-Bsymbolic`, depth to mm -- the ICRA 2018 slambench2 GPU fixes; ReFusion: `-Bsymbolic`) and
  reconfigures `build/` with `CUDA_COMPUTE_CAPABILITY=86` (adds kfusion-cuda and InfiniTAM-cuda too).
  Run: `docker run --rm --cpus=3 --gpus all -e NVIDIA_DRIVER_CAPABILITIES=all -v <cache>:/data osrr/pamela-project__slambench:iros2021-gpu`
  (default `DEMO_ALGOS="efusion refusion kfusion-cuda infinitam-cuda"`, `DEMO_OUT=/data/out_gpu`).
- FullFusion is not built: its fork github.com/mihaibujanca/fullfusion-jetson no longer exists (404).
  OpenLORIS (registration form) and ETH Illumination (download page gone) are not used.
