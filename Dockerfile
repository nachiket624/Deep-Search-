FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    DEBIAN_FRONTEND=noninteractive \
    QT_X11_NO_MITSHM=1 \
    INDEX_DIR=/app/indexfiles \
    LOG_DIR=/app/logs \
    WATCH_DIRS=/data

# Install system dependencies for PySide6/Qt6, textract, and Xvfb/noVNC
RUN apt-get update && apt-get install -y --no-install-recommends \
    libgl1 \
    libglib2.0-0 \
    libegl1 \
    libxkbcommon-x11-0 \
    libdbus-1-3 \
    libxcb-cursor0 \
    libxcb-icccm4 \
    libxcb-image0 \
    libxcb-keysyms1 \
    libxcb-randr0 \
    libxcb-render-util0 \
    libxcb-shape0 \
    libxcb-xfixes0 \
    libxcb-xinerama0 \
    libfontconfig1 \
    libx11-xcb1 \
    xdg-utils \
    antiword \
    poppler-utils \
    unrtf \
    xvfb \
    x11vnc \
    novnc \
    websockify \
    fluxbox \
    netcat-openbsd \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Install Python dependencies
COPY DeepSearch/requirements-docker.txt /app/requirements-docker.txt
RUN pip install --no-cache-dir -r /app/requirements-docker.txt \
    && pip install --no-cache-dir --no-deps textract==1.6.5

# Copy application source
COPY DeepSearch /app/DeepSearch
COPY entrypoint.sh /app/entrypoint.sh

# Grant necessary permissions for indexes, logs, data, and entrypoint
RUN sed -i 's/\r$//' /app/entrypoint.sh \
    && chmod +x /app/entrypoint.sh \
    && mkdir -p /app/db /app/indexfiles /app/logs /data \
    && chmod -R 777 /app/db /app/indexfiles /app/logs /data

EXPOSE 5900 6080

ENTRYPOINT ["/app/entrypoint.sh"]
