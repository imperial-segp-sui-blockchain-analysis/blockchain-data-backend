# Use the official Python image as the base image
FROM python:3.13.1-slim

# Set the working directory inside the container
WORKDIR /backend-analysis-app/

# Set the environment variable for Python path
ENV PYTHONPATH=.:./src/:./cpp_extensions/

# Expose the port that Flask will run on
EXPOSE 5000

# Copy the requirements file into the container
COPY requirements.txt .

# Install Python dependencies
RUN pip install --upgrade pip
RUN pip install --no-cache-dir -r requirements.txt

# Copy the application code into the container
COPY ./src/ ./src/

# Set the environment variable for Flask app
ENV FLASK_APP=src/app.py
ENV FLASK_ENV=production

# Command to run the Flask app
CMD ["flask", "run", "--host", "0.0.0.0", "--port", "5000"]
