from abc import abstractmethod
from src.analysis.result import EmptyResult, Result
from src.analysis_state_producer import AnalysisStateProducer
from src.analysis.db_entity import DBEntity


class AnalysisState(DBEntity, AnalysisStateProducer):
    @abstractmethod
    # If two states overlap in time, then this code will be incorrect
    def compose(self, other: "AnalysisState") -> "AnalysisState":
        pass


class EmptyState(AnalysisState):
    def compose(self, other: AnalysisState) -> AnalysisState:
        return self

    def gen_res(self) -> Result:
        return EmptyResult()
