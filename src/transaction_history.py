from datetime import datetime
from typing import Any, Iterable, List, TypedDict
import pandas as pd
from pandas import DataFrame
import json
from typing import Generator
from itertools import count
from abc import ABC, abstractmethod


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


class Extractor(ABC):
    """
    Abstract base class for transaction extractors.
    """

    @property
    @abstractmethod
    def columns(self) -> list[str]:
        """
        Abstract property to define the columns required for extraction.
        """
        pass

    @abstractmethod
    def extract(self, tx: Tx) -> list[dict[str, Any]]:
        """
        Abstract method to extract data from a transaction.
        Should return a list of dictionaries or other iterable structures
        that conform to the defined columns.
        """
        pass


class TransactionExtractor(Extractor):
    """
    Extractor for transaction time.
    """

    columns: list[str] = [
        "transaction_id",
        "unix_time",
    ]  # Define the required column for this extractor

    def extract(self, tx: Tx) -> list[dict[str, Any]]:
        """
        Extract transaction time.
        """
        return [{TxHistory.unix_time_label: tx.unix_time}]  # Extraction logic


class ObjectExtractor(Extractor):
    """
    Extractor for transaction objects.
    """

    # Define the required column for this extractor
    columns: list[str] = [
        "transaction_id",
        "object_id",
    ]

    def extract(self, tx: Tx) -> list[dict[str, Any]]:
        """
        Extract objects associated with the transaction.
        """
        return [
            {TxHistory.object_id_label: obj} for obj in tx.objects
        ]  # Extraction logic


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
        self.transaction_list: List[Tx] = []

    def fill_transaction_list(self) -> None:
        """Helper function to fill the transaction list if it is not already filled"""
        if self.transaction_list == []:
            self.transaction_list = [x for x in self.history_generator()]

    def create_dataframe(self, extractor: Extractor) -> pd.DataFrame:
        """Helper function to create dataframes

        Args:
            Takes an extractor: Extractor which extracts the data from each transaction

        Returns:
            pd.Dataframe: A dataframe with the data specified in the extractor"""
        self.fill_transaction_list()
        rows = (
            {**row, TxHistory.transaction_id_label: tx_id}
            for tx, tx_id in zip(self.transaction_list, count(1))
            for row in extractor.extract(tx)
        )
        return pd.DataFrame(rows)

    def create_transaction_dataframe(self) -> None:
        """Creates a transaction dataframe"""
        self.transactions = self.create_dataframe(TransactionExtractor())

    def create_object_dataframe(self) -> None:
        """ "Creates an object dataframe"""
        self.objects = self.create_dataframe(ObjectExtractor())

    def history_generator(self) -> Generator[Tx, None, None]:
        """Generates transaction stream data

        Returns:
            Generator[Tx, None, None]: Stream of transactions"""
        for transaction in self.network_iterable:
            data: TxData = json.loads(transaction)
            unix_time: float = data["timestamp"]
            objects: List[str] = data["objects"]
            yield Tx(unix_time, objects)

    def json_to_history(self, network_iterable: Iterable[str]) -> None:
        """Converts a JSON payload with the body defined by TxData type and converts it into a TxHistory

        Args:
            json_string (str): JSON holding information of transactions to be processed

        Returns:
            List[Tx]: List of transaction objects stored in the JSON string
        """
        self.network_iterable = network_iterable
        self.create_object_dataframe()
        self.create_transaction_dataframe()


def shorten_id(id: str) -> str:
    """Shortens an id string into the first 4 and last 4 characters.

    Args:
        id (str): id to shorten

    Returns:
        str: shortented id
    """
    return f"{id[:4]}...{id[-4:]}"
