import asyncio
from typing import Any, AsyncGenerator, Dict, Generator
from gql import Client, gql
from gql.transport.websockets import WebsocketsTransport


class Ingestor:

    def __init__(self, start: int, end: int):
        self.start = start
        self.end = end

    async def subscribe_to_transactions(self) -> AsyncGenerator[Dict[str, Any], None]:
        # Define the GraphQL subscription query using variables
        subscription_query = gql(
            """
        subscription($startTimestampMs: Int!, $endTimestampMs: Int!) {
            transactionStream(startTimestampMs: $startTimestampMs, endTimestampMs: $endTimestampMs) {
                transactions {
                    timestamp
                    objects {
                        address
                    }
                }
            }
        }
        """
        )

        # Set up the WebSocket transport
        transport = WebsocketsTransport(url="ws://localhost:8000/graphql/ws")

        # Create a GraphQL client
        async with Client(
            transport=transport, fetch_schema_from_transport=False
        ) as session:
            # Execute the subscription with variables
            async for result in session.subscribe(
                subscription_query,
                variable_values={
                    "startTimestampMs": self.start,
                    "endTimestampMs": self.end,
                },
            ):
                # Yield each result
                yield result

    @staticmethod
    def sync_generator_from_async(
        async_gen: AsyncGenerator[Any, None]
    ) -> Generator[Any, None, None]:
        loop = asyncio.get_event_loop()
        async_gen_iter = async_gen.__aiter__()

        while True:
            try:
                # Advance the async generator and yield the result
                yield loop.run_until_complete(async_gen_iter.__anext__())
            except StopAsyncIteration:
                break

    def run(self) -> Generator[Dict[str, Any], None, None]:
        # Asynchronous generator to fetch transactions
        for data in self.sync_generator_from_async(self.subscribe_to_transactions()):
            for transaction in data["transactionStream"]["transactions"]:
                yield transaction


# # Entry point
# if __name__ == "__main__":
#     ingestor = Ingestor(1737373456000, 1737373506000)


#     for transaction in ingestor.run():
#         print(transaction)
