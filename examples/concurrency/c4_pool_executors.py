"""concurrent.futures: map, submit, Future, as_completed."""
import time
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor, as_completed

from c3_multiprocessing_primes import count_primes

def call_service(name: str, seconds: float) -> str:
    time.sleep(seconds)
    return f"{name} ok after {seconds}s"

if __name__ == "__main__":
    # 1) Threads + map: results come back in INPUT order
    jobs = [("customer", 1.5), ("weather", 0.5), ("prediction", 1.0)]
    with ThreadPoolExecutor(max_workers=3) as ex:
        for result in ex.map(call_service, *zip(*jobs)):
            print("map        ->", result)

    # 2) Threads + submit + as_completed: results in COMPLETION order
    with ThreadPoolExecutor(max_workers=3) as ex:
        futures = {ex.submit(call_service, n, s): n for n, s in jobs}
        first = next(iter(futures))
        print("submitted; done yet?", first.done())
        for fut in as_completed(futures):
            print("completed  ->", fut.result())

    # 3) Processes for CPU-bound work
    ranges = [(0, 50_000), (50_000, 100_000), (100_000, 150_000), (150_000, 200_000)]
    t0 = time.perf_counter()
    with ProcessPoolExecutor() as ex:
        total = sum(ex.map(count_primes, *zip(*ranges)))
    print(f"primes < 200000 = {total} in {time.perf_counter() - t0:.2f}s")
