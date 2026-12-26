#!/usr/bin/python3
"""Mesa 26.3.3, Zink: no needless barrier (and split render pass) for textures that stay bound from one batch to the next.
Usage: stale_access.py MESA_SOURCE_DIR      (AI-written, not for upstream)

A texture is written, then a barrier for reading it is recorded in the reordered command buffer: that is noted in
'unordered_access' only, 'access' still says "written". When the next batch takes over the bound textures it marks them as used in
order. If such a texture is then bound again during a render pass, Zink sees the old write, ends the pass and adds a barrier. If the
depth buffer was not to be stored after the pass, it is lost for the rest of the frame: missing text in Qt Quick apps."""
import sys
p = sys.argv[1] + '/src/gallium/drivers/zink/zink_context.c'
s = open(p).read()
def r(a, b):
    global s
    assert s.count(a) == 1, (a, s.count(a))
    s = s.replace(a, b)
r('''static void
update_resource_refs_for_stage(struct zink_context *ctx, mesa_shader_stage stage)
{''', '''/* the last access of an earlier batch may have been synchronized by its reordered cmdbuf only:
 * ordered barriers in this batch must start from there, or they split the renderpass for nothing
 */
static ALWAYS_INLINE void
carry_over_unordered_access(struct zink_context *ctx, struct zink_resource *res)
{
   if (res->obj->is_buffer || !res->obj->unordered_access || zink_resource_usage_matches(res, ctx->bs))
      return;
   res->obj->access = res->obj->unordered_access;
   res->obj->access_stage = res->obj->unordered_access_stage;
   res->obj->unordered_access = 0;
   res->obj->unordered_access_stage = 0;
}

static void
update_resource_refs_for_stage(struct zink_context *ctx, mesa_shader_stage stage)
{''')
r('''            zink_batch_resource_usage_set(ctx->bs, res, is_write, is_buffer);
            if (!ctx->unordered_blitting)
''', '''            if (!ctx->unordered_blitting)
               carry_over_unordered_access(ctx, res);
            zink_batch_resource_usage_set(ctx->bs, res, is_write, is_buffer);
            if (!ctx->unordered_blitting)
''')
r('''            zink_batch_resource_usage_set(ctx->bs, res, r->access & PIPE_IMAGE_ACCESS_WRITE, res->obj->is_buffer);
''', '''            if (!ctx->unordered_blitting)
               carry_over_unordered_access(ctx, res);
            zink_batch_resource_usage_set(ctx->bs, res, r->access & PIPE_IMAGE_ACCESS_WRITE, res->obj->is_buffer);
''')
open(p, 'w').write(s)
