from src.analysis.analysis_state import AnalysisState
from src.analysis.analysis import Analysis
from endpoint.persistence import persist_completion, persist_result
from src.analysis_state_consumer import AnalysisConsumer


class CollectResultConsumer(AnalysisConsumer):
    def __init__(self, analysis_id: str) -> None:
        self.finished: bool = False
        self.analysis_id = analysis_id

    def save(self) -> None:
        self.finished = True
        persist_completion(self.analysis_id)

    # Collect stream
    def consume(self, analysis: Analysis[AnalysisState]) -> None:
        persist_result(self.analysis_id, analysis.state.gen_res())
