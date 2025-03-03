from src.database.mongo_client import mongo_client


class ProgressLoader:
    def __init__(self, report_id: str) -> None:
        self.report_id = report_id
        self.chunks = 0
        self.total_chunks = 0

        self.db = mongo_client["results"]
        self.metadata = self.db["metadata"]

    def update_total(self, total: int) -> None:
        if self.total_chunks == 0:
            self.total_chunks = total

    def notify(self) -> None:
        if self.total_chunks == 0:
            raise ValueError("Total chunks not set")

        self.chunks += 1

        percentage = self.chunks / self.total_chunks * 100
        print("Progress: ", percentage)

        # Update db with new percentage
        self.metadata.update_one(
            {"serialized_obj.report_id": self.report_id},
            {"$set": {"progress": percentage}},
        )
