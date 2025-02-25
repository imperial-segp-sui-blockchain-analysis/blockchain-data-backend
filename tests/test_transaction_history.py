# from typing import List

# from src.transaction_history import (
#     ChainObject,
#     Sender,
#     Tx,
#     TxJSON,
#     json_to_transactions,
#     shorten_id,
# )


# def test_chain_object_creation() -> None:
#     """Test ChainObject creation and string representation"""
#     obj = ChainObject("0x1234567890abcdef")
#     assert obj.address == "0x1234567890abcdef"
#     assert str(obj) == "Object Data//Address:0x1234567890abcdef"


# def test_chain_object_equality() -> None:
#     """Test ChainObject equality based on address"""
#     obj1 = ChainObject("0x1234567890abcdef")
#     obj2 = ChainObject("0x1234567890abcdef")
#     obj3 = ChainObject("0xabcdef1234567890")

#     assert obj1 == obj2
#     assert obj1 != obj3


# def test_tx_creation() -> None:
#     """Test Tx creation and string representation"""
#     obj1 = ChainObject("0x1234567890abcdef")
#     obj2 = ChainObject("0xabcdef1234567890")
#     timestamp = 1672531200  # Jan 1, 2023, 00:00:00 UTC
#     user: Sender = Sender("greg")
#     tx = Tx(timestamp, [obj1, obj2], user, "1234")
#     assert tx.unix_time == timestamp
#     assert tx.objects == [obj1, obj2]
#     print(tx)
#     expected_str = "Transaction:\nTimestamp: (Jan 20, 1970 09:35:31 +UTC)\nInformation on Objects:\nObject Data//Address:0x1234567890abcdef\nObject Data//Address:0xabcdef1234567890"

#     assert str(tx) == expected_str


# def test_json_to_transactions() -> None:
#     """Test conversion of JSON to transaction objects"""
#     json_data: List[TxJSON] = [
#         {
#             "timestamp": 1672531200,
#             "objects": [
#                 {"address": "0x1234567890abcdef"},
#                 {"address": "0xabcdef1234567890"},
#             ],
#             "sender": {"address": "0x1234"},
#             "transaction_id": "1234",
#         },
#         {
#             "timestamp": 1672617600,
#             "objects": [{"address": "0x1111222233334444"}],
#             "sender": {"address": "0x1234"},
#             "transaction_id": "1234",
#         },
#     ]

#     transactions: List[Tx] = json_to_transactions(json_data)
#     assert len(transactions) == 2
#     assert transactions[0].unix_time == 1672531200
#     assert len(transactions[0].objects) == 2
#     assert transactions[0].objects[0].address == "0x1234567890abcdef"
#     assert transactions[1].unix_time == 1672617600
#     assert len(transactions[1].objects) == 1
#     assert transactions[1].objects[0].address == "0x1111222233334444"


# def test_shorten_id() -> None:
#     """Test the shorten_id utility function"""
#     assert shorten_id("0x1234567890abcdef") == "0x12...cdef"
#     assert shorten_id("abcd") == "abcd...abcd"
#     assert shorten_id("a") == "a...a"  # Edge case for very short strings
