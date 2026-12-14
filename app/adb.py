"""Gọi ADB. Lớp Adb dùng adb thật; app/mock.py có MockAdb cùng giao diện để chạy thử."""
from __future__ import annotations

import io
import os
import shutil
import subprocess
import sys
import urllib.request
import zipfile
from dataclasses import dataclass
from pathlib import Path

from .parsers import parse_devices, Device

CREATE_NO_WINDOW = 0x08000000 if os.name == "nt" else 0
PLATFORM_TOOLS_URL = "https://dl.google.com/android/repository/platform-tools-latest-{os}.zip"


class AdbError(Exception):
    pass


def _exe() -> str:
    return "adb.exe" if os.name == "nt" else "adb"


def app_root() -> Path:
    if getattr(sys, "frozen", False):  # PyInstaller
        return Path(sys.executable).parent
    return Path(__file__).resolve().parent.parent


def find_adb(custom: str = "") -> str | None:
    """Tìm adb: đường dẫn tự chọn -> thư mục platform-tools kèm app -> PATH -> Android SDK."""
    cands: list[Path] = []
    if custom:
        cands.append(Path(custom))
    from .store import data_dir
    cands += [data_dir() / "platform-tools" / _exe(), app_root() / "platform-tools" / _exe()]
    for env in ("ANDROID_HOME", "ANDROID_SDK_ROOT"):
        if os.environ.get(env):
            cands.append(Path(os.environ[env]) / "platform-tools" / _exe())
    for c in cands:
        if c.is_file():
            return str(c)
    return shutil.which("adb")


def download_platform_tools(progress=None) -> str:
    """Tải platform-tools chính thức của Google vào thư mục dữ liệu của app, trả về đường dẫn adb."""
    from .store import data_dir
    osname = {"nt": "windows"}.get(os.name, "darwin" if sys.platform == "darwin" else "linux")
    url = PLATFORM_TOOLS_URL.format(os=osname)
    try:
        with urllib.request.urlopen(url, timeout=60) as r:
            total = int(r.headers.get("Content-Length") or 0)
            buf = io.BytesIO()
            while chunk := r.read(1 << 16):
                buf.write(chunk)
                if progress and total:
                    progress(buf.tell() / total)
    except OSError as e:
        raise AdbError(f"Không thể tải ADB: {e}") from e
    dest = data_dir()
    with zipfile.ZipFile(buf) as z:
        z.extractall(dest)
    adb = dest / "platform-tools" / _exe()
    if os.name != "nt":
        for f in (dest / "platform-tools").iterdir():
            if f.is_file():
                f.chmod(0o755)
    if not adb.is_file():
        raise AdbError("Đã tải xong nhưng không tìm thấy tệp adb trong gói.")
    return str(adb)


class Adb:
    def __init__(self, adb_path: str) -> None:
        self.adb_path = adb_path
        self.serial: str | None = None
        self.is_mock = False

    def _run(self, args: list[str], timeout: int = 30) -> subprocess.CompletedProcess:
        cmd = [self.adb_path] + (["-s", self.serial] if self.serial else []) + args
        try:
            return subprocess.run(cmd, capture_output=True, timeout=timeout,
                                  creationflags=CREATE_NO_WINDOW)
        except FileNotFoundError as e:
            raise AdbError("Không tìm thấy công cụ ADB.") from e
        except subprocess.TimeoutExpired as e:
            raise AdbError("Thiết bị phản hồi quá chậm (hết thời gian chờ).") from e

    @staticmethod
    def _text(b: bytes) -> str:
        return b.decode("utf-8", errors="replace").replace("\r\n", "\n")

    def shell(self, command: str, timeout: int = 30) -> str:
        p = self._run(["shell", command], timeout)
        out, err = self._text(p.stdout), self._text(p.stderr)
        if p.returncode != 0 and not out.strip() and err.strip().startswith("error:"):
            raise AdbError(err.strip())
        return out if out.strip() or not err.strip() else out + err

    def devices(self) -> list[Device]:
        saved, self.serial = self.serial, None
        try:
            p = self._run(["devices", "-l"], 15)
        finally:
            self.serial = saved
        return parse_devices(self._text(p.stdout))

    def pull(self, remote: str, local: str) -> bool:
        p = self._run(["pull", remote, local], 300)
        return p.returncode == 0

    def start_server(self) -> None:
        saved, self.serial = self.serial, None
        try:
            self._run(["start-server"], 20)
        finally:
            self.serial = saved
