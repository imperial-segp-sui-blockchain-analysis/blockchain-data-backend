# from src.transaction_history import ChainObject, TxHistory, Tx, shorten_id
# from src.object_popularity import ObjectPopularity
# from src.analysis import Analysis, BarChart, Result
# from datetime import datetime

# # Create a history to use
# history = TxHistory()
# obj1: ChainObject = ChainObject("00000000000000000000000000000001")
# obj2: ChainObject = ChainObject("00000000000000000000000000000002")
# obj3: ChainObject = ChainObject("00000000000000000000000000000003")

# # tx1 = Tx(
# #     datetime(2025, 1, 13, 19, 8, 36).timestamp(),
# #     [obj1, obj2, obj3],
# # )
# # tx2 = Tx(
# #     datetime(2025, 1, 14, 14, 30, 0).timestamp(),
# #     [obj1, obj2],
# # )
# # tx3 = Tx(
# #     datetime(2025, 1, 14, 14, 30, 0).timestamp(),
# #     [obj1],
# # )

# # history.add(tx1)
# # history.add(tx2)
# # history.add(tx3)


# def test_object_popularity() -> None:
#     """Test the analyse method: object popularity"""
#     analyser: Analysis = ObjectPopularity()
#     result: Result = analyser.analyse(history)
#     assert isinstance(result, BarChart)
#     assert result.x_data == [
#         shorten_id(obj1.address),
#         shorten_id(obj2.address),
#         shorten_id(obj3.address),
#     ]
#     assert result.y_data == [3, 2, 1]
