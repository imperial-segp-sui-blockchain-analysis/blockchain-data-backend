import os
import asyncio
import queue
from concurrent.futures import ThreadPoolExecutor
from typing import Any, Dict, Generator, List, Optional
from gql import Client, gql
from gql.transport.websockets import WebsocketsTransport

from src.pipeline.ingestor_pipeline.ingest_graphql_builder import build_ingestor_query
from src.transaction_history import ChainObject, Sender, Tx
from src.pipeline.stage import Source


class Ingestor:
    def __init__(
        self, start: int, end: int, transport_str: Optional[str] = None
    ) -> None:
        self.start = start
        self.end = end

        if transport_str:
            self.transport = WebsocketsTransport(url=transport_str)
        else:
            ingestor_endpoint = os.getenv("INGESTOR_ENDPOINT", "ingestor")
            self.transport = WebsocketsTransport(
                url="ws://{}:8000/graphql/ws/".format(ingestor_endpoint)
            )

    async def subscribe_to_transactions(self, q: queue.Queue[Dict[str, Any]]) -> None:
        """
        Subscribe to transactions and put the results into a queue.
        """

        subscription_query = gql(build_ingestor_query())

        try:
            async with Client(
                transport=self.transport, fetch_schema_from_transport=False
            ) as session:
                print(f"[DEBUG] Ingestor started for range {self.start} - {self.end}")
                async for result in session.subscribe(
                    subscription_query,
                    variable_values={
                        "startTimestampMs": self.start,
                        "endTimestampMs": self.end,
                    },
                ):
                    q.put(result)  # Place result in the queue
        except Exception as e:
            print(f"[ERROR] Exception in subscription: {e}")


class IngestorPool:
    def __init__(
        self, threads: int, start: int, end: int, transport_str: Optional[str] = None
    ):
        self.ingestors = []
        self.threads = threads
        diff: int = (end - start) // threads
        curr = start
        while curr < end:
            ingestor = Ingestor(
                curr, min(curr + diff, end), transport_str=transport_str
            )
            self.ingestors.append(ingestor)
            curr += diff

    def run(self) -> Generator[Dict[str, Any], None, None]:
        """
        Run ingestors concurrently using threads and a shared queue.
        """
        q: queue.Queue[Dict[str, Any]] = queue.Queue()

        # Thread function to run each ingestor's subscription
        def thread_function(ingestor: Ingestor) -> None:
            asyncio.run(ingestor.subscribe_to_transactions(q))

        # Use ThreadPoolExecutor for concurrent execution
        with ThreadPoolExecutor(max_workers=self.threads) as executor:
            futures = [
                executor.submit(thread_function, ingestor)
                for ingestor in self.ingestors
            ]

            try:
                while any(future.running() for future in futures):
                    while not q.empty():
                        for transaction in q.get()["transactionStream"]["transactions"]:
                            yield transaction
            except KeyboardInterrupt:
                print("[INFO] Stopping ingestion pool.")
            finally:
                for future in futures:
                    future.cancel()


NUM_INGEST_THREADS = 1


# TODO: make ingestor source just create one single pool that is configured in different ways to avoid connecting too many times
class OnlineIngestorSource(Source[Tx]):

    def __init__(
        self,
        start: int,
        end: int,
        transport_str: Optional[str] = None,
        tot_threads: int = 1,
    ) -> None:
        self.start = start
        self.end = end
        self.transport_str = transport_str
        self.tot_threads = tot_threads

    def get_input_stream(self) -> Generator[Tx, None, None]:
        ingestor = IngestorPool(
            self.tot_threads, self.start, self.end, transport_str=self.transport_str
        )
        json_data = ingestor.run()

        for transaction in json_data:
            unix_time: int = transaction["timestamp"]
            unwrapped_objects = transaction["objects"]["unwrappedObjects"]
            mutated_objects = transaction["objects"]["mutatedObjects"]
            deleted_objects = transaction["objects"]["deletedObjects"]
            new_objects = transaction["objects"]["newObjects"]
            wrapped_objects = transaction["objects"]["wrappedObjects"]

            all_objects = (
                unwrapped_objects
                + mutated_objects
                + deleted_objects
                + new_objects
                + wrapped_objects
            )

            objects: List[ChainObject] = [
                ChainObject(obj_json["address"]) for obj_json in all_objects
            ]
            user: Sender = Sender(transaction["sender"]["address"])
            transaction_id: str = transaction["transactionId"]
            yield Tx(unix_time, objects, user, transaction_id)


# if __name__ == "__main__":
#     start = 1737373456000
#     end = start + 60 * 1000 * 60 * 24
#     ingestor_pool = IngestorPool(threads=8, start=start, end=end)
#     for data in ingestor_pool.run():
#         print(data)
