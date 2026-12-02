"""校园网门户的浏览器登录流程。"""

import time

from playwright.sync_api import Error as PlaywrightError
from playwright.sync_api import TimeoutError as PlaywrightTimeoutError
from playwright.sync_api import sync_playwright


IPGW_URL = "http://ipgw.neu.edu.cn"

LOGIN_URL = (
    "https://pass.neu.edu.cn/tpass/login"
    "?service=http%3A%2F%2Fipgw.neu.edu.cn%2Fsrun_portal_sso%3Fac_id%3D15"
)
HEADLESS = True
TIMEOUT_MS = 30000


def fill_first(page, selectors: list[str], value: str) -> bool:
    for selector in selectors:
        try:
            loc = page.locator(selector).first
            if loc.count() > 0 and loc.is_visible(timeout=1500):
                loc.fill(value)
                return True
        except PlaywrightError:
            continue
    return False


def click_first(page, selectors: list[str]) -> bool:
    for selector in selectors:
        try:
            loc = page.locator(selector).first
            if loc.count() > 0 and loc.is_visible(timeout=1500):
                loc.click()
                return True
        except PlaywrightError:
            continue
    return False


def submit_credentials(page, username: str, password: str) -> None:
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
        username,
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
        password,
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


def login(username: str, password: str) -> None:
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
            for attempt in range(3):
                try:
                    page.goto(LOGIN_URL, wait_until="domcontentloaded", timeout=TIMEOUT_MS)
                    break
                except PlaywrightError:
                    if attempt == 2:
                        raise
                    time.sleep(5)
            time.sleep(2)

            # 如果还在一网通办登录页，就填写账号密码并提交
            if "pass.neu.edu.cn" in page.url:
                submit_credentials(page, username, password)

            # 最后访问一次网关主页，触发/确认放行
            page.goto(IPGW_URL, wait_until="domcontentloaded", timeout=TIMEOUT_MS)
            time.sleep(2)

            print("campus login done")
            print("current url:", page.url)

        finally:
            browser.close()
