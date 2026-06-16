# Web Bug / Web Beacon Windows 本地实验包（含脚本化像素扩展）

## 1. 实验目的

本实验用于课程报告《网页臭虫 Web Bug 的工作原理、隐私风险与检测防御方法分析》。

实验只在 Windows 本机 `127.0.0.1` 上运行，演示：

1. 网页中不可见的 1×1 图片也会触发 HTTP 请求；
2. HTML 邮件中的远程图片可以模拟邮件打开追踪原理；
3. JavaScript 可以动态创建 1×1 像素请求；
4. Beacon API 可以异步发送页面事件上报；
5. Chrome / Edge DevTools 的 Network 与 Request Blocking 可以用于检测和阻断 Web Bug 请求。

## 2. 文件说明

- `app.py`：本地实验服务器，包含所有页面、透明像素、脚本化像素、Beacon 接口和日志功能。
- `start_windows.bat`：Windows 一键启动脚本。
- `logs/webbug_logs.csv`：实验运行后自动生成的日志文件。

## 3. 运行方式

1. 安装 Python 3。
2. 解压本实验包。
3. 双击 `start_windows.bat`。
4. 浏览器打开：`http://127.0.0.1:8000`

也可以在 PowerShell 中运行：

```powershell
cd webbug_windows_lab_scripted_extension
python app.py
```

## 4. 新增入口

- 新型脚本化像素模拟：`http://127.0.0.1:8000/scripted_pixel.html`
- 脚本化像素端点：`/scripted-pixel.gif`
- Beacon API 上报端点：`/beacon`
- 日志页面：`http://127.0.0.1:8000/logs.html`

## 5. 安全与伦理说明

本实验只用于本机课程学习，不用于真实用户追踪，不向他人发送追踪邮件，不采集真实个人信息。
