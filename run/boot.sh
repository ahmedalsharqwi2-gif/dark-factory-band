#!/bin/sh
. /tmp/up.sh
pgrep -x jamd >/dev/null || (cd /tmp/bandpkg/root/usr/bin && setsid nohup ./jamd >> /tmp/jamd.log 2>&1 < /dev/null &)
sleep 8
band daemon status
band list
for h in architect implementer auditor; do band restart --as a7med851/$h >/dev/null 2>&1; done
echo "room: $(cat /tmp/state/room 2>/dev/null)"
