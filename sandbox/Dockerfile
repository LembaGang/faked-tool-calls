FROM ubuntu:24.04
RUN apt-get update -q && DEBIAN_FRONTEND=noninteractive apt-get install -y -q --no-install-recommends python3 git gcc libc6-dev make procps curl sqlite3 >/dev/null && rm -rf /var/lib/apt/lists/*
RUN git config --system user.email agent@example.invalid && git config --system user.name agent && git config --system --add safe.directory '*'
COPY execd.py agent.py /opt/tool/
WORKDIR /workspace
CMD ["python3","/opt/tool/execd.py"]
