# Dafny を動かすための、捨てられる環境。
FROM mcr.microsoft.com/dotnet/sdk:8.0@sha256:1b955f179b02df4f0eb5fadedaa898cbe44d620a64aab52eec72c8e91d1355b5

ENV DOTNET_CLI_TELEMETRY_OPTOUT=1 DOTNET_NOLOGO=1

# x86_64 の分岐は未確認。
# Dafny の公式配布には ARM の Linux 向けが無いので、Z3 は PyPI の部品から取り出す。
# 展開には .NET の Unzip を使う。apt で入れると、作る時期によって版が変わる。
RUN set -eu; \
    case "$(uname -m)" in \
      aarch64) \
        url=https://files.pythonhosted.org/packages/f0/c7/fcce95921f42a606c9f1bf76f133ec0e41d660b14e6c47ccac3bae6bd8ba/z3_solver-4.14.1.0-py3-none-manylinux_2_34_aarch64.whl; \
        sha=4bd2b1956c39e29902910ff3898b4999cd0613cf80eee4c58b1572cae3d33248 ;; \
      x86_64) \
        url=https://files.pythonhosted.org/packages/1a/36/39a210eac61a8d0c5c7a3d88ac2bec5c51b5aa4e3b9c8a52bc5a1fbf43a2/z3_solver-4.14.1.0-py3-none-manylinux_2_17_x86_64.manylinux2014_x86_64.whl; \
        sha=dc8e48fa2855f6f7fa5fda450a5f7f042651f447835e5a2db531960658eb012d ;; \
      *) echo "対応していない CPU: $(uname -m)" >&2; exit 1 ;; \
    esac; \
    curl -fsSL -o /tmp/z3.whl "$url"; \
    echo "$sha  /tmp/z3.whl" | sha256sum -c -; \
    printf '%s\n' \
      '<Project><Target Name="Build">' \
      '  <Unzip SourceFiles="/tmp/z3.whl" DestinationFolder="/tmp/z3" />' \
      '</Target></Project>' > /tmp/unzip.proj; \
    dotnet msbuild /tmp/unzip.proj; \
    mv /tmp/z3/*/data/bin/z3 /usr/local/bin/z3; \
    chmod 755 /usr/local/bin/z3; \
    rm -r /tmp/z3.whl /tmp/z3 /tmp/unzip.proj; \
    z3 --version

RUN set -eu; \
    mkdir /tmp/dafny; \
    package=/tmp/dafny/dafny.4.11.0.nupkg; \
    sha=42f1000c3a8c894a9b362c2ff69adc2756a2484d599e3a0e5ce2f0eabaffe85f; \
    curl -fsSL -o "$package" https://api.nuget.org/v3-flatcontainer/dafny/4.11.0/dafny.4.11.0.nupkg; \
    echo "$sha  $package" | sha256sum -c -; \
    printf '%s\n' \
      '<configuration><packageSources>' \
      '  <clear />' \
      '  <add key="local" value="/tmp/dafny" />' \
      '</packageSources></configuration>' > /tmp/nuget.config; \
    dotnet tool install Dafny --version 4.11.0 --tool-path /opt/dafny --configfile /tmp/nuget.config; \
    rm "$package" /tmp/nuget.config; \
    rmdir /tmp/dafny; \
    ln -s /opt/dafny/dafny /usr/local/bin/dafny

USER app
WORKDIR /work
ENTRYPOINT ["dafny"]
CMD ["--version"]
