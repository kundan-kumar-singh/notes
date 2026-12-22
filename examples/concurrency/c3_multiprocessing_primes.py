"""CPU-bound work: one process vs several, with a Queue to collect results."""
import multiprocessing as mp
import time

def count_primes(start: int, end: int) -> int:
    count = 0
    for n in range(max(start, 2), end):
        if all(n % d for d in range(2, int(n ** 0.5) + 1)):
            count += 1
    return count

def worker(start: int, end: int, results: "mp.Queue") -> None:
    results.put((start, end, count_primes(start, end)))

if __name__ == "__main__":           # required: children re-import this module
    N, P = 200_000, 4
    t0 = time.perf_counter()
    print("single process:", count_primes(0, N), f"{time.perf_counter() - t0:.2f}s")

    step = N // P
    ranges = [(i * step, (i + 1) * step) for i in range(P)]
    results: mp.Queue = mp.Queue()
    t0 = time.perf_counter()
    procs = [mp.Process(target=worker, args=(s, e, results)) for s, e in ranges]
    for p in procs: p.start()
    parts = [results.get() for _ in procs]      # drain the queue before join
    for p in procs: p.join()
    print(f"{P} processes  :", sum(c for _, _, c in parts), f"{time.perf_counter() - t0:.2f}s")
