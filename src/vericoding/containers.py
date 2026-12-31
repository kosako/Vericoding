"""Apple の container で検査を 1 件ずつ実行する。"""

import subprocess
import time
from contextlib import suppress
from pathlib import Path
from uuid import uuid4

MAX_WORKERS = 3


def container(*args: str, timeout: int = 15) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["container", *args],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        encoding="utf-8",
        timeout=timeout,
        check=False,
    )


def setup_error(image: str, directory: str) -> str | None:
    try:
        if container("list").returncode:
            return "container サービスを起動してください。container system start"
        if container("image", "inspect", image).returncode:
            return f"イメージを作成してください。container build -t {image} {directory}"
    except FileNotFoundError:
        return "Apple の container をインストールしてください。brew install container"
    except (OSError, subprocess.TimeoutExpired):
        return "container に接続できません。container system status"
    return None


def _cleanup_after_timeout(name: str) -> str:
    # stop 自体が時間切れになっても強制削除を試みる。
    with suppress(OSError, subprocess.TimeoutExpired):
        container("stop", name)
    try:
        removed = container("delete", "--force", name)
        if removed.returncode == 0:
            return "時間切れ"
        failure = removed.stdout.strip()
    except (OSError, subprocess.TimeoutExpired) as exc:
        failure = str(exc)

    # --rm が先に削除した場合と、停止後に数秒遅れて削除する場合がある。
    warning = f"時間切れ。削除結果を確認してください。{name}"
    for attempt in range(4):
        if attempt:
            time.sleep(1)
        try:
            listed = container("list", "--all", "--quiet", timeout=5)
        except (OSError, subprocess.TimeoutExpired) as exc:
            return f"{warning} 一覧を取得できません。{exc}"
        if listed.returncode:
            return f"{warning} 一覧を取得できません。{listed.stdout.strip()}"
        if name not in listed.stdout.splitlines():
            return "時間切れ"
    return f"{warning} コンテナが残っています。{failure}"


def run(
    image: str, source: Path, *args: str, env: tuple[str, ...] = (), offline: bool = False
) -> subprocess.CompletedProcess[str] | str:
    """完了したら終了コードと出力を、時間切れなら後片付けの結果を返す。"""
    name = f"vericoding-{uuid4().hex}"
    try:
        return container(
            "run",
            "--rm",
            "--progress",
            "none",
            "--memory",
            "2g",
            "--cpus",
            "2",
            "--name",
            name,
            "--mount",
            f"type=bind,source={source},target=/work,readonly",
            *(("--network", "none") if offline else ()),
            *(arg for value in env for arg in ("--env", value)),
            image,
            *args,
            timeout=90,
        )
    except subprocess.TimeoutExpired:
        # run のプロセスを止めてもサービスが管理するコンテナは残り得る。
        return _cleanup_after_timeout(name)
