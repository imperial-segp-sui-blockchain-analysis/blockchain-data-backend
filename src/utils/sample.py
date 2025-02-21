from src.pipeline.ingestor_pipeline.ingest_online import IngestorPool
from pathlib import Path
import json


def dump_samples(
    start_time: int, end_time: int, slice_length: int, num_samples: int, path_name: str
) -> None:
    """
    divides the given window into num_samples periods, then dumps a sample of length slice_length to a file.
    each dump is stored in a file inside a folder given by path_name (will create a folder for you)

    Args:
        start_time (int): start time for dumps
        end_time (int): end time for dumps
        slice_length (int): how long to take from each window
        num_samples (int): how many samples you want to take between start_time and end_time
        path_name (str): folder for dumps
    """

    folder = Path(path_name)
    folder.mkdir(exist_ok=True)

    # take num_samples equivalently spaced measurements of
    # slice_length over a period of end_time - start_time
    period = (end_time - start_time) // num_samples

    if period <= slice_length:
        slice_length = period

    for i in range(num_samples):
        section_start = i * period + start_time
        section_end = section_start + slice_length
        file_path = folder / f"{i}_{section_start}-{section_end}.dump"

        ingestor = IngestorPool(1, section_start, section_end)
        json_data = ingestor.run()

        if json_data:
            with file_path.open("w"):
                for transaction in json_data:
                    # filter ingested data to make sure its in range (can be removed later if not needed)
                    if (
                        transaction["timestamp"] >= section_start
                        and transaction["timestamp"] < section_end
                    ):
                        file_path.write_text(json.dumps(transaction) + "\n")

            if file_path.stat().st_size == 0:
                file_path.unlink()  # delete file if file is empty


# example of how you could call dump_samples (takes 20 * 20s windows from 20 mins of data)
# if __name__ == "__main__":
#     start = 1737373456000
#     end = start + 60 * 20
#     dump_samples(start, end, 20, 20, "test_sampler")
