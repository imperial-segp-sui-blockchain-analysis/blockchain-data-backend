from typing import Generator, List, Type, Dict

from src.analysis import (
    Analysis,
    ClustersResult,
    EmptyResult,
    LineChart,
    Result,
    BarChart,
    ScatterPlot,
    MultipleResult,
)
from src.transaction_history import Tx
from src.utils import get_offline_input_stream, get_online_input_stream

from primitives import (
    Cluster,
    ClusterData,
    Data,
    Link,
    PairFloatData,
    PairStrData,
    FloatPoint,
    StrPoint,
)

from collector import AnalysisCollector

from abc import ABC, abstractmethod


class Endpoint(ABC):
    """Fetches the information from the data source

    Args:
        ABC: An abstract base class
    """

    def __init__(self, anal_list: List[Type[Analysis]]) -> None:
        self.anal_list = anal_list

    @abstractmethod
    def run(self) -> Dict[str, List[Data]]:
        """Fetches the data from the data source

        Returns:
            Dict[str, List[PairData]]: A dictionary of the data fetched
        """
        pass

    # Convert internal Result format into Strawberry data format
    def __map__(self, res: Dict[str, Result]) -> Dict[str, List[Data]]:
        """Maps a dictionary of Results into PairData

        Args:
            res (Dict[str, Result]): A dictionary of results

        Returns:
            Dict[str, List[PairData]]: A dictionary of PairData
        """
        res_new: Dict[str, List[Data]] = {}
        for key, value in res.items():
            res_new[key] = self.__maptype__(value)

        return res_new

    def __maptype__(self, value: Result) -> List[Data]:
        """Maps individual Result objects into PairData

        Args:
            value (Result): A Result object

        Returns:
            List[PairData]: A list of PairData objects
        """
        # BarChart represents [(str, float)] data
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
                    x_axis=value.x_label,
                    y_axis=value.y_label,
                )
            ]

        # ScatterPlot represents [(float, float)] data
        elif isinstance(value, ScatterPlot):
            points_float: List[FloatPoint] = [
                FloatPoint(x=x, y=y) for x, y in value.data_points
            ]
            return [
                PairFloatData(
                    points=points_float,
                    label=value.description,
                    x_axis=value.x_label,
                    y_axis=value.y_label,
                )
            ]

        elif isinstance(value, MultipleResult):
            # Loop through each result and map them
            aggregate: List[Data] = []
            for res in value.results:
                aggregate.extend(self.__maptype__(res))

            return aggregate

        elif isinstance(value, ClustersResult):
            clusters: List[Cluster] = [
                Cluster(
                    clusterId=str(c.id),
                    nodes=list(map(str, c.nodes)),
                    links=[
                        Link(source=str(link.source), target=str(link.target))
                        for link in c.links
                    ],
                )
                for c in value.clusters
            ]

            return [ClusterData(clusters=clusters, label=value.description)]

        elif isinstance(value, LineChart):
            # LineChart represents [(float, float)] data
            points_line_chart = list(zip(value.x_data, value.y_data))
            # Convert points into correct data type
            points_line_chart_list: List[FloatPoint] = [
                FloatPoint(x=x, y=y) for x, y in points_line_chart
            ]
            return [
                PairFloatData(
                    points=points_line_chart_list,
                    label=value.description,
                    x_axis=value.x_label,
                    y_axis=value.y_label,
                )
            ]
        elif isinstance(value, EmptyResult):
            print("Empty result from analysis, has something broken?")
            return []
        else:
            # TODO: Handle fragments as well
            # Add tests for this
            raise ValueError("Unknown result type")


class OfflineEndpoint(Endpoint):
    def __init__(self, anal_list: List[Type[Analysis]]):
        super().__init__(anal_list)

    def run(self) -> Dict[str, List[Data]]:
        # Ingest data using offline .json file
        input_stream: Generator[Tx, None, None] = get_offline_input_stream()

        resolver = AnalysisCollector(input_stream, self.anal_list)
        return self.__map__(resolver.run())


class OnlineEndpoint(Endpoint):
    def __init__(self, anal_list: List[Type[Analysis]], start: int, end: int):
        super().__init__(anal_list)
        self.start = start
        self.end = end

    def run(self) -> Dict[str, List[Data]]:
        input_stream: Generator[Tx, None, None] = get_online_input_stream(
            self.start, self.end
        )

        resolver = AnalysisCollector(input_stream, self.anal_list)
        return self.__map__(resolver.run())
