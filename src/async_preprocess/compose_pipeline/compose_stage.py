from abc import abstractmethod
from typing import Callable, Generator, Generic, TypeVar

from src.pipeline.consumer import Consumer
from src.analysis.analysis_state import AnalysisState
from src.pipeline.stage import Stage

T = TypeVar("T", bound="AnalysisState")


class DList(Generic[T]):
    def __init__(self, compose_part: Callable[[T], T]) -> None:
        """Initialize a difference list with a function (default is identity)."""
        self.compose_part: Callable[[T], T] = compose_part

    def to_state(self, empty: T) -> T:
        """Convert the difference list to an `AnalysisState` by applying the function to `EmptyState`."""
        return self.compose_part(
            empty
        )  # Applying function chain to the neutral element

    def append(self, other: "DList[T]") -> "DList[T]":
        """Efficiently append two difference lists (monoidal composition)."""
        return DList(lambda x: (self.compose_part(other.compose_part(x))))

    @staticmethod
    def from_state(
        state: T,
        compose: Callable[[T, T], T],
    ) -> "DList[T]":
        """Create a difference list with a single element."""
        return DList(lambda x: (compose(state, x)))


class ComposeAnalysis(Stage[T, T]):
    @staticmethod
    @abstractmethod
    def compose(this: T, other: T) -> T:
        pass

    def process(
        self, in_stream: Generator[T, None, None], out_consumer: Consumer[T]
    ) -> Generator[T, None, None]:

        # correct as we are evaluating only at the end, with right-assoc- however
        # TODO: force a new empty state with the empty() function, type issues
        empty = self.state
        state: DList[T] = DList.from_state(self.state, lambda x, y: self.compose(x, y))
        for data in in_stream:
            if data.composer == self.__class__.__name__:
                state = state.append(
                    DList.from_state(data, lambda x, y: self.compose(x, y))
                )

            yield data

        out_consumer.send(state.to_state(empty))
