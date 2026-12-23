#!/usr/bin/env python3
"""Offscreen (pbuffer) surfaces for the Mir EGL platform. Run once after port_mir.py: python3 -I add_pbuffer.py <src>
Written by an AI (Claude). Ubuntu Touch's on-screen keyboard asks for them and got no EGL config."""
import sys
D = sys.argv[1] + '/src/egl/drivers/dri2/'
def edit(name, *subs):
    t = open(D + name).read()
    assert 'dri2_mir_create_pbuffer_surface' not in t, name + ': already done'
    for a, b in subs:
        assert t.count(a) == 1, (name, a, t.count(a))
        t = t.replace(a, b)
    open(D + name, 'w').write(t)

NEW = '''/* As in platform_surfaceless.c, the one buffer of a pbuffer is a front buffer. */
_EGLSurface *
dri2_mir_create_pbuffer_surface(_EGLDisplay *disp, _EGLConfig *conf,
                                const EGLint *attrib_list)
{
   struct dri2_egl_display *dri2_dpy = dri2_egl_display(disp);
   struct dri2_egl_config *dri2_conf = dri2_egl_config(conf);
   struct dri2_egl_surface *dri2_surf;
   const struct dri_config *config;

   dri2_surf = calloc(1, sizeof *dri2_surf);
   if (!dri2_surf) {
      _eglError(EGL_BAD_ALLOC, "eglCreatePbufferSurface");
      return NULL;
   }

   if (!dri2_init_surface(&dri2_surf->base, disp, EGL_PBUFFER_BIT, conf,
                          attrib_list, false, NULL))
      goto cleanup_surf;

   clear_cached_buffers(dri2_surf);

   config = dri2_get_dri_config(dri2_conf, EGL_PBUFFER_BIT,
                                dri2_surf->base.GLColorspace);
   if (!config) {
      _eglError(EGL_BAD_MATCH, "Unsupported surfacetype/colorspace configuration");
      goto cleanup_surf;
   }

   dri2_surf->visual = dri2_image_format_for_pbuffer_config(dri2_dpy, config);
   if (!dri2_mir_create_drawable(dri2_dpy, config, dri2_surf, GBM_FORMAT_ARGB8888))
      goto cleanup_surf;

   return &dri2_surf->base;

cleanup_surf:
   free(dri2_surf);
   return NULL;
}

EGLBoolean
dri2_mir_destroy_pbuffer_surface(_EGLDisplay *disp, _EGLSurface *surf)
{
   struct dri2_egl_surface *dri2_surf = dri2_egl_surface(surf);

   driDestroyDrawable(dri2_surf->dri_drawable);
   if (dri2_surf->front)
      dri2_destroy_image(dri2_surf->front);

   free(dri2_surf->gbm_surf);
   dri2_fini_surface(surf);
   free(surf);

   return EGL_TRUE;
}

'''
GUARD = '   if (%s->Type == EGL_PBUFFER_BIT)\n      return %s;\n\n'
def guard(head, var, ret): return head, head + GUARD % (var, ret)
DESTROY = 'dri2_mir_destroy_pbuffer_surface(disp, surf)'
S = '(_EGLDisplay *disp, _EGLSurface *surf)\n{\n'
I = '(_EGLDisplay *disp, _EGLSurface *surf, EGLint interval)\n{\n'
W = '(_EGLDisplay *disp, _EGLSurface *draw,\n                     const EGLint *rects, EGLint n_rects)\n{\n'
rs = open(D + 'platform_rs.c').read()
i = rs.index('dri2_rs_swap_buffers(_EGLDisplay'); rs_swap = rs[i:rs.index('{\n', i) + 2]
i = rs.index('            dri2_add_config(disp, dri2_dpy->driver_configs[i],'); rs_conf = rs[i:rs.index(';\n', i)]
assert rs_conf.count('EGL_WINDOW_BIT') == 1, rs_conf

edit('platform_mir.c',
  ('''   struct dri2_egl_surface *dri2_surf = loaderPrivate;

   if (buffer_mask & __DRI_IMAGE_BUFFER_BACK) {''', '''   struct dri2_egl_surface *dri2_surf = loaderPrivate;

   if (dri2_surf->base.Type == EGL_PBUFFER_BIT) {
      buffers->image_mask = 0;
      buffers->front = NULL;
      buffers->back = NULL;

      if (buffer_mask & __DRI_IMAGE_BUFFER_FRONT) {
         if (!dri2_surf->front)
            dri2_surf->front = dri_create_image(
               dri2_egl_display(dri2_surf->base.Resource.Display)->dri_screen_render_gpu,
               dri2_surf->base.Width, dri2_surf->base.Height,
               dri2_surf->visual, NULL, 0, 0, NULL);
         if (!dri2_surf->front)
            return 0;

         buffers->image_mask = __DRI_IMAGE_BUFFER_FRONT;
         buffers->front = dri2_surf->front;
      }

      return 1;
   }

   if (buffer_mask & __DRI_IMAGE_BUFFER_BACK) {'''),
  guard('dri2_destroy_mir_surface' + S, 'surf', DESTROY),
  guard('dri2_set_swap_interval' + I, 'surf', 'EGL_TRUE'),
  guard('dri2_swap_buffers' + W, 'draw', 'EGL_TRUE'),
  ('static const struct dri2_egl_display_vtbl dri2_mir_display_vtbl = {\n',
   NEW + 'static const struct dri2_egl_display_vtbl dri2_mir_display_vtbl = {\n   .create_pbuffer_surface = dri2_mir_create_pbuffer_surface,\n'),
  ('driver_configs[i], EGL_WINDOW_BIT, NULL);', 'driver_configs[i],\n                         EGL_WINDOW_BIT | EGL_PBUFFER_BIT, NULL);'))
edit('platform_rs.c',
  guard('dri2_rs_destroy_surface' + S, 'surf', DESTROY),
  guard('dri2_rs_swap_interval' + I, 'surf', 'EGL_TRUE'),
  guard(rs_swap, 'draw', 'EGL_TRUE'),
  (rs_conf, rs_conf.replace('EGL_WINDOW_BIT', 'EGL_WINDOW_BIT | EGL_PBUFFER_BIT')),
  ('dri2_rs_display_vtbl = {\n', 'dri2_rs_display_vtbl = {\n   .create_pbuffer_surface = dri2_mir_create_pbuffer_surface,\n'))
h = open(D + 'egl_dri2.h').read(); a = 'EGLBoolean\ndri2_mir_create_drawable('
edit('egl_dri2.h', (a, '''_EGLSurface *
dri2_mir_create_pbuffer_surface(_EGLDisplay *disp, _EGLConfig *conf,
                                const EGLint *attrib_list);

EGLBoolean
dri2_mir_destroy_pbuffer_surface(_EGLDisplay *disp, _EGLSurface *surf);

''' + a))
