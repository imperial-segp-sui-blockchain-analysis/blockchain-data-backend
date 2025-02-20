from src.analysis.analysis_state import EmptyState
from src.analysis.objects_per_transaction import ObjectsPerTransaction
from src.analysis_state_generator import dummmy_res_generator
from src.transaction_history import ChainObject, Sender, TxHistory, Tx
from src.analysis.result import LineChart, Result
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
    "1234",
)
tx2 = Tx(
    int(datetime(2025, 1, 14, 14, 30, 0).timestamp()),
    [obj1, obj2, obj3],
    Sender("0x1234"),
    "1234",
)
tx3 = Tx(
    int(datetime(2025, 1, 14, 14, 30, 0).timestamp()), [obj1], Sender("0x1234"), "1234"
)


def test_objects_per_transaction() -> None:
    """Test the analyse method: object per transaction"""
    analyser = ObjectsPerTransaction(dummmy_res_generator())

    # Process transactions in a functional manner
    for tx in (tx1, tx2, tx3):
        if isinstance(analyser.state, EmptyState):
            break
        analyser.state = analyser.process(analyser.state, tx)

    result: Result = analyser.state.gen_res()

    # Assertions
    assert isinstance(result, LineChart)
    assert len(result.x_data) == len(result.y_data)
    # fit_kde_dist should return 1000 values
    assert len(result.x_data) == 1000
