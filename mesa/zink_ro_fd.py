#!/usr/bin/env python3
"""Zink: close the dma-buf of a display (scanout) buffer after importing it. python3 -I zink_ro_fd.py <mesa source>
Written by an AI (Claude). Each such buffer kept its file handle, and with it its memory, for ever."""
import sys
p = sys.argv[1] + '/src/gallium/drivers/zink/zink_resource.c'; t = open(p).read()
def sub(a, b):
    global t
    assert t.count(a) == 1, (a, t.count(a)); t = t.replace(a, b)
assert 'ro_fd' not in t, 'already done'
sub('''#ifdef HAVE_LIBDRM
   if (!whandle && screen->ro && (templ2.bind & PIPE_BIND_SCANOUT)) {
      struct winsys_handle handle;
''', '''#ifdef HAVE_LIBDRM
   struct winsys_handle handle;
   int ro_fd = -1;
   if (!whandle && screen->ro && (templ2.bind & PIPE_BIND_SCANOUT)) {
''')
sub('''      whandle = &handle;
   }
#endif

   res->obj = resource_object_create(screen, &templ2, whandle, &linear, res->modifiers, res->modifiers_count, loader_private, user_mem);
''', '''      whandle = &handle;
      ro_fd = handle.handle;
   }
#endif

   res->obj = resource_object_create(screen, &templ2, whandle, &linear, res->modifiers, res->modifiers_count, loader_private, user_mem);
#ifdef HAVE_LIBDRM
   /* the import has its own duplicate */
   if (ro_fd >= 0)
      close(ro_fd);
#endif
''')
open(p, 'w').write(t)
