from src.transaction_history import ChainObject, Sender, TxHistory, Tx
from src.analysis.object_popularity import ObjectPopularity
from src.result import BarChart, MultipleResult, Result
from datetime import datetime

# Create a history to use
history = TxHistory()
obj1: ChainObject = ChainObject("00000000000000000000000000000001")
obj2: ChainObject = ChainObject("00000000000000000000000000000002")
obj3: ChainObject = ChainObject("00000000000000000000000000000003")

tx1 = Tx(
    int(datetime(2025, 1, 13, 19, 8, 36).timestamp()),
    [obj1, obj2],
    Sender("0x1234"),
    "1234",
)
tx2 = Tx(
    int(datetime(2025, 1, 14, 14, 30, 0).timestamp()),
    [obj1, obj2],
    Sender("0x1234"),
    "1234",
)
tx3 = Tx(
    int(datetime(2025, 1, 14, 14, 30, 0).timestamp()), [obj1], Sender("0x1234"), "1234"
)


def test_object_popularity() -> None:
    """Test the analyse method: object popularity"""
    analyser = ObjectPopularity()

    # Process transactions in a functional manner
    for tx in (tx1, tx2, tx3):
        analyser.state = analyser.process_analysis(analyser.state, tx)

    result: Result = analyser.state.gen_res()

    # Assertions

    assert isinstance(result, MultipleResult)
    results = result.results
    res1 = results[0]
    res2 = results[1]
    assert isinstance(res1, BarChart)
    assert len(res1.x_data) == len(res1.y_data)
    assert isinstance(res2, BarChart)
    assert len(res2.x_data) == len(res2.y_data)
