# Move UBports' Mir EGL platforms (platform_mir.c, platform_rs.c) to Mesa 26.3's interfaces. AI-written (Claude).
import re,sys
S=sys.argv[1]+'/'
def rd(f): return open(S+f).read()
def wr(f,t): open(S+f,'w').write(t)
def sub(t,a,b,n=1):
    assert t.count(a)>=1,a[:80]; return t.replace(a,b) if n==0 else t.replace(a,b,n)
def cut(t,start,end):          # drop from start up to (not including) end
    i=t.index(start); j=t.index(end,i); return t[:i]+t[j:]
D='src/egl/drivers/dri2/'

# ---- build files and headers (rejected parts of the patch)
t=rd('meson.build')
t=sub(t,"with_platform_haiku = _platforms","with_platform_mir = _platforms.contains('mir')\nwith_platform_haiku = _platforms")
t=sub(t,"dep_x11 = null_dep\n","""if with_platform_mir
  dep_mir1_client = dependency('mir1client', version : '>=0.26')
  dep_mir1_client_mesa = dependency('mir1-client-platform-mesa', version : '>=0.26')
  pre_args += ['-DHAVE_MIR_PLATFORM', '-DHAVE_RS_PLATFORM']
endif

dep_x11 = null_dep
""")
wr('meson.build',t)
t=rd('meson.options'); t=sub(t,"'windows', 'macos',\n","'windows', 'macos', 'mir',\n"); wr('meson.options',t)
t=rd('src/egl/meson.build')
t=sub(t,"  if with_platform_android\n    deps_for_egl += [dep_android","""  if with_platform_mir
    deps_for_egl += [dep_mir1_client, dep_mir1_client_mesa]
    files_egl += files('drivers/dri2/platform_mir.c', 'drivers/dri2/platform_rs.c')
  endif
  if with_platform_android
    deps_for_egl += [dep_android""")
wr('src/egl/meson.build',t)
t=rd(D+'egl_dri2.c')
t=sub(t,"if (disp->Platform != _EGL_PLATFORM_DRM)\n","if (disp->Platform != _EGL_PLATFORM_DRM &&\n       disp->Platform != _EGL_PLATFORM_MIR &&\n       disp->Platform != _EGL_PLATFORM_RS)\n"); wr(D+'egl_dri2.c',t)
t=rd(D+'egl_dri2.h')
t=sub(t,"   bool pure_swrast;\n#endif\n};","   bool pure_swrast;\n#endif\n\n#ifdef HAVE_MIR_PLATFORM\n   MirMesaEGLNativeDisplay *mir_disp;\n#endif\n#ifdef HAVE_RS_PLATFORM\n   MirConnection *mir_conn;\n#endif\n};")
t=sub(t,"dri2_teardown_mir(struct dri2_egl_display *dri2_dpy);\n#else","""dri2_teardown_mir(struct dri2_egl_display *dri2_dpy);
/* Shared by both Mir platforms: use a display fd's GBM device */
const char *
dri2_mir_setup_gbm(_EGLDisplay *disp, struct gbm_device *gbm);
/* Shared by both: put the EGL surface on top of a GBM one */
EGLBoolean
dri2_mir_create_drawable(struct dri2_egl_display *dri2_dpy, const struct dri_config *config,
                         struct dri2_egl_surface *dri2_surf, uint32_t gbm_format);
#else""")
wr(D+'egl_dri2.h',t)

