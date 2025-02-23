from abc import abstractmethod
from typing import Generator, Generic, List, TypeVar

S = TypeVar("S")  # output data type


class Consumer(Generic[S]):

    def __init__(self) -> None:
        self.__capacity = 0
        self.gen: Generator[None, S, None] = self.__generator()

    def set_capacity(self, capacity: int) -> None:
        self.__capacity = capacity
        self.gen = self.__generator()
        next(self.gen)

    def __generator(self) -> Generator[None, S, None]:
        for _ in range(self.__capacity):
            res = yield
            self.consume(res)

        self.save()
        yield

    def send(self, elem: S) -> None:
        if self.gen:
            self.gen.send(elem)

    def close(self) -> None:
        if self.gen:
            self.gen.close()

    @abstractmethod
    def save(self) -> None:
        pass

    @abstractmethod
    def consume(self, out: S) -> None:
        pass


class NullConsumer(Consumer[S]):
    def save(self) -> None:
        pass

    def consume(self, out: S) -> None:
        pass


class Accumulator(Consumer[S]):
    def __init__(self) -> None:
        self.outputs: List[S] = []

    def save(self) -> None:
        pass

    def consume(self, out: S) -> None:
        self.outputs.append(out)

    def generator(self) -> Generator[S, None, None]:
        for out in self.outputs:
            yield out
