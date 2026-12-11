#!/bin/sh
cd "$(dirname "$0")/.." || exit 1
grep -q 'RULES.md' AGENTS.md || { echo "agents: FAIL AGENTS.md does not name RULES.md"; exit 1; }
echo "agents: ok"
