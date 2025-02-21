# from abc import abstractmethod
# from functools import partial, reduce
# from typing import Callable, Generic, List, TypeVar

# from src.analysis.analysis_state import AnalysisState, EmptyState
# from src.pipeline.stage import Stage

# T = TypeVar("T", AnalysisState, EmptyState)


# class DList(Generic[T]):
#     def __init__(self, compose_part: partial[T]) -> None:
#         """Initialize a difference list with a function (default is identity)."""
#         self.compose_part = compose_part

#     def to_state(self) -> T:
#         """Convert the difference list to an `AnalysisState` by applying the function to `EmptyState`."""
#         return self.compose_part(
#             EmptyState()
#         )  # Applying function chain to the neutral element

#     def append(self, other: "DList[T]") -> "DList[T]":
#         """Efficiently append two difference lists (monoidal composition)."""
#         return DList(partial(self.compose_part, other.compose_part))

#     @staticmethod
#     def from_state(
#         state: T,
#         compose: Callable[[T, T], T],
#     ) -> "DList[T]":
#         """Create a difference list with a single element."""
#         return DList(partial(compose, state))


# class ComposeAnalysis(Stage[T, T]):
#     @staticmethod
#     @abstractmethod
#     def compose(this: T, other: T) -> T:
#         pass

#     # ensures right associativity with the DList
#     def compose_states(self, states: List[T]) -> T:
#         empty: T = EmptyState()
#         val: AnalysisState | EmptyState = reduce(
#             # TODO: Change this to subclass
#             lambda fxs, state: fxs.append(
#                 DList.from_state(state, ComposeAnalysis.compose)
#             ),
#             states,
#             DList.from_state(empty, ComposeAnalysis.compose),
#         ).to_state()

#         return val
