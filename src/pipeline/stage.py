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

    def set_state(self, state: S) -> None:
        self.state = state


class IdentityStage(Stage[T, Any]):
    def process(
        self, in_stream: Generator[T, None, None], out_consumer: Consumer[Any]
    ) -> Generator[T, None, None]:
        for data in in_stream:
            out_consumer.send(data)

            yield data


class Source(Stage[T, None], Generic[T]):
    @abstractmethod
    def get_input_stream(self) -> Generator[T, None, None]:
        pass

    def process(
        self, in_stream: Generator[T, None, None], out_consumer: Consumer[None]
    ) -> Generator[T, None, None]:

        return self.get_input_stream()


class NewSource(Source[T], Generic[T]):
    def __init__(self, in_stream: Generator[T, None, None]) -> None:
        self.in_stream = in_stream

    @staticmethod
    def from_iterable(lst: Iterable[T]) -> "NewSource[T]":
        def gen_from_iterable() -> Generator[T, None, None]:
            for item in lst:
                yield item

        return NewSource(gen_from_iterable())

    def get_input_stream(self) -> Generator[T, None, None]:
        return self.in_stream
