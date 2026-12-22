"""Running blocking code from asyncio: to_thread, run_in_executor with your own pools."""
import asyncio
import time
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor

from c3_multiprocessing_primes import count_primes

def blocking_io(name: str) -> str:
    time.sleep(1)                    # e.g. a sync SDK call (requests, boto3, psycopg)
    return f"{name} done"

async def main() -> None:
    loop = asyncio.get_running_loop()

    # 1) Simplest: asyncio.to_thread (uses the loop's default thread pool)
    t0 = time.perf_counter()
    print(await asyncio.gather(*(asyncio.to_thread(blocking_io, n) for n in "abc")),
          f"{time.perf_counter() - t0:.2f}s")

    # 2) Explicit control: your own pool size via run_in_executor
    with ThreadPoolExecutor(max_workers=2) as pool:     # only 2 at a time
        t0 = time.perf_counter()
        tasks = [loop.run_in_executor(pool, blocking_io, n) for n in "abcd"]
        print(await asyncio.gather(*tasks), f"{time.perf_counter() - t0:.2f}s (4 jobs, 2 workers)")

    # 3) CPU-bound: a process pool so the GIL is not a bottleneck
    with ProcessPoolExecutor() as pool:
        ranges = [(0, 100_000), (100_000, 200_000)]
        parts = await asyncio.gather(*(loop.run_in_executor(pool, count_primes, s, e) for s, e in ranges))
        print("primes:", sum(parts))

if __name__ == "__main__":
    asyncio.run(main())
