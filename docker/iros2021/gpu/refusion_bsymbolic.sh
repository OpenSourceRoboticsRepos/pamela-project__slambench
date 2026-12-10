#!/bin/sh
# ReFusion (mihaibujanca/refusion fork, cloned by `make refusion`; not an upstream file):
# link libeigen_wrapper / librefusion / librefusion-original-library with -Wl,-Bsymbolic, so that their
# Eigen template instances are not bound to the Eigen 3.3 instances exported by the -rdynamic loader (the
# same ODR clash that hung OpenVINS and broke ElasticFusion's JacobiSVD).
set -e
f=${1:-benchmarks/refusion/src/original}/CMakeLists.txt
grep -q "replication patch" "$f" || cat >> "$f" <<'EOT'

# [replication patch] -Bsymbolic (Eigen 3.2/3.3 symbol interposition through the -rdynamic loader)
set_property(TARGET eigen_wrapper refusion ${appname}-original APPEND_STRING PROPERTY LINK_FLAGS " -Wl,-Bsymbolic")
EOT
tail -3 "$f"
