# Start with the official Rust image
FROM rust:latest AS build

# Install Docker inside the container
RUN apt-get update && apt-get install -y \
    docker \
    curl \
    && rm -rf /var/lib/apt/lists/*
