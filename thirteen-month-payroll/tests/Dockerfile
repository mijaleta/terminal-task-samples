FROM python:3.12-slim-bookworm@sha256:632b142d1919e68b62ff253ce73cec78dc0ea7ae7809f096f50e36311ac3d0b2

ENV LANG=C.UTF-8

RUN pip install --no-cache-dir pytest==8.4.1 pytest-json-ctrf==0.3.5

WORKDIR /app

# The payroll program runs as "nobody", who must not be able to read the tests.
COPY . /tests/
RUN chmod -R go-rwx /tests
