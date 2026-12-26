/* eglDupNativeFenceFDANDROID in different situations. How many times does it fail? */
#include <EGL/egl.h>
#include <EGL/eglext.h>
#include <GLES2/gl2.h>
#include <stdio.h>
#include <unistd.h>
#include <pthread.h>
static EGLDisplay d; static EGLConfig c; static PFNEGLCREATESYNCKHRPROC cs; static PFNEGLDESTROYSYNCKHRPROC ds; static PFNEGLDUPNATIVEFENCEFDANDROIDPROC du;
static int one(int fl) { EGLSyncKHR s = cs(d, EGL_SYNC_NATIVE_FENCE_ANDROID, NULL); if (!s) return 2; if (fl) glFlush(); int f = du(d, s); ds(d, s); if (f < 0) return 1; close(f); return 0; }
static void run(const char *n, int kind) { int bad = 0, none = 0;
 for (int i = 0; i < 200; i++) { if (kind == 1 || kind == 3) { glClearColor(i / 200., 0, 0, 1); glClear(GL_COLOR_BUFFER_BIT); } if (kind == 2) { glClear(GL_COLOR_BUFFER_BIT); glFinish(); } if (kind == 4) usleep(3000);
  int r = one(kind != 3); bad += r == 1; none += r == 2; } printf("%-34s failed %3d of 200, no sync %d, egl %x gl %x\n", n, bad, none, eglGetError(), glGetError()); }
static EGLContext ctx(EGLContext sh) { EGLint a[] = {EGL_CONTEXT_CLIENT_VERSION, 2, EGL_NONE}; return eglCreateContext(d, c, sh, a); }
int main(void) { PFNEGLGETPLATFORMDISPLAYEXTPROC g = (void*)eglGetProcAddress("eglGetPlatformDisplayEXT"); d = g(EGL_PLATFORM_SURFACELESS_MESA, EGL_DEFAULT_DISPLAY, NULL); eglInitialize(d, 0, 0); eglBindAPI(EGL_OPENGL_ES_API);
 EGLint a[] = {EGL_SURFACE_TYPE, EGL_PBUFFER_BIT, EGL_RENDERABLE_TYPE, EGL_OPENGL_ES2_BIT, EGL_NONE}, n; eglChooseConfig(d, a, &c, 1, &n); EGLint p[] = {EGL_WIDTH, 256, EGL_HEIGHT, 256, EGL_NONE};
 cs = (void*)eglGetProcAddress("eglCreateSyncKHR"); ds = (void*)eglGetProcAddress("eglDestroySyncKHR"); du = (void*)eglGetProcAddress("eglDupNativeFenceFDANDROID");
 EGLContext x = ctx(0), y = ctx(x); eglMakeCurrent(d, eglCreatePbufferSurface(d, c, p), eglCreatePbufferSurface(d, c, p), y); EGLSurface s = eglCreatePbufferSurface(d, c, p); eglMakeCurrent(d, s, s, y);
 puts((char*)glGetString(GL_RENDERER)); run("fresh context, nothing drawn", 0); run("clear", 1); run("clear, no flush", 3); run("finished before", 2); run("idle, nothing drawn", 4); eglMakeCurrent(d, s, s, x); run("second context, nothing drawn", 0); return 0; }
