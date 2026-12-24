# Vericoding

AI が書いたコードを、何を根拠に受け入れるか。小さな題材で実験し、そのコードと結果を置くリポジトリです。

実験ごとに Issue を立て、問い、仮説、数え方を先に決めてから始めます。最初の題材は割り勘です ([#1](https://github.com/kosako/Vericoding/issues/1))。まだ準備中で、結果はありません。

## 動かす

[uv](https://docs.astral.sh/uv/) を使います。Python は `.python-version` の版を uv が用意します。

```sh
uv sync
uv run ruff check . && uv run ruff format --check . && uv run mypy && uv run pytest -q
```

2 行目は、CI と同じ検査です。
