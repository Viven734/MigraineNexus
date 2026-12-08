# 在项目账号下发布 MigraineNexus

GitHub CLI 会在临时目录保存本次授权。请在你自己的终端运行，浏览器登录你要用于项目的 GitHub 账号。Zenodo 使用同一个 GitHub 账号登录。这套流程独立于 ChatGPT 插件账号。

## 1. 发布代码

在装有 Git、GitHub CLI 和 Python 3 的电脑上，将 `publish.sh`、`SHA256SUMS`、`MigraineNexus-2026.12-rc1-source.zip` 和 `MigraineNexus-2026.12-rc1-data.zip` 放在同一个目录。在 Linux、macOS 或 Windows 的 Git Bash 中在该目录运行以下命令。

```bash
bash publish.sh .
```

使用 GitHub 官方授权页输入终端显示的一次性授权码。终端会显示 GitHub 返回的用户名，请核对并输入该账号的用户名。确认后脚本创建或重用该账号下的公开 `MigraineNexus` 仓库、上传已校验的源码并创建 `2026.12-rc1` 版本。若同名仓库已有不同源码，脚本会停止并保留仓库历史。[GitHub CLI 登录说明](https://cli.github.com/manual/gh_auth_login)

## 2. 存档数据

脚本打开 Zenodo 上传页。登录后新建数据集记录，上传 `MigraineNexus-2026.12-rc1-data.zip`。以下字段可以直接用于草稿，作者及许可请以项目组确认的信息为准。

| 字段 | 内容 |
| --- | --- |
| Title | MigraineNexus research dataset and evaluation materials, version 2026.12-rc1 |
| Resource type | Dataset |
| Version | `2026.12-rc1` |
| Creators | 按最终投稿稿件的署名及顺序填写，核对作者机构和 ORCID |
| Description | Versioned processed expression matrices, differential-expression results and a literature-derived migraine knowledge graph. The archive includes graph identifiers and PubMed links, cohort robustness analyses and metadata for a prospective evaluation set. Its README documents sources, scope and checksums. |
| Related identifier | 项目 GitHub 版本页 `https://github.com/项目用户名/MigraineNexus/releases/tag/2026.12-rc1` |
| License | 按作者确认的许可填写。数据包的来源和范围见其内附 README。 |

预览并核对文件后从 Zenodo 发布，复制该版本 DOI。用匿名窗口从 GitHub 和 DOI 分别打开文件、下载并对照 `SHA256SUMS`。把两个验证通过的链接写入网站 `public/release/manifest.json` 的 `github` 和 `doi` 字段，并同步到稿件的 Data Availability 与逐条回复。[Zenodo 上传说明](https://help.zenodo.org/docs/deposit/create-new-upload/)

## 3. 医院网站部署

`web-dist.zip` 用于 Apache 静态目录。先在医院有权限的测试环境解包到新的目录，检查根目录 `index.html`、`js/`、`css/` 和 `release/manifest.json`。部署新的 Django 代码时从服务环境取得密钥和数据库连接，使用现有的科学数据与已验证的数据压缩包。确认 Apache 将 `/api/` 代理给 Django，并将 `/geia`、`/neo4j`、`/download` 等前端路径回退到 `index.html`。测试环境通过查询、图谱证据和四包校验后再切换。旧静态目录和后端版本作为回滚点保留。

HTTPS 证书及中间证书请由医院运维安装。先通过外部 HTTPS 应用检查，再切换公开入口的 HTTP 跳转。正式可用性记录从新站上线开始收集。[监测说明](monitoring/README.md)
