/* Ubuntu Touch's volume sliders: a louder low end, and a second slider for ringtones and notifications.
 * Preloaded into ayatana-indicator-sound-service.
 *
 * 1. Low end.
 * The service uses the slider's value as PulseAudio volume, whose scale is cubic: 60 % is -13 dB, but 30 % -31 dB and 16 % -48 dB.
 * Here everything above 0 starts at FLOOR: 60 % is -9 dB, 30 % -19 dB, 16 % -26 dB. 0 and 100 % (and amplified values) stay.
 * Only the volumes per kind of sound (stream-restore roles, over D-Bus) are changed, in both directions, so the slider does not jump.
 * The warning for loud headphones works on the real volume of the stream and stays at its level; its "cancel" sets that level itself.
 *
 * 2. Second slider. PulseAudio keeps a volume per kind of sound. The service has one slider: music while music plays, otherwise alerts.
 * Here it gets music's entry when it asks for the one of alerts, so its slider stays on music (alarms and calls still take over while they
 * sound), and alerts get their own action and slider below it.
 *
 * aarch64-linux-gnu-gcc -O2 -Wall -shared -fPIC -s -o volume_sliders.so volume_sliders.c */
#define _GNU_SOURCE
#include <dlfcn.h>
#include <stdint.h>
#include <string.h>

#define NORM 65536u
#define FLOOR (NORM / 4)
#define WARN_DB (-8.0)		/* warning-volume-decibels */

typedef struct _GVariant GVariant;
extern GVariant *g_variant_new(const char *, ...), *g_variant_ref_sink(GVariant *), *g_variant_get_child_value(GVariant *, unsigned long);
extern void g_variant_get(GVariant *, const char *, ...), g_variant_unref(GVariant *);
extern void *g_variant_builder_new(const char *), g_variant_builder_add(void *, const char *, ...), g_variant_builder_unref(void *);
extern int g_variant_is_of_type(GVariant *, const char *);
extern unsigned long g_variant_n_children(GVariant *);
extern void g_object_set_data_full(void *, const char *, void *, void (*)(void *));
extern void *g_object_get_data(void *, const char *);
extern const char *g_dbus_message_get_member(void *);
extern uint32_t pa_sw_volume_from_dB(double);
extern GVariant *g_variant_new_double(double), *g_menu_item_get_attribute_value(void *, const char *, const void *);
extern double g_variant_get_double(GVariant *);
extern const char *g_action_get_name(void *);
extern void *g_simple_action_new_stateful(const char *, const void *, GVariant *), *g_menu_item_new(const char *, const char *);
extern void *g_themed_icon_new(const char *), *g_object_ref(void *);
extern GVariant *g_icon_serialize(void *);
extern void g_simple_action_set_state(void *, GVariant *), g_object_unref(void *), g_free(void *);
extern void g_menu_item_set_attribute_value(void *, const char *, GVariant *);
extern int g_menu_item_get_attribute(void *, const char *, const char *, ...);
extern unsigned long g_signal_connect_data(void *, const char *, void *, void *, void *, int);
extern unsigned g_dbus_connection_signal_subscribe(void *, const char *, const char *, const char *, const char *, const char *, int, void *, void *, void *);
extern int64_t g_get_monotonic_time(void);
extern char *g_strdup(const char *);

#define ENTRY "org.PulseAudio.Ext.StreamRestore1.RestoreEntry"
#define REAL(f) ({ static typeof(&f) p; if (!p) p = dlsym(RTLD_NEXT, #f); p; })

static uint32_t last_slider, last_volume;	/* the way back is exact for what we set */

static uint32_t to_volume(uint32_t s)
{
	uint32_t v = s, warn = pa_sw_volume_from_dB(WARN_DB);

	if (s && s < NORM && s != warn && s + 1 != warn)
		v = FLOOR + (uint64_t)s * (NORM - FLOOR) / NORM;
	last_slider = s;
	last_volume = v;
	return v;
}

static uint32_t to_slider(uint32_t v)
{
	if (v == last_volume)
		return last_slider;
	if (!v || v >= NORM)
		return v;
	/* set by somebody else below our lowest level: 1 % */
	return v <= FLOOR + NORM / 100 ? NORM / 100 : (uint64_t)(v - FLOOR) * NORM / (NORM - FLOOR);
}

