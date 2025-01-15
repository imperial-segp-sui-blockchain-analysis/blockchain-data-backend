from datetime import datetime
from typing import List, TypedDict
import pandas as pd
from pandas import DataFrame
import json


class Tx:
    """Represents an on-chain transaction"""

    def __init__(self, unix_time: float, keys: List[str]) -> None:
        """Stores a timestamp and the keys associated with the transaction"""
        self.unix_time: float = unix_time
        self.keys: List[bytes] = [bytes.fromhex(key) for key in keys]

    def __str__(self) -> str:
        """Formats the transaction into a human readable string.
        The expected format is (Jan 13, 2025 19:08:36 +UTC).

        Returns:
            str: Formatted transaction
        """
        return f"Transaction:\nTimestamp: {datetime.fromtimestamp(self.unix_time).strftime("(%b %d, %Y %H:%M:%S +UTC)")}\nKeys involved: {", ".join([key.hex() for key in self.keys])}"


class TxData(TypedDict):
    """Object that stores the JSON transaction object

    Args:
        TypedDict: Strictly typed base class
    """

    timestamp: float
    keys: List[str]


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
        keys: List[str] = transaction["keys"]
        transactions.append(Tx(unix_time, keys))

    return transactions


class TxHistory:
    """Object that stores multiple transactions."""

    def __init__(self) -> None:
        """A transaction history stores unique transactions with their corresponding unix timestamps and keys involved in that transaction"""
        # Distinct tables for transactions & keys
        self.transactions: DataFrame = pd.DataFrame(
            columns=["transaction_id", "unix_time"]
        )
        self.keys: DataFrame = pd.DataFrame(columns=["transaction_id", "key"])
        # Unique transaction ID
        self.next_id: int = 1

    def add(self, tx: Tx) -> None:
        """Adds a transactions data to the object

        Args:
            tx (Tx): The transaction that needs to be added
        """
        # Take next unique transaction ID
        tx_id: int = self.next_id
        # Add to timestamp table
        self.transactions = pd.concat(
            [
                self.transactions,
                pd.DataFrame([{"transaction_id": tx_id, "timestamp": tx.unix_time}]),
            ],
            ignore_index=True,
        )
        # Add to keys table
        self.keys = pd.concat(
            [
                self.keys,
                pd.DataFrame(
                    [{"transaction_id": tx_id, "key": key} for key in tx.keys]
                ),
            ],
            ignore_index=True,
        )
        self.next_id += 1


def json_to_history(json_string: str) -> TxHistory:
    """Converts a JSON payload with the body defined by TxData type and converts it into a TxHistory

    Args:
        json_string (str): JSON holding information of transactions to be processed

    Returns:
        List[Tx]: List of transaction objects stored in the JSON string
    """
    data: List[TxData] = json.loads(json_string)

    transactions: TxHistory = TxHistory()

    # For each transaction in the data add it to
    for transaction in data:
        unix_time: float = transaction["timestamp"]
        keys: List[str] = transaction["keys"]
        transactions.add(Tx(unix_time, keys))

    return transactions
