from collections import defaultdict
from dataclasses import dataclass
from typing import Callable, Generator, Iterable, List, Optional, Tuple
from src.analysis.result import MultipleResult, Result, ScatterPlot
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


class BotDetection(Analysis):
    THRESHOLD = 20

    def __init__(self, res: Generator[None, Result, None]) -> None:
        super().__init__(res)
        self.user_data: defaultdict[Sender, UserData] = defaultdict(UserData)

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

    def process(self, tx: Tx) -> None:
        # Assuming data is in order
        user = tx.user
        time = tx.unix_time
        # High volume + any high frequency
        self.user_data[user].volume += 1
        last_time = self.user_data[user].last_seen
        if last_time:
            diff = time - last_time
            if diff < BotDetection.THRESHOLD:
                self.user_data[user].fast_transaction = True
        else:
            self.user_data[user].first_seen = time
        self.user_data[user].last_seen = time
