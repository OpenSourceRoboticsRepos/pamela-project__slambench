#!/usr/bin/env python3
"""Patch benchmarks/efusion/src/original/efusion_library.cpp (cloned fork, not an upstream file).

Same issue as kfusion_depth_scale.py: ElasticFusion expects depth in millimetres, but the current TUM
dataset-generator stores raw TUM depth (5000 units/m, DepthSensor::DisparityParams[0] = 0.0002 m/unit).
Rescale the depth buffer to mm in sb_update_frame.
"""
import sys
p = sys.argv[1]
s = open(p).read()
old = """	if(target != nullptr) {
		memcpy(target, s->GetData(), s->GetSize());
		s->FreeData();
	}"""
new = """	if(target != nullptr) {
		memcpy(target, s->GetData(), s->GetSize());
		s->FreeData();
		if (target == (char*)inputDepth) { // [replication patch] rescale depth units to millimetres
			const float k = depth_sensor->DisparityParams[0] * 1000.0f;
			if (k > 0.0f && (k < 0.999f || k > 1.001f)) {
				const size_t n = (size_t)depth_sensor->Width * depth_sensor->Height;
				for (size_t i = 0; i < n; i++) inputDepth[i] = (uint16_t)(inputDepth[i] * k + 0.5f);
			}
		}
	}"""
if "replication patch" in s:
    print("already patched", p); sys.exit(0)
assert s.count(old) == 1, "pattern not found"
open(p, "w").write(s.replace(old, new))
print("patched", p)
