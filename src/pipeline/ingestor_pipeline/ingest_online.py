from typing import Any, Dict, Generator, Optional
from src.pipeline.ingestor_pipeline.ingest_source import IngestorSource
from src.pipeline.ingestor_pipeline.ingestor_pool import IngestorPool


NUM_INGEST_THREADS = 1


# TODO: make ingestor source just create one single pool that is configured in different ways to avoid connecting too many times
class OnlineIngestorSource(IngestorSource):

    def __init__(
        self,
        start: int,
        end: int,
        transport_str: Optional[str] = None,
        tot_threads: int = NUM_INGEST_THREADS,
    ) -> None:
        super().__init__(start, end)
        self.transport_str = transport_str
        self.tot_threads = tot_threads

    def get_json_data(self) -> Generator[Dict[str, Any], None, None]:
        return IngestorPool(
            self.tot_threads, self.start, self.end, transport_str=self.transport_str
        ).run()


if __name__ == "__main__":
    start = 1737373456000
    end = start + 60 * 1000 * 60 * 24
    ingestor_pool = IngestorPool(threads=8, start=start, end=end)
    for data in ingestor_pool.run():
        print(data)
