from collections import defaultdict
from src.transaction_history import ChainObject, Tx
from src.analysis import Analysis, MultipleResult, Result, BarChart
from typing import Generator, Set


class Cluster:

    def __init__(self) -> None:
        self.cluster: Set[ChainObject] = set()
        self.merges: int = 0

    def add_items(self, cluster: Set[ChainObject]) -> "Cluster":
        self.cluster = cluster
        return self

    def union(self, other: "Cluster") -> None:
        self.cluster.union(other.cluster)
        self.merges += 1


class ObjectClustering(Analysis):
    """Find the number of clusters of objects of a particular length

    Args:
        Analysis: Extends the analysis abstract class
    """

    def __init__(self, res: Generator[None, Result, None]) -> None:
        super().__init__(res)
        self.clusters: defaultdict[ChainObject, Cluster] = defaultdict(Cluster)

    def __gen_clustering_frequency(self) -> BarChart:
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
            cluster_counts[len(cluster.cluster)] += 1

        x_data, y_data = map(list, zip(*cluster_counts.items()))
        return BarChart(title, x_label, y_label, x_data, y_data, description)

    def __gen_merges_frequency(self) -> BarChart:
        # define parameters needed for the BarChart result
        x_label = "merge size"
        y_label = "frequency"
        title: str = "Analysis: Number of merges of cluster by Transaction"
        description: str = (
            "The following plot describes the frequency of merges a cluster goes through. A cluster is defined as the equivalence relation where for every A, B in the cluster, there exists a path of transactions that links them."
        )

        unique_clusters = self.clusters.values()
        merges_counts: defaultdict[int, float] = defaultdict(float)

        for cluster in unique_clusters:
            merges_counts[cluster.merges] += 1

        x_data, y_data = map(list, zip(*merges_counts.items()))
        return BarChart(title, x_label, y_label, x_data, y_data, description)

    def gen_res(self) -> Result:
        """Take a history and report back the desired statistic of number of times each object is referenced.

        Args:
            history (TxHistory): Transaction history to process

        Returns:
            Result: In this case a barchart object is returned.
        """

        return MultipleResult(
            "Multiple: Object clustering",
            "Multiple results for object clustering",
            [self.__gen_clustering_frequency(), self.__gen_merges_frequency()],
        )

    def process(self, tx: Tx) -> None:
        our_cluster = Cluster().add_items(set(tx.objects))
        for object in tx.objects:
            if object in self.clusters:
                our_cluster.union(self.clusters[object])

        for x in our_cluster.cluster:
            self.clusters[x] = our_cluster
