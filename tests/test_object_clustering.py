# from src.analysis.object_clustering import ObjectClustering
# from src.result_generator import dummmy_res_generator
# from src.transaction_history import ChainObject, Sender, TxHistory, Tx
# from src.analysis.result import Result, ClustersResult
# from datetime import datetime

# # Create a history to use
# history = TxHistory()
# obj1: ChainObject = ChainObject("00000000000000000000000000000001")
# obj2: ChainObject = ChainObject("00000000000000000000000000000002")
# obj3: ChainObject = ChainObject("00000000000000000000000000000003")
# obj4: ChainObject = ChainObject("00000000000000000000000000000004")

# tx1 = Tx(
#     int(datetime(2025, 1, 13, 19, 8, 36).timestamp()),
#     [obj1, obj2],
#     Sender("0x1234"),
#     "1234",
# )
# tx2 = Tx(
#     int(datetime(2025, 1, 14, 14, 30, 0).timestamp()),
#     [obj1, obj3],
#     Sender("0x1234"),
#     "1234",
# )
# tx3 = Tx(
#     int(datetime(2025, 1, 14, 14, 30, 0).timestamp()), [obj4], Sender("0x1234"), "1234"
# )


# # def test_objects_clustering_frequency() -> None:
# #     """Test the analyse method: object per transaction"""
# #     analyser = ObjectClustering(dummmy_res_generator())

# #     # Process transactions in a functional manner
# #     for tx in (tx1, tx2, tx3):
# #         analyser.process(tx)

# #     result: Result = analyser.gen_res()

# #     # Assertions
# #     assert isinstance(result, MultipleResult)
# #     assert len(result.results) == 3

# #     clustering_result = result.results[0]
# #     assert isinstance(clustering_result, BarChart)
# #     assert sorted(list(map(str, clustering_result.x_data))) == ["1", "3"]
# #     assert clustering_result.y_data == [1, 1]


# # def test_objects_merges_frequency() -> None:
# #     """Test the analyse method: object per transaction"""
# #     analyser = ObjectClustering(dummmy_res_generator())

# #     # Process transactions in a functional manner
# #     for tx in (tx1, tx2, tx3):
# #         analyser.process(tx)

# #     result: Result = analyser.gen_res()

# #     # Assertions
# #     assert isinstance(result, MultipleResult)
# #     assert len(result.results) == 3

# #     merging_result = result.results[1]
# #     assert isinstance(merging_result, BarChart)
# #     assert list(map(str, merging_result.x_data)) == ["2", "1"]
# #     assert merging_result.y_data == [1, 1]


# # def test_objects_merges_against_clustering__frequency() -> None:
# #     """Test the analyse method: object per transaction"""
# #     analyser = ObjectClustering(dummmy_res_generator())

# #     # Process transactions in a functional manner
# #     for tx in (tx1, tx2, tx3):
# #         analyser.process(tx)

# #     result: Result = analyser.gen_res()

# #     # Assertions
# #     assert isinstance(result, ClustersResult)
# #     # assert len(result.results) == 3

# #     # merges_against_clustering_result = result.results[2]
# #     # assert isinstance(merges_against_clustering_result, ScatterPlot)
# #     # assert sorted(merges_against_clustering_result.data_points) == sorted(
# #     #     [(3, 2), (1, 1)]
# #     # )
