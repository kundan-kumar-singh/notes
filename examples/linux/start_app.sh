#!/usr/bin/env bash
# Start the worker in the background, safely. Usage: ./start_app.sh [app_dir]
set -euo pipefail                       # stop on errors, unset variables, failed pipes

APP_DIR="${1:-$(pwd)}"                  # first argument, or the current directory
LOG_FILE="$APP_DIR/app.log"
STARTED_AT="$(date '+%Y-%m-%d %H:%M:%S')"

cd "$APP_DIR" || { echo "no such directory: $APP_DIR" >&2; exit 1; }

if [[ ! -r graceful_worker.py ]]; then
  echo "graceful_worker.py not found or not readable in $APP_DIR" >&2
  exit 1
fi

if [[ -f .env ]]; then
  set -a; source .env; set +a           # export every variable defined in .env
fi

nohup python3 graceful_worker.py >>"$LOG_FILE" 2>&1 </dev/null &
PID=$!
echo "$PID" > app.pid
echo "started PID $PID at $STARTED_AT as $(whoami); logs: $LOG_FILE"
