# mutmut を動かすための、捨てられる環境。
FROM docker.io/library/python:3.12.16-slim-trixie@sha256:df5f432ededef71dda688441d1e57f631b2427541ac6cce5cf65da41745d3f76

ENV PYTHONDONTWRITEBYTECODE=1 PIP_NO_CACHE_DIR=1 PIP_DISABLE_PIP_VERSION_CHECK=1

COPY requirements.txt /tmp/requirements.txt
RUN pip install --require-hashes --only-binary :all: -r /tmp/requirements.txt \
    && rm /tmp/requirements.txt \
    && install -d -o nobody -g nogroup /work

# mutmut は、書き換えたコードを作業場所の中に作る。元のコードは /work に複製して使う。
USER nobody
ENV HOME=/work
WORKDIR /work
# mutmut は設定が無いと --version も動かない。既定では入っている部品を並べる。
CMD ["pip", "list"]
