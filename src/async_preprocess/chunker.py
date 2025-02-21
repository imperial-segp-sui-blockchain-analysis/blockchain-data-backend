from typing import Callable, Generator, List, Tuple, TypeVar

from src.pipeline.stage import Source

T = TypeVar("T")

# A predicate that takes an item of type T and returns a boolean.
Predicate = Callable[[T, int, int], bool]


class ChunkedIngestorSource(Source[Tuple[List[T], int, int]]):
    def __init__(
        self,
        data: Source[T],
        chunk_range: int,
        start: int,
        end: int,
        predicate: Predicate[T],
    ) -> None:
        self.data = data
        self.chunk_range = chunk_range
        self.start = start
        self.end = end
        self.predicate = predicate

    def get_input_stream(self) -> Generator[Tuple[List[T], int, int], None, None]:
        end_mini = self.start + self.chunk_range
        chunk: List[T] = []

        for item in self.data.get_input_stream():
            # End condition: if our current window exceeds the overall end time, break.
            if end_mini > self.end:
                break
            # Use the predicate to decide if the item belongs in the current chunk.
            elif self.predicate(item, self.start, end_mini):
                chunk.append(item)
            else:
                # If we've accumulated items for this chunk, yield them.
                if chunk:
                    yield chunk, self.start, end_mini
                    chunk = [item]
                # Move to the next chunk
                self.start = end_mini
                end_mini += self.chunk_range
        # Finally if we have left over data, the return non-complete chunk
        if chunk:
            yield chunk, self.start, end_mini
