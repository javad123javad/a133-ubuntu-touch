/* PulseAudio 16.1 module: the volume slider sets the Bluetooth speaker's own volume.
 *
 * Ubuntu Touch's slider changes the volume of the music (stream role "multimedia"). A Bluetooth speaker with "absolute volume" has a second
 * one, the volume of its PulseAudio sink, that no slider shows: at 38 % and 40 % nothing was heard. Here, on such a speaker:
 * - The speaker gets the slider's value (volume_sliders.c starts the music at 25 %, which is far too loud on a speaker), and the music is sent at full level: a volume factor takes its own attenuation back.
 * - On connecting, the slider takes the speaker's level (never the other way round, so nothing gets loud); its own buttons move the slider.
 * - Other sounds keep their level but never get louder than the speaker's volume.
 * - The tablet's own level comes back when the speaker leaves, also if nothing plays then or after a restart (state file).
 *
 * Between two steps the sound may be too quiet for a moment, never too loud: a factor grows only after the attenuation is in place.
 * Uses PulseAudio's internal headers: build for exactly the installed version (build_speaker_volume.sh). */
#include <config.h>
#include <stdio.h>
#include <sys/socket.h>
#include <unistd.h>
#include <pulse/rtclock.h>
#include <pulse/timeval.h>
#include <pulse/xmalloc.h>
#include <pulsecore/core.h>
#include <pulsecore/core-rtclock.h>
#include <pulsecore/core-util.h>
#include <pulsecore/hashmap.h>
#include <pulsecore/log.h>
#include <pulsecore/modargs.h>
#include <pulsecore/module.h>
#include <pulsecore/sink.h>
#include <pulsecore/sink-input.h>

PA_MODULE_AUTHOR("a133-ubuntu-touch");
PA_MODULE_DESCRIPTION("The volume slider sets the Bluetooth speaker's own volume");
PA_MODULE_VERSION(PACKAGE_VERSION);
PA_MODULE_LOAD_ONCE(true);
PA_MODULE_USAGE("api=<device.api of the speakers, bluez by default; another one for tests> floor=<music volume of the slider's lowest step in percent, as in volume_sliders.c; 25 by default>");

#define KEY "speaker-volume"
#define STEP (PA_VOLUME_NORM / 127)		/* the speaker knows 0..127 */
#define SOON (50 * PA_USEC_PER_MSEC)
#define ECHO (700 * PA_USEC_PER_MSEC)		/* the speaker's answers to our own changes, maybe late and in between */

struct userdata {
	pa_core *core;
	char *api, *state;
	pa_volume_t floor;		/* "music level" below: with the slider's low end, as streams have it */
	pa_hashmap *factors;		/* sink input -> pa_volume_t* now in force */
	pa_time_event *timer;
	pa_usec_t quiet_until;		/* until then the speaker's reports are echoes */
	pa_volume_t tablet, speaker;	/* the music's level away from the speaker, and the last one on it */
	bool on_speaker;		/* the role's stored level is the speaker's */
	bool busy;			/* our own change: hooks do nothing */
};

static const char *const args[] = { "api", "floor", NULL };

static bool near(pa_volume_t a, pa_volume_t b) { return (a > b ? a - b : b - a) <= STEP + STEP / 2; }

static bool managed(struct userdata *u, pa_sink *s)
{
	const char *api = s ? pa_proplist_gets(s->proplist, PA_PROP_DEVICE_API) : NULL, *p;

	if (!api || !pa_streq(api, u->api) || !(s->flags & PA_SINK_HW_VOLUME_CTRL))
		return false;
	p = pa_proplist_gets(s->proplist, "bluetooth.protocol");
	return !p || pa_streq(p, "a2dp_sink");	/* not calls */
}

static bool is_music(pa_proplist *p) { const char *r = pa_proplist_gets(p, PA_PROP_MEDIA_ROLE); return r && pa_streq(r, "multimedia"); }

/* speaker 0..100 % <-> music level floor..100 %; 0 stays 0 */
static pa_volume_t to_music(struct userdata *u, pa_volume_t v)
{
	return v ? u->floor + (uint64_t)PA_MIN(v, PA_VOLUME_NORM) * (PA_VOLUME_NORM - u->floor) / PA_VOLUME_NORM : 0;
}

