from abc import abstractmethod
from typing import Any, Generator, Generic, Iterable, TypeVar

from src.pipeline.consumer import Consumer


T = TypeVar("T")  # input data type
S = TypeVar("S")  # output data type


class Stage(Generic[T, S]):
    @abstractmethod
    def process(
        self, in_stream: Generator[T, None, None], out_consumer: Consumer[S]
    ) -> Generator[T, None, None]:
        pass


# class ComposeStage(Stage[AnalysisState, AnalysisState]):
#     def process(
#         self, in_stream: Generator[AnalysisState, None, None], out_consumer: Consumer[AnalysisState]
#     ) -> Generator[AnalysisState, None, None]:
#         pass


class Source(Stage[T, Any], Generic[T]):
    @abstractmethod
    def get_input_stream(self) -> Generator[T, None, None]:
        pass

    def process(
        self, in_stream: Generator[T, None, None], out_consumer: Consumer[Any]
    ) -> Generator[T, None, None]:
        return self.get_input_stream()


class NewSource(Source[T], Generic[T]):
    def __init__(self, in_stream: Generator[T, None, None]):
        self.in_stream = in_stream

    @staticmethod
    def from_iterable(lst: Iterable[T]) -> "NewSource[T]":
        def gen_from_iterable() -> Generator[T, None, None]:
            for item in lst:
                yield item

        return NewSource(gen_from_iterable())

    def get_input_stream(self) -> Generator[T, None, None]:
        return self.in_stream
