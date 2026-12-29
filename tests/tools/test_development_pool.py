"""Check backpressure and output order with already-completed futures."""

from concurrent.futures import Future

from tools.development_pool import completed, ordered_map


class ImmediatePool:
    def __init__(self):
        self.submitted = 0

    def submit(self, function, value):
        self.submitted += 1
        future = Future()
        future.set_result(function(value))
        return future


def test_ordered_map_bounds_eager_results_and_preserves_order():
    pool = ImmediatePool()
    values = ordered_map(pool, str, range(8), workers=2)
    assert next(values) == "0"
    assert pool.submitted == 2
    assert list(values) == [str(i) for i in range(1, 8)]


def test_completed_bounds_outstanding_work():
    pool = ImmediatePool()
    pairs = completed(pool, range(8), lambda executor, item: executor.submit(str, item), workers=3)
    item, future = next(pairs)
    assert future.result() == str(item)
    assert pool.submitted == 3
    assert sorted([(item, future), *pairs], key=lambda pair: pair[0])[-1][1].result() == "7"
    assert pool.submitted == 8


def test_json_array_reader_handles_rows_larger_than_input_buffer():
    from io import StringIO

    from tools.development_pool import json_array, read_json_array

    rows = [{"value": "Ω" * 100_000}, {"value": '",]'}]
    stream = StringIO()
    json_array(stream, rows)
    stream.seek(0)
    assert list(read_json_array(stream)) == rows


def test_json_array_reader_rejects_malformed_and_trailing_content():
    from io import StringIO

    import pytest

    from tools.development_pool import read_json_array

    for payload in ('[{"v":1}', '[{"v":1},]', "[] extra", "{}", ""):
        with pytest.raises(ValueError):
            list(read_json_array(StringIO(payload)))
