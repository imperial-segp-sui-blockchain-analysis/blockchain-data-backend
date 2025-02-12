# from collections import defaultdict
# from src.bot_user_detection import UserData
# from src.transaction_history import ChainObject, Sender, Tx
# from src.analysis import (
#     Analysis,
#     MultipleResult,
#     NodeGraph,
#     Result,
# )
# from typing import Generator, Iterable, List, Set


# class Cluster:
#     init_number: int = 0

#     def __init__(self, user: str) -> None:
#         self.user = user
#         self.cluster: Set[ChainObject] = set()
#         self.number: int = Cluster.init_number
#         Cluster.init_number += 1
#         self.leader: Cluster = self
#         self.merged_with: List[Cluster] = []
#         self.seen: Set[int] = set()

#     @staticmethod
#     def hashChainObjectList(cs: Iterable[ChainObject]) -> int:
#         return sum(map(lambda x: hash(x.address), cs))

#     def add_items(self, cluster: Set[ChainObject]) -> "Cluster":
#         self.cluster = cluster
#         self.seen.add(self.hashChainObjectList(cluster))
#         self.my_hash = self.hashChainObjectList(cluster)
#         self.merged_with.append(self)
#         return self

#     def union(self, other: "Cluster") -> None:
#         # self.cluster = self.cluster.union(other.cluster)
#         # Find leader of self
#         # Get elems from other leader
#         if self.leader != other.leader:
#             self.leader.merged_with.extend(
#                 filter(lambda x: x.my_hash not in self.seen, other.leader.merged_with)
#             )
#             self.leader.seen.update(other.leader.seen)
#             other_leader = other.leader
#             for cluster in other.leader.merged_with:
#                 cluster.leader = self.leader
#             other_leader.merged_with = []
#             other_leader.seen = set()


# class ClusterUnioned:
#     def __init__(self, cluster: Set[ChainObject], merges: int) -> None:
#         self.cluster = cluster
#         self.merges = merges


# class UserClustering(Analysis):
#     """Find the number of clusters of objects of a particular length

#     Args:
#         Analysis: Extends the analysis abstract class
#     """

#     def __init__(self, res: Generator[None, Result, None]) -> None:
#         super().__init__(res)
#         self.clusters: defaultdict[ChainObject, Cluster] = defaultdict(
#             lambda: Cluster("")
#         )
#         self.user_data: defaultdict[Sender, UserData] = defaultdict(UserData)
#         self.bots: Set[str] = set()

#     def gen_res(self) -> Result:
#         """Take a history and report back the desired statistic of number of times each object is referenced.

#         Args:
#             history (TxHistory): Transaction history to process

#         Returns:
#             Result: In this case a barchart object is returned.
#         """

#         # Setup hashmap
#         all_clusters: defaultdict[str, list[Set[ChainObject]]] = defaultdict(list)
#         for data in self.clusters.values():
#             if data.leader == data:
#                 # Ensure type consistency: Convert explicitly
#                 all_clusters[data.user].extend(
#                     [x.cluster for x in data.merged_with if isinstance(x.cluster, set)]
#                 )

#                 # all_clusters[data.user].extend(
#                 #     list(map(lambda x: x.cluster, data.merged_with))
#                 # )

#         # Now we filter for bot users
#         clusters_no_bot: defaultdict[str, list[Set[ChainObject]]] = defaultdict(list)
#         for user, data in all_clusters.items():  # type: ignore
#             if user in self.bots:
#                 clusters_no_bot[user] = data  # type: ignore

#         # Now we get clusters with bots
#         clusters_bots: defaultdict[str, list[Set[ChainObject]]] = defaultdict(list)
#         for user, data in all_clusters.items():  # type: ignore
#             if user not in self.bots:
#                 clusters_bots[user] = data  # type: ignore

#         node_graph = NodeGraph(
#             "Interactive Graph",
#             "A graph showing all users related by shared objects (as edges)",
#             all_clusters,
#         )

#         node_graph_bots = NodeGraph(
#             "Interactive Graph",
#             "A graph showing bot users related by shared objects (as edges)",
#             clusters_bots,
#         )

#         node_graph_no_bots = NodeGraph(
#             "Interactive Graph",
#             "A graph showing non-bot users related by shared objects (as edges)",
#             clusters_no_bot,
#         )

#         return MultipleResult(
#             "",
#             "Interactive User Graphs",
#             "Different interactive graphs depending botness",
#             [node_graph, node_graph_bots, node_graph_no_bots],
#         )

#     def process(self, tx: Tx) -> None:
#         our_cluster = Cluster(tx.user.address).add_items(set(tx.objects))
#         for object in tx.objects:
#             if object in self.clusters:
#                 our_cluster.union(self.clusters[object])

#         for x in our_cluster.cluster:
#             self.clusters[x] = our_cluster

#         # Assuming data is in order
#         user = tx.user
#         time = tx.unix_time
#         # High volume + any high frequency
#         self.user_data[user].volume += 1
#         last_time = self.user_data[user].last_seen
#         if last_time:
#             diff = time - last_time
#             if diff < 20:
#                 self.bots.add(user.address)
#         else:
#             self.user_data[user].first_seen = time
#         self.user_data[user].last_seen = time
