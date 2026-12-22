#!/usr/bin/env bash
# Stop gracefully (SIGTERM), retrying, then force (SIGKILL) as a last resort.
set -euo pipefail
PID="$(cat app.pid)"
kill -TERM "$PID" 2>/dev/null || { echo "process $PID not running"; exit 0; }

for attempt in 1 2 3 4 5; do
  if ! kill -0 "$PID" 2>/dev/null; then   # kill -0 = "does it still exist?"
    echo "stopped gracefully after $attempt check(s)"; rm -f app.pid; exit 0
  fi
  sleep 1
done
echo "still running; sending SIGKILL" >&2
kill -KILL "$PID"
rm -f app.pid
