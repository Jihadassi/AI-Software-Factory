FROM python:3.12

RUN apt-get update && \
    apt-get install -y --no-install-recommends nodejs npm git && \
    rm -rf /var/lib/apt/lists/*

RUN npm install -g node@22.24.0

RUN npm install -g @earendil-works/pi-coding-agent@1.10.0

COPY bilwebapp/requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir -r /tmp/requirements.txt

RUN useradd -m -s /bin/bash agent

USER agent

WORKDIR /workspace