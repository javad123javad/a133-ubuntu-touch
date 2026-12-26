#!/usr/bin/env python3
# Usage: small_windows.py MESA_SOURCE
# Mir 1.8 only asks for display buffers from 800x600 on. Smaller ones would lie in the graphics chip's memory, whose handles Mir
# can't share on this tablet (display and graphics chip are two devices): windows below that size, like the questions for
# permissions, never appeared and their programs waited forever. So make all of them display buffers.
# AI-written (Claude), not for upstream.
import sys
p=sys.argv[1]+'/src/gbm/backends/dri/gbm_dri.c'; s=open(p).read()
a='''   if (usage & GBM_BO_USE_SCANOUT)
      dri_use |= __DRI_IMAGE_USE_SCANOUT;
   if (usage & GBM_BO_USE_CURSOR)'''
b='''   /* A133: Mir 1.8 can only share display buffers, but does not ask for them for small windows */
   if (usage & (GBM_BO_USE_SCANOUT | GBM_BO_USE_RENDERING))
      dri_use |= __DRI_IMAGE_USE_SCANOUT;
   if (usage & GBM_BO_USE_CURSOR)'''
if b in s: sys.exit('already changed')
i=s.index('\ngbm_dri_bo_create(')          # the same lines are in another function before it
assert s[i:].count(a)==1; open(p,'w').write(s[:i]+s[i:].replace(a,b)); print('changed')
