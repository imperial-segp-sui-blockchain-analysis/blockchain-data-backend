# import json
# from src.transaction_history import (
#     ChainObject,
#     Tx,
#     TxJSON,
#     TxHistory,
#     json_to_transactions,
# )
# from datetime import datetime
# from typing import List


# def test_tx_creation() -> None:
#     """Test creating a single transaction"""
#     unix_time: float = datetime(2025, 1, 13, 19, 8, 36).timestamp()
#     obj1: ChainObject = ChainObject("0x00000000000000000000000000000001")
#     obj2: ChainObject = ChainObject("0x00000000000000000000000000000002")

#     objects: list[ChainObject] = [
#         obj1,
#         obj2,
#     ]
#     tx = Tx(unix_time, objects)

#     assert tx.unix_time == unix_time
#     assert tx.objects == objects
#     assert (
#         str(tx)
#         == f"Transaction:\nTimestamp: (Jan 13, 2025 19:08:36 +UTC)\nInformation on Objects: {str(obj1)}, {str(obj2)}"
#     )


# # def test_tx_history_add_transaction() -> None:
# #     """Test adding transactions to the transaction history"""
# #     history = TxHistory()

#     obj1: ChainObject = ChainObject("0x00000000000000000000000000000001")
#     obj2: ChainObject = ChainObject("0x00000000000000000000000000000002")
#     obj3: ChainObject = ChainObject("0x00000000000000000000000000000003")
#     obj4: ChainObject = ChainObject("0x00000000000000000000000000000004")
#     obj5: ChainObject = ChainObject("0x00000000000000000000000000000005")
#     # Create transactions
#     tx1 = Tx(
#         datetime(2025, 1, 13, 19, 8, 36).timestamp(),
#         [
#             obj1,
#             obj2,
#         ],
#     )
#     tx2 = Tx(
#         datetime(2025, 1, 14, 14, 30, 0).timestamp(),
#         [
#             obj3,
#             obj4,
#             obj5,
#         ],
#     )

# #     # Add transactions to history
# #     history.add(tx1)
# #     history.add(tx2)

# #     # Validate transactions table
# #     assert len(history.transactions) == 2
# #     assert history.transactions[history.transaction_id_label].to_list() == ["1", "2"]
# #     assert (
# #         history.transactions[history.unix_time_label][0]
# #         == datetime(2025, 1, 13, 19, 8, 36).timestamp()
# #     )
# #     assert (
# #         history.transactions[history.unix_time_label][1]
# #         == datetime(2025, 1, 14, 14, 30, 0).timestamp()
# #     )

#     # Validate objects table
#     assert len(history.objects) == 5
#     assert history.objects[history.transaction_id_label].to_list() == [
#         "1",
#         "1",
#         "2",
#         "2",
#         "2",
#     ]
#     assert history.objects[history.object_id_label].to_list() == [
#         obj1.address,
#         obj2.address,
#         obj3.address,
#         obj4.address,
#         obj5.address,
#     ]


# # def test_tx_history_empty() -> None:
# #     """Test transaction history starts empty"""
# #     history = TxHistory()

# #     assert len(history.transactions) == 0
# #     assert len(history.objects) == 0


# def test_tx_history_increment_transaction_id() -> None:
#     """Test transaction ID increments correctly"""
#     history = TxHistory()
#     obj1: ChainObject = ChainObject("00000000000000000000000000000001")
#     obj2: ChainObject = ChainObject("00000000000000000000000000000002")
#     obj3: ChainObject = ChainObject("00000000000000000000000000000003")
#     obj4: ChainObject = ChainObject("00000000000000000000000000000004")
#     obj5: ChainObject = ChainObject("00000000000000000000000000000005")

# #     # Add transactions
# #     tx1 = Tx(datetime(2025, 1, 13, 19, 8, 36).timestamp(), [obj1, obj2])
# #     tx2 = Tx(datetime(2025, 1, 14, 14, 30, 0).timestamp(), [obj3, obj4, obj5])
# #     history.add(tx1)
# #     history.add(tx2)

# #     # Check transaction IDs
# #     assert history.transactions[history.transaction_id_label].to_list() == ["1", "2"]


# def test_to_transactions_valid() -> None:
#     # Test a valid JSON string with valid 32-byte hex
#     address1: str = "b8f8b1be6f2a2b5fa6c4ed50896fdc394bedce86cfb64c935e629319b0be197f"
#     address2: str = "62e900c5c01f125b619eb0421b32103a0bb3ef61fe202c1fbe04f2e34404a684"
#     address3: str = "a2d76f87a4c1d98a34ed58c9be8255d9be7c74625cfa3de695d586db4f980b38"
#     unix_time_1: float = 1673505600
#     unix_time_2: float = 1673509200

#     json_string: List[TxJSON] = json.loads(
#         f"""
#     [
#         {{
#             "timestamp": {unix_time_1},
#             "objects": [
#                 {{"address": "{address1}"}},
#                 {{"address": "{address2}"}}
#             ]
#         }},
#         {{
#             "timestamp": {unix_time_2},
#             "objects": [
#                 {{"address": "{address3}"}}
#             ]
#         }}
#     ]
#     """
#     )
#     transactions: List[Tx] = json_to_transactions(json_string)

#     # Verify that transactions are correctly converted to Tx objects
#     assert len(transactions) == 2
#     assert transactions[0].unix_time == unix_time_1
#     assert transactions[0].objects == [
#         ChainObject(address1),
#         ChainObject(address2),
#     ]
#     assert transactions[1].unix_time == unix_time_2
#     assert transactions[1].objects == [ChainObject(address3)]


# def test_to_history_valid() -> None:
#     address1: str = "b8f8b1be6f2a2b5fa6c4ed50896fdc394bedce86cfb64c935e629319b0be197f"
#     address2: str = "62e900c5c01f125b619eb0421b32103a0bb3ef61fe202c1fbe04f2e34404a684"
#     address3: str = "a2d76f87a4c1d98a34ed58c9be8255d9be7c74625cfa3de695d586db4f980b38"
#     unix_time_1: float = 1673505600
#     unix_time_2: float = 1673509200

#     json_string: List[TxJSON] = json.loads(
#         f"""
#     [
#         {{
#             "timestamp": {unix_time_1},
#             "objects": [
#                 {{"address": "{address1}"}},
#                 {{"address": "{address2}"}}
#             ]
#         }},
#         {{
#             "timestamp": {unix_time_2},
#             "objects": [
#                 {{"address": "{address3}"}}
#             ]
#         }}
#     ]
#     """
#     )
#     history: TxHistory = TxHistory()
#     history.json_to_history(json_string)

#     # Verify that history contains the correct transactions
#     assert len(history.transactions) == 2
#     assert history.transactions[history.unix_time_label][0] == unix_time_1
#     assert history.transactions[history.unix_time_label][1] == unix_time_2
#     assert history.objects[history.object_id_label].to_list() == [
#         address1,
#         address2,
#         address3,
#     ]
