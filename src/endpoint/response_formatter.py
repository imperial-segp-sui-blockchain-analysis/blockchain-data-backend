from typing import List, Tuple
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

import uuid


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

            new_uuids = []
            new_sizes = []
            new_links = []

            for i in range(0, len(value.sizes)):
                if value.sizes[i] >= 5:
                    new_uuids.append(value.uuids[i])
                    new_sizes.append(value.sizes[i])
                    new_links.append(value.links[i])

            return [
                ClusterData(
                    label=value.description,
                    uuids=new_uuids,
                    sizes=new_sizes,
                    insights=value.insights,
                    links=new_links,
                )
            ]

        elif isinstance(value, ClusterResult):
            links: set[Tuple[str, str]] = set()
            for x, ys in zip(value.transactions, value.connected_to):
                links.update(((x, y) for y in ys))

            return [
                Cluster(
                    label=value.description,
                    clusterId=str(uuid.uuid1().int),
                    insights=value.insights,
                    nodes=[
                        Node(id=n, transactions=t)
                        for n, t in zip(value.transactions, value.nodes_list)
                    ],
                    links=[Link(source=s, target=t) for s, t in links],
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
