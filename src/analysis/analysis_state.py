from abc import abstractmethod
from typing import Any, Dict
from src.analysis.result import EmptyResult
from src.analysis_state_producer import AnalysisStateProducer
from src.analysis.db_entity import DBEntity


class AnalysisState(DBEntity, AnalysisStateProducer):
    @abstractmethod
    def compose(self, other: "AnalysisState") -> "AnalysisState":
        pass


class EmptyState(AnalysisState):
    def compose(self, other: AnalysisState) -> AnalysisState:
        return self

    def to_dict(self, add_type: bool = True) -> Dict[str, Any]:
        return DBEntity.to_dict(self)

    def gen_res(self) -> Any:
        return EmptyResult()
