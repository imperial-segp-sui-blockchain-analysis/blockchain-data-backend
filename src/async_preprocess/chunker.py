from typing import Callable, Generator, List, Tuple, TypeVar

from src.transaction_history import Tx


def list_to_generator(lst: List[Tx]) -> Generator[Tx, None, None]:
    for item in lst:
        yield item


T = TypeVar("T")

# A predicate that takes an item of type T and returns a boolean.
Predicate = Callable[[T, int, int], bool]


def chunked_generator(
    data: Generator[T, None, None],
    chunk_range: int,
    start: int,
    end: int,
    predicate: Predicate[T],
) -> Generator[Tuple[List[T], int, int], None, None]:
    end_mini = start + chunk_range
    chunk: List[T] = []
    for item in data:
        # End condition: if our current window exceeds the overall end time, break.
        if end_mini > end:
            break
        # Use the predicate to decide if the item belongs in the current chunk.
        elif predicate(item, start, end_mini):
            chunk.append(item)
        else:
            # If we've accumulated items for this chunk, yield them.
            if chunk:
                yield chunk, start, end_mini
                chunk = []
            # Move to the next chunk
            start = end_mini
            end_mini += chunk_range
    # Finally drop anything which is outside our time range
