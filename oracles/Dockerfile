# TanStack Oracles を動かすための、捨てられる環境。動かすときは何も取りに行かない。
FROM docker.io/library/node:24.24.0-bookworm-slim@sha256:57701ab7c5e907b8a28c043c4ae5dad66156fc2016bc05602f07d688cf2c0202

WORKDIR /opt/oracles
COPY package.json package-lock.json ./
# 部品のインストール用 script は動かさない。版とハッシュは package-lock.json で固定する。
RUN npm ci --ignore-scripts --no-audit --no-fund && npm cache clean --force

# 元のコードは /work に読み取り専用で渡し、/tmp に複製して使う。
ENV HOME=/tmp PATH=/opt/oracles/node_modules/.bin:$PATH
USER nobody
WORKDIR /work
CMD ["npm", "ls", "--prefix", "/opt/oracles"]
