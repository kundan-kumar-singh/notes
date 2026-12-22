#!/usr/bin/env bash
# Warn when the root filesystem is fuller than a threshold. Usage: ./disk_check.sh [threshold]
THRESHOLD="${1:-90}"
USAGE="$(df -P / | awk 'NR==2 {gsub("%",""); print $5}')"
if (( USAGE >= THRESHOLD )); then
  echo "WARNING: / is ${USAGE}% full (threshold ${THRESHOLD}%)"
  exit 2
else
  echo "OK: / is ${USAGE}% full"
fi
for f in *.log; do
  [[ -e "$f" ]] || continue             # no .log files -> the glob stays literal
  echo "$f: $(wc -l < "$f") lines"
done
