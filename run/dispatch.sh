#!/bin/sh
# usage: dispatch.sh <chat_id> <body-file> [mention-handle]
. /tmp/up.sh
C="$1"; B="$2"; H="${3:-architect}"
P=$(band room participants "$C" 2>/dev/null | grep -E "a7med851/$H \[" | sed -n 's/.*id=\([0-9a-f-]*\)).*/\1/p' | head -1)
echo "MENTION_ID=$P"
[ -z "$P" ] && { echo "no participant id for $H"; exit 1; }
band room send "$C" "$(cat "$B")" --mention "$P" 2>&1 | tail -3
