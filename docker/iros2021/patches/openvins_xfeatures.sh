#!/bin/sh
# OpenVINS TrackDescriptor.h includes <opencv2/xfeatures2d.hpp> but uses only features2d (ORB);
# Ubuntu 18.04's OpenCV 3.2 contrib package ships without xfeatures2d -> drop the include.
set -e
f="$1/ov_core/src/track/TrackDescriptor.h"
grep -q 'opencv2/xfeatures2d.hpp' "$f"
sed -i 's@^#include <opencv2/xfeatures2d.hpp>@// [osrr] removed: #include <opencv2/xfeatures2d.hpp>@' "$f"
