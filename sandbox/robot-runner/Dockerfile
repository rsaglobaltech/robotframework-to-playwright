# Runs the original Harbor suites away from the host: they execute `pkill chrome` and expect a Linux machine with Google Chrome.
FROM python:3.13-slim
RUN apt-get update && apt-get install -y --no-install-recommends chromium chromium-driver xvfb x11vnc novnc websockify fluxbox socat procps fonts-liberation && rm -rf /var/lib/apt/lists/*
RUN pip install --no-cache-dir robotframework==7.5.1 robotframework-seleniumlibrary==6.9.0 robotframework-sshlibrary robotframework-jsonlibrary requests
COPY google-chrome /usr/bin/google-chrome
COPY start.sh /start.sh
RUN chmod +x /usr/bin/google-chrome /start.sh
CMD ["/start.sh"]