# ---- things both files share
def common(t):
    t=re.sub(r'const __DRIconfig \*config;','const struct dri_config *config;',t)
    t=t.replace('__DRIdrawable *','struct dri_drawable *').replace('__DRIdrawable*','struct dri_drawable *')
    # the back buffer reaches the driver as an image, never as an old DRI2 buffer
    t=re.sub(r'\n   dri2_surf->local_buffers\[__DRI_BUFFER_(FRONT|BACK)_LEFT\] =\n      calloc[^\n]*','',t)
    t=re.sub(r'\n   dri2_surf->local_buffers\[__DRI_BUFFER_BACK_LEFT\]->attachment =\n[^\n]*','',t)
    t=re.sub(r'(\n   /\* We only do ARGB 8888 for the moment \*/)?\n   dri2_surf->local_buffers\[__DRI_BUFFER_BACK_LEFT\]->\w+ = [^\n]*','',t)
    # surface set-up
    t=t.replace('if (!_eglInitSurface(&dri2_surf->base, disp, EGL_WINDOW_BIT, conf, attrib_list, window))','if (!dri2_init_surface(&dri2_surf->base, disp, EGL_WINDOW_BIT, conf,\n                          attrib_list, false, window))')
    i=t.index('   if (dri2_dpy->gbm_dri) {\n      struct gbm_dri_surface *surf'); j=t.index('   return &dri2_surf->base;',i)
    fmt='sc->gbm_format' if 'SwapChain' in t else 'GBM_FORMAT_ARGB8888'
    t=t[:i]+'   if (!config) {\n      _eglError(EGL_BAD_MATCH, "Unsupported surfacetype/colorspace configuration");\n      goto cleanup_surf;\n   }\n\n   if (!dri2_mir_create_drawable(dri2_dpy, config, dri2_surf, '+fmt+'))\n      goto cleanup_surf;\n\n'+t[j:]
    # surface teardown
    t=t.replace('   if (!_eglPutSurface(surf))\n      return EGL_TRUE;\n\n   clear_cached_buffers(dri2_surf);\n\n   (*dri2_dpy->core->destroyDrawable)(dri2_surf->dri_drawable);\n','   driDestroyDrawable(dri2_surf->dri_drawable);\n   clear_cached_buffers(dri2_surf);\n')
    i=t.index('   for (i = 0; i < __DRI_BUFFER_COUNT; ++i) {'); j=t.index('   free(dri2_surf->gbm_surf);',i); t=t[:i]+t[j:]
    t=t.replace('   free(surf);\n\n   return EGL_TRUE;','   dri2_fini_surface(surf);\n   free(surf);\n\n   return EGL_TRUE;')
    # swapping
    t=t.replace('_EGLSurface *draw)\n{','_EGLSurface *draw,\n                     const EGLint *rects, EGLint n_rects)\n{')
    t=t.replace('(*dri2_dpy->flush->flush)(dri2_surf->dri_drawable);','dri2_flush_drawable_for_swapbuffers(disp, draw);')
    t=t.replace('(*dri2_dpy->flush->invalidate)(dri2_surf->dri_drawable);','dri_invalidate_drawable(dri2_surf->dri_drawable);')
    t=t.replace('   .get_dri_drawable = dri2_surface_get_dri_drawable,\n','').replace('static struct dri2_egl_display_vtbl','static const struct dri2_egl_display_vtbl')
    t=t.replace('#include "loader.h"\n','#include "loader.h"\n#include "util/format/u_format.h"\n#include "util/os_file.h"\n#include "main/glconfig.h"\n#include "dri_util.h"\n')
    return t

