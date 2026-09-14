import time
import os
from dotenv import load_dotenv
from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeoutError


# 加载同目录下的 .env 文件（打包成 exe 后也会读取当前目录）
load_dotenv()


# 如果本机已安装 Playwright 浏览器，让 PyInstaller 单文件 exe 也能找到
if not os.environ.get("PLAYWRIGHT_BROWSERS_PATH"):
    _local_ms_playwright = os.path.join(
        os.environ.get("LOCALAPPDATA", ""), "ms-playwright"
    )
    if os.path.isdir(_local_ms_playwright):
        os.environ["PLAYWRIGHT_BROWSERS_PATH"] = _local_ms_playwright


# =========================
# 配置区（从 .env 文件读取）
# =========================

USERNAME = os.getenv("NEU_USERNAME", "")
PASSWORD = os.getenv("NEU_PASSWORD", "")

if not USERNAME or not PASSWORD:
    raise RuntimeError(
        "环境变量 NEU_USERNAME 或 NEU_PASSWORD 未设置。\n"
        "请在程序同目录下的 .env 文件中填写账号和密码，"
        "可参考 .env.example 模板。"
    )

IPGW_URL = "http://ipgw.neu.edu.cn"

LOGIN_URL = (
    "https://pass.neu.edu.cn/tpass/login"
    "?service=http%3A%2F%2Fipgw.neu.edu.cn%2Fsrun_portal_sso%3Fac_id%3D15"
)

HEADLESS = True          # True = 不弹浏览器窗口；如果失败，改成 False 调试
START_DELAY = 5          # 开机自启时等 WiFi 连上，单位秒
TIMEOUT_MS = 30000


# =========================
# 页面操作工具
# =========================

def fill_first(page, selectors: list[str], value: str) -> bool:
    for selector in selectors:
        try:
            loc = page.locator(selector).first
            if loc.count() > 0 and loc.is_visible(timeout=1500):
                loc.fill(value)
                return True
        except Exception:
            pass
    return False


def click_first(page, selectors: list[str]) -> bool:
    for selector in selectors:
        try:
            loc = page.locator(selector).first
            if loc.count() > 0 and loc.is_visible(timeout=1500):
                loc.click()
                return True
        except Exception:
            pass
    return False


# =========================
# 主登录流程
# =========================

def campus_login() -> None:
    time.sleep(START_DELAY)

    with sync_playwright() as p:
        browser = p.chromium.launch(
            headless=HEADLESS,
            args=[
                "--disable-gpu",
                "--no-sandbox",
            ],
        )

        context = browser.new_context(
            viewport={"width": 1400, "height": 900},
            ignore_https_errors=True,
        )

        page = context.new_page()
        page.set_default_timeout(TIMEOUT_MS)

        try:
            page.goto(LOGIN_URL, wait_until="domcontentloaded", timeout=TIMEOUT_MS)
            time.sleep(2)

            # 如果还在一网通办登录页，就填写账号密码并提交
            if "pass.neu.edu.cn" in page.url:
                ok_user = fill_first(
                    page,
                    [
                        'input[name="un"]',
                        'input#un',
                        'input[name="username"]',
                        'input#username',
                        'input[type="text"]',
                        'input[placeholder*="账号"]',
                        'input[placeholder*="用户名"]',
                        'input[placeholder*="学号"]',
                    ],
                    USERNAME,
                )

                ok_pass = fill_first(
                    page,
                    [
                        'input[name="pd"]',
                        'input#pd',
                        'input[name="password"]',
                        'input#password',
                        'input[type="password"]',
                        'input[placeholder*="密码"]',
                    ],
                    PASSWORD,
                )

                if not ok_user or not ok_pass:
                    raise RuntimeError("没有找到账号或密码输入框")

                clicked = click_first(
                    page,
                    [
                        "#index_login_btn",
                        "#login",
                        ".login-btn",
                        ".login_box_landing_btn",
                        'button[type="submit"]',
                        'input[type="submit"]',
                        'button:has-text("登录")',
                        'a:has-text("登录")',
                        "text=登录",
                    ],
                )

                if not clicked:
                    page.locator('input[type="password"]').first.press("Enter")

                try:
                    page.wait_for_load_state("networkidle", timeout=15000)
                except PlaywrightTimeoutError:
                    pass

                time.sleep(2)

            # 最后访问一次网关主页，触发/确认放行
            page.goto(IPGW_URL, wait_until="domcontentloaded", timeout=TIMEOUT_MS)
            time.sleep(2)

            print("campus login done")
            print("current url:", page.url)

        finally:
            browser.close()


if __name__ == "__main__":
    campus_login()
