from src.transaction_history import ChainObject, Tx
from src.analysis.result import (
    ClusterResult,
    ClustersResult,
    MultipleResult,
    Result,
)
from src.analysis.analysis import Analysis
from typing import Dict, Generator, Iterable, List, Set
import uuid


class Cluster:
    init_number: int = 0

    def __init__(self, my_hash: int, transaction_id: str) -> None:
        self.transaction_id: str = transaction_id
        self.my_hash = my_hash
        self.number: int = Cluster.init_number
        Cluster.init_number += 1
        self.leader: Cluster = self
        self.merged_with: List[Cluster] = [self]
        self.seen: Set[int] = set([my_hash])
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


class ObjectClustering(Analysis):
    """Find the number of clusters of objects of a particular length

    Args:
        Analysis: Extends the analysis abstract class
    """

    def __init__(self, res: Generator[None, Result, None]) -> None:
        super().__init__(res)
        self.clusters: Dict[ChainObject, Cluster] = {}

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

        for data in set(self.clusters.values()):
            # Find the leader
            if data.leader == data:
                producer: str = uuid.uuid1().hex
                uuids.append(producer)
                sizes.append(len(data.seen))
                results.append(
                    ClusterResult(
                        producer,
                        "",
                        "",
                        [x.transaction_id for x in data.merged_with],
                        [list(x.connected) for x in data.merged_with],
                    )
                )

        clusters_result: ClustersResult = ClustersResult(
            self.__class__.__name__, title, description, uuids, sizes
        )
        results.append(clusters_result)

        return MultipleResult(self.__class__.__name__, "", "", results)

    def process(self, tx: Tx) -> None:

        def hashChainObjectList(cs: Iterable[ChainObject]) -> int:
            return sum(map(lambda x: hash(x.address), cs))

        h: int = hashChainObjectList(tx.objects)

        our_cluster = Cluster(h, tx.transaction_id)
        for object in tx.objects:
            if object in self.clusters:
                our_cluster.union(self.clusters[object])

        for object in tx.objects:
            self.clusters[object] = our_cluster.leader
        # for x in our_cluster.cluster:
        #     self.clusters[x] = our_cluster
