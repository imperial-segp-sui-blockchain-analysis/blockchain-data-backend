from collections import defaultdict
import json
from typing import Callable, DefaultDict, Generator, List, Optional, TypeVar

from src.transaction_history import Sender, Tx, TxJSON, ChainObject
from src.ingestor.ingest import IngestorPool

NUM_INGEST_THREADS = 1


def get_online_input_stream(
    start: int, end: int, transport_str: Optional[str] = None
) -> Generator[Tx, None, None]:
    ingestor = IngestorPool(NUM_INGEST_THREADS, start, end, transport_str=transport_str)
    json_data = ingestor.run()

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


K = TypeVar("K")
T = TypeVar("T")


def merge_dicts(
    d1: DefaultDict[K, T],
    d2: DefaultDict[K, T],
    conflict_resolver: Callable[[K, T, T], T],
    default_factory: Callable[[], T],
) -> DefaultDict[K, T]:
    merged: DefaultDict[K, T] = defaultdict(default_factory)
    # Get all unique keys from both dictionaries
    all_keys = set(d1) | set(d2)
    for key in all_keys:
        if key in d1 and key in d2:
            # Resolve conflict using the provided function
            merged[key] = conflict_resolver(key, d1[key], d2[key])
        elif key in d1:
            merged[key] = d1[key]
        else:
            merged[key] = d2[key]
    return merged


def choose_max(key: str, val1: float, val2: float) -> float:
    return max(val1, val2)


def append_list(key: str, val1: List[T], val2: List[T]) -> List[T]:
    return val1 + val2


def add_merge(key: K, val1: float, val2: float) -> float:
    return val1 + val2
