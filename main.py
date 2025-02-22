import argparse
from typing import Any, List
from src.analysis.analysis import Analysis
from src.analysis.analysis_state import AnalysisState
from src.pipeline.ingestor_pipeline.ingest_offline import OfflineIngestorSource
from src.pipeline.ingestor_pipeline.ingest_online import OnlineIngestorSource
from src.analysis.bot_user_detection import BotDetection
from src.analysis.chain_load import ChainLoad
from src.analysis.object_periodicity import ObjectPeriodicity
from src.analysis.object_popularity import ObjectPopularity
from src.pipeline.ingestor_pipeline.report_consumer import ReportConsumer
from src.transaction_history import Tx
from src.analysis.objects_per_transaction import ObjectsPerTransaction
from src.pipeline.stage import Source
from src.pipeline.pipeline import Pipeline


def main() -> None:
    # 1. Get Data
    # TODO: Connect to an injestor that polls the data from start/end datess
    parser = argparse.ArgumentParser(description="Process transaction history data.")
    parser.add_argument(
        "--online", action="store_true", help="Use online ingestor to fetch data."
    )
    parser.add_argument("--offline", action="store_true", help="Use offline JSON file.")
    args = parser.parse_args()

    ingestor_source: Source[Tx]
    if args.online:
        start = 1737373456000
        end = start + 1000 * 60
        ingestor_source = OnlineIngestorSource(start, end)
    elif args.offline:
        ingestor_source = OfflineIngestorSource()
    else:
        raise ValueError("Either --online or --offline must be specified.")

    # 2. setup pipeline data
    anal_list: List[Analysis[Any]] = [
        ObjectPopularity(),
        BotDetection(),
        ObjectsPerTransaction(),
        ChainLoad(),
        ObjectPeriodicity(),
    ]
    report_consumer = ReportConsumer()

    # 3. Run pipeline
    pipeline: Pipeline[Tx, AnalysisState] = Pipeline(
        ingestor_source, anal_list, report_consumer
    )

    pipeline.run()
    report_consumer.close()


if __name__ == "__main__":
    main()
