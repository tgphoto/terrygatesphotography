#!/bin/sh
# Fails when check.sh is not the shared one (tools/pr-check/check.sh on main of tgphoto/how-we-code, docs/pr-check.md there). Change it there, then run tools/pr-check/sync.py.
cd "$(dirname "$0")/.." || exit 1
want=102c2dc46b757a4ccdd23f1c669db5174ede9c207d51f5420745ea0de519e4c5
got=$(python3 -c 'import hashlib; print(hashlib.sha256(open("check.sh", "rb").read()).hexdigest())')
[ "$got" = "$want" ] || { echo "pr-check-mirror: FAIL check.sh is $got, not the shared $want"; exit 1; }
echo "pr-check-mirror: ok"
