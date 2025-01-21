from collections import defaultdict
from src.transaction_history import ChainObject, Tx
from src.analysis import Analysis, Result, BarChart
from typing import Generator, Set


class ObjectClustering(Analysis):
    """Find the number of clusters of objects of a particular length

    Args:
        Analysis: Extends the analysis abstract class
    """

    def __init__(self, res: Generator[None, Result, None]) -> None:
        super().__init__(res)
        self.clusters: defaultdict[ChainObject, Set[ChainObject]] = defaultdict(
            Set[ChainObject]
        )

    def gen_res(self) -> Result:
        """Take a history and report back the desired statistic of number of times each object is referenced.

        Args:
            history (TxHistory): Transaction history to process

        Returns:
            Result: In this case a barchart object is returned.
        """
        # define parameters needed for the BarChart result
        x_label = "cluster length"
        y_label = "frequency"
        title: str = "Analysis: Object clustering by Transaction"
        description: str = (
            "The following plot describes the number of object clusters of a certain length. A cluster is defined as the equivalence relation where for every A, B in the cluster, there exists a path of transactions that links them."
        )

        unique_clusters = self.clusters.values()
        cluster_counts: defaultdict[int, float] = defaultdict(float)

        for cluster in unique_clusters:
            cluster_counts[len(cluster)] += 1

        x_data, y_data = map(list, zip(*cluster_counts.items()))
        res: BarChart = BarChart(title, x_label, y_label, x_data, y_data, description)

        return res

    def process(self, tx: Tx) -> None:
        our_set = set(tx.objects)
        for object in tx.objects:
            if object in self.clusters:
                our_set.union(self.clusters[object])

        for x in our_set:
            self.clusters[x] = our_set
