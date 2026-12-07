# PS5 Payload Manager — 自定义仓库源

给 [ps5-payload-manager](https://github.com/itsPLK/ps5-payload-manager) 提供的一个第三方 payload 目录（catalog）。
包含以下 payload，并由 GitHub Actions 每天自动抓取各上游仓库的最新 Release 刷新版本 / 下载链接 / SHA-256，
所以在管理器里会自然提示"有更新"并可软件内升级：

- Kstuff NG (p2k fork) — Pharaoh2k/kstuff-ng-p2k
- Kstuff NG (upstream) — EchoStretch/kstuff-ng
- ShadowMountPlus — drakmor/ShadowMountPlus
- nanoDNS — drakmor/nanoDNS
- Kraken Mount — quer3q/kraken-mount
- OnionHEN — aydencharles/onionHEN
- PrefBar — X1NONs/PrefBar
- OmniPad-CE — jpemendonca/OmniPad-CE
- WebKit Autoloader (一次性安装器) — itsPLK/ps5-webkit-autoloader

> `ps5-payload-manager` 本身**没有**加入：按官方规范，自定义源会隐藏管理器自身并拒绝从其安装，管理器更新只走官方仓库。

## 文件说明

| 文件 | 作用 |
|---|---|
| `payloads.json` | 真正的目录文件，**就是这个的 raw 链接填进管理器**。平时不用手动改，CI 自动刷新。顶层含 `icons_url`，每条含稳定 `icon_key`。 |
| `icons.json` | 图标库（复刻官方写法）：每个 `icon_key` 对应一张 base64 的 PNG/JPEG/SVG logo。6 个复用官方原图，3 个（kstuff-ng-p2k / kraken-mount / OmniPad-CE）取自各项目官方 logo。 |
| `sources.json` | 你想增删 payload 或改名称/描述/分类时，**只改这个**。每条的 `icon_key` 是稳定值，CI 重建时会保留。 |
| `scripts/build_catalog.py` | 读取 `sources.json`，查各仓库最新 release，重写 `payloads.json`。 |
| `.github/workflows/update-payloads.yml` | 每天定时 + 手动触发运行上面的脚本并提交。 |

## 第一次部署（新建仓库）

1. **找到你的 owner（用户名）**：打开 https://github.com ，点右上角你的头像 → **Your profile**。浏览器地址栏 `https://github.com/XXXXX` 里的 `XXXXX` 就是你的 owner。

2. **新建仓库**：GitHub 右上 **+ → New repository**。
   - Repository name：填 `ps5-payloads`（可自定义）。
   - 选 **Public**。
   - 勾选 **Add a README file**。
   - Create repository。

3. **上传这些文件**：在仓库页 **Add file → Upload files**，把本目录下的
   `payloads.json`、`sources.json`、`icons.json`、`scripts/build_catalog.py`、`.github/workflows/update-payloads.yml`
   拖进去提交（保持 `scripts/` 和 `.github/workflows/` 的层级）。
   （或本地用 git push，见下。）

4. **开启 Actions**：仓库 **Settings → Actions → General**，"Workflow permissions" 选 **Read and write permissions**（脚本需要写回 payloads.json）。保存。

5. **首次刷新**：仓库 **Actions → Update Payload Catalog → Run workflow**（手动触发一次）。跑完 `payloads.json` 里所有条目的 checksum / 日期都会被自动补全。
   - 即使不手动跑，`payloads.json` 已经带正确的版本和链接，源现在就能用；定时任务会在每天自动维护。

## 在管理器里添加源

把下面链接填进管理器 **Settings → Manage Sources → Add Source**：

```
https://raw.githubusercontent.com/Juzi1ng/ps5-payloads/main/payloads.json
```

添加后，管理器会校验并加载该源。以后上游发新版，等 CI 跑完（或手动 Run workflow），
在管理器里对应 payload 上就会出现更新，可直接软件内升级。

## 以后怎么增删 payload

只编辑 `sources.json` 里 `payloads` 数组的条目，字段含义：

- `id`：稳定标识（尽量别改，收藏/自动加载依赖它）。
- `repo`：`作者/仓库名`。
- `asset_match`：用正则从 release 资产里挑出真正的 payload 文件。
  注意像 nanoDNS 有 `nanodns.elf` 和 `nanodns-ps4.elf`，正则要能唯一命中。
- 其余 `name/category/author/description/source/details_url` 是展示信息。

改完提交 push，CI 下次运行会自动重建 `payloads.json`（也可手动 Run workflow 立即生效）。

## 可选：用本地 git 代替网页上传

```bash
git clone https://github.com/Juzi1ng/ps5-payloads.git
cd ps5-payloads
# 把 payloads.json、sources.json、scripts/、.github/ 放进来
git add .
git commit -m "add custom payload catalog"
git push
```
