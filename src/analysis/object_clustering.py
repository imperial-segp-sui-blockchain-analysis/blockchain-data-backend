from collections import defaultdict
from src.transaction_history import ChainObject, Tx
from src.analysis.analysis import (
    Analysis,
    ClustersResult,
    Result,
    BarChart,
    ScatterPlot,
)
from typing import Generator, Iterable, List, Set, Tuple


class Cluster:
    init_number: int = 0

    def __init__(self) -> None:
        self.cluster: Set[ChainObject] = set()
        self.number: int = Cluster.init_number
        Cluster.init_number += 1
        self.leader: Cluster = self
        self.merged_with: List[Cluster] = []
        self.seen: Set[int] = set()

    @staticmethod
    def hashChainObjectList(cs: Iterable[ChainObject]) -> int:
        return sum(map(lambda x: hash(x.address), cs))

    def add_items(self, cluster: Set[ChainObject]) -> "Cluster":
        self.cluster = cluster
        self.seen.add(self.hashChainObjectList(cluster))
        self.my_hash = self.hashChainObjectList(cluster)
        self.merged_with.append(self)
        return self

    def union(self, other: "Cluster") -> None:
        # self.cluster = self.cluster.union(other.cluster)
        # Find leader of self
        # Get elems from other leader
        if self.leader != other.leader:
            self.leader.merged_with.extend(
                filter(lambda x: x.my_hash not in self.seen, other.leader.merged_with)
            )
            self.leader.seen.update(other.leader.seen)
            other_leader = other.leader
            for cluster in other.leader.merged_with:
                cluster.leader = self.leader
            other_leader.merged_with = []
            other_leader.seen = set()


class ClusterUnioned:
    def __init__(self, cluster: Set[ChainObject], merges: int) -> None:
        self.cluster = cluster
        self.merges = merges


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

        return BarChart(self.__class__.__name__, title, x_label, y_label, description)

    def __gen_merges_frequency(self) -> BarChart:
        # define parameters needed for the BarChart result
        x_label = "number of merges"
        y_label = "frequency"
        title: str = "Analysis: Number of merges of cluster by Transaction"
        description: str = (
            "The following plot describes the frequency of merges a cluster goes through. A cluster is defined as the equivalence relation where for every A, B in the cluster, there exists a path of transactions that links them."
        )

        return BarChart(self.__class__.__name__, title, x_label, y_label, description)

    def __gen_merges_against_clustering_size(self) -> ScatterPlot:
        x_label = "cluster size"
        y_label = "number of merges"
        title: str = "Analysis: Number of merges of cluster by cluster size"
        description: str = (
            "The following plot describes the number of merges against cluster size. A cluster is defined as the equivalence relation where for every A, B in the cluster, there exists a path of transactions that links them."
        )

        return ScatterPlot(
            self.__class__.__name__, title, description, x_label, y_label
        )

    def __gen_clusters_result(self) -> ClustersResult:
        title = "Clusters: All clusters extracted from objects"
        description = "Disjoint clusters of objects that interact together"

        return ClustersResult(self.__class__.__name__, title, description)

    def gen_res(self) -> Result:
        """Take a history and report back the desired statistic of number of times each object is referenced.

        Args:
            history (TxHistory): Transaction history to process

        Returns:
            Result: In this case a barchart object is returned.
        """

        merges_by_clusters: ScatterPlot = self.__gen_merges_against_clustering_size()
        clustering_freq: BarChart = self.__gen_clustering_frequency()
        merges_freq: BarChart = self.__gen_merges_frequency()
        clusters_result: ClustersResult = self.__gen_clusters_result()

        cluster_counts: defaultdict[int, float] = defaultdict(float)
        merges_counts: defaultdict[int, float] = defaultdict(float)
        data_points: List[Tuple[float, float]] = []

        # Setup hashmap
        clusters = defaultdict(list)
        for data in self.clusters.values():
            if data.leader == data:
                clusters[data.number] = list(map(lambda x: x.cluster, data.merged_with))

        # Perform unions
        cluster_unions = []
        for v in clusters.values():
            if v:
                cluster_unions.append(ClusterUnioned(set.union(*v), len(v)))

        seen = set()
        for cluster in cluster_unions:
            h = Cluster.hashChainObjectList(cluster.cluster)
            if h in seen:
                print("Duplicate", flush=True)
            else:
                print("Not Duplicate", flush=True)
            seen.add(h)
            clusters_result.add_bundle_objects(cluster.cluster)

            cluster_counts[len(cluster.cluster)] += 1
            merges_counts[cluster.merges] += 1
            data_points.append((len(cluster.cluster), cluster.merges))

        merges_by_clusters.add_data_points(data_points)

        cluster_size, cluster_data = map(list, zip(*cluster_counts.items()))
        clustering_freq.add_data(cluster_size, cluster_data)

        merges_size, merges_data = map(list, zip(*merges_counts.items()))
        merges_freq.add_data(merges_size, merges_data)

        # return MultipleResult(
        #     self.__class__.__name__,
        #     "Multiple: Object clustering",
        #     "Multiple results for object clustering",
        #     [clusters_result, clustering_freq, merges_freq, merges_by_clusters],
        # )

        return clusters_result

    def process(self, tx: Tx) -> None:
        our_cluster = Cluster().add_items(set(tx.objects))
        for object in tx.objects:
            if object in self.clusters:
                our_cluster.union(self.clusters[object])

        for x in our_cluster.cluster:
            self.clusters[x] = our_cluster
