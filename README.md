# NEU 校园网自动登录

Windows 下的东北大学校园网登录脚本。程序可连接已保存的校园 Wi-Fi，使用 Playwright 完成统一身份认证，并在首次运行时按配置登记当前用户的 Windows 登录自启项。

> 开发机运行登录程序会导致断网。请只在需要连接校园网的目标 Windows 主机上运行和测试；在开发机打包不会执行登录流程。

## 使用打包好的程序

1. 在目标电脑上先保存一次校园 Wi-Fi 配置。默认配置名称为 `NEU`，可用 `netsh wlan show profiles` 查看已有名称。
2. 将 `campus_login.exe` 放在固定目录，把 `.env.example` 复制为同目录的 `.env`，填写账号和密码：

   ```dotenv
   NEU_USERNAME=你的学号
   NEU_PASSWORD=你的密码
   NEU_AUTO_START=true
   NEU_WIFI_PROFILE=NEU
   ```

3. 在目标电脑运行一次 `campus_login.exe`。它会尝试连接 `NEU` Wi-Fi、执行登录，并将自身登记到当前用户的 Windows 登录自启项。以后在该用户登录 Windows 时自动运行，无需手动添加启动快捷方式。

打包版包含所需的 Playwright 浏览器，目标电脑无需安装 Python。`.env` 包含明文密码，请勿提交到 Git 或随意分享。移动 exe 后，需要在新位置再运行一次，更新自启路径。

## 从源码运行

在 Windows PowerShell 中：

```powershell
conda activate torch
python -m pip install -r requirements.txt
python -m playwright install chromium
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
# 编辑 .env，填写实际账号和密码
python .\campus_login.py
```

源码模式的自启项指向当前 Conda 环境的 `pythonw.exe` 和 `startup_runner.pyw`，自启输出写入项目目录的 `startup.log`。移动项目目录后，也需要在新位置重新运行一次以更新路径。

## 配置和自启开关

| 配置项 | 作用 |
| --- | --- |
| `NEU_USERNAME`、`NEU_PASSWORD` | 校园网统一身份认证账号和密码。 |
| `NEU_AUTO_START=true` | 运行时登记当前用户的 Windows 登录自启项。 |
| `NEU_AUTO_START=false` | 运行时移除该自启项；直接运行程序仍会尝试登录。 |
| `NEU_WIFI_PROFILE=NEU` | 使用已保存的 Wi-Fi 配置连接网络，并将该配置设为自动连接；留空则跳过 Wi-Fi 连接步骤。 |

修改开关后，如需立即更新自启项而不执行登录，在程序目录运行：

```powershell
.\campus_login.exe --startup-only
# 源码模式：python .\campus_login.py --startup-only
```

自启使用当前用户的 `HKCU\Software\Microsoft\Windows\CurrentVersion\Run`，因此在**用户登录 Windows 后**触发。关闭自启时，先把 `.env` 中的 `NEU_AUTO_START` 改为 `false`，再执行上述命令。

## 打包

在已安装依赖和 Playwright Chromium 的开发环境中执行：

```powershell
python -m pip install pyinstaller
python -m PyInstaller --noconfirm .\campus_login.spec
```

产物位于 `dist\campus_login.exe`。`campus_login.spec` 从当前用户的 `%LOCALAPPDATA%\ms-playwright` 收集浏览器；若提示缺少浏览器，先运行上面的 `python -m playwright install chromium` 命令。

## 排查

- 程序要求目标电脑已经保存 `NEU_WIFI_PROFILE` 指定的 Wi-Fi 配置；它不会创建 Wi-Fi 凭据。
- Clash/Mihomo 可能影响校园网门户访问。遇到门户连接失败时，可先关闭它再检查 Wi-Fi 和登录状态。
- `campus login done` 表示脚本走到了最后一步，不等于校园网已确认放行；请再实际访问外网验证。源码自启失败时查看 `startup.log`。
