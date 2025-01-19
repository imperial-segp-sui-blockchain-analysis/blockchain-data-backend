from abc import ABC, abstractmethod

from typing import List
from src.transaction_history import TxHistory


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
    """A generic analysis object

    Args:
        ABC: Abstract base class
    """

    def __call__(self, history: TxHistory) -> Result:
        """When called completes an analysis on a known history of transactions

        Args:
            history (TxHistory): the history to complete the analysis on

        Returns:
            Result: the result of the analysis
        """
        return self.analyse(history)

    @abstractmethod
    def analyse(self, history: TxHistory) -> Result:
        """Abstract analyse function that varies based on the type of analysis

        Args:
            history (TxHistory): history to analsyse

        Returns:
            Result: The result of the analysis
        """
        pass