static pa_volume_t to_speaker(struct userdata *u, pa_volume_t v)
{
	if (!v || v >= PA_VOLUME_NORM)
		return PA_MIN(v, PA_VOLUME_NORM);
	return PA_MAX(STEP + 1, v <= u->floor ? 0 : (uint64_t)(v - u->floor) * PA_VOLUME_NORM / (PA_VOLUME_NORM - u->floor));	/* not silent */
}

/* the speaker's volume as music level */
static pa_volume_t sink_level(struct userdata *u, pa_sink *s) { return to_music(u, pa_cvolume_max(pa_sink_get_volume(s, false))); }

static void save_state(struct userdata *u)
{
	FILE *f;

	if (!u->on_speaker) {
		unlink(u->state);
		return;
	}
	if (!(f = pa_fopen_cloexec(u->state, "w")))
		return;
	fprintf(f, "%u %u\n", u->tablet, u->speaker);
	fclose(f);
}

static void later(struct userdata *u, pa_usec_t t) { pa_core_rttime_restart(u->core, u->timer, pa_rtclock_now() + t); }

/* what the stream lacks to full level or, for a sound louder than the speaker's volume, to that sound's own level */
static void set_factor(struct userdata *u, pa_sink_input *i, bool only_down)
{
	pa_volume_t m = PA_MAX(sink_level(u, i->sink), pa_cvolume_max(&i->volume)), f, *old = pa_hashmap_get(u->factors, i);
	pa_cvolume v;

	f = m == 0 || m >= PA_VOLUME_NORM ? PA_VOLUME_NORM : pa_sw_volume_divide(PA_VOLUME_NORM, m);
	if (old ? *old == f : f == PA_VOLUME_NORM)
		return;
	if (only_down && f > (old ? *old : PA_VOLUME_NORM)) {
		later(u, SOON);
		return;
	}
	pa_log_debug("Stream %u: factor for %u %% (speaker's level %u %%)", i->index, (unsigned)((uint64_t)m * 100 / PA_VOLUME_NORM), (unsigned)((uint64_t)sink_level(u, i->sink) * 100 / PA_VOLUME_NORM));
	if (old) {
		pa_sink_input_remove_volume_factor(i, KEY);
		pa_hashmap_remove_and_free(u->factors, i);
	}
	if (f == PA_VOLUME_NORM)
		return;
	pa_sink_input_add_volume_factor(i, KEY, pa_cvolume_set(&v, i->sample_spec.channels, f));
	old = pa_xnew(pa_volume_t, 1);
	*old = f;
	pa_hashmap_put(u->factors, i, old);
}

static void drop_factor(struct userdata *u, pa_sink_input *i)
{
	if (pa_hashmap_remove_and_free(u->factors, i) >= 0)
		pa_sink_input_remove_volume_factor(i, KEY);
}

static void set_music(struct userdata *u, pa_sink_input *i, pa_volume_t level)
{
	pa_cvolume v;

	if (!i->volume_writable || pa_cvolume_max(&i->volume) == level)
		return;
	u->busy = true;
	pa_sink_input_set_volume(i, pa_cvolume_set(&v, i->sample_spec.channels, level), true, true);
	u->busy = false;
}

static void set_speaker(struct userdata *u, pa_sink *s, pa_volume_t level)
{
	pa_cvolume v;

	level = to_speaker(u, level);
	if (pa_cvolume_max(pa_sink_get_volume(s, false)) == level)
		return;
	u->quiet_until = pa_rtclock_now() + ECHO;
	u->busy = true;
	pa_sink_set_volume(s, pa_cvolume_set(&v, s->sample_spec.channels, level), true, true);
	u->busy = false;
	later(u, ECHO);
}

/* The level music has to start with on this sink; asked is the one it comes with */
static pa_volume_t music_level(struct userdata *u, pa_sink *s, pa_volume_t asked)
{
	if (managed(u, s)) {
		if (!u->on_speaker) {
			if (u->tablet == PA_VOLUME_INVALID)
				u->tablet = asked;
			u->on_speaker = true;
		} else if (!near(asked, u->speaker) && !near(asked, u->tablet))
			set_speaker(u, s, asked);	/* the slider was moved while nothing played */
		u->speaker = sink_level(u, s);
		save_state(u);
		return u->speaker;
	}
	if (u->on_speaker) {
		if (near(asked, u->speaker))
			asked = u->tablet;
		u->on_speaker = false;
		save_state(u);
	}
	return u->tablet = asked;
}

