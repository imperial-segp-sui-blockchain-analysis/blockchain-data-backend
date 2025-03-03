from abc import abstractmethod
from typing import Callable, Generator, Generic, Optional, TypeVar

from src.endpoint.progress_loader import ProgressLoader
from src.utils.class_utils import get_all_subclasses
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


# TODO: lift both compose analysis and analysis to extend form same stage class to abstract common behaviour and initialisation
class ComposeAnalysis(Stage[T, T]):
    def __init__(
        self,
        state: Optional[T] = None,
        progress_loader: Optional[ProgressLoader] = None,
    ) -> None:
        self.progress_loader = progress_loader
        if state:
            self.set_state(state)
        else:
            raise ValueError("Did not provide state to compose analysis stage")

    @staticmethod
    @abstractmethod
    def compose(this: T, other: T) -> T:
        pass

    def process(
        self, in_stream: Generator[T, None, None], out_consumer: Consumer[T]
    ) -> Generator[T, None, None]:
        # TODO: force a new empty state with the empty() function, type issues
        # correct as we are evaluating only at the end, with right-associative
        states = []
        data_count = 0

        for data in in_stream:
            # just consume the state that is relevant to me
            if data.composer == self.__class__.__name__:
                states.append(data)

            data_count += 1
            yield data

        if self.progress_loader:
            self.progress_loader.update_total(data_count)

        out = self.state
        for idx in range(len(states) - 1, -1, -1):
            out = self.compose(states[idx], out)

            if self.progress_loader:
                self.progress_loader.notify()
        out_consumer.send(out)

    @classmethod
    def to_compose(
        cls, state: T, progress_loader: Optional[ProgressLoader] = None
    ) -> "ComposeAnalysis[T]":
        """Finds and returns an instance of the composer class for the given state."""

        composer_name = state.composer  # Get the class name as a string

        # Get all ComposeAnalysis subclasses
        subclasses = get_all_subclasses(cls)

        # Ensure the composer class exists
        if composer_name not in subclasses:
            raise ValueError(
                f"Composer class '{composer_name}' not found in ComposeAnalysis subclasses."
            )

        # get class and instantiate it
        ret = subclasses[composer_name](progress_loader=progress_loader)
        return ret