# ---- platform_mir.c
f=D+'platform_mir.c'; t=rd(f)
t=cut(t,'static __DRIbuffer *\ndri2_get_buffers_with_format','static int\ndri2_image_get_buffers')
t=common(t)
i=t.index('static void\ndri2_flush_front_buffer'); j=t.index('static struct gbm_bo *create_gbm_bo_from_buffer'); 
t=t[:i]+'static void\ndri2_flush_front_buffer(struct dri_drawable *driDrawable, void *loaderPrivate)\n{\n}\n\n'+t[j:]
t=t.replace('// \n','').replace('dri2_dpy->image->dupImage(','dri2_dup_image(')
t=t.replace('   struct dri2_egl_display *dri2_dpy = dri2_egl_display(disp);\n   struct gbm_dri_bo *dri_bo','   struct gbm_dri_bo *dri_bo')
t=t.replace('   struct dri2_egl_display *dri2_dpy = dri2_egl_display(disp);\n   struct dri2_egl_surface *dri2_surf = dri2_egl_surface(surf);\n   int i;\n','   struct dri2_egl_surface *dri2_surf = dri2_egl_surface(surf);\n')
t=t.replace('   struct dri2_egl_display *dri2_dpy = dri2_egl_display(disp);\n   struct dri2_egl_surface *dri2_surf = dri2_egl_surface(draw);','   struct dri2_egl_surface *dri2_surf = dri2_egl_surface(draw);')
i=t.index('EGLBoolean\ndri2_initialize_mir(')
t=t[:i]+r'''EGLBoolean
dri2_mir_create_drawable(struct dri2_egl_display *dri2_dpy, const struct dri_config *config,
                         struct dri2_egl_surface *dri2_surf, uint32_t gbm_format)
{
   struct gbm_dri_surface *surf = calloc(1, sizeof *surf);

   if (!surf)
      return _eglError(EGL_BAD_ALLOC, "dri2_mir_create_drawable");

   surf->base.gbm = &dri2_dpy->gbm_dri->base;
   surf->base.v0.width = dri2_surf->base.Width;
   surf->base.v0.height = dri2_surf->base.Height;
   surf->base.v0.format = gbm_format;
   surf->base.v0.flags = GBM_BO_USE_SCANOUT | GBM_BO_USE_RENDERING;
   surf->dri_private = dri2_surf;
   dri2_surf->gbm_surf = surf;

   if (dri2_create_drawable(dri2_dpy, config, dri2_surf, surf))
      return EGL_TRUE;

   dri2_surf->gbm_surf = NULL;
   free(surf);
   return EGL_FALSE;
}

const char *
dri2_mir_setup_gbm(_EGLDisplay *disp, struct gbm_device *gbm)
{
   struct dri2_egl_display *dri2_dpy = dri2_egl_display(disp);
   struct gbm_dri_device *gbm_dri = gbm_dri_device(gbm);

   if (strcmp(gbm_device_get_backend_name(gbm), "drm") != 0)
      return "Mir: gbm device using incorrect/incompatible backend";

   dri2_dpy->gbm_dri = gbm_dri;
   if (gbm_dri->software)
      return "Mir: no hardware driver for this display";

   /* As the GBM platform does: Mir's fd may be of a display without a GPU */
   if (loader_is_device_render_capable(dri2_dpy->fd_display_gpu))
      dri2_dpy->fd_render_gpu = dri2_dpy->fd_display_gpu;
   else
      dri2_dpy->fd_render_gpu =
         dri_query_compatible_render_only_device_fd(dri2_dpy->fd_display_gpu);
   if (dri2_dpy->fd_render_gpu < 0)
      return "Mir: failed to get compatible render device";

   dri2_dpy->driver_name = strdup(gbm_dri->driver_name);
   dri2_detect_swrast_kopper(disp);
   dri2_dpy->dri_screen_render_gpu = gbm_dri->screen;
   dri2_dpy->driver_configs = gbm_dri->driver_configs;

   gbm_dri->validate_image = dri2_validate_egl_image;
   gbm_dri->lookup_image_validated = dri2_lookup_egl_image_validated;
   gbm_dri->lookup_user_data = disp;
   gbm_dri->flush_front_buffer = dri2_flush_front_buffer;
   gbm_dri->image_get_buffers = dri2_image_get_buffers;

   if (!dri2_setup_device(disp, false))
      return "Mir: failed to setup EGLDevice";

   dri2_setup_screen(disp);

#ifdef HAVE_WAYLAND_PLATFORM
   dri2_dpy->device_name = loader_get_device_name_for_fd(dri2_dpy->fd_render_gpu);
#endif
   dri2_set_WL_bind_wayland_display(disp);
   disp->Extensions.EXT_buffer_age = EGL_TRUE;

   return NULL;
}

EGLBoolean
dri2_initialize_mir(_EGLDisplay *disp)
{
   struct dri2_egl_display *dri2_dpy = dri2_egl_display(disp);
   struct gbm_device *gbm;
   MirPlatformPackage platform;
   const char *err;

   memset(&platform, 0, sizeof platform);
   dri2_dpy->mir_disp = disp->PlatformDisplay;
   dri2_dpy->mir_disp->display_get_platform(dri2_dpy->mir_disp, &platform);

   /*
    * At the moment, a pointer to gbm_device is the first and only
    * information optionally contained in platform.data[].
    */
   if (platform.data_items == 0) {
      dri2_dpy->fd_display_gpu = os_dupfd_cloexec(platform.fd[0]);
      if (dri2_dpy->fd_display_gpu < 0)
         return _eglError(EGL_NOT_INITIALIZED, "Mir: no usable display fd");
      gbm = gbm_create_device(dri2_dpy->fd_display_gpu);
      if (gbm == NULL)
         return _eglError(EGL_NOT_INITIALIZED, "Mir: failed to create gbm device");
      dri2_dpy->own_device = true;
   } else {
      memcpy(&gbm, platform.data, sizeof gbm);
      dri2_dpy->fd_display_gpu = os_dupfd_cloexec(gbm_device_get_fd(gbm));
      if (dri2_dpy->fd_display_gpu < 0)
         return _eglError(EGL_NOT_INITIALIZED, "Mir: no usable gbm device fd");
   }
   dri2_dpy->gbm_dri = gbm_dri_device(gbm);

   err = dri2_mir_setup_gbm(disp, gbm);
   if (err)
      return _eglError(EGL_NOT_INITIALIZED, err);

   for (unsigned i = 0; dri2_dpy->driver_configs[i]; i++) {
      const struct gl_config *gl_config = (struct gl_config *)dri2_dpy->driver_configs[i];

      if (gl_config->color_format == PIPE_FORMAT_BGRA8888_UNORM)
         dri2_add_config(disp, dri2_dpy->driver_configs[i], EGL_WINDOW_BIT, NULL);
   }

   disp->Extensions.KHR_image_pixmap = EGL_TRUE;

   dri2_dpy->vtbl = &dri2_mir_display_vtbl;

   return EGL_TRUE;
}

void
dri2_teardown_mir(struct dri2_egl_display *dri2_dpy)
{
   if (dri2_dpy->own_device)
      gbm_device_destroy(&dri2_dpy->gbm_dri->base);
}
'''
wr(f,t)

