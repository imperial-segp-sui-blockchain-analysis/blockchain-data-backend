import argparse


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Asynchronous ingestor preprocessing service."
    )

    parser.add_argument(
        "--ingestor",
        type=str,
        required=True,
        help="GraphQL URL (e.g., ws://localhost:8000/graphql/ws/)",
    )

    parser.add_argument(
        "--database",
        type=str,
        required=True,
        help="MongoDB connection string (e.g., mongodb://admin:admin@localhost:27017/)",
    )

    parser.add_argument(
        "--start", type=int, required=True, help="Start timestamp in milliseconds"
    )

    parser.add_argument(
        "--end", type=int, required=True, help="End timestamp in milliseconds"
    )

    args = parser.parse_args()

    print(args)
