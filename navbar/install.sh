#!/bin/sh
# On the tablet, as root, in this folder: install.sh [remove | keys]   (keys: only the part for the apps, no restart)
# Adds the bar with back, home and recent apps. Restarts the display (closes open apps) and goes back by itself if
# Lomiri does not start or complains about the changed files. After a system update that replaced them: run it again.
cd "$(dirname "$0")" || exit 1
O=/opt/navbar-orig; U=/run/user/32011; B=/usr/share/lomiri/Components/NavigationBar.qml; X=com.a133.navigation-bar.gschema.xml
FILES=$(sed -n 's/^+++ b//p' navbar.patch)
user() { sudo -u phablet XDG_RUNTIME_DIR=$U "$@"; }
put() { install -m 644 "$1" "$2.tmp" && mv "$2.tmp" "$2"; }
schemas() { glib-compile-schemas /usr/share/glib-2.0/schemas 2>/dev/null; }
PLUGINS="/usr/lib/aarch64-linux-gnu/qt5/plugins/platforms/libqpa-ubuntumirclient.so /usr/lib/aarch64-linux-gnu/qt6/plugins/platforms/libqpa-ubuntumirclient.so"
# Apps learn the back key; they need to be started again. Without this the bar works, only Back does nothing in most apps.
keys() {
	for f in $PLUGINS; do
		t=$(mktemp); python3 -I app_keys.py "$f" "$t"
		case $? in
		0) mkdir -p "$O$(dirname "$f")"; cp -a "$f" "$O$f"; put "$t" "$f"; echo "$f: knows the back key now";;
		3) echo "$f: knows the back key already";;
		esac
		rm -f "$t"
	done
}
changed() { grep -qi navigationBar /usr/share/lomiri/Shell.qml; }
back() { for f in $FILES $PLUGINS; do [ -e "$O$f" ] && put "$O$f" "$f"; done; rm -f "$B" "/usr/share/glib-2.0/schemas/$X" $O/installed.sums; schemas; }
restart() {
	since=$(date '+%F %T'); systemctl restart lightdm; sleep 3
	for i in $(seq 40); do
		sleep 1
		[ -S $U/wayland-0 ] && [ "$(user systemctl --user is-active lomiri-full-greeter)" = active ] && break
		[ "$i" = 40 ] && { echo "Lomiri did not start"; return 1; }
	done
	sleep 6
	user journalctl --user -u lomiri-full-greeter --since "$since" --no-pager -o cat > /tmp/navbar.log
	if grep -E "(Shell|Stage|NavigationBar|PageHeader|IndicatorItem)\.qml.*(not a type|unavailable|[Uu]nexpected|Expected|non-existent|Duplicate|ReferenceError|TypeError.*avigation)|navigationBar.*(Error|loop)" /tmp/navbar.log; then return 1; fi
	echo "Lomiri up after about $((i+3)) s"
}
if [ "$1" = keys ]; then keys; exit; fi
if [ "$1" = remove ]; then changed || { echo "not installed"; exit 0; }; back; restart; exit; fi
# An installed file is ours (start from its original) or came with a system update (start from that one)
T=$(mktemp -d)
for f in $FILES; do
	mkdir -p "$T$(dirname "$f")" "$O$(dirname "$f")"
	grep -qxF "$(sha256sum "$f")" $O/installed.sums 2>/dev/null || cp -a "$f" "$T/new"
	if [ -e "$T/new" ]; then mv "$T/new" "$T$f"; else cp -a "$O$f" "$T$f"; fi
done
O2=$(mktemp -d); cp -a "$T/." "$O2"
# Nothing is changed unless every part of the patch fits
if ! patch -s -d "$T" -p1 < navbar.patch; then echo "The patch does not fit these files: nothing changed"; rm -r "$T" "$O2"; exit 1; fi
cp -a "$O2/." "$O"; rm -r "$O2"
put $X /usr/share/glib-2.0/schemas/$X; schemas; put NavigationBar.qml $B
for f in $FILES; do put "$T$f" "$f"; done; rm -r "$T"; sha256sum $FILES > $O/installed.sums
keys
restart && exit 0
echo "Going back"; back; restart; exit 1
