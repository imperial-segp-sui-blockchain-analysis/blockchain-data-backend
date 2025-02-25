from typing import List
from src.result import (
    BarChart,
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
                    x_axis=value.x_label,
                    y_axis=value.y_label,
                )
            ]

        elif isinstance(value, ClustersResult):
            clusters: List[Cluster] = [
                Cluster(
                    clusterId=c.id,
                    nodes=[Node(id=node.id) for node in c.nodes],
                    links=[
                        Link(source=str(link.source), target=str(link.target))
                        for link in c.links
                    ],
                )
                for c in value.clusters
            ]

            return [ClusterData(clusters=clusters, label=value.description)]

        elif isinstance(value, EmptyResult):
            return []

        elif isinstance(value, ErrorResult):
            raise Exception(
                f"Error: ErrorResult encountered with message {value.error}"
            )

        else:
            # For any result type we do not expect, we panic.
            raise Exception(
                f"Panic: Unexpected result type: {type(value).__name__} there is no conversion to a response type for such a result."
            )
