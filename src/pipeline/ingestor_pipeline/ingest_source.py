from abc import abstractmethod
from typing import Any, Dict, Generator, List
from src.pipeline.stage import Source
from src.transaction_history import ChainObject, Sender, Tx


class IngestorSource(Source[Tx]):

    def __init__(self, start: int, end: int) -> None:
        self.start = start
        self.end = end

    @abstractmethod
    def get_json_data(self) -> Generator[Dict[str, Any], None, None]:
        pass

    def get_input_stream(self) -> Generator[Tx, None, None]:
        json_data = self.get_json_data()

        for transaction in json_data:
            unix_time: int = transaction["timestamp"]
            unwrapped_objects = transaction["objects"]["unwrappedObjects"]
            mutated_objects = transaction["objects"]["mutatedObjects"]
            deleted_objects = transaction["objects"]["deletedObjects"]
            new_objects = transaction["objects"]["newObjects"]
            wrapped_objects = transaction["objects"]["wrappedObjects"]

            all_objects = (
                unwrapped_objects
                + mutated_objects
                + deleted_objects
                + new_objects
                + wrapped_objects
            )

            objects: List[ChainObject] = [
                ChainObject(obj_json["address"]) for obj_json in all_objects
            ]
            user: Sender = Sender(transaction["sender"]["address"])
            transaction_id: str = transaction["transactionId"]
            yield Tx(unix_time, objects, user, transaction_id)


# if __name__ == "__main__":
#     start = 1737373456000
#     end = start + 60 * 1000 * 60 * 24
#     ingestor_pool = IngestorPool(threads=8, start=start, end=end)
#     for data in ingestor_pool.run():
#         print(data)
