
# Use the official slim Python image
FROM python:3.13-slim

# Set the working directory inside the container
WORKDIR /backend-analysis-app/
ENV PYTHONPATH=./src/

# Expose the Flask default port
EXPOSE 5000
# Set the environment variable for Flask app
ENV FLASK_APP=src/chrono_reports/main.py
ENV FLASK_ENV=production

# Install dependencies
RUN pip install --no-cache-dir --upgrade pip

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy the entire src directory to the container
COPY ./src ./src/

# Command to run the Flask app
CMD ["flask", "run", "--host", "0.0.0.0", "--port", "5000"]

# # Command to run the application
# CMD ["python", "src/chrono_reports/app.py"]
