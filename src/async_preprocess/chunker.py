from typing import Generator, List

from src.transaction_history import Tx


def list_to_generator(lst: List[Tx]) -> Generator[Tx, None, None]:
    for item in lst:
        yield item


# Chunk based on timestamp, each item is within the same range of timestamps
def chunked_generator(
    data: Generator[Tx, None, None], chunk_timestamp: int
) -> Generator[Generator[Tx, None, None], None, None]:
    chunk: List[Tx] = []
    for item in data:
        if not chunk:
            chunk.append(item)
        elif item.unix_time - chunk[0].unix_time < chunk_timestamp:
            chunk.append(item)
        else:
            yield list_to_generator(chunk)
            chunk = [item]
    if chunk:
        yield list_to_generator(chunk)
