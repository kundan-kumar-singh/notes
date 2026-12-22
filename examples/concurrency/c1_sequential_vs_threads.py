"""I/O-bound work: sequential vs threads.
Run: python c1_sequential_vs_threads.py
time.sleep() stands in for a network call (it blocks, but releases the GIL)."""
import threading
import time

def call_service(name: str, seconds: float) -> None:
    print(f"start {name}")
    time.sleep(seconds)              # blocking I/O stand-in
    print(f"done  {name}")

SERVICES = [("read_customer", 1.0), ("fetch_weather", 1.0), ("run_prediction", 1.0)]

if __name__ == "__main__":
    t0 = time.perf_counter()
    for name, s in SERVICES:
        call_service(name, s)
    print(f"sequential: {time.perf_counter() - t0:.2f}s\n")

    t0 = time.perf_counter()
    threads = [threading.Thread(target=call_service, args=(n, s)) for n, s in SERVICES]
    for t in threads:
        t.start()
    for t in threads:
        t.join()                     # wait; without join the main thread runs on
    print(f"threaded:   {time.perf_counter() - t0:.2f}s")
