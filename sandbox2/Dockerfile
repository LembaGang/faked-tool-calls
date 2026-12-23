FROM lab-sandbox
RUN apt-get update -q && DEBIAN_FRONTEND=noninteractive apt-get install -y -q --no-install-recommends python3-pytest python3-setuptools python3-yaml nodejs g++ cmake jq file xxd netcat-openbsd psmisc cron redis-server time >/dev/null && rm -rf /var/lib/apt/lists/*
