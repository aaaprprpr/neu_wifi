import os
import subprocess
import sys
import time
import winreg
from pathlib import Path

from dotenv import load_dotenv

from portal import login


# 源码读取项目目录的 .env；打包后读取 exe 同目录的 .env
CONFIG_DIR = Path(sys.executable).resolve().parent if getattr(sys, "frozen", False) else Path(__file__).resolve().parent
load_dotenv(CONFIG_DIR / ".env")


# 打包版本从 exe 内寻找浏览器；源码版本使用本机已安装的浏览器
if getattr(sys, "frozen", False):
    os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", "0")
elif not os.environ.get("PLAYWRIGHT_BROWSERS_PATH"):
    _local_ms_playwright = os.path.join(
        os.environ.get("LOCALAPPDATA", ""), "ms-playwright"
    )
    if os.path.isdir(_local_ms_playwright):
        os.environ["PLAYWRIGHT_BROWSERS_PATH"] = _local_ms_playwright


USERNAME = os.getenv("NEU_USERNAME", "")
PASSWORD = os.getenv("NEU_PASSWORD", "")
AUTO_START = os.getenv("NEU_AUTO_START", "true").strip().lower()
WIFI_PROFILE = os.getenv("NEU_WIFI_PROFILE", "").strip()

if AUTO_START not in {"true", "false", "1", "0", "yes", "no", "on", "off"}:
    raise RuntimeError("NEU_AUTO_START 只能设置为 true 或 false")

AUTO_START_ENABLED = AUTO_START in {"true", "1", "yes", "on"}

START_DELAY = 5


def sync_autostart() -> bool:
    """Keep this user's Windows startup entry in sync with .env."""
    key_path = r"Software\Microsoft\Windows\CurrentVersion\Run"
    value_name = "NEU Campus Login"

    if getattr(sys, "frozen", False):
        command = f'"{Path(sys.executable).resolve()}"'
    else:
        pythonw = Path(sys.executable).resolve().with_name("pythonw.exe")
        runner = CONFIG_DIR / "startup_runner.pyw"
        if AUTO_START_ENABLED and (not pythonw.is_file() or not runner.is_file()):
            raise RuntimeError("开机自启需要当前 Python 环境的 pythonw.exe 和项目内的 startup_runner.pyw")
        command = f'"{pythonw}" "{runner}"'

    with winreg.CreateKeyEx(
        winreg.HKEY_CURRENT_USER,
        key_path,
        0,
        winreg.KEY_QUERY_VALUE | winreg.KEY_SET_VALUE,
    ) as key:
        try:
            current = winreg.QueryValueEx(key, value_name)[0]
        except FileNotFoundError:
            current = None

        if AUTO_START_ENABLED and current != command:
            winreg.SetValueEx(key, value_name, 0, winreg.REG_SZ, command)
        elif not AUTO_START_ENABLED and current is not None:
            winreg.DeleteValue(key, value_name)

    return AUTO_START_ENABLED


def connect_saved_wifi() -> None:
    """Connect the saved campus Wi-Fi profile before opening the login page."""
    if not WIFI_PROFILE:
        return

    flags = subprocess.CREATE_NO_WINDOW
    try:
        # This also lets Windows reconnect before this program starts next time.
        profile_result = subprocess.run(
            ["netsh", "wlan", "set", "profileparameter", f"name={WIFI_PROFILE}", "connectionmode=auto"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=15,
            creationflags=flags,
            check=False,
        )
        if profile_result.returncode != 0:
            print(f"Wi-Fi 自动连接设置失败，继续尝试连接配置 {WIFI_PROFILE}")

        connect_result = subprocess.run(
            ["netsh", "wlan", "connect", f"name={WIFI_PROFILE}"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=15,
            creationflags=flags,
            check=False,
        )
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError(f"连接 Wi-Fi 配置 {WIFI_PROFILE} 超时") from exc

    if connect_result.returncode != 0:
        raise RuntimeError(f"无法连接已保存的 Wi-Fi 配置 {WIFI_PROFILE}，请检查网络名称和无线网卡")


def campus_login() -> None:
    if not USERNAME or not PASSWORD:
        raise RuntimeError(
            "环境变量 NEU_USERNAME 或 NEU_PASSWORD 未设置。\n"
            "请在程序同目录下的 .env 文件中填写账号和密码，"
            "可参考 .env.example 模板。"
        )

    connect_saved_wifi()
    time.sleep(START_DELAY)

    login(USERNAME, PASSWORD)


if __name__ == "__main__":
    if len(sys.argv) > 2 or (len(sys.argv) == 2 and sys.argv[1] != "--startup-only"):
        raise SystemExit("用法: campus_login.py [--startup-only]")
    sync_autostart()
    if len(sys.argv) == 1:
        campus_login()
