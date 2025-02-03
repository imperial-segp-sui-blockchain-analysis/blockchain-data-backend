from typing import Generator, List, Type, Dict
from src.analysis import Analysis, Result, BarChart, ScatterPlot, MultipleResult
from src.pipeline import Pipeline
from src.result_consumer import ResultConsumer
from src.result_generator import ResultGenerator
from src.transaction_history import Tx

from main import get_offline_input_stream

from primitives import PairFloatData, PairStrData, PairData, FloatPoint, StrPoint


class CollectResultConsumer(ResultConsumer):
    def __init__(self) -> None:
        self.res_list: Dict[str, Result] = {}
        self.finished: bool = False

    def save(self) -> None:
        self.finished = True

    # Collect stream
    def consume(self, res: Result) -> None:
        self.res_list[res.id] = res


class AnalysisCollector:
    def __init__(
        self, input_stream: Generator[Tx, None, None], anal_list: List[Type[Analysis]]
    ):
        self.input_stream = input_stream
        self.anal_list = anal_list

    def run(self) -> Dict[str, Result]:
        # Setup pipeline data
        consumer = CollectResultConsumer()
        res_get = ResultGenerator(consumer, len(self.anal_list)).generator()

        pipeline = Pipeline(self.anal_list, self.input_stream, res_get)
        pipeline.run()

        # Busy wait for job to finish
        while not consumer.finished:
            pass

        # Job done!
        return consumer.res_list


class OfflineAnalysisCollector:
    def __init__(self, anal_list: List[Type[Analysis]]):
        self.anal_list = anal_list

    def run(self) -> Dict[str, List[PairData]]:
        # Ingest data using offline .json file
        input_stream: Generator[Tx, None, None] = get_offline_input_stream()

        resolver = AnalysisCollector(input_stream, self.anal_list)
        return self.__map__(resolver.run())

    # Convert internal Result format into Strawberry data format
    def __map__(self, res: Dict[str, Result]) -> Dict[str, List[PairData]]:
        res_new: Dict[str, List[PairData]] = {}
        for key, value in res.items():
            # BarChart represents [(str, float)] data
            res_new[key] = self.__maptype__(value)

        return res_new

    def __maptype__(self, value: Result) -> List[PairData]:
        if isinstance(value, BarChart):
            points_tuple = list(zip(value.x_data, value.y_data))
            # Convert points into correct data type
            points_str: List[StrPoint] = [
                StrPoint(id=str(x), value=y) for x, y in points_tuple
            ]
            return [
                PairStrData(
                    points=points_str,
                    label=value.description,
                )
            ]

        # ScatterPlot represents [(float, float)] data
        elif isinstance(value, ScatterPlot):
            points_float: List[FloatPoint] = [
                FloatPoint(x=x, y=y) for x, y in value.data_points
            ]
            return [PairFloatData(points=points_float, label=value.description)]
        elif isinstance(value, MultipleResult):
            # Loop through each result and map them
            aggregate: List[PairData] = []
            for res in value.results:
                aggregate.extend(self.__maptype__(res))

            return aggregate

        else:
            raise ValueError("Unknown result type")


if __name__ == "__main__":
    from main import get_offline_input_stream

    input_stream: Generator[Tx, None, None] = get_offline_input_stream()

    # Setup analysis list
    from src.objects_per_transaction import ObjectsPerTransaction
    from src.object_popularity import ObjectPopularity

    anal_list: List[Type[Analysis]] = [ObjectsPerTransaction, ObjectPopularity]

    resolver = AnalysisCollector(input_stream, anal_list)
    print(resolver.run())
