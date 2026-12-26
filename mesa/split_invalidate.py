#!/usr/bin/python3
"""Mesa 26.3.3: keep depth (and color) data when a render pass is split in the middle of a frame.
Usage: split_invalidate.py MESA_SOURCE_DIR      (AI-written, not for upstream)

An app that swaps buffers does not need the depth buffer any more, so the threaded context tells the driver to throw it away at the
end of the render pass. The driver has to decide that when the pass begins. If a copy, a flush or the like then ends the pass early
(Qt Quick enlarging its letter texture between two draws), the depth is gone for the rest of the frame, and what is drawn after that
fails the depth test. So: after such a call the hint is not given for this pass."""
import sys
def edit(path, pairs):
    s = open(path).read()
    for a, b in pairs:
        assert s.count(a) == 1, (path, a, s.count(a))
        s = s.replace(a, b)
    open(path, 'w').write(s)
D = sys.argv[1] + '/src/gallium/auxiliary/util/u_threaded_context'
edit(D + '.h', [('''         uint8_t pad2 : 4;
         uint16_t pad3;
''', '''         uint8_t pad2 : 4;
         /* internal tc use; a call after the first draw/clear may make the driver end the renderpass early */
         bool may_split : 1;
         uint16_t pad3 : 15;
''')])
s = open(D + '.c').read()
a = s.index('tc_add_sized_call(struct threaded_context *tc'); e = s.index('\n}\n', a); body = s[a:e]
i = body.rindex('   return call;')
body = body[:i] + '''   /* info may be new here if this call started a new batch */
   if (tc_call_may_split_rp(id) && tc->renderpass_info_recording &&
       TC_RENDERPASS_INFO_HAS_WORK(tc->renderpass_info_recording->data32[0]))
      tc->renderpass_info_recording->may_split = true;

''' + body[i:]
s = s[:a] + body + s[e:]
open(D + '.c', 'w').write(s)
edit(D + '.c', [('''/* update metadata at draw time */
static void
tc_parse_draw(''', '''/* calls that can make a driver end the current renderpass before all of its draws are done:
 * attachments must be stored then, so invalidate hints cannot be used
 */
static ALWAYS_INLINE bool
tc_call_may_split_rp(enum tc_call_id id)
{
   switch (id) {
   case TC_CALL_flush:
   case TC_CALL_flush_deferred:
   case TC_CALL_fence_server_sync:
   case TC_CALL_resource_copy_region:
   case TC_CALL_image_copy_buffer:
   case TC_CALL_blit:
   case TC_CALL_generate_mipmap:
   case TC_CALL_texture_subdata:
   case TC_CALL_texture_unmap:
   case TC_CALL_buffer_subdata:
   case TC_CALL_buffer_unmap:
   case TC_CALL_transfer_flush_region:
   case TC_CALL_clear_buffer:
   case TC_CALL_clear_texture:
   case TC_CALL_clear_render_target:
   case TC_CALL_clear_depth_stencil:
   case TC_CALL_launch_grid:
   case TC_CALL_texture_barrier:
   case TC_CALL_memory_barrier:
   case TC_CALL_begin_query:
   case TC_CALL_end_query:
   case TC_CALL_get_query_result_resource:
   case TC_CALL_set_stream_output_targets:
      return true;
   default:
      return false;
   }
}

/* update metadata at draw time */
static void
tc_parse_draw('''),
('''   struct tc_renderpass_info *info = tc_get_renderpass_info(tc);
   if (info) {
      if (tc->fb_resources[PIPE_MAX_COLOR_BUFS] == resource) {
         info->zsbuf_invalidate = true;''', '''   struct tc_renderpass_info *info = tc_get_renderpass_info(tc);
   if (info) {
      if (tc->fb_resources[PIPE_MAX_COLOR_BUFS] == resource) {
         info->zsbuf_invalidate = !info->may_split;'''),
('''               info->cbuf_invalidate |= BITFIELD_BIT(i);''', '''               if (!info->may_split)
                  info->cbuf_invalidate |= BITFIELD_BIT(i);''')])
