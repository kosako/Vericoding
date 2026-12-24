# Vericoding

- 確かめる: `uv run ruff check . && uv run ruff format --check . && uv run mypy && uv run pytest -q`
- 正本: 実験の問い、仮説、数え方は、その実験の Issue。始めた後に数え方を変えたら、Issue に理由を残す
- 置かない: 記事の原稿。この repo に置くのは、実験のコードと結果だけ
- 触らない: `ruff-base.toml`、`.copier-answers.yml`
- 設計を決める前か変える前: https://github.com/kosako/engineering-catalog の README を開き、設計を確かめる page へ進んで、変えるものの行から読む
- engineering-catalog の版: `.github/workflows/` で部品 (`kosako/engineering-catalog/actions/`) を呼ぶ行の tag で読む。無ければ最新の tag
