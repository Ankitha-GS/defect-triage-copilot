"""Performance test: are suggestions for a week of 60 defects ready within 5 minutes?

Run it against the app on this computer:  python -m scripts.performance_test
Or against another address:               python -m scripts.performance_test https://...
It adds 60 defects to the app that it tests.
"""

import sys
import time
from pathlib import Path

import httpx2

WEEK = Path("samples/week_of_60.csv")
LIMIT = 5 * 60  # seconds


def timed(action):
    start = time.monotonic()
    reply = action()
    reply.raise_for_status()
    return reply.json(), time.monotonic() - start


def main():
    address = sys.argv[1].rstrip("/") if len(sys.argv) > 1 else "http://localhost:8000"
    with httpx2.Client(base_url=address, timeout=20 * 60) as client:
        client.get("/health").raise_for_status()  # wakes the app if it is asleep
        _, first = timed(lambda: client.post("/defects", json={"title": "App closes when I press pay"}))
        print(f"One report, first:  {first:.1f} seconds")
        _, second = timed(lambda: client.post("/defects", json={"title": "Search is slow"}))
        print(f"One report, second: {second:.1f} seconds")
        result, week = timed(lambda: client.post("/defects/import", files={"file": WEEK.open("rb")}))
        print(f"A week of {result['imported']} defects: {week:.0f} seconds")
    print("PASSED" if week <= LIMIT else "FAILED", f"(the limit is {LIMIT} seconds)")
    sys.exit(week > LIMIT)


if __name__ == "__main__":
    main()
