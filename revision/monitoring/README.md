# 站点验收

在境内院外及境外各一台主机运行以下检查，使用各自真实的网络位置作为 vantage。生产版本上线后记录开始和结束时间。使用冻结的本次数据清单核对四个下载包。

```bash
python3 revision/monitoring/probe.py check --base https://migraine.gdghospital.org.cn --vantage outside-hospital-cn --log observations.jsonl
python3 revision/monitoring/probe.py downloads --base https://migraine.gdghospital.org.cn --vantage outside-hospital-cn --manifest proj/vue-notus-main/public/release/manifest.json --log observations.jsonl
python3 revision/monitoring/probe.py report --log observations.jsonl
```

首条每五分钟执行一次。下载检查每天执行一次。双点连续 7 天每点预期有 2,016 个五分钟时隙。将实际记录数与预期时隙比较，探针自身停机的时段标为缺测。两处记录合并时先按时间排序。同一节点同一模式避免重叠运行。报告列出观测到的失败起点和随后首次成功的时间，历史根因需比对同一时段的服务日志。管理员用本地保存的日志核对域名解析、TLS、Apache、Django、MariaDB、Neo4j 和限流响应，复测前后记录变更版本。

浏览器检查使用完整修订快照。每日在其中一个观测点运行，保存退出码和时间。

```bash
python3 -m pip install playwright
python3 -m playwright install chromium
python3 revision/monitoring/browser.py https://migraine.gdghospital.org.cn proj/vue-notus-main/public/release/manifest.json
```

医院部署先用同版本的临时目录和测试端口验证，再切换 Apache DocumentRoot 或上游。先在服务环境中设置 Django 密钥、现有数据库账号和 Neo4j 账号。保留旧代码、数据目录及虚拟主机备份作为回滚点。安装受信任证书及中间证书后，使用院外浏览器检查 HTTPS 首页、深链接、三个查询界面和下载；验收通过再将 HTTP 入口重定向至同域 HTTPS。
