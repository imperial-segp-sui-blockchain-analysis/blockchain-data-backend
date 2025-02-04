from typing import List
from pylatex import Document, Section, Subsection, Figure, NewPage
from pylatex.utils import NoEscape
import matplotlib

# Configure matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import uuid
import os
from src.analysis import (
    BarChart,
    MultipleResult,
    Result,
    ScatterPlot,
    NodeGraph,
    LineChart,
)
from src.result_consumer import ResultConsumer


class Report(ResultConsumer):
    """Generates a report based on a series of requirements"""

    def __init__(self) -> None:
        """Creates an empty latex report"""

        # save all files into a temporary location
        tmp_dir = "tmp"
        if not os.path.exists(tmp_dir):
            os.makedirs(tmp_dir)

        # set the preamble for the report
        doc = Document(f"{tmp_dir}/report")
        # package used to make sure figures stay where we place them
        doc.preamble.append(NoEscape(r"\usepackage{float}"))
        doc.preamble.append(NoEscape(r"\usepackage{hyperref}"))

        doc.preamble.append(NoEscape(r"\title{Analysis report}"))
        doc.preamble.append(NoEscape(r"\author{SEGP18}"))
        doc.preamble.append(NoEscape(r"\date{\today}"))

        doc.append(NoEscape(r"\maketitle"))

        self.doc: Document = doc
        self.tmp_dir = tmp_dir
        self.figure_paths: List[str] = []

    def save(self) -> None:
        """saves the report"""
        self.doc.generate_pdf(clean_tex=True)

        for image_path in self.figure_paths:
            if os.path.exists(image_path):
                os.remove(image_path)

    def consume(self, res: Result, section: bool = True) -> None:
        """Add a new analyses section to the report, based on the type of result

        Args:
            res (Result): The result to add
        """
        # Each new result has its own page with a title, description then visual
        title = Subsection(res.title)
        if section:
            self.doc.append(NewPage())
            title = Section(res.title)

        with self.doc.create(title):
            self.doc.append(res.description)

        if isinstance(res, BarChart):
            self.__add_bar_chart(res)
        elif isinstance(res, MultipleResult):
            self.__add_multiple_results(res)
        elif isinstance(res, ScatterPlot):
            self.__add_scatter_plot(res)
        elif isinstance(res, NodeGraph):
            self.__add_node_graph(res)
        elif isinstance(res, LineChart):
            self.__add_line_chart(res)
        else:
            raise NotImplementedError

    def __add_node_graph(self, data: NodeGraph) -> None:

        # # Save to HTML file
        rand: str = uuid.uuid4().hex
        path: str = os.path.join(self.tmp_dir, f"{rand}.html")

        data.graph.toggle_physics(False)
        print("[DEBUG] Outputting to html file")
        data.graph.write_html(path)

        # self.doc.append(Hyperref(path, "Open Interactive Graph"))
        self.doc.append(
            NoEscape(
                "\\href{{{}}}{{{}}}".format(f"{rand}.html", "Open Interactive Graph")
            )
        )

    def __add_multiple_results(self, data: MultipleResult) -> None:
        """Adds sections for multiple results

        Args:
            data (MultipleResult): _description_
        """
        for res in data.results:
            self.consume(res, False)

    def __add_scatter_plot(self, data: ScatterPlot) -> None:
        """Adds a section for analysis with a scatter plot to the report

        Args:
            data (DataFrame): _description_
            x_label (str): _description_
            y_label (str): _description_
            title (str): _description_
        """
        # Create the scatter plot
        plt.figure(figsize=(6, 4))

        x_data, y_data = zip(*data.data_points)

        # Limit to 30 datapoints
        plt.scatter(x_data, y_data, color="skyblue", marker=data.marker, s=50)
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

        self.__add_figure(filename, path)

    def __add_figure(self, filename: str, path: str, position: str = "H") -> None:
        # Add the latex image
        with self.doc.create(Figure(position=position)) as plot:
            plot.add_image(filename, width=NoEscape(r"0.8\textwidth"))

        self.figure_paths.append(path)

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

        self.__add_figure(filename, path)

    def __add_line_chart(self, data: LineChart) -> None:
        # Create the barchart
        plt.figure(figsize=(6, 4))
        # Limit to 30 datapoints
        x_data, y_data = data.x_data, data.y_data
        plt.plot(x_data, y_data, color="skyblue")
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

        self.__add_figure(filename, path)
