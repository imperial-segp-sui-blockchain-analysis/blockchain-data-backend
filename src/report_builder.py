from typing import List
from pylatex import Document, Section, Figure, NewPage
from pylatex.utils import NoEscape
import matplotlib.pyplot as plt
import uuid
import os
from src.analysis import BarChart, Result


class Report:
    """Generates a report based on a series of requirements"""

    def __init__(self) -> None:
        """Creates an empty latex report"""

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

    def generate(self, results: List[Result]) -> None:
        """Generate a report based on a list of analysis results

        Args:
            results (List[Result]): The list of results to add to the report
        """
        for res in results:
            self.__add_result(res)

    def __add_result(self, res: Result) -> None:
        """Add a new analyses section to the report, based on the type of result

        Args:
            res (Result): The result to add
        """
        # Each new result has its own page with a title, description then visual
        self.doc.append(NewPage())

        with self.doc.create(Section(res.title)):
            self.doc.append(res.description)

        if isinstance(res, BarChart):
            self.__add_bar_chart(res)
        else:
            raise NotImplementedError

    def __add_bar_chart(self, data: BarChart) -> None:
        """Adds a section for analysis with a bar chart to the report

        Args:
            data (DataFrame): _description_
            x_label (str): _description_
            y_label (str): _description_
            title (str): _description_
        """
        # Create the barchart
        plt.figure(figsize=(6, 4))
        # Limit to 30 datapoints
        plt.bar(data.x_data[:30], data.y_data[:30], color="skyblue")
        plt.title(data.title)
        plt.xlabel(data.x_label)
        plt.xticks(rotation=45, ha="right", fontsize=7)
        plt.ylabel(data.y_label)
        plt.tight_layout()

        # Generate a unique filename for the image for latex compilation
        filename: str = f"temp_{uuid.uuid4().hex}.png"
        path: str = os.path.join(self.tmp_dir, filename)

        plt.savefig(path)
        plt.close()

        # Add the latex image
        with self.doc.create(Figure(position="htbp")) as plot:
            plot.add_image(filename, width=NoEscape(r"0.8\textwidth"))
