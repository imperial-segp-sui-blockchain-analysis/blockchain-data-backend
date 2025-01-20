from abc import ABC, abstractmethod

from typing import Generator, List
from src.transaction_history import Tx


class Result(ABC):
    """Stores the information on a result object

    Args:
        ABC: An abstract base class
    """

    def __init__(self, title: str, description: str) -> None:
        """Creates a result object with a title and description

        Args:
            title (str): The name of the analysis carried out
            description (str): A description of the analysis carried out
        """
        super().__init__()
        self.title: str = title
        self.description: str = description


class BarChart(Result):
    """An analyses that resulted that can be interpreted as a bar chart

    Args:
        Result: Child of the result class
    """

    def __init__(
        self,
        title: str,
        x_label: str,
        y_label: str,
        x_data: List[str],
        y_data: List[float],
        description: str,
    ) -> None:
        """Contains all data needed to visualise a bar chart object

        Args:
            title (str): title of the analysis carried out
            x_label (str): label for the x axis
            y_label (str): label for the y axis
            x_data (List[str]): data points for the x axis
            y_data (List[float]): data points for the y axis
            description (str): description of the analysis carried out
        """
        super().__init__(title, description)
        self.x_label: str = x_label
        self.y_label: str = y_label
        self.x_data: List[str] = x_data
        self.y_data: List[float] = y_data


class Analysis(ABC):


    def __init__(self, res: Generator[None, Result, None]) -> None:
        self.res = res

    # FP
    def analyse(self, mine: Generator[Tx, None, None]) -> Generator[Tx, None, None]:
        for data in mine:
            self.process(data)
            yield data
        self.res.send(self.gen_res())

    @abstractmethod
    def gen_res(self) -> Result:
        pass

    @abstractmethod
    def process(self, tx: Tx) -> None:
        pass
