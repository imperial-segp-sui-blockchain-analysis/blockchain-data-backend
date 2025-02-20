import argparse
from typing import Any, Generator, List, Type
from src.analysis.bot_user_detection import BotDetection
from src.analysis.chain_load import ChainLoad
from src.analysis.object_periodicity import ObjectPeriodicity
from src.analysis.object_popularity import ObjectPopularity
from src.pipeline import Pipeline
from src.report_builder import Report
from src.analysis_state_generator import AnalysisStateGenerator
from src.transaction_history import Tx
from src.analysis.analysis import Analysis
from src.analysis.objects_per_transaction import ObjectsPerTransaction
from src.utils import get_online_input_stream, get_offline_input_stream


def main() -> None:
    # 1. Get Data
    # TODO: Connect to an injestor that polls the data from start/end datess
    parser = argparse.ArgumentParser(description="Process transaction history data.")
    parser.add_argument(
        "--online", action="store_true", help="Use online ingestor to fetch data."
    )
    parser.add_argument("--offline", action="store_true", help="Use offline JSON file.")
    args = parser.parse_args()

    input_stream: Generator[Tx, None, None]
    if args.online:
        start = 1737373456000
        end = start + 1000 * 60
        input_stream = get_online_input_stream(start, end)
    elif args.offline:
        input_stream = get_offline_input_stream()
    else:
        raise ValueError("Either --online or --offline must be specified.")

    # 2. setup pipeline data
    anal_list: List[Type[Analysis[Any]]] = [
        ObjectPopularity,
        BotDetection,
        ObjectsPerTransaction,
        ChainLoad,
        ObjectPeriodicity,
    ]
    res_get = AnalysisStateGenerator(Report(), len(anal_list)).generator()

    # 3. Run pipeline
    pipeline: Pipeline = Pipeline(anal_list, input_stream, res_get)

    pipeline.run()
    res_get.close()


if __name__ == "__main__":
    main()
