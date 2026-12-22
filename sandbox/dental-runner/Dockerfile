# The dental-appointment application, its Robot suites and a browser in one container. Context: projects/dental-appointment.
FROM --platform=linux/amd64 node:14-bullseye AS frontend
WORKDIR /app
COPY frontend/package.json frontend/package-lock.json ./
# package-lock.json is not valid JSON, so npm ci refuses it.
RUN npm install --no-audit --no-fund
COPY frontend ./
RUN npm run build:css && npm run build:js

FROM python:3.8-bookworm
RUN apt-get update && apt-get install -y --no-install-recommends nginx firefox-esr chromium chromium-driver python3-venv && rm -rf /var/lib/apt/lists/*
# Chromium as root needs --no-sandbox; the container is the sandbox.
RUN printf '#!/bin/sh\nexec /usr/lib/chromium/chromium --no-sandbox --disable-dev-shm-usage --window-size=1420,1080 "$@"\n' > /usr/bin/chromium && ln -s chromium /usr/bin/google-chrome
# The author runs the suites in Firefox: in Chrome, Selenium cannot empty a React field and three tests fail.
ADD --checksum=sha256:8fd90b951422fbad5b56539fb344dff66eb3f986d615d8d6fde9f1f62dad610c https://github.com/mozilla/geckodriver/releases/download/v0.37.1/geckodriver-v0.37.1-linux-aarch64.tar.gz /tmp/g.tgz
RUN tar xzf /tmp/g.tgz -C /usr/local/bin && rm /tmp/g.tgz
RUN /usr/bin/python3 -m venv /robot && /robot/bin/pip install --no-cache-dir robotframework==7.5.1 robotframework-seleniumlibrary==6.9.0 robotframework-requests==0.9.7
COPY backend/requirements.txt /tmp/
RUN pip install --no-cache-dir -r /tmp/requirements.txt
COPY . /code
COPY --from=frontend /app/build /srv/app
COPY --from=runner nginx.conf /etc/nginx/nginx.conf
COPY --from=runner fake_smtp.py /srv/fake_smtp.py
COPY --from=runner proxy.conf /etc/nginx/proxy.conf
RUN openssl req -x509 -newkey rsa:2048 -nodes -days 3650 -subj /CN=smtp.gmail.com -addext subjectAltName=DNS:smtp.gmail.com -keyout /etc/fake-smtp.key -out /etc/fake-smtp.crt
COPY --from=runner docker-shim.sh /usr/local/bin/docker
WORKDIR /code
CMD ["sh", "-c", "nginx && (python3 /srv/fake_smtp.py &) && exec sh backend/scripts/start.sh"]
