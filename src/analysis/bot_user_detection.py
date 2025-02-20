from collections import defaultdict
from dataclasses import dataclass
from typing import Any, Callable, Dict, Generator, Iterable, List, Optional, Tuple
from src.analysis.db_entity import DBEntity
from src.analysis.analysis_state import AnalysisState
from src.analysis.result import MultipleResult, Result, ScatterPlot
from src.analysis.analysis import Analysis
from src.transaction_history import Sender, Tx
from src.utils import merge_dicts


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
        self.user_data: defaultdict[Sender, UserData] = defaultdict(UserData)

    def compose(self, other: "AnalysisState") -> AnalysisState:
        if not isinstance(other, self.__class__):
            raise TypeError("Can only compose with the same type")
        else:
            self.user_data = merge_dicts(
                self.user_data, other.user_data, merge_user_data, UserData
            )
            return self

    def to_dict(self) -> Dict[str, Any]:
        return DBEntity.type_to_dict(self)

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


class BotDetection(Analysis):
    state: BotDetectionState

    THRESHOLD = 20

    def __init__(self, res: Generator[None, AnalysisState, None]) -> None:
        super().__init__(res, BotDetectionState())

    def gen_res(self) -> Result:
        return self.state.gen_res()

    def process(self, tx: Tx) -> None:
        # Assuming data is in order
        user = tx.user
        time = tx.unix_time
        # High volume + any high frequency
        self.state.user_data[user].volume += 1
        last_time = self.state.user_data[user].last_seen
        if last_time:
            diff = time - last_time
            if diff < BotDetection.THRESHOLD:
                self.state.user_data[user].fast_transaction = True
        else:
            self.state.user_data[user].first_seen = time
        self.state.user_data[user].last_seen = time
