from src.objects_per_transaction import ObjectsPerTransaction
from src.result_generator import dummmy_res_generator
from src.transaction_history import ChainObject, Sender, TxHistory, Tx
from src.analysis import BarChart, Result
from datetime import datetime

# Create a history to use
history = TxHistory()
obj1: ChainObject = ChainObject("00000000000000000000000000000001")
obj2: ChainObject = ChainObject("00000000000000000000000000000002")
obj3: ChainObject = ChainObject("00000000000000000000000000000003")

tx1 = Tx(
    int(datetime(2025, 1, 13, 19, 8, 36).timestamp()),
    [obj1, obj2, obj3],
    Sender("0x1234"),
)
tx2 = Tx(
    int(datetime(2025, 1, 14, 14, 30, 0).timestamp()),
    [obj1, obj2, obj3],
    Sender("0x1234"),
)
tx3 = Tx(int(datetime(2025, 1, 14, 14, 30, 0).timestamp()), [obj1], Sender("0x1234"))


def test_objects_per_transaction() -> None:
    """Test the analyse method: object per transaction"""
    analyser = ObjectsPerTransaction(dummmy_res_generator())

    # Process transactions in a functional manner
    for tx in (tx1, tx2, tx3):
        analyser.process(tx)

    result: Result = analyser.gen_res()

    # Assertions
    assert isinstance(result, BarChart)
    actual = sorted(zip(result.x_data, result.y_data))
    expected = sorted(zip([str(1.0), 3.0], [str(1.0), 2.0]))
    assert actual == expected
