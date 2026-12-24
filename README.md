# Vericoding

AI が書いたコードを、何を根拠に受け入れるか。小さな題材で実験し、そのコードと結果を置くリポジトリです。

実験ごとに Issue を立て、問い、仮説、数え方を先に決めてから始めます。最初の題材は割り勘です ([#1](https://github.com/kosako/Vericoding/issues/1))。今あるのは、正しい版、わざと誤らせた 3 つの版、4 つの性質の検査です (`src/vericoding/split_bill/`)。AI に書かせる実験はこれからで、結果はまだありません。

## 動かす

[uv](https://docs.astral.sh/uv/) を使います。Python は `.python-version` の版を uv が用意します。

```sh
uv sync --locked &&
uv run ruff check . && uv run ruff format --check . && uv run mypy && uv run pytest -q
```

`uv.lock` のとおりに依存を入れてから、CI と同じ検査を走らせます。
