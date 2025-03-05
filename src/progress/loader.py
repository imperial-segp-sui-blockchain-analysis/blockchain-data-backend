from abc import ABC, abstractmethod


class Loader(ABC):
    @abstractmethod
    def notify(self) -> None:
        pass

    @abstractmethod
    def update_total(self, total: int) -> None:
        pass
