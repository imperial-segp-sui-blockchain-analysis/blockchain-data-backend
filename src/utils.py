import json
from typing import Generator, List, Optional

from src.transaction_history import Sender, Tx, TxJSON, ChainObject
from src.ingestor.ingest import IngestorPool

NUM_INGEST_THREADS = 1


def get_online_input_stream(
    start: int, end: int, transport_str: Optional[str] = None
) -> Generator[Tx, None, None]:
    ingestor = IngestorPool(NUM_INGEST_THREADS, start, end, transport_str=transport_str)
    json_data = ingestor.run()

    for transaction in json_data:
        # print(transaction)
        # print("transaction here")
        unix_time: int = transaction["timestamp"]
        # print(round(((unix_time - start) / (end - start)) * 100))

        # Unpack and concatenate the objects
        # TODO: Separate wrapped, unwrapped, created, ... objects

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


def get_offline_input_stream() -> Generator[Tx, None, None]:
    with open("./tmp/snap3.json", "r") as file:
        # unpack the object to be in the correct form
        data: List[TxJSON] = json.load(file)["data"]["snapshot"]["transactions"]

    for transaction in data:
        unix_time: int = transaction["timestamp"]
        objects: List[ChainObject] = [
            ChainObject(obj_json["address"]) for obj_json in transaction["objects"]
        ]
        user: Sender = Sender(transaction["sender"]["address"])
        transaction_id: str = transaction["transaction_id"]
        yield Tx(unix_time, objects, user, transaction_id)
