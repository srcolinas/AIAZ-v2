# AI Client Dockerfile for Teyuna AI player
FROM python:3.12-slim

# Install UV package manager
COPY --from=ghcr.io/astral-sh/uv:latest /uv /bin/uv

WORKDIR /app

# Copy dependency files
COPY pyproject.toml ./

# Install dependencies (including optional pydantic-ai)
RUN uv sync --frozen --no-dev || uv sync --no-dev

# Copy application code
COPY src ./src

# Run the AI client
CMD ["uv", "run", "python", "-m", "src.main"]
