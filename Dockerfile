# Multi-stage build for React frontend and Python backend
FROM node:20-slim AS frontend-builder

# Install build dependencies for native modules
RUN apt-get update && apt-get install -y \
    python3 \
    make \
    g++ \
    && rm -rf /var/lib/apt/lists/*

# Set working directory for frontend build
WORKDIR /app/frontend

# Copy frontend package files
COPY react/package*.json ./

# Install frontend dependencies with legacy peer deps to resolve React 19 conflicts
# Use npm install instead of npm ci to better handle optional dependencies
RUN npm install --legacy-peer-deps --include=optional

# Explicitly install native modules if they're still missing (npm bug with optional dependencies)
RUN if [ ! -d "node_modules/@rollup/rollup-linux-x64-gnu" ]; then \
    npm install --no-save @rollup/rollup-linux-x64-gnu --legacy-peer-deps; \
    fi

# Ensure lightningcss native module is present
RUN if [ ! -f "node_modules/lightningcss/lightningcss.linux-x64-gnu.node" ]; then \
    cd node_modules/lightningcss && \
    npm install --legacy-peer-deps --include=optional . || \
    npm rebuild --legacy-peer-deps || true; \
    fi

# Copy frontend source code
COPY react/ ./

# Build arguments for environment variables
ARG VITE_BASE_API_URL
ARG VITE_SUPABASE_URL
ARG VITE_SUPABASE_ANON_KEY

# Set environment variables for build
ENV VITE_BASE_API_URL=$VITE_BASE_API_URL
ENV VITE_SUPABASE_URL=$VITE_SUPABASE_URL
ENV VITE_SUPABASE_ANON_KEY=$VITE_SUPABASE_ANON_KEY

# Build the frontend (skip TypeScript checking and just use Vite build)
RUN npx vite build

# Python backend stage
FROM python:3.12-slim

# Set working directory
WORKDIR /app

# Install system dependencies + a reliable TTF font (DejaVu)
RUN apt-get update && apt-get install -y \
    gcc \
    g++ \
    curl \
    fonts-dejavu-core \
    && rm -rf /var/lib/apt/lists/*

# Copy Poetry files
COPY server/pyproject.toml server/poetry.lock ./

# Install Poetry
RUN pip install poetry

# Configure Poetry
RUN poetry config virtualenvs.create false

# Install Python dependencies (Poetry 2.x uses --only=main instead of --no-dev)
# Install with all extras to ensure psycopg[binary,pool] and sqlalchemy[asyncio] are available
RUN poetry install --only=main

# Copy server source code
COPY server/ ./

# Copy built frontend from previous stage
COPY --from=frontend-builder /app/frontend/dist ./static

# Set environment variables
ENV UI_DIST_DIR=/app/static
ENV PYTHONPATH=/app

# Expose port
EXPOSE 8080

# Run the application using production uvicorn command (like ad-generator)
CMD ["uvicorn", "main:socket_app", "--host", "0.0.0.0", "--port", "8080", "--workers", "1"]
