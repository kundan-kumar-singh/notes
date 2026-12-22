"""A race condition and its fix with threading.Lock.
The sleep(0) between read and write forces a thread switch at the worst moment."""
import threading
import time

counter = 0
lock = threading.Lock()

def unsafe_increment(n: int) -> None:
    global counter
    for _ in range(n):
        current = counter            # read
        time.sleep(0)                # let another thread run (simulates I/O)
        counter = current + 1        # write: may overwrite another thread's update

def safe_increment(n: int) -> None:
    global counter
    for _ in range(n):
        with lock:                   # only one thread in this block at a time
            current = counter
            time.sleep(0)
            counter = current + 1

def run(target) -> int:
    global counter
    counter = 0
    threads = [threading.Thread(target=target, args=(1000,)) for _ in range(4)]
    for t in threads: t.start()
    for t in threads: t.join()
    return counter

if __name__ == "__main__":
    print("expected:", 4 * 1000)
    print("unsafe  :", run(unsafe_increment))   # usually far less than 4000
    print("locked  :", run(safe_increment))     # always 4000
