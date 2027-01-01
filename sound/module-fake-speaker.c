/* For speaker_volume_test.sh: makes a null sink behave like a Bluetooth speaker with its own volume (0..127). Argument: sink name */
#include <config.h>
#include <sys/socket.h>
#include <pulsecore/core.h>
#include <pulsecore/core-util.h>
#include <pulsecore/module.h>
#include <pulsecore/sink.h>
PA_MODULE_VERSION(PACKAGE_VERSION);
static void vol(pa_sink *s){pa_volume_t g=(uint64_t)pa_cvolume_max(&s->real_volume)*127/PA_VOLUME_NORM;pa_cvolume_set(&s->real_volume,s->sample_spec.channels,(uint64_t)g*PA_VOLUME_NORM/127);}
int pa__init(pa_module *m){pa_sink *s;uint32_t i;PA_IDXSET_FOREACH(s,m->core->sinks,i)if(pa_streq(s->name,m->argument)){pa_sink_set_soft_volume(s,NULL);pa_sink_set_set_volume_callback(s,vol);}return 0;}