/* a(uu), one entry per channel -> the same with the other scale, NULL if it is something else */
static GVariant *convert(GVariant *a, uint32_t (*f)(uint32_t))
{
	GVariant *e;
	uint32_t channel, v;
	unsigned long i, n;
	void *b;

	if (!g_variant_is_of_type(a, "a(uu)"))
		return NULL;
	n = g_variant_n_children(a);
	b = g_variant_builder_new("a(uu)");
	for (i = 0; i < n; i++) {
		e = g_variant_get_child_value(a, i);
		g_variant_get(e, "(uu)", &channel, &v);
		g_variant_unref(e);
		g_variant_builder_add(b, "(uu)", channel, f(v));
	}
	a = g_variant_new("a(uu)", b);
	g_variant_builder_unref(b);
	return a;
}

void g_dbus_connection_call(void *, const char *, const char *, const char *, const char *, GVariant *, const void *, int, int, void *, void *, void *);

#define ROLE "sink-input-by-media-role:"
#define PROPS "org.freedesktop.DBus.Properties"

static void *pulse, *alert_action;
static char *alert_path;
static double alert_value;
static int64_t alert_set_at;

static void show_alert(GVariant *a)	/* a(uu) */
{
	uint32_t channel, v;
	GVariant *e;

	if (!g_variant_is_of_type(a, "a(uu)") || !g_variant_n_children(a))
		return;
	e = g_variant_get_child_value(a, 0);
	g_variant_get(e, "(uu)", &channel, &v);
	g_variant_unref(e);
	alert_value = to_slider(v) / (double)NORM;
	if (alert_action)
		g_simple_action_set_state(alert_action, g_variant_new_double(alert_value));
}

static void alert_updated(void *c, const char *sender, const char *path, const char *iface, const char *signal, GVariant *par, void *data)
{
	GVariant *a;

	/* echoes of our own changes come late while the finger moves */
	if (g_get_monotonic_time() - alert_set_at < 500000 || !g_variant_is_of_type(par, "(a(uu))"))
		return;
	a = g_variant_get_child_value(par, 0);
	show_alert(a);
	g_variant_unref(a);
}

static void alert_moved(void *action, GVariant *value, void *data)
{
	double d = g_variant_is_of_type(value, "d") ? g_variant_get_double(value) : -1;
	void *b;

	if (!(d >= 0 && d <= 1))
		return;
	alert_value = d;
	g_simple_action_set_state(action, g_variant_new_double(d));
	if (!pulse || !alert_path)
		return;
	alert_set_at = g_get_monotonic_time();
	b = g_variant_builder_new("a(uu)");
	g_variant_builder_add(b, "(uu)", 0u, to_volume(d * NORM));
	REAL(g_dbus_connection_call)(pulse, ENTRY, alert_path, PROPS, "Set", g_variant_new("(ssv)", ENTRY, "Volume", g_variant_new("a(uu)", b)),
				     NULL, 0, -1, NULL, NULL, NULL);
	g_variant_builder_unref(b);
}

/* The service looks up the entries of the kinds of sound */
GVariant *g_dbus_connection_call_sync(void *c, const char *name, const char *path, const char *iface, const char *method, GVariant *par,
				      const void *reply, int flags, int timeout, void *cancel, void *err)
{
	typeof(&g_dbus_connection_call_sync) real = REAL(g_dbus_connection_call_sync);
	GVariant *r, *v;
	const char *s;

	if (!par || strcmp(method, "GetEntryByName") || !g_variant_is_of_type(par, "(s)"))
		return real(c, name, path, iface, method, par, reply, flags, timeout, cancel, err);
	g_variant_get(par, "(&s)", &s);
	if (strcmp(s, ROLE "alert"))
		return real(c, name, path, iface, method, par, reply, flags, timeout, cancel, err);
	r = real(c, name, path, iface, method, par, reply, flags, timeout, cancel, err);
	if (!r)
		return r;
	g_free(alert_path);
	g_variant_get(r, "(o)", &alert_path);
	if (pulse)
		g_object_unref(pulse);
	pulse = g_object_ref(c);
	g_dbus_connection_signal_subscribe(c, NULL, ENTRY, "VolumeUpdated", alert_path, NULL, 0, alert_updated, NULL, NULL);
	v = real(c, ENTRY, alert_path, PROPS, "Get", g_variant_new("(ss)", ENTRY, "Volume"), NULL, 0, 2000, NULL, NULL);
	if (v) {
		GVariant *a;

		g_variant_get(v, "(v)", &a);
		show_alert(a);
		g_variant_unref(a);
		g_variant_unref(v);
	}
	v = real(c, name, path, iface, method, g_variant_new("(s)", ROLE "multimedia"), reply, flags, timeout, cancel, NULL);
	if (v) {
		g_variant_unref(r);
		r = v;
	}
	return r;
}

