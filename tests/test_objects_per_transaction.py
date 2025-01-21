# from src.transaction_history import ChainObject, TxHistory, Tx
# from src.objects_per_transaction import ObjectsPerTransaction
# from src.analysis import Result, BarChart, Analysis
# from datetime import datetime

# # Create a history to use
# history = TxHistory()
# obj1: ChainObject = ChainObject("00000000000000000000000000000001")
# obj2: ChainObject = ChainObject("00000000000000000000000000000002")
# obj3: ChainObject = ChainObject("00000000000000000000000000000003")
# obj4: ChainObject = ChainObject("00000000000000000000000000000004")
# obj5: ChainObject = ChainObject("00000000000000000000000000000005")
# tx1 = Tx(
#     datetime(2025, 1, 13, 19, 8, 36).timestamp(),
#     [
#         obj1,
#         obj2,
#     ],
# )
# tx2 = Tx(
#     datetime(2025, 1, 14, 14, 30, 0).timestamp(),
#     [
#         obj3,
#         obj4,
#         obj5,
#     ],
# )

# # history.add(tx1)
# # history.add(tx2)


# def test_objects_per_transaction() -> None:
#     """Use the example history to make sure the analyser will correctly count the number of objects used per transaction"""
#     analyser: Analysis = ObjectsPerTransaction()
#     result: Result = analyser.analyse(history)
#     assert isinstance(result, BarChart)
#     assert result.x_data == ["2", "1"]
#     assert result.y_data == [3, 2]
