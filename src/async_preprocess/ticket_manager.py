# the ticket spans one day of duration
import random
from typing import Tuple
from src.database.mongo_client import mongo_client
from datetime import datetime
import time

# ticket span of 1 hour
TICKET_SPAN = 60 * 60 * 1_000

# time when sui blockchain started, around May 2023
MAX_TIME = int(datetime(2023, 5, 1).timestamp() * 1000)

# Convert to milliseconds
ticket_db = mongo_client["chunker_tickets"]["tickets"]

# deadlocks can happen if a worker dies in the middle of receiving a new ticket
MAX_DEADLOCK_ITERS = 20


# this class ensures to grant a ticket of time for a worker
class TicketManager:
    def get_time_cached(self) -> int:
        start = ticket_db.find_one({"ticket_type": "start"})
        if not start:
            start = {"time": TicketManager.now_chunk()}

        end = ticket_db.find_one({"ticket_type": "end"})
        if not end:
            end = {"time": TicketManager.now_chunk()}

        return int(start["time"] - end["time"])

    @staticmethod
    def now_chunk() -> int:
        now = int(datetime.now().timestamp() * 1000)  # Current time in milliseconds
        return now - now % TICKET_SPAN

    @staticmethod
    def wait() -> None:
        # random times to ensure all the workers slightly out of sync
        time.sleep(random.uniform(0.1, 0.7))

    def __init__(self) -> None:
        now = self.now_chunk()

        # add start and end according to needs
        ticket_db.find_one_and_update(
            {"ticket_type": "start"},
            {
                "$setOnInsert": {
                    "ticket_type": "start",
                    "time": now,
                    "dirty": 0,
                },
            },
            upsert=True,  # Insert a new document if no match is found
        )

        ticket_db.find_one_and_update(
            {"ticket_type": "end"},
            {
                "$setOnInsert": {
                    "ticket_type": "end",
                    "time": now,
                    "dirty": 0,
                },
            },
            upsert=True,  # Insert a new document if no match is found
        )

    def get_ticket(self) -> Tuple[int, int]:
        now = self.now_chunk()

        try:
            start_ticket = None

            # busy wait until you own this start timestamp
            for _ in range(MAX_DEADLOCK_ITERS):
                start_ticket = ticket_db.find_one_and_update(
                    {
                        "ticket_type": "start",
                        "dirty": 0,
                    },  # Match documents where dirty is 0
                    {"$set": {"dirty": 1}},
                    return_document=True,  # Return the updated/inserted document
                )

                if start_ticket:
                    break

                # do not flood db with requests
                self.wait()

            # if we tried to get this document more than max iters and still not available, possible deadlock
            # and thus we force take it from other workers
            if not start_ticket:
                start_ticket = ticket_db.find_one_and_update(
                    {"ticket_type": "start"},  # Match documents where dirty is 0
                    {"$set": {"dirty": 1}},
                    return_document=True,  # Return the updated/inserted document
                )

            earliest = int(start_ticket["time"])

            # that is if the dirty was 0 so we are the only ones owning this chunk
            # if another chunk has gone by in real world time, update it
            if now - earliest >= TICKET_SPAN:
                new_earliest = earliest + TICKET_SPAN
                ticket_db.update_one(
                    {"ticket_type": "start"}, {"$set": {"time": new_earliest}}
                )

                return earliest, new_earliest
        finally:
            # release the lock on this entry
            ticket_db.find_one_and_update(
                {"ticket_type": "start", "dirty": 1}, {"$set": {"dirty": 0}}
            )

        try:
            end_ticket = None

            # busy wait until you own this end timestamp
            for _ in range(MAX_DEADLOCK_ITERS):
                end_ticket = ticket_db.find_one_and_update(
                    {
                        "ticket_type": "end",
                        "dirty": 0,
                    },  # Match documents where dirty is 0
                    {"$set": {"dirty": 1}},
                    return_document=True,  # Return the updated/inserted document
                )

                if end_ticket:
                    break

                # do not flood db with requests
                self.wait()

            # if we tried to get this document more than max iters and still not available, possible deadlock
            # and thus we force take it from other workers
            if not end_ticket:
                end_ticket = ticket_db.find_one_and_update(
                    {"ticket_type": "end"},  # Match documents where dirty is 0
                    {"$set": {"dirty": 1}},
                    return_document=True,  # Return the updated/inserted document
                )

            latest = int(end_ticket["time"])

            # that is if the dirty was 0 so we are the only ones owning this chunk
            # if end ticket is not beyond the time
            if latest - TICKET_SPAN > MAX_TIME:
                new_latest = latest - TICKET_SPAN
                ticket_db.update_one(
                    {"ticket_type": "end"}, {"$set": {"time": new_latest}}
                )

                return new_latest, latest

            # in this case we have populated the database as much as possible
            raise ValueError(
                f"We have processed as much data as possible according to max time: {MAX_TIME} and ticket span of {int(TICKET_SPAN / 1000)}s"
            )
        finally:
            # release the lock on this entry
            ticket_db.find_one_and_update(
                {"ticket_type": "end", "dirty": 1}, {"$set": {"dirty": 0}}
            )
