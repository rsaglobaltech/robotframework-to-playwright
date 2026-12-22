# Analysis sandbox: Python and Robot Framework only. Project code is mounted read-only and never imported.
FROM python:3.13-slim
RUN pip install --no-cache-dir robotframework==7.5.1 && useradd -m tester
USER tester
WORKDIR /out
