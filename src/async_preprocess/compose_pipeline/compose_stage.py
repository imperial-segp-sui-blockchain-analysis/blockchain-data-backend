from abc import abstractmethod
from typing import Any, Callable, Generator, Generic, Optional, Set, Type, TypeVar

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
    def __init__(self, state: Optional[T] = None) -> None:
        if state:
            self.set_state(state)
        else:
            raise ValueError("Did not provide state to compose analysis stage")

    @staticmethod
    @abstractmethod
    def compose(this: T, other: T) -> T:
        pass

    @classmethod
    def to_compose(cls, state: T) -> "ComposeAnalysis[T]":
        """Finds and returns an instance of the composer class for the given state."""

        composer_name = state.composer  # Get the class name as a string

        # Recursively find all subclasses of ComposeAnalysis
        def get_all_subclasses(
            cls: Type[ComposeAnalysis[Any]],
        ) -> Set[Type[ComposeAnalysis[Any]]]:
            if hasattr(cls, "__abstractmethods__"):
                # If the class is abstract, do not attempt to get subclasses
                raise ValueError(
                    f"Cannot pass abstract class {cls.__name__} to get_all_subclasses"
                )

            return set(cls.__subclasses__()).union(
                *(get_all_subclasses(sub) for sub in cls.__subclasses__())
            )

        # Get all ComposeAnalysis subclasses
        subclasses = {cls.__name__: cls for cls in get_all_subclasses(cls)}

        # Ensure the composer class exists
        if composer_name not in subclasses:
            raise ValueError(
                f"Composer class '{composer_name}' not found in ComposeAnalysis subclasses."
            )

        # get class and instantiate it
        return subclasses[composer_name]()

    def process(
        self, in_stream: Generator[T, None, None], out_consumer: Consumer[T]
    ) -> Generator[T, None, None]:
        print(
            f"[DEBUG]: Composing states of type with composer: '{self.__class__.__name__}'"
        )

        # TODO: force a new empty state with the empty() function, type issues
        # correct as we are evaluating only at the end, with right-associative
        empty = self.state
        state: DList[T] = DList.from_state(self.state, lambda x, y: self.compose(x, y))

        for data in in_stream:
            # just consume the state that is relevant to me
            if data.composer == self.__class__.__name__:
                state = state.append(
                    DList.from_state(data, lambda x, y: self.compose(x, y))
                )

            yield data

        out_consumer.send(state.to_state(empty))
