#!/usr/bin/env bash
# Headless robustness demo for "Robust SLAM Systems: Are We There Yet?" (IROS 2021), CPU only.
#  1. fetches the sequences into /data (mounted cache) if missing and converts them to .slam files with
#     SLAMBench's dataset-generator (TUM fr1/xyz baseline; Bonn RGB-D Dynamic balloon and crowd;
#     optional UZH-FPV indoor_forward_3 for the stereo-inertial OpenVINS = the repo's demo-droneflight),
#  2. runs every algorithm DEMO_RUNS times per sequence through build/bin/slambench (the paper runs 10x),
#  3. computes per run ATE RMSE, ATE/trajectory length, correct rate of tracking (CR) and failures, and
#     the per-(algorithm, sequence) medians (docker/iros2021/robustness_metrics.py),
#  4. prints "[demo] RESULT: PASS" if every sequence has at least one evaluated (algorithm) result.
# Env: DEMO_DATASETS [tum_fr1_xyz bonn_balloon bonn_crowd] (also uzh_if3), DEMO_ALGOS [orbslam2 orbslam3]
#      (also kfusion-openmp infinitam lsdslam; open_vins is run on uzh_if3 only; GPU image docker/Dockerfile.gpu:
#      efusion refusion kfusion-cuda infinitam-cuda, the default there), DEMO_RUNS [3],
#      DEMO_THREADS [3], DEMO_OUT [/data/out], DEMO_CR_THRESHOLD [0.1 m], DEMO_TIMEOUT [1800 s].
set -u
cd /slambench2
DATA=${DEMO_DATA:-/data}
OUT=${DEMO_OUT:-$DATA/out}
DATASETS=${DEMO_DATASETS:-tum_fr1_xyz bonn_balloon bonn_crowd}
ALGOS=${DEMO_ALGOS:-orbslam2 orbslam3}
RUNS=${DEMO_RUNS:-3}
THR=${DEMO_CR_THRESHOLD:-0.1}
TMO=${DEMO_TIMEOUT:-1800}
export OMP_NUM_THREADS=${DEMO_THREADS:-3}
mkdir -p "$OUT/gt" "$DATA/TUM/freiburg1" "$DATA/BONN" "$DATA/UZHFPV"
ln -sfn "$DATA/TUM" datasets/TUM
ln -sfn "$DATA/BONN" datasets/BONN
ln -sfn "$DATA/UZHFPV" datasets/UZHFPV

fetch() { # url dest
  [ -s "$2" ] && return 0
  echo "[demo] downloading $1" >&2
  wget -q -O "$2.part" "$1" && mv "$2.part" "$2"
}

# prepare <dataset>: prints "slamfile|groundtruth.txt"
prepare() {
  case $1 in
    tum_fr1_xyz)
      local tgz=$DATA/TUM/freiburg1/rgbd_dataset_freiburg1_xyz.tgz f=datasets/TUM/freiburg1/rgbd_dataset_freiburg1_xyz.slam
      if [ ! -s "$f" ]; then
        fetch https://cvg.cit.tum.de/rgbd/dataset/freiburg1/rgbd_dataset_freiburg1_xyz.tgz "$tgz" || return 1
        touch "$tgz"; make "$f" SBQUIET=1 > "$OUT/convert_$1.log" 2>&1 || return 1; rm -rf "${f%.slam}.dir"
      fi
      [ -s "$OUT/gt/$1.txt" ] || tar xzf "$tgz" -O rgbd_dataset_freiburg1_xyz/groundtruth.txt > "$OUT/gt/$1.txt"
      echo "$f|$OUT/gt/$1.txt" ;;
    bonn_*)
      local s=rgbd_${1}; local zip=$DATA/BONN/$s.zip f=datasets/BONN/$s.slam
      if [ ! -s "$f" ]; then
        fetch "http://www.ipb.uni-bonn.de/html/projects/rgbd_dynamic2019/$s.zip" "$zip" || return 1
        rm -rf "$DATA/BONN/$s.dir"; mkdir -p "$DATA/BONN/$s.dir"; unzip -q "$zip" -d "$DATA/BONN/$s.dir" || return 1
        # same command as the repo's dataset-utils.makefile BONN rule, minus the optional 676 MB reference
        # point cloud (-ply), which only the reconstruction metric needs
        ./build/bin/dataset-generator -d bonn -i "$DATA"/BONN/$s.dir/* -o "$f" -grey true -rgb true -gt true -depth true \
          > "$OUT/convert_$1.log" 2>&1 || return 1
        cp "$DATA"/BONN/$s.dir/*/groundtruth.txt "$DATA/BONN/$s.groundtruth.txt"
        rm -rf "$DATA/BONN/$s.dir"
      fi
      cp "$DATA/BONN/$s.groundtruth.txt" "$OUT/gt/$1.txt"
      echo "$f|$OUT/gt/$1.txt" ;;
    uzh_if3)
      local s=indoor_forward_3_snapdragon_with_gt; local f=datasets/UZHFPV/$s.slam
      if [ ! -s "$f" ]; then
        # the repo's demo-droneflight data rules (dataset-utils.makefile), replayed step by step: the make
        # rule chain re-downloads the 845 MB zip on every call (its prerequisite calib/getdatasets is
        # never created), so only the calibration zip is fetched through make
        { make datasets/UZHFPV/calib/indoor_forward_calib_snapdragon.zip SBQUIET=1 \
          && fetch "https://download.ifi.uzh.ch/rpg/web/datasets/uzh-fpv-newer-versions/v2/$s.zip" "$DATA/UZHFPV/$s.zip" \
          && rm -rf "$DATA/UZHFPV/$s.dir" && mkdir -p "$DATA/UZHFPV/$s.dir" && unzip -q "$DATA/UZHFPV/$s.zip" -d "$DATA/UZHFPV/$s.dir" \
          && cp "$DATA/UZHFPV/indoor_forward_calib_snapdragon.yaml" "$DATA/UZHFPV/$s.dir/sensors.yaml" \
          && cp "$DATA/UZHFPV/imu_indoor_forward_calib_snapdragon.yaml" "$DATA/UZHFPV/$s.dir/imu.yaml" \
          && ./build/bin/dataset-generator -d uzhfpv -i "datasets/UZHFPV/$s.dir" -o "$f" -imu true --stereo true --event false -gt true; \
        } > "$OUT/convert_$1.log" 2>&1 || return 1
        # UZH-FPV groundtruth.txt is "id timestamp tx ty tz qx qy qz qw" -> TUM format
        awk '!/^#/ {print $2,$3,$4,$5,$6,$7,$8,$9}' "$DATA/UZHFPV/$s.dir/groundtruth.txt" > "$DATA/UZHFPV/$s.groundtruth.txt"
        rm -rf "$DATA/UZHFPV/$s.dir"
      fi
      cp "$DATA/UZHFPV/$s.groundtruth.txt" "$OUT/gt/$1.txt"
      echo "$f|$OUT/gt/$1.txt" ;;
    *) return 1 ;;
  esac
}

