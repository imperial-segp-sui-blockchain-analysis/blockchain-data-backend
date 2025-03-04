from typing import List
import src.result as result
from src.result import (
    BarChart,
    ClusterResult,
    ClustersResult,
    EmptyResult,
    ErrorResult,
    LineChart,
    MultipleResult,
    Result,
    ScatterPlot,
)

from src.endpoint.primitives import (
    Cluster,
    ClusterData,
    Data,
    FloatPoint,
    Link,
    Node,
    PairFloatData,
    PairStrData,
    StrPoint,
)


class ResponseFormatter:
    @staticmethod
    def res_to_data(value: Result) -> List[Data]:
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
                    insights=value.insights,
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
                    insights=value.insights,
                    x_axis=value.x_label,
                    y_axis=value.y_label,
                )
            ]

        elif isinstance(value, MultipleResult):
            print("getting multiple results", flush=True)

            # Loop through each result and map them
            aggregate: List[Data] = []
            for res in value.results:
                aggregate.extend(ResponseFormatter.res_to_data(res))

            return aggregate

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
                    insights=value.insights,
                    x_axis=value.x_label,
                    y_axis=value.y_label,
                )
            ]

        elif isinstance(value, ClustersResult):
            return [
                ClusterData(
                    label=value.description,
                    uuids=value.uuids,
                    sizes=value.sizes,
                    insights=value.insights,
                )
            ]

        elif isinstance(value, ClustersResult):
            return [
                ClusterData(
                    label=value.description,
                    uuids=value.uuids,
                    sizes=value.sizes,
                    insights=value.insights,
                )
            ]

        elif isinstance(value, ClusterResult):
            cluster: result.Cluster = value.to_cluster(
                list(zip(value.transactions, value.connected_to))
            )
            return [
                Cluster(
                    label=value.description,
                    clusterId=cluster.id,
                    insights=value.insights,
                    nodes=[Node(id=n.id) for n in cluster.nodes],
                    links=[
                        Link(source=link.source, target=link.target)
                        for link in cluster.links
                    ],
                )
            ]

        elif isinstance(value, EmptyResult):
            return []

        elif isinstance(value, ErrorResult):
            raise Exception(
                f"Error: ErrorResult encountered with message {value.error}"
            )

        else:
            # For any result type we do not expect, we panic.
            raise Exception(f"Panic: Unexpected result type: {type(value).__name__}")
