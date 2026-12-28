"""Bound submission and buffering independently of campaign cohort size."""

from __future__ import annotations

import json
from collections import deque
from concurrent.futures import FIRST_COMPLETED, wait
from itertools import islice

from tools.development_resources import pool_receipt


def completed(pool, items, submit, *, workers):
    """Yield item/future pairs as they finish, keeping at most one per worker."""
    source = iter(items)
    pending = {submit(pool, item): item for item in islice(source, workers)}
    peak = len(pending)
    try:
        while pending:
            done, _ = wait(pending, return_when=FIRST_COMPLETED)
            while done:
                future = done.pop()
                item = pending.pop(future)
                yield item, future
                del future
                for next_item in islice(source, 1):
                    pending[submit(pool, next_item)] = next_item
    finally:
        for future in pending:
            future.cancel()
        pool_receipt(workers, peak)


def ordered_map(pool, function, items, *, workers):
    """Yield ordered values with bounded lookahead and no unbounded reorder buffer."""
    source = iter(items)
    pending = deque(pool.submit(function, item) for item in islice(source, workers))
    peak = len(pending)
    try:
        while pending:
            yield pending.popleft().result()
            for item in islice(source, 1):
                pending.append(pool.submit(function, item))
    finally:
        for future in pending:
            future.cancel()
        pool_receipt(workers, peak)


def tally_wins(rows, keys, totals, wins):
    """Count wins per report group as each CSV row passes through."""
    for row in rows:
        group = tuple(row[key] for key in keys)
        totals[group] += 1
        wins[group] += bool(row["won"])
        yield row


def atomic_json(path, row):
    """Publish a complete JSON receipt without allocating a full encoded copy."""
    temporary = path.with_suffix(".tmp")
    with temporary.open("w", encoding="utf-8") as stream:
        json.dump(row, stream, indent=2, default=str)
    temporary.replace(path)


def json_array(stream, rows):
    """Write a JSON array incrementally while consuming each row once."""
    stream.write("[")
    for index, row in enumerate(rows):
        stream.write(",\n" if index else "\n")
        json.dump(row, stream, default=str)
    stream.write("\n]\n")
