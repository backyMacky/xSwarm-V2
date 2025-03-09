FROM python:3.9-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    NLTK_DATA=/usr/share/nltk_data \
    DEBIAN_FRONTEND=noninteractive

WORKDIR /app

# Install system dependencies including Chrome/browser automation requirements
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libssl-dev \
    libffi-dev \
    libxml2-dev \
    libxslt1-dev \
    zlib1g-dev \
    curl \
    sqlite3 \
    libsqlite3-dev \
    wget \
    gnupg \
    # Chrome dependencies
    xvfb \
    libgconf-2-4 \
    libnss3 \
    libxss1 \
    libasound2 \
    fonts-liberation \
    libappindicator3-1 \
    libatk-bridge2.0-0 \
    libatk1.0-0 \
    libcups2 \
    libdbus-1-3 \
    libgdk-pixbuf2.0-0 \
    libgtk-3-0 \
    libnspr4 \
    libxcomposite1 \
    libxdamage1 \
    libxrandr2 \
    xdg-utils \
    && rm -rf /var/lib/apt/lists/*

# Install Chrome for Selenium
RUN wget -q -O - https://dl-ssl.google.com/linux/linux_signing_key.pub | apt-key add - \
    && echo "deb [arch=amd64] http://dl.google.com/linux/chrome/deb/ stable main" > /etc/apt/sources.list.d/google-chrome.list \
    && apt-get update \
    && apt-get install -y google-chrome-stable \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies
COPY requirements.txt /app/
RUN pip install --upgrade pip \
    && pip install --no-cache-dir -r requirements.txt \
    && pip install gunicorn==23.0.0 gevent --no-cache-dir \
    # Remove the concurrent package if it's in requirements.txt
    && pip uninstall -y concurrent 2>/dev/null || true

# Setup NLTK data
RUN mkdir -p /usr/share/nltk_data \
    && python -m nltk.downloader -d /usr/share/nltk_data punkt stopwords punkt_tab

# Install Playwright browsers
RUN playwright install chromium \
    && playwright install-deps chromium

# Copy application
COPY app/ /app/

# Create necessary directories with appropriate permissions
RUN mkdir -p /app/storage/logs /app/storage/financial_cache /app/storage/scraper_cache /app/storage/scraper_logs /app/static /app/user_settings \
    && chmod -R 755 /app/storage/logs /app/storage/financial_cache /app/storage/scraper_cache /app/storage/scraper_logs /app/static /app/user_settings

EXPOSE 5000

CMD ["gunicorn", "--worker-class", "gevent", "--workers", "4", "--threads", "4", \
     "--bind", "0.0.0.0:5000", "--log-level", "info", "--access-logfile", "-", \
     "--error-logfile", "-", "backys_swarm:app"]