# -*- mode: python ; coding: utf-8 -*-


import json
import os
from importlib.util import find_spec
from pathlib import Path

playwright_dir = Path(find_spec('playwright').origin).parent
driver_dir = playwright_dir / 'driver'
browser_manifest = json.loads((driver_dir / 'package' / 'browsers.json').read_text(encoding='utf-8'))
revision = next(
    browser['revision']
    for browser in browser_manifest['browsers']
    if browser['name'] == 'chromium-headless-shell'
)
browser_name = f'chromium_headless_shell-{revision}'
browser_dir = Path(os.environ['LOCALAPPDATA']) / 'ms-playwright' / browser_name
if not browser_dir.is_dir():
    raise FileNotFoundError(f'Missing Playwright browser: {browser_dir}')

browser_datas = [
    (str(driver_dir), 'playwright/driver'),
    (str(browser_dir), f'playwright/driver/package/.local-browsers/{browser_name}'),
]

a = Analysis(
    ['campus_login.py'],
    pathex=[],
    binaries=[],
    datas=browser_datas,
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='campus_login',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=True,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
