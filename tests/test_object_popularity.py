from src.transaction_history import TxHistory, Tx
from src.object_popularity import ObjectPopularity
from datetime import datetime
from pandas import DataFrame

# Create a history to use
history = TxHistory()
obj1: str = "00000000000000000000000000000001"
obj2: str = "00000000000000000000000000000002"
obj3: str = "00000000000000000000000000000003"

tx1 = Tx(
    datetime(2025, 1, 13, 19, 8, 36).timestamp(),
    [obj1, obj2, obj3],
)
tx2 = Tx(
    datetime(2025, 1, 14, 14, 30, 0).timestamp(),
    [obj1, obj2],
)
tx3 = Tx(
    datetime(2025, 1, 14, 14, 30, 0).timestamp(),
    [obj1],
)

history.add(tx1)
history.add(tx2)
history.add(tx3)


def test_objects_per_transaction() -> None:
    """Use the example history to make sure the analyser will correctly count the number of objects used per transaction"""
    analyser: ObjectPopularity = ObjectPopularity()

    # For Df comparison sort the results ascending by transaction id and then we do not care about indexes here so drop them
    result: DataFrame = (
        analyser(history)
        .sort_values(by="frequency", ascending=True)
        .reset_index(drop=True)
    )

    expected: DataFrame = DataFrame(
        {
            "object_id": [
                bytes.fromhex(obj3),
                bytes.fromhex(obj2),
                bytes.fromhex(obj1),
            ],
            "frequency": [1, 2, 3],
        }
    ).reset_index(drop=True)

    assert result.equals(expected)
