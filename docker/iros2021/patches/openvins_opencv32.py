#!/usr/bin/env python3
"""OpenVINS (rpng-master fork) calls cv::parallel_for_ with a lambda, an overload added in OpenCV 3.3.
Ubuntu 18.04 / the SLAMBench image has OpenCV 3.2 -> wrap the lambda in a cv::ParallelLoopBody adapter."""
import sys
p = sys.argv[1]
s = open(p).read()
adapter = '''#include <functional>
namespace ov_core {
// [osrr] OpenCV 3.2 has no parallel_for_(Range, lambda) overload
struct OsrrLambdaBody : public cv::ParallelLoopBody {
    std::function<void(const cv::Range&)> f;
    explicit OsrrLambdaBody(std::function<void(const cv::Range&)> fn) : f(fn) {}
    void operator()(const cv::Range& r) const override { f(r); }
};
}
'''
assert "parallel_for_(cv::Range(0, ct_cols*ct_rows), [&]" in s and s.count("            });") == 1
s = s.replace("namespace ov_core {", adapter + "namespace ov_core {", 1)
s = s.replace("parallel_for_(cv::Range(0, ct_cols*ct_rows), [&]", "parallel_for_(cv::Range(0, ct_cols*ct_rows), OsrrLambdaBody([&]")
s = s.replace("            });", "            }));")
open(p, "w").write(s)
print("patched", p)
