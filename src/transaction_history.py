from dataclasses import dataclass
from datetime import datetime
from typing import Dict, Iterable, List, TypedDict
import pandas as pd
from pandas import DataFrame
from typing import Generator

from src.database.db_entity import DBEntity


@dataclass(frozen=True)
class ChainObject(DBEntity):
    """Store general information on an object that is stored on-chain"""

    """Creates a representation of an object on chain

        Args:
    address (str): address the object is stored at on chain
    """
    address: str

    def __str__(self) -> str:
        return f"Object Data//Address:{self.address}"


@dataclass(frozen=True)
class Sender:
    address: str

    def __str__(self) -> str:
        return f"User:{self.address}"


class Tx:
    """Represents an on-chain transaction"""

    def __init__(
        self,
        unix_time: int,
        objects: List[ChainObject],
        user: Sender,
        transaction_id: str,
    ) -> None:
        """Create the transaction object

        Args:
            unix_time (float): time the transaction occurred at
            objects (List[ChainObject]): The objects involved in the transaction
        """
        self.unix_time: int = unix_time
        self.objects: List[ChainObject] = objects
        self.user: Sender = user
        self.transaction_id: str = transaction_id

    def __str__(self) -> str:
        """Formats the transaction into a human readable string.
        The expected format for time is (Jan 13, 2025 19:08:36 +UTC).

        Returns:
            str: Formatted transaction
        """
        return "Transaction:\nTimestamp: {}\nInformation on Objects:\n{}".format(
            datetime.fromtimestamp(self.unix_time // 1000).strftime(
                "(%b %d, %Y %H:%M:%S +UTC)"
            ),
            "\n".join(str(obj) for obj in self.objects),
        )


class ChainObjectJSON(TypedDict):
    """Object that storefor transaction in json_data:{
            #     unix_time: float = transaction["timestamp"]
            #     objects: List[ChainObject] = [
            #         ChainObject(obj_json["address"]) for obj_json in transaction["objects"]
            #     ]
            #     self.add(Tx(unix_time, objects))

    s the JSON for an on-chain object

        Args:
            TypedDict: Strictly typed base class
    """

    address: str


class TxJSON(TypedDict):
    """Object that stores the JSON for a transaction object

    Args:
        TypedDict: Strictly typed base class
    """

    timestamp: int
    objects: List[ChainObjectJSON]
    sender: Dict[str, str]
    transaction_id: str


def json_to_transactions(json_data: List[TxJSON]) -> List[Tx]:
    """Converts a JSON payload into a list of Tx objects


    Args:
        json_data (List[TxJSON]): Transactions in a JSON format

    Returns:
        List[Tx]: List of transactions
    """

    transactions: List[Tx] = []

    for transaction in json_data:
        unix_time: int = transaction["timestamp"]
        objects: List[ChainObject] = [
            ChainObject(obj_json["address"]) for obj_json in transaction["objects"]
        ]

        user: Sender = Sender(transaction["sender"]["address"])
        digest: str = transaction["transaction_id"]

        transactions.append(Tx(unix_time, objects, user, digest))

    return transactions


class TxHistory:
    """Object that stores multiple transactions."""

    transaction_id_label = "transaction_id"
    unix_time_label = "unix_time"
    object_id_label = "object_id"

    def __init__(self) -> None:
        """A transaction history stores unique transactions with their corresponding unix timestamps and objects involved in that transaction"""
        # Distinct tables for transactions & objects

        transaction_id_label = "transaction_id"
        unix_time_label = "unix_time"
        object_id_label = "object_id"

        self.transactions: DataFrame = pd.DataFrame(
            columns=[transaction_id_label, unix_time_label]
        )
        self.objects: DataFrame = pd.DataFrame(
            columns=[transaction_id_label, object_id_label]
        )
        # Unique transaction ID
        self.next_id: int = 1

    def history_generator(self) -> Generator[Tx, None, None]:
        """Generates transaction stream data

        Returns:
            Generator[Tx, None, None]: Stream of transactions"""
        for transaction in self.network_iterable:
            unix_time: int = transaction["timestamp"]
            objects: List[ChainObject] = [
                ChainObject(obj_json["address"]) for obj_json in transaction["objects"]
            ]
            user: Sender = Sender(transaction["sender"]["address"])
            digest: str = transaction["transaction_id"]
            yield Tx(unix_time, objects, user, digest)

    def json_to_history(self, network_iterable: Iterable[TxJSON]) -> None:
        """Converts a JSON payload with the body defined by TxData type and converts it into a TxHistory

        Args:
            json_data (List[TxJSON]): Transactions in a JSON format

        Returns:
            List[Tx]: List of transactions
        """
        self.network_iterable = network_iterable

        # For each transaction in the data add it to
        # for transaction in json_data:
        #     unix_time: float = transaction["timestamp"]
        #     objects: List[ChainObject] = [
        #         ChainObject(obj_json["address"]) for obj_json in transaction["objects"]
        #     ]
        #     self.add(Tx(unix_time, objects))


def shorten_id(id: str) -> str:
    """Shortens an id string into the first 4 and last 4 characters.

    Args:
        id (str): id to shorten

    Returns:
        str: shortented id
    """
    return f"{id[:4]}...{id[-4:]}"
