"""asyncio: coroutines, await, gather, and the cost of blocking the loop."""
import asyncio
import time

async def fetch(name: str, seconds: float) -> str:
    await asyncio.sleep(seconds)     # non-blocking: yields to the event loop
    return f"{name} ({seconds}s)"

async def bad_fetch(name: str, seconds: float) -> str:
    time.sleep(seconds)              # BLOCKING: freezes the whole event loop
    return f"{name} ({seconds}s)"

async def main() -> None:
    t0 = time.perf_counter()
    results = await asyncio.gather(fetch("a", 1), fetch("b", 1), fetch("c", 1))
    print(results, f"{time.perf_counter() - t0:.2f}s  <- concurrent")

    t0 = time.perf_counter()
    results = await asyncio.gather(*(bad_fetch(n, 1) for n in "abc"))
    print(results, f"{time.perf_counter() - t0:.2f}s  <- time.sleep blocked the loop")

if __name__ == "__main__":
    asyncio.run(main())