static void join(struct userdata *u, pa_sink_input *i)
{
	if (is_music(i->proplist))
		set_music(u, i, music_level(u, i->sink, pa_cvolume_max(&i->volume)));
	if (managed(u, i->sink))
		set_factor(u, i, false);
	else
		drop_factor(u, i);
}

/* Bring music and factors in line with what the speaker says now */
static void follow_speakers(struct userdata *u)
{
	pa_sink *s;
	pa_sink_input *i;
	uint32_t si, ii;

	PA_IDXSET_FOREACH(s, u->core->sinks, si) {
		if (!PA_SINK_IS_LINKED(s->state) || !managed(u, s))
			continue;
		PA_IDXSET_FOREACH(i, s->inputs, ii) {
			if (!PA_SINK_INPUT_IS_LINKED(i->state))
				continue;
			if (is_music(i->proplist)) {
				if (!u->on_speaker)
					music_level(u, s, pa_cvolume_max(&i->volume));
				if (!near(pa_cvolume_max(&i->volume), sink_level(u, s))) {
					set_music(u, i, sink_level(u, s));
					u->speaker = sink_level(u, s);
				}
			}
			set_factor(u, i, false);
		}
	}
}

static void timer_cb(pa_mainloop_api *a, pa_time_event *e, const struct timeval *t, void *userdata)
{
	struct userdata *u = userdata;

	follow_speakers(u);
	if (u->on_speaker)
		save_state(u);
}

static pa_hook_result_t fixate_cb(pa_core *c, pa_sink_input_new_data *d, struct userdata *u)
{
	pa_volume_t asked, level;
	pa_cvolume v;

	if (!d->sink || !is_music(d->proplist) || !d->volume_writable)
		return PA_HOOK_OK;
	asked = d->volume_is_set ? pa_cvolume_max(&d->volume) : PA_VOLUME_NORM;
	if ((level = music_level(u, d->sink, asked)) != asked) {
		pa_sink_input_new_data_set_volume(d, pa_cvolume_set(&v, d->sample_spec.channels, level));
		d->volume_is_absolute = true;
		d->save_volume = true;
	}
	return PA_HOOK_OK;
}

static pa_hook_result_t put_cb(pa_core *c, pa_sink_input *i, struct userdata *u)
{
	if (i->sink)
		join(u, i);
	return PA_HOOK_OK;
}

/* Still on the speaker: the tablet's level goes in before the other sink plays anything */
static pa_hook_result_t move_start_cb(pa_core *c, pa_sink_input *i, struct userdata *u)
{
	pa_sink_input *j;
	uint32_t n;

	if (!i->sink || !managed(u, i->sink))
		return PA_HOOK_OK;
	if (is_music(i->proplist) && u->on_speaker) {
		PA_IDXSET_FOREACH(j, i->sink->inputs, n)
			if (PA_SINK_INPUT_IS_LINKED(j->state) && is_music(j->proplist)) {
				drop_factor(u, j);
				set_music(u, j, u->tablet);
			}
		u->on_speaker = false;
		save_state(u);
	}
	drop_factor(u, i);
	return PA_HOOK_OK;
}

static pa_hook_result_t unlink_cb(pa_core *c, pa_sink_input *i, struct userdata *u)
{
	pa_hashmap_remove_and_free(u->factors, i);
	return PA_HOOK_OK;
}

static pa_hook_result_t music_changed_cb(pa_core *c, pa_sink_input *i, struct userdata *u)
{
	pa_volume_t v = pa_cvolume_max(&i->volume);
	pa_sink_input *j;
	uint32_t n;

	if (u->busy || !i->sink || !PA_SINK_INPUT_IS_LINKED(i->state))
		return PA_HOOK_OK;
	if (!managed(u, i->sink)) {
		if (is_music(i->proplist) && !u->on_speaker)
			u->tablet = v;
		return PA_HOOK_OK;
	}
	if (is_music(i->proplist)) {
		if (!u->on_speaker) {
			if (u->tablet == PA_VOLUME_INVALID)
				u->tablet = v;
			u->on_speaker = true;
		}
		u->speaker = v;
		set_speaker(u, i->sink, v);
	}
	PA_IDXSET_FOREACH(j, i->sink->inputs, n)
		if (PA_SINK_INPUT_IS_LINKED(j->state))
			set_factor(u, j, true);
	return PA_HOOK_OK;
}

