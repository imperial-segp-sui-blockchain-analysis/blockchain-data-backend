# Use the official Python image as the base image
FROM python:3.13.1-slim

WORKDIR /backend-analysis-app/

ENV PYTHONPATH=.:./src/:./endpoint/:./cpp_extensions/
EXPOSE 3000

# Install the Python dependencies
RUN pip install --upgrade pip

# Copy the requirements file into the container
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy the application into the container
COPY ./src/ ./src/

# Run the endpoint
CMD ["strawberry", "server", "endpoint.schema", "--port", "3000"]
