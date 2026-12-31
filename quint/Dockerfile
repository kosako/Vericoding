# Quint を動かすための、捨てられる環境。設計を調べる Apalache と TLC も入れ、動かすときは何も取りに行かない。
FROM docker.io/library/eclipse-temurin:21.0.13.1_2-jre-noble@sha256:24993b031606539deb2743c4623a63285995177fcabbf8f99378a241dddab5f7

ARG TARGETARCH
ENV QUINT_HOME=/opt/quint

ADD --checksum=sha256:8ac8488422c30d552735bae11b92a2d014d8e02e8608702acc08f9a2d8a9abb2 \
    https://github.com/apalache-mc/apalache/releases/download/v0.62.4/apalache.tgz /tmp/apalache.tgz
RUN mkdir -p "$QUINT_HOME/apalache-dist-0.62.4" "$QUINT_HOME/rust-evaluator-v0.8.0" \
    && tar -xzf /tmp/apalache.tgz -C "$QUINT_HOME/apalache-dist-0.62.4" \
    && rm /tmp/apalache.tgz

RUN set -eu; \
    case "$TARGETARCH" in \
      arm64) quint=e8622b4e12c208e747de48a850646b4e41fef2cda48b0a3c2a9d5a310c6c357c; \
             evaluator=bba4edec6fc51a0491cc54add445b7204819cbcb013bd32222f5e97c00f126ef; cpu=aarch64 ;; \
      amd64) quint=f0fd6a0ce630fe581efb36af075d61a33a1d7070645deaca733d94b7860a6ec5; \
             evaluator=774020b648a887f511d040fd564a8223c62a996b80f8dc50ea24d8630235be51; cpu=x86_64 ;; \
      *) echo "対応していない CPU: $TARGETARCH"; exit 1 ;; \
    esac; \
    releases=https://github.com/informalsystems/quint/releases/download; \
    curl -fsSL -o /usr/local/bin/quint "$releases/v0.35.1/quint-linux-$TARGETARCH"; \
    curl -fsSL -o /tmp/evaluator.tar.gz "$releases/evaluator/v0.8.0/quint_evaluator-$cpu-unknown-linux-gnu.tar.gz"; \
    printf '%s  %s\n' "$quint" /usr/local/bin/quint "$evaluator" /tmp/evaluator.tar.gz | sha256sum -c -; \
    chmod 755 /usr/local/bin/quint; \
    tar -xzf /tmp/evaluator.tar.gz -C "$QUINT_HOME/rust-evaluator-v0.8.0"; \
    rm /tmp/evaluator.tar.gz; \
    chmod -R a+rX "$QUINT_HOME"

# Apalache は今いるフォルダに作業用の file を書く。検査する file は、読み取り専用の /work に置く。
ENV TMPDIR=/tmp JVM_ARGS=-Xmx1536m
USER nobody
WORKDIR /tmp
ENTRYPOINT ["quint"]
CMD ["--help"]
