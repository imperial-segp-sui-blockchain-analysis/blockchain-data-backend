from src.transaction_history import Tx, TxHistory
from datetime import datetime


def test_tx_creation() -> None:
    """Test creating a single transaction"""
    timestamp: datetime = datetime(2025, 1, 13, 19, 8, 36)
    keys: list[str] = ["key1", "key2"]
    tx = Tx(timestamp, keys)

    assert tx.timestamp == timestamp
    assert tx.keys == keys
    assert (
        str(tx)
        == "Transaction:\nTimestamp: (Jan 13, 2025 19:08:36 +UTC)\nKeys involved: key1, key2"
    )


def test_tx_history_add_transaction() -> None:
    """Test adding transactions to the transaction history"""
    history = TxHistory()

    # Create transactions
    tx1 = Tx(datetime(2025, 1, 13, 19, 8, 36), ["key1", "key2"])
    tx2 = Tx(datetime(2025, 1, 14, 14, 30, 0), ["key3", "key4", "key5"])

    # Add transactions to history
    history.add(tx1)
    history.add(tx2)

    # Validate transactions table
    assert len(history.transactions) == 2
    assert history.transactions["transaction_id"].to_list() == [1, 2]
    assert history.transactions["timestamp"][0] == datetime(2025, 1, 13, 19, 8, 36)
    assert history.transactions["timestamp"][1] == datetime(2025, 1, 14, 14, 30, 0)

    # Validate keys table
    assert len(history.keys) == 5
    assert history.keys["transaction_id"].to_list() == [1, 1, 2, 2, 2]
    assert history.keys["key"].to_list() == ["key1", "key2", "key3", "key4", "key5"]


def test_tx_history_empty() -> None:
    """Test transaction history starts empty"""
    history = TxHistory()

    assert len(history.transactions) == 0
    assert len(history.keys) == 0


def test_tx_history_increment_transaction_id() -> None:
    """Test transaction ID increments correctly"""
    history = TxHistory()

    # Add transactions
    tx1 = Tx(datetime(2025, 1, 13, 19, 8, 36), ["key1", "key2"])
    tx2 = Tx(datetime(2025, 1, 14, 14, 30, 0), ["key3", "key4", "key5"])
    history.add(tx1)
    history.add(tx2)

    # Check transaction IDs
    assert history.transactions["transaction_id"].to_list() == [1, 2]