void g_action_map_add_action(void *map, void *action)
{
	REAL(g_action_map_add_action)(map, action);
	if (alert_action || strcmp(g_action_get_name(action), "mic-volume"))
		return;
	alert_action = g_simple_action_new_stateful("alert-volume", NULL, g_variant_new_double(alert_value));
	g_signal_connect_data(alert_action, "change-state", alert_moved, NULL, NULL, 0);
	REAL(g_action_map_add_action)(map, alert_action);
}

void g_menu_append_item(void *menu, void *item)
{
	static const char *const same[] = { "x-ayatana-type", "min-value", "max-value", "step", "digits" };
	const char *action = NULL;
	GVariant *v;
	void *mine, *icon;

	REAL(g_menu_append_item)(menu, item);
	if (!g_menu_item_get_attribute(item, "action", "&s", &action) || strcmp(action, "indicator.volume"))
		return;
	mine = g_menu_item_new("Ringtones and notifications", "indicator.alert-volume");
	for (unsigned i = 0; i < sizeof(same) / sizeof(*same); i++)
		if ((v = g_menu_item_get_attribute_value(item, same[i], NULL))) {
			g_menu_item_set_attribute_value(mine, same[i], v);
			g_variant_unref(v);
		}
	for (int i = 0; i < 2; i++) {
		icon = g_themed_icon_new(i ? "ringtone-volume-high" : "ringtone-volume-low");
		v = g_icon_serialize(icon);
		g_menu_item_set_attribute_value(mine, i ? "max-icon" : "min-icon", v);
		g_variant_unref(v);
		g_object_unref(icon);
	}
	REAL(g_menu_append_item)(menu, mine);
	g_object_unref(mine);
}

void g_dbus_connection_call(void *c, const char *name, const char *path, const char *iface, const char *method, GVariant *par,
			    const void *reply, int flags, int timeout, void *cancel, void *cb, void *data)
{
	GVariant *mine = NULL;

	if (par && method && !strcmp(method, "Set") && g_variant_is_of_type(par, "(ssv)")) {
		const char *i, *p;
		GVariant *v, *n;

		g_variant_get(par, "(&s&sv)", &i, &p, &v);
		if (!strcmp(i, ENTRY) && !strcmp(p, "Volume") && (n = convert(v, to_volume)))
			mine = g_variant_ref_sink(g_variant_new("(ssv)", i, p, n));
		g_variant_unref(v);
	}
	/* one list of objects per signal: ours has to be on it */
	if (par && method && alert_path && !strcmp(method, "ListenForSignal") && g_variant_is_of_type(par, "(sao)")) {
		const char *signal, *o = NULL;
		void *b = g_variant_builder_new("ao");
		GVariant *list = g_variant_get_child_value(par, 1), *e;

		g_variant_get(par, "(&sao)", &signal, NULL);
		if (g_variant_n_children(list)) {
			e = g_variant_get_child_value(list, 0);
			g_variant_get(e, "&o", &o);
			g_variant_builder_add(b, "o", o);
			g_variant_unref(e);
		}
		g_variant_builder_add(b, "o", alert_path);
		mine = g_variant_ref_sink(g_variant_new("(sao)", signal, b));
		g_variant_builder_unref(b);
		g_variant_unref(list);
	}
	if (mine)
		g_variant_ref_sink(par);	/* the call would have taken it */
	REAL(g_dbus_connection_call)(c, name, path, iface, method, mine ? mine : par, reply, flags, timeout, cancel, cb, data);
	if (mine) {
		g_variant_unref(par);
		g_variant_unref(mine);
	}
}

GVariant *g_dbus_connection_call_finish(void *c, void *res, void *err)
{
	GVariant *r = REAL(g_dbus_connection_call_finish)(c, res, err), *v, *n;

	if (r && g_variant_is_of_type(r, "(v)")) {
		g_variant_get(r, "(v)", &v);
		n = convert(v, to_slider);
		g_variant_unref(v);
		if (n) {
			g_variant_unref(r);
			r = g_variant_ref_sink(g_variant_new("(v)", n));
		}
	}
	return r;
}

GVariant *g_dbus_message_get_body(void *msg)
{
	GVariant *b = REAL(g_dbus_message_get_body)(msg), *v, *n, *old;
	const char *m = g_dbus_message_get_member(msg);

	if (!b || !m || strcmp(m, "VolumeUpdated") || !g_variant_is_of_type(b, "(a(uu))"))
		return b;
	old = g_object_get_data(msg, "volume-curve");	/* lives as long as the message */
	if (old)
		return old;
	v = g_variant_get_child_value(b, 0);
	n = convert(v, to_slider);
	g_variant_unref(v);
	if (!n)
		return b;
	n = g_variant_ref_sink(g_variant_new("(@a(uu))", n));
	g_object_set_data_full(msg, "volume-curve", n, (void (*)(void *))g_variant_unref);
	return n;
}
