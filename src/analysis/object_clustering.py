from src.async_preprocess.compose_pipeline.compose_stage import ComposeAnalysis
from src.database.db_entity import DBEntity
from src.analysis.analysis_state import AnalysisState
from src.transaction_history import ChainObject, Tx
from src.result import (
    ClustersResult,
    Result,
    BarChart,
    ScatterPlot,
)
from src.analysis.analysis import Analysis
from typing import Dict, Iterable, List, Set


class Cluster(DBEntity):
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

    def __str__(self) -> str:
        return f"Cluster {self.transaction_id} with leader {self.leader.transaction_id}\n\tMerged with: {self.merged_with}\n\tConnected: {self.connected}"

    def __repr__(self) -> str:
        return f"Cluster {self.transaction_id} with leader {self.leader.transaction_id}"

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


class ObjectClusteringState(AnalysisState):
    def __init__(self) -> None:
        super().__init__(ObjectClustering.__name__, ObjectClusteringCompose.__name__)
        self.clusters: Dict[int, Cluster] = {}

    @staticmethod
    def empty() -> "ObjectClusteringState":
        return ObjectClusteringState()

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


class ObjectClustering(Analysis[ObjectClusteringState]):
    """Find the number of clusters of objects of a particular length"""

    def __init__(self) -> None:
        super().__init__(ObjectClusteringState())

    @staticmethod
    def process_analysis(state: ObjectClusteringState, tx: Tx) -> ObjectClusteringState:

        def hashChainObjectList(cs: Iterable[ChainObject]) -> int:
            return sum(map(lambda x: hash(x.address), cs)) % 0xFFFFFFFF

        h: int = hashChainObjectList(tx.objects)
        our_cluster = Cluster(h, tx.transaction_id)

        for object in tx.objects:
            if hash(object) in state.clusters:
                our_cluster.union(state.clusters[hash(object)])

        for object in tx.objects:
            state.clusters[hash(object)] = our_cluster.leader

        return state


class ObjectClusteringCompose(ComposeAnalysis[ObjectClusteringState]):
    def __init__(self) -> None:
        super().__init__(ObjectClusteringState())

    @staticmethod
    def compose(
        this: ObjectClusteringState, other: ObjectClusteringState
    ) -> ObjectClusteringState:
        for obj, other_cluster in other.clusters.items():
            if obj in this.clusters:
                self_cluster = this.clusters[obj]
                self_cluster.union(other_cluster)
            else:
                this.clusters[obj] = other_cluster.leader
        return this
