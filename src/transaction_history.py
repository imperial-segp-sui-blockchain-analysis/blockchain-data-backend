from datetime import datetime
from typing import List, TypedDict
import pandas as pd
from pandas import DataFrame
import json


class Tx:
    """Represents an on-chain transaction"""

    def __init__(self, unix_time: float, objects: List[str]) -> None:
        """Stores a timestamp and the objects associated with the transaction"""
        self.unix_time: float = unix_time
        self.objects: List[str] = objects

    def __str__(self) -> str:
        """Formats the transaction into a human readable string.
        The expected format for time is (Jan 13, 2025 19:08:36 +UTC).

        Returns:
            str: Formatted transaction
        """
        return f"Transaction:\nTimestamp: {datetime.fromtimestamp(self.unix_time).strftime('(%b %d, %Y %H:%M:%S +UTC)')}\nObjects involved: {', '.join(self.objects)}"


class TxData(TypedDict):
    """Object that stores the JSON transaction object

    Args:
        TypedDict: Strictly typed base class
    """

    timestamp: float
    objects: List[str]


def json_to_transactions(json_string: str) -> List[Tx]:
    """Converts a JSON payload with the body defined by TxData type and converts it into a list of Tx objects

    Args:
        json_string (str): JSON holding information of transactions to be processed

    Returns:
        List[Tx]: List of transaction objects stored in the JSON string
    """
    data: List[TxData] = json.loads(json_string)

    transactions: List[Tx] = []

    for transaction in data:
        unix_time: float = transaction["timestamp"]
        objects: List[str] = transaction["objects"]
        transactions.append(Tx(unix_time, objects))

    return transactions


class TxHistory:
    """Object that stores multiple transactions."""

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
        self.transaction_id_label = transaction_id_label
        self.unix_time_label = unix_time_label
        self.object_id_label = object_id_label

    def add(self, tx: Tx) -> None:
        """Adds a transactions data to the object

        Args:
            tx (Tx): The transaction that needs to be added
        """
        # Take next unique transaction ID
        tx_id: str = str(self.next_id)
        # Add to timestamp table
        self.transactions = pd.concat(
            [
                self.transactions,
                pd.DataFrame(
                    [
                        {
                            self.transaction_id_label: tx_id,
                            self.unix_time_label: tx.unix_time,
                        }
                    ]
                ),
            ],
            ignore_index=True,
        )
        # Add to objects table
        self.objects = pd.concat(
            [
                self.objects,
                pd.DataFrame(
                    [
                        {self.transaction_id_label: tx_id, self.object_id_label: obj}
                        for obj in tx.objects
                    ]
                ),
            ],
            ignore_index=True,
        )
        self.next_id += 1

    def json_to_history(self, json_string: str) -> None:
        """Converts a JSON payload with the body defined by TxData type and converts it into a TxHistory

        Args:
            json_string (str): JSON holding information of transactions to be processed

        Returns:
            List[Tx]: List of transaction objects stored in the JSON string
        """
        data: List[TxData] = json.loads(json_string)

        # For each transaction in the data add it to
        for transaction in data:
            unix_time: float = transaction["timestamp"]
            objects: List[str] = transaction["objects"]
            self.add(Tx(unix_time, objects))


def shorten_id(id: str) -> str:
    """Shortens an id string into the first 4 and last 4 characters.

    Args:
        id (str): id to shorten

    Returns:
        str: shortented id
    """
    return f"{id[:4]}...{id[-4:]}"
