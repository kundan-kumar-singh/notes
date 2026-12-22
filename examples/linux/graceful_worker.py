"""A long-running worker that shuts down cleanly on SIGTERM (kill PID) or SIGINT (Ctrl-C).
Run in the background:   nohup python3 graceful_worker.py > app.log 2>&1 < /dev/null &
Stop it gracefully:      kill -TERM <PID>      (kill -9 skips the cleanup!)"""
import logging
import os
import signal
import time

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("worker")

running = True

def handle_stop(signum, frame):
    global running                   # without 'global' we'd create a local variable
    log.info("received %s, finishing current job...", signal.Signals(signum).name)
    running = False

signal.signal(signal.SIGTERM, handle_stop)
signal.signal(signal.SIGINT, handle_stop)

if __name__ == "__main__":
    log.info("started with PID %d (env APP_ENV=%s)", os.getpid(), os.getenv("APP_ENV", "dev"))
    job = 0
    try:
        while running:
            job += 1
            log.info("processing job %d", job)
            time.sleep(1)
    finally:
        log.info("cleanup done, exiting")    # close DB connections, flush files, etc.
