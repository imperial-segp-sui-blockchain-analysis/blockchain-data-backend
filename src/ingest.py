import os
import asyncio
import queue
from concurrent.futures import ThreadPoolExecutor
from typing import Any, Dict, Generator
from gql import Client, gql
from gql.transport.websockets import WebsocketsTransport


class Ingestor:
    def __init__(self, start: int, end: int):
        self.start = start
        self.end = end
        ingestor_endpoint = os.getenv("INGESTOR_ENDPOINT", "ingestor")
        self.transport = WebsocketsTransport(
            url="ws://{}:8000/graphql/ws/".format(ingestor_endpoint)
        )

    async def subscribe_to_transactions(self, q: queue.Queue[Dict[str, Any]]) -> None:
        """
        Subscribe to transactions and put the results into a queue.
        """
        subscription_query = gql(
            """
            subscription($startTimestampMs: Int!, $endTimestampMs: Int!) {
                transactionStream(startTimestampMs: $startTimestampMs, endTimestampMs: $endTimestampMs) {
                    transactions {
                        timestamp
                        objects {
                        unwrappedObjects {
                            address
                        }
                        mutatedObjects {
                            address
                        }
                        deletedObjects {
                            address
                        }
                        newObjects {
                            address
                        }
                        wrappedObjects {
                            address
                        }
                        }
                        sender {
                            address
                        }
                }
                    
                }
            }
            """
        )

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
    def __init__(self, threads: int, start: int, end: int):
        self.ingestors = []
        self.threads = threads
        diff: int = (end - start) // threads
        curr = start
        while curr < end:
            ingestor = Ingestor(curr, min(curr + diff, end))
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


if __name__ == "__main__":
    start = 1737373456000
    end = start + 60 * 1000 * 60 * 24
    ingestor_pool = IngestorPool(threads=8, start=start, end=end)
    for data in ingestor_pool.run():
        print(data)
