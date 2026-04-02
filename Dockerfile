# Stage 1: Base build stage
FROM python:3.13-slim AS builder

# Set the working directory
WORKDIR /app

# Install build dependencies
RUN apt-get update && apt-get install -y \
    build-essential \
    nodejs npm \
    gdal-bin \
    libgdal-dev \
    libgeos-dev \
    && rm -rf /var/lib/apt/lists/*

# Install dependencies in a virtual environment
COPY requirements.txt .
RUN python -m venv /venv && /venv/bin/pip install --upgrade pip \
    && /venv/bin/pip install --no-cache-dir -r requirements.txt

# Copy full project
COPY . .

# Build Tailwind assets
WORKDIR /app/theme/static_src
RUN npm install && npm run build

# Stage 2: Production stage
FROM python:3.13-slim

WORKDIR /app

RUN apt-get update && apt-get install -y \
    gdal-bin \
    libgdal-dev \
    libgeos-dev \
    && rm -rf /var/lib/apt/lists/*

# Copy venv from builder
COPY --from=builder /venv /venv
ENV PATH="/venv/bin:$PATH"

# Copy project files
COPY . .

# Copy built tailwind assets
COPY --from=builder /app/theme/static/css/dist /app/theme/static/css/dist

# Expose Django port
EXPOSE 8000

# Start the application using Gunicorn
CMD ["gunicorn", "--bind", "0.0.0.0:8000", "--access-logfile=-", "--workers", "1", "--threads", "2", "local_service_finder.wsgi:application"]
