from collections import defaultdict
from src.analysis.object_clustering import Cluster
from src.async_preprocess.compose_pipeline.compose_stage import ComposeAnalysis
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


class UserClusteringState(AnalysisState):
    def __init__(self) -> None:
        super().__init__(UserClustering.__name__, UserClusteringCompose.__name__)
        self.clusters: Dict[int, Cluster] = {}
        self.seen_transactions: defaultdict[int, Set[str]] = defaultdict(set)

    @staticmethod
    def empty() -> "UserClusteringState":
        return UserClusteringState()

    def get_all_nodes(self, cluster: Cluster) -> List[str]:
        return list(self.seen_transactions[cluster.my_hash])

    def gen_res(self) -> Result:
        """Take a history and report back the desired statistic of number of times each user is referenced.

        Args:
            history (TxHistory): Transaction history to process

        Returns:
            Result: In this case a barchart user is returned.
        """

        title = "Clusters: All clusters extracted from users"
        description = "Disjoint clusters of users that interact together"

        results: List[Result] = []
        uuids: List[str] = []
        sizes: List[int] = []
        links: List[int] = []

        for data in set(self.clusters.values()):
            if data.leader == data:
                producer: str = uuid.uuid1().hex
                uuids.append(producer)

                nodes: List[str] = [x.value for x in data.merged_with]
                unique_nodes = list(dict.fromkeys(nodes))

                nodes_list: List[List[str]] = [
                    self.get_all_nodes(x)
                    for x in data.merged_with
                    if x.value in unique_nodes
                ]
                sizes.append(len(nodes_list))

                adj: List[List[str]] = [
                    list(x.connected)
                    for x in data.merged_with
                    if x.value in unique_nodes
                ]

                link: int = sum(
                    len(x.connected)
                    for x in data.merged_with
                    if x.value in unique_nodes
                )

                links.append(link)
                results.append(
                    ClusterResult(producer, "", "", unique_nodes, adj, nodes_list)
                )

        clusters_result: ClustersResult = ClustersResult(
            self.__class__.__name__, title, description, uuids, sizes, links
        )
        results.append(clusters_result)

        return MultipleResult(self.__class__.__name__, "", "", results)


class UserClustering(Analysis[UserClusteringState]):
    """Find the number of clusters of users of a particular length"""

    def __init__(self) -> None:
        super().__init__(UserClusteringState())

    @staticmethod
    def process_analysis(state: UserClusteringState, tx: Tx) -> UserClusteringState:

        def hashChainObjectList(cs: Iterable[ChainObject]) -> int:
            return sum(map(lambda x: hash(x.address), cs)) % 0xFFFFFFFF

        h: int = hashChainObjectList(tx.objects)

        if h in state.seen_transactions:
            # We have processed this transaction before
            state.seen_transactions[h].add(tx.transaction_id)
            return state

        state.seen_transactions[h].add(tx.transaction_id)

        our_cluster = Cluster(h, tx.user.address)
        for object in tx.objects:
            if hash(object) in state.clusters:
                our_cluster.union(state.clusters[hash(object)])

        for object in tx.objects:
            state.clusters[hash(object)] = our_cluster.leader

        return state


class UserClusteringCompose(ComposeAnalysis[UserClusteringState]):
    def __init__(self, progress_loader: Optional[Loader] = None) -> None:
        super().__init__(UserClusteringState(), progress_loader=progress_loader)

    @staticmethod
    def compose(
        this: UserClusteringState, other: UserClusteringState
    ) -> UserClusteringState:
        for usr, other_cluster in other.clusters.items():
            if usr in this.clusters:
                self_cluster = this.clusters[usr]
                self_cluster.union(other_cluster)
            else:
                this.clusters[usr] = other_cluster.leader

        for k, v in other.seen_transactions.items():
            this.seen_transactions[k].update(v)

        return this
