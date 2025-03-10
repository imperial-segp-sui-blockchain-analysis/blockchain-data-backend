from collections import defaultdict
from src.async_preprocess.compose_pipeline.compose_stage import ComposeAnalysis
from src.database.db_entity import DBEntity
from src.analysis.analysis_state import AnalysisState
from src.progress.loader import Loader
from src.transaction_history import ChainObject, Tx
from src.result import (
    ClusterResult,
    ClustersResult,
    MultipleResult,
    Result,
)
from src.analysis.analysis import Analysis
from typing import Dict, Iterable, List, Optional, Set
import uuid


class Cluster(DBEntity):
    init_number: int = 0

    def __init__(self, my_hash: int, value: str) -> None:
        self.value: str = value
        self.my_hash = my_hash
        self.number: int = Cluster.init_number
        Cluster.init_number += 1
        self.leader: Cluster = self
        self.merged_with: List[Cluster] = [self]
        self.seen: Set[int] = set([my_hash])
        self.connected: Set[str] = set()

    def __str__(self) -> str:
        return f"Cluster {self.value} with leader {self.leader.value}\n\tMerged with: {self.merged_with}\n\tConnected: {self.connected}"

    def __repr__(self) -> str:
        return f"Cluster {self.value} with leader {self.leader.value}"

    def union(self, other: "Cluster") -> None:
        # self.cluster = self.cluster.union(other.cluster)
        # Find leader of self
        # Get elems Nodefrom other leader
        if self.leader != other.leader:
            self.leader.merged_with.extend(
                other.leader.merged_with,
            )
            self.leader.seen.update(other.leader.seen)
            other_leader = other.leader
            for cluster in other.leader.merged_with:
                cluster.leader = self.leader
            other_leader.merged_with = []
            other_leader.seen = set()

        self.connected.add(other.value)
        other.connected.add(self.value)


class ObjectClusteringState(AnalysisState):
    def __init__(self) -> None:
        super().__init__(ObjectClustering.__name__, ObjectClusteringCompose.__name__)
        self.clusters: Dict[int, Cluster] = {}
        self.seen_transactions: defaultdict[int, Set[str]] = defaultdict(set)

    @staticmethod
    def empty() -> "ObjectClusteringState":
        return ObjectClusteringState()

    def get_all_nodes(self, cluster: Cluster) -> List[str]:
        return list(self.seen_transactions[cluster.my_hash])

    def gen_res(self) -> Result:
        """Take a history and report back the desired statistic of number of times each object is referenced.

        Args:
            history (TxHistory): Transaction history to process

        Returns:
            Result: In this case a barchart object is returned.
        """

        title = "Clusters: All clusters extracted from objects"
        description = "Disjoint clusters of objects that interact together"

        results: List[Result] = []
        uuids: List[str] = []
        sizes: List[int] = []
        links: List[int] = []

        for data in set(self.clusters.values()):
            # Find the leader
            if data.leader == data:
                producer: str = uuid.uuid1().hex
                uuids.append(producer)
                sizes.append(len(data.seen))
                nodes: List[str] = [x.value for x in data.merged_with]
                nodes_list: List[List[str]] = [
                    self.get_all_nodes(x) for x in data.merged_with
                ]
                adj: List[List[str]] = [list(x.connected) for x in data.merged_with]
                link: int = sum(len(x.connected) for x in data.merged_with)
                links.append(link)
                results.append(ClusterResult(producer, "", "", nodes, adj, nodes_list))

        clusters_result: ClustersResult = ClustersResult(
            self.__class__.__name__, title, description, uuids, sizes, links
        )
        results.append(clusters_result)

        return MultipleResult(self.__class__.__name__, "", "", results)


class ObjectClustering(Analysis[ObjectClusteringState]):
    """Find the number of clusters of objects of a particular length"""

    def __init__(self) -> None:
        super().__init__(ObjectClusteringState())

    @staticmethod
    def process_analysis(state: ObjectClusteringState, tx: Tx) -> ObjectClusteringState:

        def hashChainObjectList(cs: Iterable[ChainObject]) -> int:
            return sum(map(lambda x: hash(x.address), cs)) % 0xFFFFFFFF

        h: int = hashChainObjectList(tx.objects)

        if h in state.seen_transactions:
            # We have processed this transaction before
            state.seen_transactions[h].add(tx.transaction_id)
            return state

        state.seen_transactions[h].add(tx.transaction_id)

        our_cluster = Cluster(h, tx.transaction_id)
        for object in tx.objects:
            if hash(object) in state.clusters:
                our_cluster.union(state.clusters[hash(object)])

        for object in tx.objects:
            state.clusters[hash(object)] = our_cluster.leader

        return state


class ObjectClusteringCompose(ComposeAnalysis[ObjectClusteringState]):
    def __init__(self, progress_loader: Optional[Loader] = None) -> None:
        super().__init__(ObjectClusteringState(), progress_loader=progress_loader)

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

        # not needed on frontend for now so removed for performance
        # for k, v in other.seen_transactions.items():
        #     this.seen_transactions[k].update(v)
        for k, _ in other.seen_transactions.items():
            this.seen_transactions[k] = set()
            other.seen_transactions[k] = set()

        return this
