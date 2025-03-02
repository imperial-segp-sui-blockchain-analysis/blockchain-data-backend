from functools import reduce
from typing import Any, Dict, List, Optional
from pymongo.collection import Collection
import base64

MAX_SIZE = 16000000


def get_chunks(data: str) -> List[str]:
    chunks = []
    for i in range(0, len(data), MAX_SIZE):
        chunks.append(data[i : i + MAX_SIZE])
    return chunks


def store_in_chunks(table: Collection[Any], data: str) -> List[str]:

    # Insert as new entry if type not found in chunk_ids

    b64data: str = base64.b64encode(data.encode("utf-8")).decode("utf-8")

    chunks: List[str] = get_chunks(b64data)
    chunk_ids: List[str] = []
    for chunk in chunks:
        chunk_dict = {"value": chunk}
        chunk_ids.append(table.insert_one(chunk_dict).inserted_id)

    return chunk_ids


def collect_chunks(table: Collection[Any], chunk_ids: List[str]) -> Optional[str]:

    maybe_chunks: List[Optional[Dict[str, Any]]] = list(
        map(lambda id: table.find_one({"_id": id}), chunk_ids)
    )

    if None in maybe_chunks:
        print("[ERROR] Missing data in chunk list")
        return None

    chunks: List[Dict[str, Any]] = [chunk for chunk in maybe_chunks if chunk]

    values: List[str] = []
    for chunk in chunks:
        values.append(chunk["value"])

    return base64.b64decode(reduce(lambda x, y: x + y, values)).decode("utf-8")
