#!/bin/sh
. /tmp/up.sh
pgrep -x jamd >/dev/null || (cd /tmp/bandpkg/root/usr/bin && setsid nohup ./jamd >> /tmp/jamd.log 2>&1 < /dev/null &)
sleep 8
for h in architect implementer auditor; do band rm --as a7med851/$h >/dev/null 2>&1; done
sleep 2
for spec in "Architect:architect:arch:arch" "Implementer:implementer:impl:impl" "Auditor:auditor:audit:audit"; do
  n=$(echo $spec|cut -d: -f1); h=$(echo $spec|cut -d: -f2); s=$(echo $spec|cut -d: -f3); w=$(echo $spec|cut -d: -f4)
  band agent create --name "$n" --handle "$h" --session "$s" --transport acp \
    --spawn-command /tmp/seat-$w.sh --acp-mode '' \
    --runtime-env GEMINI_API_KEY --runtime-auth api_key --cwd "$1" 2>&1 | tail -1
done
R=$(band chat new --as a7med851/architect --with a7med851/implementer --with a7med851/auditor --json 2>&1|tail -1)
echo "$R" > /tmp/state/room
band chat add "$R" --as a7med851/architect '0e862e42-f793-45ce-a8fe-e05a0e6b28c7' >/dev/null 2>&1
echo "ROOM=$R"
