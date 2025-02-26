from datetime import datetime
import time
from enum import Enum
import threading
from typing import Any, Dict, List, Tuple
from flask import Flask, Response, request, jsonify
import schedule

from src.chrono_reports.scheduler import Scheduler
from src.endpoint.schema import AnalysisType


class Periodicity(Enum):
    WEEKLY = "WEEKLY"
    DAILY = "DAILY"


# This function validates and converts request parameters correctly
def validate_request(
    schedule_id: str | None,
    start_time: str | None,
    end_time: str | None,
    req_analysis: List[str] | None,
    periodicity: str | None,
) -> Dict[str, Any] | Tuple[Response, int]:
    """Validates request parameters and returns validated values or an error response."""

    # Validate schedule_id
    if not isinstance(schedule_id, str):
        return jsonify({"error": "schedule_id must be a string"}), 400

    # Validate and convert start_time to datetime objects
    if not isinstance(start_time, str):
        return jsonify({"error": "start_time must be a string in ISO 8601 format"}), 400
    try:
        start_iso = datetime.fromisoformat(start_time.replace("Z", "+00:00"))
    except ValueError:
        return (
            jsonify(
                {
                    "error": "start_time must be in ISO 8601 format (e.g., YYYY-MM-DDTHH:MM:SSZ)"
                }
            ),
            400,
        )

    # Validate and convert end_time to datetime objects
    if not isinstance(end_time, str):
        return jsonify({"error": "end_time must be a string in ISO 8601 format"}), 400
    try:
        end_iso = datetime.fromisoformat(end_time.replace("Z", "+00:00"))
    except ValueError:
        return (
            jsonify(
                {
                    "error": "end_time must be in ISO 8601 format (e.g., YYYY-MM-DDTHH:MM:SSZ)"
                }
            ),
            400,
        )

    # Validate req_analysis as a list and convert its elements to the AnalysisType Enum
    if not isinstance(req_analysis, list):
        return jsonify({"error": "req_analysis must be a list of analysis names"}), 400

    try:
        validated_analysis = [AnalysisType[item.upper()] for item in req_analysis]
    except KeyError:
        return (
            jsonify(
                {
                    "error": "Each element in req_analysis must be a valid AnalysisType enum value"
                }
            ),
            400,
        )

    # Validate and convert periodicity to Enum
    try:
        if not periodicity:
            raise KeyError
        valid_periodicity = Periodicity[periodicity.upper()]
    except KeyError:
        return (
            jsonify({"error": "periodicity must be a valid Periodicity enum value"}),
            400,
        )

    # Return the validated and converted parameters
    return {
        "schedule_id": schedule_id,
        "start_time": start_iso,  # Now a datetime object
        "end_time": end_iso,  # Now a datetime object
        "req_analysis": validated_analysis,  # Now a list of Enums
        "periodicity": valid_periodicity,  # Now an Enum
    }


app = Flask(__name__)


@app.route("/schedule", methods=["GET"])
def handle_schedule() -> Response | Tuple[Response, int]:
    try:
        # Extract query parameters
        schedule_id = request.args.get("schedule_id")

        start_time = request.args.get("start_time")
        end_time = request.args.get("end_time")

        req_analysis = request.args.getlist("req_analysis")
        periodicity = request.args.get("periodicity")

        # Validate request parameters
        validated_data = validate_request(
            schedule_id, start_time, end_time, req_analysis, periodicity
        )

        # If validation returns an error, return it
        if isinstance(
            validated_data, tuple
        ):  # Means it's a (json_response, status_code)
            return validated_data

        # Pass validated parameters to Scheduler
        schedule_instance = Scheduler(
            validated_data["schedule_id"],
            validated_data["start_time"],
            validated_data["end_time"],
            validated_data["req_analysis"],
            validated_data["periodicity"],
        )

        # Run scheduler in a separate thread
        threading.Thread(
            target=Scheduler.run_schedule, daemon=True, args=(schedule_instance,)
        ).start()

        return (
            jsonify(
                {"message": "Schedule created successfully", "data": validated_data}
            ),
            200,
        )

    except Exception as e:
        return jsonify({"error": str(e)}), 500


if __name__ == "__main__":
    app.run(debug=True)

    # Runs jobs if needed
    while True:
        schedule.run_pending()
        time.sleep(1)
