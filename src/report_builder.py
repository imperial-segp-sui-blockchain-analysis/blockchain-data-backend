from src.transaction_history import TxHistory
from src.objects_per_transaction import ObjectsPerTransaction
from src.object_popularity import ObjectPopularity
from pandas import DataFrame, Series
from typing import Any
from pylatex import Document, Section, Figure, NewPage
from pylatex.utils import NoEscape
import matplotlib.pyplot as plt
import uuid
import os


class ReportGen:
    """Generates a report based on a series of requirements"""

    def __init__(self, history: TxHistory) -> None:
        """Creates an empty latex report and sets a global history to use for analysis

        Args:
            history (TxHistory): Added a history for analysers to use
        """
        self.history: TxHistory = history

        # save all files into a temporary location
        tmp_dir = "tmp"
        if not os.path.exists(tmp_dir):
            os.makedirs(tmp_dir)

        # set the preamble for the report
        doc = Document(f"{tmp_dir}/report")
        doc.preamble.append(NoEscape(r"\title{Analysis report}"))
        doc.preamble.append(NoEscape(r"\author{SEGP18}"))
        doc.preamble.append(NoEscape(r"\date{\today}"))

        doc.append(NoEscape(r"\maketitle"))

        self.doc: Document = doc
        self.tmp_dir = tmp_dir

    def save(self) -> None:
        """saves the report"""
        self.doc.generate_pdf(clean_tex=True)

    def analyse_objs_per_transaction(self) -> None:
        """Adds analysis for number of objects per transaction"""
        analyser: ObjectsPerTransaction = ObjectsPerTransaction()
        result: DataFrame = analyser(self.history)
        self.__add_new_analysis(analyser.title, analyser.description)
        self.__add_bar_chart(
            result, "transaction_id", "object_count", "Objects per Transaction"
        )

    def analyse_object_popularity(self) -> None:
        """Adds the popularity of each object to the report"""
        analyser: ObjectPopularity = ObjectPopularity()
        result: DataFrame = analyser(self.history)
        # shorten the object ids to a manageable length
        result["short_object_id"] = (
            result["object_id"].str[:4] + "..." + result["object_id"].str[-4:]
        )

        self.__add_new_analysis(analyser.title, analyser.description)
        self.__add_bar_chart(
            result, "short_object_id", "frequency", "Object popularity"
        )

    def __add_new_analysis(self, title: str, description: str) -> None:
        self.doc.append(NewPage())

        with self.doc.create(Section(title)):
            self.doc.append(description)

    def __add_bar_chart(
        self, data: DataFrame, x_label: str, y_label: str, title: str
    ) -> None:
        """Adds a section for analysis with a bar chart to the report

        Args:
            data (DataFrame): _description_
            x_label (str): _description_
            y_label (str): _description_
            title (str): _description_
        """
        x_data: Series[Any] = data[x_label]
        y_data = data[y_label]
        plt.figure(figsize=(6, 4))
        plt.bar(x_data, y_data, color="skyblue")
        plt.title(title)
        plt.xlabel(x_label)
        plt.xticks(rotation=45, ha="right", fontsize=10)
        plt.ylabel(y_label)
        plt.tight_layout()

        # Generate a unique filename for the image
        filename: str = f"temp_{uuid.uuid4().hex}.png"
        path: str = os.path.join(self.tmp_dir, filename)

        plt.savefig(path)
        plt.close()

        # Add the latex image
        with self.doc.create(Figure(position="htbp")) as plot:
            plot.add_image(filename, width=NoEscape(r"0.8\textwidth"))
