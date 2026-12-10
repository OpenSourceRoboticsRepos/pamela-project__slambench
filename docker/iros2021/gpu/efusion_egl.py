#!/usr/bin/env python3
"""Headless OpenGL for ElasticFusion (bbodin fork, cloned by `make efusion`; not an upstream file).

context_helper.h opens an X display and creates a GLX window; in a container without X this throws
"X11: Failed to open X display". This patch keeps the GLX code (renamed setup_opengl_context_glx, used
when $DISPLAY is set) and adds an EGL path: NVIDIA EGL device platform + 1x1 pbuffer + desktop OpenGL
context, then glewInit() as before (GLEW's glXGetProcAddress stubs dispatch through libglvnd to the
current EGL context). CUDA-GL interop then works on the GPU without any X server.
Also links with -Wl,-Bsymbolic (see below).
Usage: efusion_egl.py <efusion source dir>
"""
import sys, os
d = sys.argv[1]
h = os.path.join(d, "context_helper.h")
s = open(h).read()
if "replication patch" not in s:
    assert s.count("inline void setup_opengl_context() {") == 1
    s = s.replace("inline void setup_opengl_context() {", "inline void setup_opengl_context_glx() {")
    egl = r'''
// [replication patch] headless EGL context (NVIDIA EGL device platform), GLX kept for $DISPLAY
#include <EGL/egl.h>
#include <EGL/eglext.h>
#include <cstdlib>
inline void setup_opengl_context() {
	if (getenv("DISPLAY") && getenv("EFUSION_USE_GLX")) { setup_opengl_context_glx(); return; }
	std::cerr << "Startup headless EGL context..." << std::endl;
	EGLDisplay dpy = EGL_NO_DISPLAY;
	PFNEGLQUERYDEVICESEXTPROC queryDevices = (PFNEGLQUERYDEVICESEXTPROC) eglGetProcAddress("eglQueryDevicesEXT");
	PFNEGLGETPLATFORMDISPLAYEXTPROC getPlatformDisplay = (PFNEGLGETPLATFORMDISPLAYEXTPROC) eglGetProcAddress("eglGetPlatformDisplayEXT");
	if (queryDevices && getPlatformDisplay) {
		EGLDeviceEXT devs[8]; EGLint n = 0;
		if (queryDevices(8, devs, &n)) {
			for (EGLint i = 0; i < n && dpy == EGL_NO_DISPLAY; i++) {
				EGLDisplay d = getPlatformDisplay(EGL_PLATFORM_DEVICE_EXT, devs[i], 0);
				EGLint ma, mi;
				if (d != EGL_NO_DISPLAY && eglInitialize(d, &ma, &mi)) {
					const char* vendor = eglQueryString(d, EGL_VENDOR);
					std::cerr << "EGL device " << i << " vendor " << (vendor ? vendor : "?") << " EGL " << ma << "." << mi << std::endl;
					if (vendor && strstr(vendor, "NVIDIA")) dpy = d; else eglTerminate(d);
				}
			}
		}
	}
	if (dpy == EGL_NO_DISPLAY) throw std::runtime_error("EGL: no NVIDIA EGL device");
	static const EGLint cfg_attribs[] = { EGL_SURFACE_TYPE, EGL_PBUFFER_BIT, EGL_RED_SIZE, 8, EGL_GREEN_SIZE, 8,
		EGL_BLUE_SIZE, 8, EGL_ALPHA_SIZE, 8, EGL_DEPTH_SIZE, 24, EGL_RENDERABLE_TYPE, EGL_OPENGL_BIT, EGL_NONE };
	EGLConfig cfg; EGLint ncfg = 0;
	if (!eglChooseConfig(dpy, cfg_attribs, &cfg, 1, &ncfg) || ncfg < 1) throw std::runtime_error("EGL: eglChooseConfig failed");
	static const EGLint pb_attribs[] = { EGL_WIDTH, 1024, EGL_HEIGHT, 768, EGL_NONE };
	EGLSurface surf = eglCreatePbufferSurface(dpy, cfg, pb_attribs);
	if (surf == EGL_NO_SURFACE) throw std::runtime_error("EGL: eglCreatePbufferSurface failed");
	if (!eglBindAPI(EGL_OPENGL_API)) throw std::runtime_error("EGL: eglBindAPI(OpenGL) failed");
	EGLContext ctx = eglCreateContext(dpy, cfg, EGL_NO_CONTEXT, NULL);
	if (ctx == EGL_NO_CONTEXT) throw std::runtime_error("EGL: eglCreateContext failed");
	if (!eglMakeCurrent(dpy, surf, surf, ctx)) throw std::runtime_error("EGL: eglMakeCurrent failed");
	GLenum g = glewInit();
	std::cerr << "EGL context: GL_VENDOR=" << glGetString(GL_VENDOR) << " GL_RENDERER=" << glGetString(GL_RENDERER)
	          << " GL_VERSION=" << glGetString(GL_VERSION) << " glewInit=" << g << std::endl;
}

#endif /* BENCHMARKS_EFUSION_INCLUDE_CONTEXT_HELPER_H_ */'''
    i = s.rstrip().rfind("#endif")
    s = s[:i] + egl.lstrip("\n") + "\n"
    open(h, "w").write(s)
c = os.path.join(d, "CMakeLists.txt")
s = open(c).read()
if "EGL" not in s:
    # EGL for the headless context; -Bsymbolic so the inlined Eigen 3.2 templates (JacobiSVD<Matrix3f> in
    # Transform::rotation) bind inside the library instead of to the Eigen 3.3 instances exported by the
    # -rdynamic slambench loader (PCL) -> "JacobiSVD didn't compute V" assertion otherwise.
    assert s.count("${CHOLMOD_LIBRARIES}\n    )") == 1
    s = s.replace("${CHOLMOD_LIBRARIES}\n    )", "${CHOLMOD_LIBRARIES} EGL -Wl,-Bsymbolic\n    )")
    open(c, "w").write(s)
print("patched", h, c)
