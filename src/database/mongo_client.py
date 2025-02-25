import os
from typing import Any
from pymongo import MongoClient


TMP_DIR = "../tmp/db_dumps/"
MONGO_USERNAME = "toor"
MONGO_PASSWORD = "ssapword"
MONGO_HOST = os.getenv("MONGO_ENDPOINT", "localhost")
MONGO_PORT = 27017

MONGO_URI = f"mongodb://{MONGO_USERNAME}:{MONGO_PASSWORD}@{MONGO_HOST}:{MONGO_PORT}/?authSource=admin"

# TODO: abstract this to a data source class
mongo_client: MongoClient[Any] = MongoClient(MONGO_URI)
