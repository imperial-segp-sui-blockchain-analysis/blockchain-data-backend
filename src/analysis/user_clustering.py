from src.analysis.object_clustering import Cluster
from src.async_preprocess.compose_pipeline.compose_stage import ComposeAnalysis
from src.analysis.analysis_state import AnalysisState
from src.endpoint.progress_loader import ProgressLoader
from src.transaction_history import ChainObject, Tx
from src.result import (
    ClusterResult,
    ClustersResult,
    MultipleResult,
    Result,
)
from src.analysis.analysis import Analysis
from typing import Dict, Iterable, List, Optional
import uuid


class UserClusteringState(AnalysisState):
    def __init__(self) -> None:
        super().__init__(UserClustering.__name__, UserClusteringCompose.__name__)
        self.clusters: Dict[int, Cluster] = {}
        self.seen_transactions: Dict[int, str] = {}

    @staticmethod
    def empty() -> "UserClusteringState":
        return UserClusteringState()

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

        for data in set(self.clusters.values()):
            # Find the leader
            if data.leader == data:
                producer: str = uuid.uuid1().hex
                uuids.append(producer)
                sizes.append(len(data.seen))
                nodes: List[str] = [x.value for x in data.merged_with]
                adj: List[List[str]] = [list(x.connected) for x in data.merged_with]
                results.append(
                    ClusterResult(
                        producer,
                        "",
                        "",
                        nodes,
                        adj,
                    )
                )

        clusters_result: ClustersResult = ClustersResult(
            self.__class__.__name__, title, description, uuids, sizes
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
            return state

        our_cluster = Cluster(h, tx.user.address)
        for object in tx.objects:
            if hash(object) in state.clusters:
                our_cluster.union(state.clusters[hash(object)])

        for object in tx.objects:
            state.clusters[hash(object)] = our_cluster.leader

        return state


class UserClusteringCompose(ComposeAnalysis[UserClusteringState]):
    def __init__(self, progress_loader: Optional[ProgressLoader] = None) -> None:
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
        return this
