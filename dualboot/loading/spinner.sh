#!/bin/sh
# The Ubuntu Touch loading page with the Mind logo: own pictures, turned for a tablet held sideways
[ -x /usr/local/libexec/mind-spinner ] && DEVICEINFO_DEVICE_NAME=mind-spinner exec /usr/local/libexec/mind-spinner "$@"
exec /usr/bin/lomiri-system-compositor-spinner.original "$@"
