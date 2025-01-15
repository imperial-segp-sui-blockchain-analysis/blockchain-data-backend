from src.transaction_history import TxHistory, Tx
from src.objects_per_transaction import ObjectsPerTransaction
from datetime import datetime
from pandas import DataFrame

# Create a history to use
history = TxHistory()
obj1: str = "00000000000000000000000000000001"
obj2: str = "00000000000000000000000000000002"
obj3: str = "00000000000000000000000000000003"
obj4: str = "00000000000000000000000000000004"
obj5: str = "00000000000000000000000000000005"
tx1 = Tx(
    datetime(2025, 1, 13, 19, 8, 36).timestamp(),
    [
        obj1,
        obj2,
    ],
)
tx2 = Tx(
    datetime(2025, 1, 14, 14, 30, 0).timestamp(),
    [
        obj3,
        obj4,
        obj5,
    ],
)

history.add(tx1)
history.add(tx2)


def test_objects_per_transaction() -> None:
    """Use the example history to make sure the analyser will correctly count the number of objects used per transaction"""
    analyser: ObjectsPerTransaction = ObjectsPerTransaction()

    # For Df comparison sort the results ascending by transaction id and then we do not care about indexes here so drop them
    result: DataFrame = (
        analyser(history)
        .sort_values(by="transaction_id", ascending=True)
        .reset_index(drop=True)
    )

    expected: DataFrame = DataFrame(
        {"transaction_id": [1, 2], "object_count": [2, 3]}
    ).reset_index(drop=True)

    print(result)

    print(expected)

    assert result.equals(expected)
