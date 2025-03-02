from datetime import datetime
import time
import threading
from typing import Any, Dict, Tuple
from flask import Flask, Response, request, jsonify
import schedule

from src.endpoint.analysis_type import AnalysisType
from src.chrono_reports.scheduler import Periodicity, Scheduler


# This function validates and converts request parameters correctly
def validate_request(data: Dict[str, Any]) -> Dict[str, Any] | Tuple[Response, int]:
    """Validates request parameters and returns validated values or an error response."""

    schedule_id = data.get("schedule_id")
    start_time = data.get("start_time")
    end_time = data.get("end_time")
    analysis = data.get("analysis")
    periodicity = data.get("periodicity")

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
    if not isinstance(analysis, list):
        return (
            jsonify(
                {"error": f"analysis: {analysis} must be a list of analysis names"}
            ),
            400,
        )

    try:
        validated_analysis = [AnalysisType[item.upper()] for item in analysis]
    except KeyError:
        return (
            jsonify(
                {
                    "error": "Each element in analysis must be a valid AnalysisType enum value"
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
        "analysis": validated_analysis,  # Now a list of Enums
        "periodicity": valid_periodicity,  # Now an Enum
    }


app = Flask(__name__)


@app.route("/schedule", methods=["POST"])
def handle_schedule() -> Response | Tuple[Response, int]:
    try:
        # Extract JSON payload
        data = request.get_json()

        if not data:
            return jsonify({"error": "Invalid JSON payload"}), 400

        # Validate request parameters
        validated_data = validate_request(data)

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
            validated_data["analysis"],
            validated_data["periodicity"],
        )

        # Run scheduler in a separate thread
        threading.Thread(
            target=Scheduler.run_schedule, daemon=True, args=(schedule_instance,)
        ).start()

        return (
            jsonify(
                {
                    "message": f"Schedule created successfully for time range: {data.get("start_time")} - {data.get("end_time")} every: {data.get("periodicity")}"
                }
            ),
            200,
        )

    except Exception as e:
        return jsonify({"error": str(e)}), 500


def run_scheduling() -> None:
    # Runs jobs if needed
    while True:
        schedule.run_pending()
        time.sleep(1)


if __name__ == "__main__":

    threading.Thread(target=run_scheduling, daemon=True).start()

    app.run(port=5000, debug=True)
