from src.progress.loader import Loader
from src.endpoint.report_meta_data import ReportMetaData


class ProgressLoader(Loader):
    def __init__(self, report_id: str) -> None:
        self.report_id = report_id
        self.chunks = 0
        self.total_chunks = 0

    def update_total(self, total: int) -> None:
        if self.total_chunks == 0:
            self.total_chunks = total

    def notify(self) -> None:
        if self.total_chunks == 0:
            raise ValueError("Total chunks not set")

        self.chunks += 1

        percentage = self.chunks / self.total_chunks * 100
        print("Progress: ", percentage)

        # Fetch the report from the db, so that we can update the progress
        report = ReportMetaData.fetch_from_db(self.report_id)

        if report.status == "NOT_FOUND":
            raise ValueError("Report could not be found")

        report.progress = percentage
        report.update_db()
