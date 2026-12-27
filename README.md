# 玄机小筑

AI 道长在线占卜 Web 应用（Flask）。道长：凤年真人。

## 功能模块

- 周易金钱卦、观音灵签、每日运势、八字命盘、大六壬、风水百科、玄学百科
- 节气提醒：节气当天首页展示节气卡片（养生建议 / 开运指引 / 五行 / 吉方 / 幸运色）
- 所有解读默认使用本地文案。保留 DeepSeek 接口，默认不向模型发送请求。

## 本地运行

```bash
pip install -r requirements.txt
python app.py
```

访问 `http://127.0.0.1:9090`（启动时打印局域网地址与终端二维码）。

端口默认 9090，可用环境变量覆盖，例如 `PORT=9000 python app.py`。

## 交互与测试

- 手机端使用折叠菜单。掷币请求超过 10 秒可重试当前一爻，已完成的爻保留在当前页面内。刷新会重新开始。
- 仅在主动启用 AI 后，金钱卦、八字和大六壬的 HTML 结果页先输出基础内容，再在同一次 HTTP 响应中追加 AI 详解。代理需允许流式传输。模型未启用时直接显示基础解读，模型超时也不影响之前输出的内容。此优化不会缩短模型自身计算时间。
- 首页按屏幕宽度选择 WebP 配图。模板引用的 CSS、JS 和图片使用带版本的链接，浏览器可缓存 7 天。掷币和提交结果不缓存。
- 在仓库根目录执行 `python -m unittest discover -s tests -v` 运行离线回归测试，使用模拟模型，无需配置密钥。

## 八字命盘的农历生日

支持公历 1900-01-01 至 2100-12-31。生日按录入的公历日期查表，年柱、月柱仍沿用原有节气规则。
`data/lunar_months.json` 每行依次记录初一的公历日期、农历年份、农历月份和是否闰月。运行时离线查询。

- 1901—2100 年采用[香港天文台公历与农历对照表](https://www.hko.gov.hk/tc/gts/time/conversion.htm)，远期月份以本次发布的年表为准。
- 1900 年采用 [Tilman Aretz 的 1900 年年历](https://www.taiwan-database.net/PDFs/B-LUNAR.pdf#page=17)，含公历 1 月对应的上年腊月。

如需重新生成，将天文台各年[纯文本年历](https://www.hko.gov.hk/tc/gts/time/calendar/text/files/T2027c.txt)保存为按年命名的 UTF-8 文件（1901.txt 至 2100.txt）。在项目根目录执行 `python tools/lunar_calendar.py <年历目录>`，再运行离线测试。

## 云端部署

- **Render**：`https://xuanji-xiaozhu.onrender.com`
  - Start Command：`gunicorn app:app --bind 0.0.0.0:$PORT`
  - Render 监听 `main` 分支，本地推送需同时更新 `master` 和 `main`
  - 在仓库所有者的 GitHub 账号中确认 Render App 已获该仓库的访问权限。
  - `.github/workflows/render-deploy.yml` 仅监听本仓库的 `main`，先跑离线测试，再从 `/healthz` 核对线上提交。Render 原生部署未生效时，使用仓库 Actions secret `RENDER_DEPLOY_HOOK_URL` 触发部署并复查版本。首次配置时将现有 Render 服务 Settings → Deploy Hook 中的完整网址保存为同名 GitHub 仓库密钥，不要写入代码、日志或聊天。
- 静态模式无需配置密钥。即使服务器保留旧密钥和旧开关，也默认使用静态文案。只有显式设置 `XUANJI_READING_MODE=ai`、`AI_API_ENABLED=true` 和有效的 `DEEPSEEK_API_KEY` 并重启服务，才会启用预留的模型接口。
- 其他部署方式：腾讯云 SCF（要求 9000 端口，部署包内 `scf_bootstrap` 已设 `PORT=9000`）、fly.io（`fly.toml`，internal_port 9090）、Dockerfile（EXPOSE 9090）

## 可用性：免费实例休眠与保活

Render 免费 Web Service 在 15 分钟无访问后休眠，下一次访问需 30–60 秒冷启动（期间返回 503 “Application loading”）。当前缓解措施：

- 仓库内 `.github/workflows/keep-alive.yml` 每 5 分钟请求一次 `/healthz` 保活（公共仓库 Actions 免费）
- 免费额度 750 实例小时/月：全天保活约 720–744 小时/月，仍在上限内；请在 Render 面板留意 Instance hours
- ⚠️ GitHub 会停用 60 天无提交仓库的定时工作流，需手动 "Enable workflow"；需要正式宕机告警时另配 UptimeRobot 等监控（探测 `/healthz` 即可）
- `/healthz` 返回轻量 JSON 健康状态，不加载业务数据，适合任何监控/探针

## 并发与 AI 超时

- `gunicorn.conf.py`：1 worker × 8 threads（gthread），AI/网络等待不会阻塞其他访客（Render 启动命令无需改动，gunicorn 会自动加载该文件）
- `ai_interpreter.py`：OpenAI 客户端默认 `timeout=30s`、`max_retries=0`，可用环境变量 `AI_API_TIMEOUT` / `AI_API_MAX_RETRIES` 调整；超时或失败自动降级为静态文案

## 特殊日期

- 8月6日、8月8日：运势固定「上」（泰卦吉象）
- 7月12日：生日彩蛋，运势「上吉」（乾卦）

## 本地开机自启（Windows）

- `launch.vbs`（静默启动）→ `startup.bat` → Flask + natapp 内网穿透（隧道目标 `127.0.0.1:9090`）
- `fix_startup.py` / `fix_startup.bat`：重建开机自启项
