from enum import Enum
from src.analysis.analysis_state import AnalysisState
from src.analysis.object_clustering import ObjectClusteringState
from src.analysis.object_periodicity import ObjectPeriodicityState
from src.analysis.object_popularity import ObjectPopularityState
from src.analysis.objects_per_transaction import ObjectsPerTransactionState
from src.analysis.user_clustering import UserClusteringState


class AnalysisType(Enum):
    OBJECT_PER_TRANSACTION = ObjectsPerTransactionState.__name__
    OBJECT_POPULARITY = ObjectPopularityState.__name__
    OBJECT_PERIODICITY = ObjectPeriodicityState.__name__
    OBJECT_CLUSTERING = ObjectClusteringState.__name__
    USER_CLUSTERING = UserClusteringState.__name__

    def to_state(self) -> AnalysisState:
        state = globals()[self.value]()
        if not isinstance(state, AnalysisState):
            raise ValueError(
                f"The enum value {self.value} does not correspond to a known AnalysisState"
            )

        return state.empty()
