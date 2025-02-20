from src.analysis.db_entity import DBEntity
from src.analysis.analysis_state import AnalysisState
from src.transaction_history import ChainObject, Tx
from src.analysis.result import (
    ClustersResult,
    Result,
    BarChart,
    ScatterPlot,
)
from src.analysis.analysis import Analysis
from typing import Any, Dict, Generator, Iterable, List, Set


class Cluster:
    init_number: int = 0

    def __init__(self, my_hash: int, transaction_id: str) -> None:
        self.transaction_id: str = transaction_id
        self.my_hash = my_hash
        self.number: int = Cluster.init_number
        Cluster.init_number += 1
        self.leader: Cluster = self
        self.merged_with: List[Cluster] = [self]
        self.seen: Set[int] = set()
        self.connected: Set[str] = set()

    def union(self, other: "Cluster") -> None:
        # self.cluster = self.cluster.union(other.cluster)
        # Find leader of self
        # Get elems from other leader
        if self.leader != other.leader:
            self.leader.merged_with.extend(
                filter(
                    lambda x: x.my_hash not in self.leader.seen,
                    other.leader.merged_with,
                )
            )
            self.leader.seen.update(other.leader.seen)
            other_leader = other.leader
            for cluster in other.leader.merged_with:
                cluster.leader = self.leader
            other_leader.merged_with = []
            other_leader.seen = set()

        self.connected.add(other.transaction_id)
        other.connected.add(self.transaction_id)


class ClusterUnioned:
    def __init__(self, cluster: Set[ChainObject], merges: int) -> None:
        self.cluster = cluster
        self.merges = merges


class ObjectClusteringState(AnalysisState):
    def __init__(self) -> None:
        self.clusters: Dict[ChainObject, Cluster] = {}

    # This code will be more efficient done left associative
    def compose(self, other: AnalysisState) -> AnalysisState:
        if not isinstance(other, ObjectClusteringState):
            raise TypeError("Can only compose with the same type")

        # Iterate over each ChainObject and its cluster in the other state
        for obj, other_cluster in other.clusters.items():
            if obj in self.clusters:
                # If the object exists in self, union the two clusters
                self_cluster = self.clusters[obj]
                self_cluster.union(other_cluster)
            else:
                # Otherwise, add the mapping from other (pointing to its leader)
                self.clusters[obj] = other_cluster.leader

        return self

    def to_dict(self) -> Dict[str, Any]:
        return DBEntity.type_to_dict(self)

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
        print("[DEBUG]: GEN CLUSTERING RESULTS")
        clusters_result: ClustersResult = self.__gen_clusters_result()

        for data in set(self.clusters.values()):
            # Find the leader
            if data.leader == data:
                clusters_result.add_bundle_objects(
                    [(x.transaction_id, x.connected) for x in data.merged_with]
                )

        return clusters_result


class ObjectClustering(Analysis):
    state: ObjectClusteringState

    """Find the number of clusters of objects of a particular length

    Args:
        Analysis: Extends the analysis abstract class
    """

    def __init__(self, res: Generator[None, AnalysisState, None]) -> None:
        super().__init__(res, ObjectClusteringState())

    def gen_res(self) -> Result:
        return self.state.gen_res()

    def process(self, tx: Tx) -> None:

        def hashChainObjectList(cs: Iterable[ChainObject]) -> int:
            return sum(map(lambda x: hash(x.address), cs))

        h: int = hashChainObjectList(tx.objects)

        our_cluster = Cluster(h, tx.transaction_id)
        for object in tx.objects:
            if object in self.state.clusters:
                our_cluster.union(self.state.clusters[object])

        for object in tx.objects:
            self.state.clusters[object] = our_cluster.leader
        # for x in our_cluster.cluster:
        #     self.clusters[x] = our_cluster
