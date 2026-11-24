# Area 1 mutation-testing image: the project's own backend image (same Python
# 3.12 + locked dependencies as the running API) plus mutmut. mutmut needs
# fork(), so it runs in Linux, never on the Windows host.
#   docker build -t area1-mutmut -f tools/mutation/Dockerfile tools/mutation
ARG BASE=repo-backend:latest
FROM ${BASE}
RUN uv pip install --python /opt/venv/bin/python "mutmut==3.8.1"
ENV PATH="/opt/venv/bin:${PATH}"
WORKDIR /work
ENTRYPOINT []
