import json
from typing import Generator, List

from src.transaction_history import Sender, Tx, TxJSON, ChainObject
from src.pipeline.stage import Source


class OfflineIngestorSource(Source[Tx]):

    def get_input_stream(self) -> Generator[Tx, None, None]:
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
