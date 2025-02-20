from abc import abstractmethod
from src.analysis.result import EmptyResult, Result
from src.analysis_state_producer import AnalysisStateProducer
from src.analysis.db_entity import DBEntity

from typing import Any, Callable, DefaultDict, List, TypeVar
from collections import defaultdict


K = TypeVar("K")
T = TypeVar("T")


def merge_dicts(
    d1: DefaultDict[K, T],
    d2: DefaultDict[K, T],
    conflict_resolver: Callable[[K, T, T], T],
    default_factory: Callable[[], T],
) -> DefaultDict[K, T]:
    merged: DefaultDict[K, T] = defaultdict(default_factory)
    # Get all unique keys from both dictionaries
    all_keys = set(d1) | set(d2)
    for key in all_keys:
        if key in d1 and key in d2:
            # Resolve conflict using the provided function
            merged[key] = conflict_resolver(key, d1[key], d2[key])
        elif key in d1:
            merged[key] = d1[key]
        else:
            merged[key] = d2[key]
    return merged


def choose_max(key: str, val1: float, val2: float) -> float:
    return max(val1, val2)


def append_list(key: str, val1: List[T], val2: List[T]) -> List[T]:
    return val1 + val2


def add_merge(key: Any, val1: float, val2: float) -> float:
    return val1 + val2


class AnalysisState(DBEntity, AnalysisStateProducer):
    @abstractmethod
    # If two states overlap in time, then this code will be incorrect
    def compose(self, other: "AnalysisState") -> "AnalysisState":
        pass


class EmptyState(AnalysisState):
    def compose(self, other: AnalysisState) -> AnalysisState:
        return self

    def gen_res(self) -> Result:
        return EmptyResult()