static pa_hook_result_t sink_changed_cb(pa_core *c, pa_sink *s, struct userdata *u)
{
	pa_usec_t now = pa_rtclock_now();

	if (!u->busy && managed(u, s))
		later(u, u->quiet_until > now ? u->quiet_until - now : SOON);
	return PA_HOOK_OK;
}

/* A speaker at full volume reports no change after connecting: look once more */
static pa_hook_result_t sink_put_cb(pa_core *c, pa_sink *s, struct userdata *u)
{
	later(u, 3 * PA_USEC_PER_SEC);
	return PA_HOOK_OK;
}

int pa__init(pa_module *m)
{
	pa_modargs *ma = pa_modargs_new(m->argument, args);
	struct userdata *u;
	pa_sink_input *i;
	uint32_t n;
	FILE *f;

	if (!ma) {
		pa_log("Bad arguments");
		return -1;
	}
	if (m->core->flat_volumes) {	/* there the two volumes are one already */
		pa_modargs_free(ma);
		return -1;
	}
	m->userdata = u = pa_xnew0(struct userdata, 1);
	u->core = m->core;
	u->api = pa_xstrdup(pa_modargs_get_value(ma, "api", "bluez"));
	n = 25;
	pa_modargs_get_value_u32(ma, "floor", &n);
	u->floor = PA_VOLUME_NORM / 100 * PA_MIN(n, 90u);
	if (n == 25)
		u->floor = PA_VOLUME_NORM / 4;
	pa_modargs_free(ma);
	u->tablet = u->speaker = PA_VOLUME_INVALID;
	u->factors = pa_hashmap_new_full(pa_idxset_trivial_hash_func, pa_idxset_trivial_compare_func, NULL, pa_xfree);
	u->timer = pa_core_rttime_new(m->core, PA_USEC_INVALID, timer_cb, u);
	u->state = pa_state_path(KEY, true);
	if (u->state && (f = pa_fopen_cloexec(u->state, "r"))) {
		u->on_speaker = fscanf(f, "%u %u", &u->tablet, &u->speaker) == 2 && PA_VOLUME_IS_VALID(u->tablet) && PA_VOLUME_IS_VALID(u->speaker);
		if (!u->on_speaker)
			u->tablet = u->speaker = PA_VOLUME_INVALID;
		fclose(f);
	}
#define HOOK(h, prio, cb) pa_module_hook_connect(m, &m->core->hooks[PA_CORE_HOOK_##h], prio, (pa_hook_cb_t)cb, u)
	HOOK(SINK_INPUT_FIXATE, PA_HOOK_LATE, fixate_cb);
	HOOK(SINK_INPUT_PUT, PA_HOOK_EARLY, put_cb);
	HOOK(SINK_INPUT_MOVE_START, PA_HOOK_EARLY, move_start_cb);
	HOOK(SINK_INPUT_MOVE_FINISH, PA_HOOK_EARLY, put_cb);
	HOOK(SINK_INPUT_UNLINK_POST, PA_HOOK_LATE, unlink_cb);
	HOOK(SINK_INPUT_VOLUME_CHANGED, PA_HOOK_LATE, music_changed_cb);
	HOOK(SINK_VOLUME_CHANGED, PA_HOOK_LATE, sink_changed_cb);
	HOOK(SINK_PUT, PA_HOOK_LATE, sink_put_cb);
	PA_IDXSET_FOREACH(i, m->core->sink_inputs, n)
		if (PA_SINK_INPUT_IS_LINKED(i->state) && i->sink)
			join(u, i);
	return 0;
}

void pa__done(pa_module *m)
{
	struct userdata *u = m->userdata;
	pa_sink_input *i;
	uint32_t n;

	if (!u)
		return;
	PA_IDXSET_FOREACH(i, m->core->sink_inputs, n)
		if (PA_SINK_INPUT_IS_LINKED(i->state) && i->sink)
			move_start_cb(m->core, i, u);
	m->core->mainloop->time_free(u->timer);
	pa_hashmap_free(u->factors);
	pa_xfree(u->state);
	pa_xfree(u->api);
	pa_xfree(u);
	m->userdata = NULL;
}
