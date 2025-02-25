import json
import os
from pathlib import Path
from typing import Any, Dict, Generator

from src.pipeline.ingestor_pipeline.ingest_source import IngestorSource
from src.pipeline.ingestor_pipeline.ingestor_pool import IngestorPool

PROJ_PATH = os.getenv("PYTHONPATH", "src")

TMP_PATH = f"{PROJ_PATH}/tmp/dumps/"
DEFAULT_DUMP = "snap3"


class OfflineIngestorSource(IngestorSource):

    def __init__(self, start: int, end: int, filename: str = DEFAULT_DUMP) -> None:
        super().__init__(start, end)
        self.filename = filename

    def get_json_data(self) -> Generator[Dict[str, Any], None, None]:
        folder = Path(TMP_PATH)
        folder.mkdir(exist_ok=True)

        file_path = folder / f"{self.filename}.dump"
        with open(file_path, "r") as file:
            for line in file:
                tx = json.loads(line.strip())

                # transactions are stored in a linear order
                if tx["timestamp"] >= self.end:
                    return

                # if in the relevant section, yield it: start <= tx < end
                if tx["timestamp"] >= self.start:
                    yield json.loads(line.strip())

    @staticmethod
    def dump_transactions(start: int, end: int, filename: str = DEFAULT_DUMP) -> None:
        folder = Path(TMP_PATH)
        folder.mkdir(exist_ok=True)

        file_path = folder / f"{filename}.dump"

        ingestor = IngestorPool(1, start, end)
        json_data = ingestor.run()

        if json_data:
            with file_path.open("a") as file:
                for transaction in json_data:
                    file.write(json.dumps(transaction) + "\n")

        print(
            f"[DEBUG]: transactions in duration {start} - {end} dumped in '{file_path}'"
        )


# if __name__ == "__main__":
#     start = 1739967120000
#     end = start + 10 * 60 * 1_000

#     OfflineIngestorSource.dump_transactions(start, end)
