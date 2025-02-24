from abc import abstractmethod
from src.result import EmptyResult, ErrorResult, Result
from src.result_producer import ResultProducer
from src.database.db_entity import DBEntity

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


def validate_class(class_name: str, base_type: type) -> bool:
    """
    Validate if the given class name corresponds to a subclass of the specified base type.

    Args:
        class_name (str): The name of the class to check.
        base_type (type): The base type to check against.

    Returns:
        bool: True if the class is a subclass of base_type, False otherwise.
    """
    cls = globals().get(class_name)  # Retrieve class by name
    return isinstance(cls, type) and issubclass(cls, base_type)


class AnalysisState(DBEntity, ResultProducer):
    def __init__(self, producer: str, composer: str) -> None:
        self.producer = producer
        self.composer = composer

    @staticmethod
    @abstractmethod
    def empty() -> "AnalysisState":
        pass


class EmptyState(AnalysisState):
    def __init__(self) -> None:
        super().__init__("", "")

    def gen_res(self) -> Result:
        return EmptyResult()

    @staticmethod
    def empty() -> AnalysisState:
        return EmptyState()


class ErrorState(AnalysisState):
    def __init__(self) -> None:
        super().__init__("", "")

    def gen_res(self) -> Result:
        return ErrorResult()

    @staticmethod
    def empty() -> AnalysisState:
        return ErrorState()