lib_of() {
  case $1 in
    orbslam2) echo build/lib/liborbslam2-original-library.so ;;
    orbslam3) echo build_iros21/lib/libORB_SLAM3-original-library.so ;;
    open_vins) echo build_iros21/lib/libopen_vins-original-library.so ;;
    kfusion-openmp) echo build/lib/libkfusion-openmp-library.so ;;
    kfusion-cpp) echo build/lib/libkfusion-cpp-library.so ;;
    infinitam) echo build/lib/libinfinitam-cpp-library.so ;;
    lsdslam) echo build/lib/liblsdslam-cpp-library.so ;;
    # GPU systems (docker/Dockerfile.gpu)
    efusion) echo build/lib/libefusion-cuda-library.so ;;
    refusion) echo build/lib/librefusion-original-library.so ;;
    kfusion-cuda) echo build/lib/libkfusion-cuda-library.so ;;
    infinitam-cuda) echo build/lib/libinfinitam-cuda-library.so ;;
  esac
}
# extra library arguments (ElasticFusion: as in the ICRA 2018 paper_run.sh)
args_of() { case $1 in efusion) echo "--textureDim 512 --nodeTextureDim 2048" ;; esac; }
gpu_state() { command -v nvidia-smi >/dev/null 2>&1 && nvidia-smi --query-gpu=name,temperature.gpu,utilization.gpu,memory.used --format=csv,noheader 2>/dev/null | sed 's/^/[demo] gpu: /'; }

echo "[demo] host: $(nproc) cpus visible, load: $(cut -d' ' -f1-3 /proc/loadavg), OMP_NUM_THREADS=$OMP_NUM_THREADS, runs=$RUNS"
fail=0
for d in $DATASETS; do
  r=$(prepare "$d") || { echo "[demo] $d: preparation failed"; tail -5 "$OUT/convert_$d.log" 2>/dev/null; fail=1; continue; }
  IFS='|' read -r f gt <<< "$r"
  ls -la "$f"
  algos=$ALGOS
  case $d in uzh_*) algos="open_vins" ;; esac   # stereo-inertial sequence: OpenVINS only
  logs=()
  for a in $algos; do
    lib=$(lib_of "$a")
    [ -f "$lib" ] || { echo "[demo] $a: $lib missing"; fail=1; continue; }
    for k in $(seq 1 "$RUNS"); do
      log="$OUT/rob_${a}_${d}_run$k.log"; rm -f "$log" "$log.crashed"
      t0=$(date +%s)
      timeout "$TMO" ./build/bin/slambench -i "$f" -load "$lib" $(args_of "$a") -o "$log" > "$OUT/stdout_${a}_${d}_run$k.txt" 2>&1
      rc=$?
      echo "[demo] $a $d run $k: exit=$rc wall=$(( $(date +%s) - t0 ))s load=$(cut -d' ' -f1-3 /proc/loadavg)"
      case $a in *cuda*|efusion|refusion) gpu_state ;; esac
      if [ $rc -ne 0 ]; then tail -3 "$OUT/stdout_${a}_${d}_run$k.txt"; [ -f "$log" ] && mv "$log" "$log.crashed"; fi
      logs+=("$log")   # a crashed / missing log is counted as a failed run
    done
  done
  echo "[demo] ===== $d (ground truth: $(basename "$gt")) ====="
  python3 /opt/iros2021/robustness_metrics.py --ate-threshold "$THR" "$gt" "${logs[@]}" | tee "$OUT/metrics_$d.txt"
  sed -n '/^AGGREGATE/,$p' "$OUT/metrics_$d.txt" | awk 'NR>2 && $3!="-" {ok=1} END {exit ok?0:1}' || fail=1
done
if [ $fail -eq 0 ]; then echo "[demo] RESULT: PASS"; exit 0; else echo "[demo] RESULT: FAIL"; exit 1; fi
