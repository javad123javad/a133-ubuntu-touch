#!/usr/bin/python3
"""Mesa 26.3.3, Zink: no endless recursion with multisampled_render_to_texture and a pending partial clear (browser crash).
Usage: shadow_recursion.py MESA_SOURCE_DIR      (AI-written, not for upstream)

Before drawing goes on in such a texture its content is copied to the multisampled image. That copy changes the framebuffer, which
executes the pending clears, which begin a render pass on the old framebuffer, which starts the same copy again, until the stack is
full ("u_blitter: Caught recursion"). The clears of the other attachments were put aside for the copy, those of the copied one were
not. Now all are, and they are applied after the copy, where they belong."""
import sys
p = sys.argv[1] + '/src/gallium/drivers/zink/zink_render_pass.c'
s = open(p).read()
def r(a, b):
    global s
    assert s.count(a) == 1, (a, s.count(a))
    s = s.replace(a, b)
r('''      unsigned clear_mask = i == PIPE_MAX_COLOR_BUFS ?
                              (BITFIELD_MASK(PIPE_MAX_COLOR_BUFS) << 2) :
                              (PIPE_CLEAR_DEPTHSTENCIL | ((BITFIELD_MASK(PIPE_MAX_COLOR_BUFS) & ~BITFIELD_BIT(i)) << 2));
      unsigned clears_enabled = ctx->clears_enabled & clear_mask;
      unsigned rp_clears_enabled = ctx->rp_clears_enabled & clear_mask;
      ctx->clears_enabled &= ~clear_mask;
      ctx->rp_clears_enabled &= ~clear_mask;
''', '''      /* store all clears: executing one from the fb unbind would begin this renderpass and recurse,
       * and partial clears of this attachment must land on top of the replicated contents
       */
      unsigned clears_enabled = ctx->clears_enabled;
      unsigned rp_clears_enabled = ctx->rp_clears_enabled;
      ctx->clears_enabled = 0;
      ctx->rp_clears_enabled = 0;
''')
open(p, 'w').write(s)
