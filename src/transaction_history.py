from datetime import datetime
from typing import List
import pandas as pd
from pandas import DataFrame


class Tx:
    """Represents an on-chain transaction"""

    def __init__(self, unix_time: float, keys: List[bytes]) -> None:
        """Stores a timestamp and the keys associated with the transaction"""
        self.unix_time: float = unix_time
        self.keys: List[bytes] = keys

    def __str__(self) -> str:
        """Formats the transaction into a human readable string.
        The expected format is (Jan 13, 2025 19:08:36 +UTC).

        Returns:
            str: Formatted transaction
        """
        return f"Transaction:\nTimestamp: {datetime.fromtimestamp(self.unix_time).strftime("(%b %d, %Y %H:%M:%S +UTC)")}\nKeys involved: {", ".join([key.hex() for key in self.keys])}"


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
