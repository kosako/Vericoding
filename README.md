# Vericoding

AI が書いたコードを、何を根拠に受け入れるか。小さな題材で実験し、そのコードと結果を置くリポジトリです。

実験ごとに Issue を立て、問い、仮説、数え方を先に決めてから始めます。最初の題材は割り勘です ([#1](https://github.com/kosako/Vericoding/issues/1))。
Python では、正しい版とわざと誤らせた 3 つの版について、4 つの性質を検査します (`src/vericoding/split_bill/`)。AI に書かせる実験はこれからで、結果はまだありません。

## 動かす

[uv](https://docs.astral.sh/uv/) を使います。Python は `.python-version` の版を uv が用意します。

```sh
uv sync --locked &&
uv run ruff check . && uv run ruff format --check . && uv run mypy && uv run pytest -q
```

`uv.lock` のとおりに依存を入れてから、CI と同じ検査を走らせます。

## 割り勘の約束を Dafny で検査する

`dafny/split_bill/` に 17 件の例があります。`divide` で始まる例は 1 人分と余りを求め、`split` で始まる例は全員への割り当てを扱います。
各ファイルの先頭に、実装や約束をどう変えたかを書いています。

### 準備と実行

macOS で Apple の `container` と uv を使います。サービスが停止中なら `container system start` で起動します。
初回と `dafny/Dockerfile` の変更後に、リポジトリのルートでイメージを作ります。ビルドにはネットワーク接続が必要です。

```sh
container build -t vericoding-dafny:4.11.0 dafny
```

次のコマンドで全件を照合します。ファイルごとにコンテナを作り、検査対象を読み取り専用でマウントします。
同時に動かすのは最大 3 件で、1 件につきメモリ 2 GB、CPU 2 個、実行時間 90 秒を上限にします。

```sh
uv run python -m vericoding.dafny_check
```

### 期待の読み方

`src/vericoding/dafny_check.py` の `EXPECTED` が期待の一覧です。
`Expectation()` の 8 件は、終了コード 0、エラー 0 件、検証済み 1 件以上を求めます。
残る 9 件は、指定した箇所で 1 件だけ指摘を受けると期待しています。
事後条件 (`ensures`) は、Dafny が示す関連位置からソースを読み、2 行に分かれた約束も末尾まで照合します。
0 除算の例では、`share := total / people;` に対する `possible division by zero` を求めます。

`split_all_equal.dfy` と `split_everyone_pays.dfy` では、`ISOLATE` の追加引数
`--isolate-assertions --verification-time-limit 10` で個別に検査します。
全員が同額を払う例は、この指定がないと実測では 30 秒で時間切れになりました。

`OK` は指摘の有無も含めて期待と一致したことを示します。全件が一致すると終了コードは 0 です。
構文エラー、時間切れ、別の約束への指摘、件数の違いは `NG` です。一覧とファイルの過不足も含め、違いがあれば 0 以外で終了します。

### 確かめた環境と限界

2026 年 12 月 27 日に、Apple の `container` 上の Linux (aarch64) で照合コマンドを実行し、17 件すべてが期待と一致しました。
イメージは .NET SDK 8.0、Dafny 4.11.0、Z3 4.14.1 を使います。x86_64 の分岐は未確認です。
照合はこの版の診断形式に依存します。`uv run pytest -q` では記録した出力などを使い、コンテナも Dafny も起動しません。

Dafny が検査するのは `.dfy` に書いたコードと約束です。Python 版の正しさや、約束自体の妥当性は保証しません。
例えば `split_without_count.dfy` は人数分を返す約束がないため、全額を 1 人に割り当てても検査に通ります。
逆に、検査が止まる理由には、証明に必要なループ不変条件が足りない場合もあります。
