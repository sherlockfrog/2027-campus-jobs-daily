# GitHub 全自动日更校招仓库部署指南（10 分钟搞定，长期 0 维护）

这个仓库会自动抓住 **GitHub + 百度/Google 搜索** 里搜 `2027秋招汇总表`、`央国企校招`、`实习汇总` 的精准应届生，且 **GitHub README 支持直接点击你的代理外链**。

## 部署步骤

1. 在 GitHub 新建一个公开仓库（建议高搜索量命名，例如：`2027-campus-jobs-daily` 或 `2027-qiuzhao-chunzhao-jobs`）。
2. 在仓库的 **Description** 和 **Topics** 填入关键词：`2027秋招`, `春招`, `校招汇总表`, `央国企`, `实习`, `campus-recruitment`。
3. 设置你的专属代理链接变量：
   - 打开仓库页面 → **Settings** → **Secrets and variables** → **Actions** → 切换到 **Variables** 标签 → 点击 **New repository variable**
   - Name 填：`AFFILIATE_URL`
   - Value 填：你朋友给你的完整代理推广链接（例如 `https://www.givemeoc.com/?ref=xxx`）
4. 开启 Actions 写入权限：
   - **Settings** → **Actions** → **General** → **Workflow permissions**
   - 选择 **Read and write permissions** → 保存。
5. 将本 `github_repo_template/` 目录内的全部文件推到你的新仓库根目录：
   ```bash
   cd D:\素材\抖音\oc_growth_engine\github_repo_template
   git init
   git add .
   git commit -m "init: 2027 campus jobs daily tracker"
   git branch -M main
   git remote add origin https://github.com/你的用户名/2027-campus-jobs-daily.git
   git push -u origin main
   ```
6. 推上去后，进仓库 **Actions** 页面 → 点 **Daily Campus Jobs Auto Update** → 点一次 **Run workflow** 验证绿色通过即可！之后每天 08:30 和 18:30 会自动更新。
7. 记得把你的仓库名 `你的用户名/2027-campus-jobs-daily` 回填到 `oc_growth_engine/config.env` 的 `GITHUB_REPO_NAME` 中。
