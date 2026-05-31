FROM python:3.12-slim

WORKDIR /app

# Install system dependencies including Allure CLI and Playwright browser deps
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    libnss3 libx11-xcb1 libxcomposite1 libxdamage1 libxrandr2 \
    libasound2 libatk-bridge2.0-0 libgtk-3-0 libgbm1 \
    && rm -rf /var/lib/apt/lists/* \
    && curl -sL https://github.com/allure-framework/allure2/releases/download/2.30.0/allure-2.30.0.tgz -o /tmp/allure.tgz \
    && tar -xzf /tmp/allure.tgz -C /opt/ \
    && ln -s /opt/allure-2.30.0/bin/allure /usr/local/bin/allure \
    && rm /tmp/allure.tgz

# Install Poetry
RUN pip install poetry==1.8.5

# Copy dependency files
COPY pyproject.toml poetry.lock* ./

# Install dependencies (no dev)
RUN poetry config virtualenvs.create false \
    && poetry install --no-dev --no-interaction --no-ansi \
    || poetry install --no-interaction --no-ansi

# Install Playwright Chromium browser (required for UI recording/execution)
RUN playwright install chromium

# Copy application code
COPY . .

# Create reports directory
RUN mkdir -p ../allure-reports/results ../allure-reports/html

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
