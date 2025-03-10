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
        self.user_to_cluster: Dict[str, Cluster] = {}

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


class UserClustering(Analysis[UserClusteringState]):
    """Find the number of clusters of users of a particular length"""

    def __init__(self) -> None:
        super().__init__(UserClusteringState())

    @staticmethod
    def process_analysis(state: UserClusteringState, tx: Tx) -> UserClusteringState:

        def hashChainObjectList(cs: Iterable[ChainObject]) -> int:
            return sum(map(lambda x: hash(x.address), cs)) % 0xFFFFFFFF

        h: int = hashChainObjectList(tx.objects)

        state.seen_transactions[h].add(tx.user.address)

        if tx.user.address in state.user_to_cluster:
            our_cluster = state.user_to_cluster[tx.user.address]
        else:
            our_cluster = Cluster(h, tx.user.address)
            state.user_to_cluster[tx.user.address] = our_cluster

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
        for obj, other_cluster in other.clusters.items():
            if obj in this.clusters:
                self_cluster = this.clusters[obj]
                self_cluster.union(other_cluster)
            else:
                this.clusters[obj] = other_cluster.leader

        for usr, other_cluster in other.user_to_cluster.items():
            if usr in this.user_to_cluster:
                self_cluster = this.user_to_cluster[usr]
                self_cluster.union(other_cluster)
            else:
                this.user_to_cluster[usr] = other_cluster.leader

        # not needed on frontend for now so removed for performance
        # for k, v in other.seen_transactions.items():
        #     this.seen_transactions[k].update(v)
        for k, _ in other.seen_transactions.items():
            this.seen_transactions[k] = set()
            other.seen_transactions[k] = set()

        return this