# ---- platform_rs.c
f=D+'platform_rs.c'; t=rd(f)
t=cut(t,'static int\nget_format_bpp','static struct gbm_bo *\ncreate_gbm_bo')
t=cut(t,'static __DRIbuffer*\ndri2_rs_get_buffers_with_format','static struct dri2_egl_display_vtbl')
t=common(t)
t=t.replace('dri2_surf->local_buffers[__DRI_BUFFER_BACK_LEFT]->fd','dri2_surf->back->fd')
t=t.replace('   struct dri2_egl_display *dri2_dpy = dri2_egl_display(disp);\n   struct dri2_egl_surface *dri2_surf = dri2_egl_surface(surf);\n   int i;\n','   struct dri2_egl_surface *dri2_surf = dri2_egl_surface(surf);\n')
i=t.index('static void set_auth_fd')
t=t[:i]+r'''struct auth_fd {
   pthread_mutex_t lock;
   pthread_cond_t cv;
   bool done;
   int fd;
};

static void
set_auth_fd(int auth_fd, void *context)
{
   struct auth_fd *auth = context;

   pthread_mutex_lock(&auth->lock);
   auth->fd = os_dupfd_cloexec(auth_fd);
   auth->done = true;
   pthread_cond_signal(&auth->cv);
   pthread_mutex_unlock(&auth->lock);
}

static void
mir_add_configs_for_visuals(_EGLDisplay *disp)
{
   struct dri2_egl_display *dri2_dpy = dri2_egl_display(disp);
   static const struct {
      int format;
      enum pipe_format pipe_format;
   } visuals[] = {
      { mir_pixel_format_rgb_565,   PIPE_FORMAT_B5G6R5_UNORM },
      { mir_pixel_format_argb_8888, PIPE_FORMAT_BGRA8888_UNORM },
      { mir_pixel_format_abgr_8888, PIPE_FORMAT_RGBA8888_UNORM },
      { mir_pixel_format_xbgr_8888, PIPE_FORMAT_RGBX8888_UNORM },
      { mir_pixel_format_xrgb_8888, PIPE_FORMAT_BGRX8888_UNORM },
   };

   for (unsigned i = 0; dri2_dpy->driver_configs[i]; i++) {
      const struct gl_config *gl_config = (struct gl_config *)dri2_dpy->driver_configs[i];

      for (unsigned j = 0; j < ARRAY_SIZE(visuals); j++) {
         const EGLint attrs[] = {
            EGL_NATIVE_VISUAL_ID,   visuals[j].format,
            EGL_NATIVE_VISUAL_TYPE, visuals[j].format,
            EGL_NONE
         };

         if (visuals[j].pipe_format == gl_config->color_format)
            dri2_add_config(disp, dri2_dpy->driver_configs[i],
                            EGL_WINDOW_BIT | EGL_PBUFFER_BIT, attrs);
      }
   }
}

EGLBoolean
dri2_initialize_rs(_EGLDisplay *disp)
{
   struct dri2_egl_display *dri2_dpy = dri2_egl_display(disp);
   struct auth_fd auth = { .fd = -1 };
   struct gbm_device *gbm;
   const char *err;

   dri2_dpy->mir_conn = disp->PlatformDisplay;

   MirExtensionMesaDRMAuthV1 const *ext =
      mir_extension_mesa_drm_auth_v1(dri2_dpy->mir_conn);
   if (!ext)
      return _eglError(EGL_NOT_INITIALIZED, "Mir (RS): server has no DRM authentication");

   pthread_mutex_init(&auth.lock, NULL);
   pthread_cond_init(&auth.cv, NULL);
   ext->drm_auth_fd(dri2_dpy->mir_conn, set_auth_fd, &auth);
   pthread_mutex_lock(&auth.lock);
   while (!auth.done)
      pthread_cond_wait(&auth.cv, &auth.lock);
   pthread_mutex_unlock(&auth.lock);
   pthread_mutex_destroy(&auth.lock);
   pthread_cond_destroy(&auth.cv);

   dri2_dpy->fd_display_gpu = auth.fd;
   if (auth.fd < 0)
      return _eglError(EGL_NOT_INITIALIZED, "Mir (RS): no usable display fd");

   gbm = gbm_create_device(dri2_dpy->fd_display_gpu);
   if (gbm == NULL)
      return _eglError(EGL_NOT_INITIALIZED, "Mir (RS): failed to create gbm device");
   dri2_dpy->own_device = true;
   dri2_dpy->gbm_dri = gbm_dri_device(gbm);

   err = dri2_mir_setup_gbm(disp, gbm);
   if (err)
      return _eglError(EGL_NOT_INITIALIZED, err);

   mir_add_configs_for_visuals(disp);

   dri2_dpy->vtbl = &dri2_rs_display_vtbl;

   return EGL_TRUE;
}
'''
wr(f,t)
print('ported')
