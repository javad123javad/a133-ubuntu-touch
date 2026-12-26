/* Headphone icon in Ubuntu Touch's top bar while headphones are the active output. Preloaded into ayatana-indicator-sound-service.
 * The service looks for "headset"/"headphone" in the active output's name (for the menu title) but always asks for a loudspeaker icon.
 * We remember the answer of that search and swap the icon. Muted icons stay.
 * aarch64-linux-gnu-gcc -O2 -Wall -shared -fPIC -fno-builtin -s -o headphone_icon.so headphone_icon.c */
#define _GNU_SOURCE
#include <dlfcn.h>
#include <fcntl.h>
#include <sound/asound.h>
#include <string.h>
#include <sys/ioctl.h>
#include <unistd.h>
#undef strstr		/* a macro in C23 */

static volatile int headphones;

/* The first icon is made before the service knows the output: ask the codec's plug switch */
__attribute__((constructor)) static void plugged_at_start(void)
{
	struct snd_ctl_elem_value v = { .id = { .iface = SNDRV_CTL_ELEM_IFACE_CARD, .name = "Headphone Jack" } };
	int fd = open("/dev/snd/controlC0", O_RDONLY | O_CLOEXEC);

	if (fd < 0)
		return;
	if (!ioctl(fd, SNDRV_CTL_IOCTL_ELEM_READ, &v))
		headphones = v.value.integer.value[0] != 0;
	close(fd);
}

char *strstr(const char *text, const char *word)
{
	static char *(*real)(const char *, const char *);
	char *found;

	if (!real)
		real = dlsym(RTLD_NEXT, "strstr");
	found = real(text, word);
	/* It searches the microphone's name too ("[In] Mic", "input-...", "headset-input"): not our business */
	if ((!strcmp(word, "headset") || !strcmp(word, "headphone")) && !real(text, "[In]") && !real(text, "input"))
		headphones = found != NULL;
	return found;
}

void *g_themed_icon_new_with_default_fallbacks(const char *name)
{
	static void *(*real)(const char *);

	if (!real)
		real = dlsym(RTLD_NEXT, "g_themed_icon_new_with_default_fallbacks");
	if (headphones && (!strncmp(name, "audio-volume-low", 16) || !strcmp(name, "audio-volume-medium-panel") ||
			   !strcmp(name, "audio-volume-high-panel")) && strlen(name) > 6 && !strcmp(name + strlen(name) - 6, "-panel"))
		name = "audio-headphones-symbolic";
	return real(name);
}
