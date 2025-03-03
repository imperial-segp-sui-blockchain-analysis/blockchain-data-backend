from collections import defaultdict
from dataclasses import dataclass
from typing import Callable, Iterable, List, Optional, Tuple
from src.async_preprocess.compose_pipeline.compose_stage import ComposeAnalysis
from src.analysis.analysis_state import AnalysisState, merge_dicts
from src.endpoint.progress_loader import ProgressLoader
from src.result import MultipleResult, Result, ScatterPlot
from src.analysis.analysis import Analysis
from src.transaction_history import Sender, Tx


@dataclass(frozen=False)
class UserData:
    volume: int = 0
    last_seen: Optional[float] = None
    first_seen: Optional[float] = None
    fast_transaction: bool = False

    def __str__(self) -> str:
        if self.last_seen is None:
            print("[ERROR] unset last_seen")
            return ""
        return f"{self.last_seen} : {self.volume}"

    def get_average_time(self) -> float:
        if self.last_seen is None or self.first_seen is None:
            print("[ERROR] unset first_seen or last_seen")
            return 0
        return (self.last_seen - self.first_seen) / self.volume


def merge_user_data(key: Sender, self: UserData, other: UserData) -> UserData:
    # Merge volume assuming they are numeric and not optional
    volume = self.volume + other.volume

    # For last_seen, choose the later timestamp, handling None.
    if self.last_seen is None:
        last_seen = other.last_seen
    elif other.last_seen is None:
        last_seen = self.last_seen
    else:
        last_seen = (
            self.last_seen if self.last_seen > other.last_seen else other.last_seen
        )

    # For first_seen, choose the earlier timestamp, handling None.
    if self.first_seen is None:
        first_seen = other.first_seen
    elif other.first_seen is None:
        first_seen = self.first_seen
    else:
        first_seen = (
            self.first_seen if self.first_seen < other.first_seen else other.first_seen
        )

    fast_transaction = self.fast_transaction or other.fast_transaction

    return UserData(volume, last_seen, first_seen, fast_transaction)


class BotDetectionState(AnalysisState):
    def __init__(self) -> None:
        super().__init__(BotDetection.__name__, BotDetectionCompose.__name__)
        self.user_data: defaultdict[Sender, UserData] = defaultdict(UserData)

    @staticmethod
    def empty() -> "BotDetectionState":
        return BotDetectionState()

    @staticmethod
    def __filter_data(
        data: Iterable[UserData], cond: Callable[[UserData], bool]
    ) -> List[Tuple[float, float]]:
        return list(
            map(
                lambda user_record: (
                    user_record.get_average_time(),
                    user_record.volume,
                ),
                filter(cond, data),
            )
        )

    def gen_res(self) -> Result:
        # Make graph
        x_label = "Average Access Time"
        y_label = "Total Access Volume"

        all_data = ScatterPlot(
            self.__class__.__name__, "All data", "", x_label, y_label
        )

        without_bots = ScatterPlot(
            self.__class__.__name__, "Bots Removed", "", x_label, y_label
        )

        only_bots = ScatterPlot(
            self.__class__.__name__, "Only Bots", "", x_label, y_label
        )
        all_values = self.user_data.values()

        all_data.add_data_points(self.__filter_data(all_values, lambda _: True))
        without_bots.add_data_points(
            self.__filter_data(all_values, lambda x: not x.fast_transaction)
        )
        only_bots.add_data_points(
            self.__filter_data(all_values, lambda x: x.fast_transaction)
        )

        return MultipleResult(
            "",
            "Bot User Analysis",
            "Bot User Analysis",
            [
                all_data,
                without_bots,
                only_bots,
            ],
        )


class BotDetection(Analysis[BotDetectionState]):
    THRESHOLD = 20

    def __init__(self) -> None:
        super().__init__(BotDetectionState())

    @staticmethod
    def process_analysis(state: BotDetectionState, tx: Tx) -> BotDetectionState:
        user = tx.user
        time = tx.unix_time
        state.user_data[user].volume += 1
        last_time = state.user_data[user].last_seen
        if last_time:
            diff = time - last_time
            if diff < BotDetection.THRESHOLD:
                state.user_data[user].fast_transaction = True
        else:
            state.user_data[user].first_seen = time
        state.user_data[user].last_seen = time
        return state


class BotDetectionCompose(ComposeAnalysis[BotDetectionState]):
    def __init__(self, progress_loader: Optional[ProgressLoader] = None) -> None:
        super().__init__(BotDetectionState(), progress_loader=progress_loader)

    @staticmethod
    def compose(this: BotDetectionState, other: BotDetectionState) -> BotDetectionState:
        this.user_data = merge_dicts(
            this.user_data, other.user_data, merge_user_data, UserData
        )
        return this
