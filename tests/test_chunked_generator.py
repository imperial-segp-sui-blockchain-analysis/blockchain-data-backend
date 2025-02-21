from typing import Any, List, Tuple

from src.pipeline.stage import NewSource
from src.async_preprocess.chunker import ChunkedIngestorSource


# Dummy transaction class for testing
class DummyTx:
    def __init__(self, unix_time: int):
        self.unix_time = unix_time

    def __repr__(self) -> str:
        return f"DummyTx({self.unix_time})"

    def __eq__(self, other: Any) -> bool:
        if isinstance(other, DummyTx):
            return self.unix_time == other.unix_time
        return False


# Predicate takes an item and the current chunk boundaries (start, end)
def predicate(tx: DummyTx, start: int, end: int) -> bool:
    return start <= tx.unix_time < end


def test_empty_data() -> None:
    data: NewSource[DummyTx] = NewSource.from_iterable([])
    # Expect no chunks when there is no data.
    result: List[Tuple[List[DummyTx], int, int]] = list(
        ChunkedIngestorSource(data, 10, 0, 100, predicate).get_input_stream()
    )
    assert result == []


def test_all_in_one_chunk() -> None:
    # All items fall in the first chunk [0, 10)
    txs = [DummyTx(1), DummyTx(5), DummyTx(9)]
    data: NewSource[DummyTx] = NewSource.from_iterable(txs)

    result: List[Tuple[List[DummyTx], int, int]] = list(
        ChunkedIngestorSource(data, 10, 0, 100, predicate).get_input_stream()
    )
    print(result)
    # We expect a single chunk spanning [0,10)
    assert len(result) == 1
    chunk, start, end = result[0]
    assert start == 0
    assert end == 10
    assert chunk == txs


def test_multiple_chunks() -> None:
    # Define a scenario with three chunks:
    # First chunk [0,10): contains tx with unix_time 1, 5.
    # Second chunk [10,20): contains tx with unix_time 12, 15.
    # Third chunk [20,30): contains tx with unix_time 22, 29.
    txs = [DummyTx(1), DummyTx(5), DummyTx(12), DummyTx(15), DummyTx(22), DummyTx(29)]
    data: NewSource[DummyTx] = NewSource.from_iterable(txs)

    result: List[Tuple[List[DummyTx], int, int]] = list(
        ChunkedIngestorSource(data, 10, 0, 30, predicate).get_input_stream()
    )
    print(result)

    assert len(result) == 3

    chunk, s, e = result[0]
    assert s == 0 and e == 10
    assert chunk == [DummyTx(1), DummyTx(5)]

    chunk, s, e = result[1]
    assert s == 10 and e == 20
    assert chunk == [DummyTx(12), DummyTx(15)]

    chunk, s, e = result[2]
    assert s == 20 and e == 30
    assert chunk == [DummyTx(22), DummyTx(29)]


def test_boundary_values() -> None:
    # Test that an item exactly at the lower boundary is included and one at the upper boundary is not.
    # For chunk [0,10), a tx at time 0 should be included but a tx at time 10 should not.
    txs = [DummyTx(0), DummyTx(10), DummyTx(15)]
    data: NewSource[DummyTx] = NewSource.from_iterable(txs)

    result: List[Tuple[List[DummyTx], int, int]] = list(
        ChunkedIngestorSource(data, 10, 0, 20, predicate).get_input_stream()
    )

    # Process first item:
    # - tx 0: 0 <= 0 < 10 is True, so it is added.
    # - tx 10: 0 <= 10 < 10 is False, so we yield the first chunk and advance chunk boundaries to [10,20).
    #   Then tx 10 is processed with new boundaries and 10 <= 10 < 20 is True.
    # - tx 15: with boundaries [10,20), 10 <= 15 < 20 is True.
    # Thus we expect one chunk for [10,20) with txs 10 and 15. The first chunk [0,10) was yielded only if it contained items.
    # In our logic, the first chunk gets yielded when an item doesn't match, so we expect two chunks:
    #   First chunk: [0] from [0,10)
    #   Second chunk: [10, 15] from [10,20)
    result_list = list(result)
    assert len(result_list) == 2

    # Verify first chunk is [0] with boundaries [0,10)
    chunk, s, e = result_list[0]
    assert s == 0 and e == 10
    assert chunk == [DummyTx(0)]

    # Verify second chunk is [10,15] with boundaries [10,20)
    chunk, s, e = result_list[1]
    assert s == 10 and e == 20
    assert chunk == [DummyTx(10), DummyTx(15)]
