from abc import abstractmethod
from src.result_producer import ResultProducer
from src.analysis.db_entity import DBEntity


class AnalysisState(DBEntity, ResultProducer):
    @abstractmethod
    def compose(self, other: "AnalysisState") -> "AnalysisState":
        pass
