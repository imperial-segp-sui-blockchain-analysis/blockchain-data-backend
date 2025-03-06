from typing import Generator, List, Optional, Tuple, TypeVar

from src.pipeline.ingestor_pipeline.ingest_online import OnlineIngestorSource
from src.pipeline.stage import Source
from src.transaction_history import Tx

T = TypeVar("T")

# one minute time range
CHUNK_RANGE = 1 * 60 * 1_000 * 10


class ChunkedIngestorSource(Source[Tuple[List[Tx], int, int]]):
    def __init__(
        self,
        start: int,
        end: int,
        chunk_range: Optional[int] = None,
        data: Optional[Source[Tx]] = None,
    ) -> None:
        self.chunk_range = chunk_range or CHUNK_RANGE

        self.start = start - start % self.chunk_range
        self.end = self.chunk_range * round(end / self.chunk_range)

        self.data = data or OnlineIngestorSource(self.start, self.end)

    def get_input_stream(self) -> Generator[Tuple[List[Tx], int, int], None, None]:
        end_mini = self.start + self.chunk_range
        curr = self.start
        chunk: List[Tx] = []

        for item in self.data.get_input_stream():
            # End condition: if our current window exceeds the overall end time, break.
            if end_mini > self.end:
                break
            # Use the predicate to decide if the item belongs in the current chunk.
            elif curr <= item.unix_time < end_mini:
                chunk.append(item)
            else:
                # If we've accumulated items for this chunk, yield them.
                if chunk:
                    yield chunk, curr, end_mini
                chunk = [item]

                # Move to the next chunk
                curr = item.unix_time - item.unix_time % self.chunk_range
                end_mini = curr + self.chunk_range
        # Finally if we have left over data, the return non-complete chunk
        if chunk:
            yield chunk, curr, end_mini
