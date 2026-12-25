FROM python:3.13-slim-trixie@sha256:8ecf205d1da0963036b80808e1d91b2a92c6eb305ecf9e663b5b4934e33d0f1f

COPY requirements.txt /opt/patchlab/requirements.txt
RUN python -m pip install --no-cache-dir --require-hashes --only-binary=:all: -r /opt/patchlab/requirements.txt
COPY runner_entry.py /opt/patchlab/runner_entry.py

USER 65532:65532
WORKDIR /tmp
ENTRYPOINT ["/usr/local/bin/python", "-I", "-B", "/opt/patchlab/runner_entry.py"]
