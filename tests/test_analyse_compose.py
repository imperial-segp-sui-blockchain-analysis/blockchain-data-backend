from src.analysis.chain_load import ChainLoadState, ChainLoadCompose
from src.analysis.objects_per_transaction import (
    ObjectsPerTransactionState,
    ObjectsPerTransactionCompose,
)
from src.analysis.bot_user_detection import (
    BotDetectionState,
    BotDetectionCompose,
    UserData,
)
from src.analysis.object_popularity import (
    ObjectPopularityState,
    ObjectPopularityCompose,
)
from src.analysis.object_periodicity import (
    ObjectPeriodicityState,
    ObjectPeriodicityCompose,
)
from src.analysis.object_clustering import (
    ObjectClusteringState,
    ObjectClusteringCompose,
    Cluster,
)
from src.transaction_history import Sender


def test_chain_load_compose() -> None:
    state1 = ChainLoadState()
    state2 = ChainLoadState()
    state3 = ChainLoadState()
    state4 = ChainLoadState()

    state1.txs = [1, 2, 3]
    state1.objs = [4, 5, 6]
    state1.clock = 3

    state2.txs = [7, 8, 9]
    state2.objs = [10, 11, 12]
    state2.clock = 4

    composed = ChainLoadCompose.compose(state1, state2)
    assert composed.txs == [1, 2, 3, 7, 8, 9]
    assert composed.objs == [4, 5, 6, 10, 11, 12]

    state3.txs = [1, 2, 3]
    state3.objs = [4, 5, 6]
    state3.clock = 3

    state4.txs = [7, 8, 9]
    state4.objs = [10, 11, 12]
    state4.clock = 4

    # Ensure behaviour is the same when we compose other way round
    composed = ChainLoadCompose.compose(state3, state4)
    assert composed.txs == [1, 2, 3, 7, 8, 9]
    assert composed.objs == [4, 5, 6, 10, 11, 12]


def test_objects_per_transaction_compose() -> None:
    state1 = ObjectsPerTransactionState()
    state2 = ObjectsPerTransactionState()

    state1.obj_lens = [1, 2, 3]
    state2.obj_lens = [4, 5, 6]

    composed = ObjectsPerTransactionCompose.compose(state1, state2)
    assert composed.obj_lens == [1, 2, 3, 4, 5, 6]


def test_bot_detection_compose() -> None:
    state1 = BotDetectionState()
    state2 = BotDetectionState()

    user1 = Sender("user1")

    state1.user_data[user1] = UserData(volume=5)
    state2.user_data[user1] = UserData(volume=10)

    composed = BotDetectionCompose.compose(state1, state2)
    assert composed.user_data[user1].volume == 15


def test_object_popularity_compose() -> None:
    state1 = ObjectPopularityState()
    state2 = ObjectPopularityState()

    state1.d["obj1"] = 5.0
    state2.d["obj1"] = 10.0
    state1.d["obj4"] = 2.0
    state2.d["obj3"] = 5.0

    composed = ObjectPopularityCompose.compose(state1, state2)
    assert len(composed.d.keys()) == 3
    assert composed.d["obj1"] == 15.0
    assert composed.d["obj4"] == 2.0
    assert composed.d["obj3"] == 5.0


def test_object_periodicity_compose() -> None:
    state1 = ObjectPeriodicityState()
    state2 = ObjectPeriodicityState()

    state1.d["obj1"] = [1, 2, 3]
    state2.d["obj1"] = [4, 5, 6]

    composed = ObjectPeriodicityCompose.compose(state1, state2)
    assert composed.d["obj1"] == [1, 2, 3, 4, 5, 6]

    state3 = ObjectPeriodicityState()
    state3.d["obj3"] = [9, 10, 11]
    state3.d["obj1"] = [1, 2, 3]

    composed = ObjectPeriodicityCompose.compose(composed, state3)
    assert composed.d.keys() == {"obj1", "obj3"}
    assert composed.d["obj1"] == [1, 2, 3, 4, 5, 6, 1, 2, 3]
    assert composed.d["obj3"] == [9, 10, 11]


def test_object_clustering_compose_basic() -> None:
    state1 = ObjectClusteringState()
    state2 = ObjectClusteringState()

    obj1_hash = 444

    cluster1 = Cluster(my_hash=123, transaction_id="tx1")
    cluster2 = Cluster(my_hash=456, transaction_id="tx2")

    state1.clusters[obj1_hash] = cluster1
    state2.clusters[obj1_hash] = cluster2

    composed = ObjectClusteringCompose.compose(state1, state2)
    print(composed.clusters[obj1_hash])
    assert composed.clusters[obj1_hash].transaction_id == "tx1"
    # TODO: Figure out why our own cluster is "merged" within itself
    assert len(composed.clusters[obj1_hash].merged_with) == 2
    assert composed.clusters[obj1_hash].merged_with[1].transaction_id == "tx2"


def test_object_clustering_compose_advanced() -> None:
    state1 = ObjectClusteringState()
    state2 = ObjectClusteringState()

    obj1_hash = 444
    obj2_hash = 555

    cluster1 = Cluster(my_hash=123, transaction_id="tx1")
    cluster2 = Cluster(my_hash=456, transaction_id="tx2")
    cluster3 = Cluster(my_hash=789, transaction_id="tx3")
    cluster4 = Cluster(my_hash=101112, transaction_id="tx4")
    cluster5 = Cluster(my_hash=131415, transaction_id="tx5")
    cluster6 = Cluster(my_hash=161718, transaction_id="tx6")

    """Cluster 1
          tx1 (leader)
          / ^
         /  |
        /   | (obj1)
       /    |
    tx4     tx2 -----> tx3
    """

    cluster1.union(cluster4)
    cluster3.union(cluster2)
    cluster1.union(cluster2)

    """Cluster 2
        tx5 (leader) (uses obj1)
        ^
        |
        | (random object)
        |
        |
        tx6
    """

    cluster5.union(cluster6)

    """Expected composed cluster
        tx1 (leader)
        / ^ \\
       /  |  \\
      /   |   \\
     /    |    \\
    tx4   |    tx5 <---- tx6
          tx2 ---> tx3
    """

    # If we have two clusters who both use the same objects, they should be merged
    state1.clusters[obj1_hash] = cluster1
    state2.clusters[obj1_hash] = cluster5

    composed = ObjectClusteringCompose.compose(state1, state2)
    print(composed.clusters[obj1_hash])

    assert composed.clusters[obj1_hash].leader == cluster1

    leader = composed.clusters[obj1_hash].leader
    assert len(leader.connected) == 3
    # Merged with all clusters including ourselves
    assert len(leader.merged_with) == 6
    # Check that all clusters have cluster1 now as leader
    for cluster in [cluster2, cluster3, cluster4, cluster5, cluster6]:
        assert cluster.leader == leader

    # Create new cluster which uses completey different objects
    state3 = ObjectClusteringState()

    state3.clusters[obj2_hash] = Cluster(my_hash=999, transaction_id="tx7")

    composed = ObjectClusteringCompose.compose(composed, state3)
    assert list(composed.clusters.keys()) == [obj1_hash, obj2_hash]
    assert composed.clusters[obj2_hash].leader.transaction_id == "tx7"
    assert composed.clusters[obj1_hash].leader == cluster1
