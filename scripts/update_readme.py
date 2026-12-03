"""Standalone GitHub Actions updater: scrapes givemeoc.com and renders SEO-rich README.md."""

from __future__ import annotations

import json
import os
import re
import time
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Any

import requests
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parent.parent
DATA_FILE = ROOT / "data" / "jobs.json"
README_FILE = ROOT / "README.md"

BASE_URL = "https://www.givemeoc.com/"
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
    ),
    "Referer": BASE_URL,
}
BJT = timezone(timedelta(hours=8))


def clean(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "").strip())


def md_cell(text: str, max_len: int = 28) -> str:
    s = clean(text).replace("|", "/")
    if len(s) > max_len:
        s = s[: max_len - 1] + "…"
    return s or "-"


def parse_date(s: str) -> datetime | None:
    m = re.search(r"(\d{4})-(\d{1,2})-(\d{1,2})", s or "")
    if not m:
        return None
    try:
        return datetime(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    except ValueError:
        return None


def scrape_pages(max_pages: int = 5) -> list[dict[str, Any]]:
    now_bjt = datetime.now(BJT).replace(tzinfo=None)
    items: list[dict[str, Any]] = []
    seen: set[tuple[str, str, str]] = set()

    for page in range(1, max_pages + 1):
        url = BASE_URL if page == 1 else f"{BASE_URL}?paged={page}"
        resp = requests.get(url, headers=HEADERS, timeout=15)
        resp.raise_for_status()
        soup = BeautifulSoup(resp.text, "html.parser")
        table = soup.find("table")
        if not table:
            break

        for row in table.find_all("tr")[1:]:
            cols = row.find_all("td")
            if len(cols) < 11:
                continue
            name = clean(cols[0].get_text())
            if not name or name in {"公司名称", "-"} or "测试研究院" in name:
                continue
            comp_type = clean(cols[1].get_text()) or "企业"
            industry = clean(cols[2].get_text())
            recruit = clean(cols[3].get_text()) or "校招"
            cohort = clean(cols[4].get_text())
            cities = clean(cols[5].get_text()) or "全国"
            if "镜像城市" in cities:
                continue
            positions = clean(cols[6].get_text()) or "多岗位"
            update_date = clean(cols[8].get_text())
            deadline = clean(cols[9].get_text()) or "招满为止"

            dl_dt = parse_date(deadline)
            days_left = (dl_dt.date() - now_bjt.date()).days if dl_dt else None
            if days_left is not None and days_left < 0:
                continue

            key = (name, recruit, update_date)
            if key in seen:
                continue
            seen.add(key)

            items.append(
                {
                    "name": name,
                    "comp_type": comp_type,
                    "industry": industry,
                    "recruit": recruit,
                    "cohort": cohort,
                    "cities": cities,
                    "positions": positions,
                    "update_date": update_date,
                    "deadline": deadline,
                    "days_left": days_left,
                }
            )
        if page < max_pages:
            time.sleep(1.0)
    return items


def build_table(rows: list[dict[str, Any]], affiliate_url: str, limit: int = 20) -> str:
    if not rows:
        return "_暂无满足该分类的近期条目，请点击上方完整汇总表实时查看。_\n"
    lines = [
        "| 公司名称 | 类型 / 届别 | 招聘性质 | 工作地点 | 热招岗位预览 | 投递截止 | 官方直投 & 笔试情况 |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ]
    for r in rows[:limit]:
        dl = r["deadline"]
        if r["days_left"] is not None and r["days_left"] <= 7:
            dl = f"🔥 {dl} (剩{r['days_left']}天)"
        type_cohort = f"{r['comp_type']} · {r['cohort']}" if r["cohort"] else r["comp_type"]
        lines.append(
            f"| **{md_cell(r['name'], 22)}** | {md_cell(type_cohort, 16)} | {md_cell(r['recruit'], 10)} "
            f"| {md_cell(r['cities'], 16)} | {md_cell(r['positions'], 24)} | {md_cell(dl, 18)} "
            f"| [直投入口 & 笔试情况 →]({affiliate_url}) |"
        )
    return "\n".join(lines) + "\n"


def render_readme(jobs: list[dict[str, Any]], affiliate_url: str) -> str:
    now_str = datetime.now(BJT).strftime("%Y-%m-%d %H:%M (北京时间)")
    today_str = datetime.now(BJT).strftime("%Y-%m-%d")

    urgent = sorted(
        [j for j in jobs if j["days_left"] is not None and 0 <= j["days_left"] <= 14],
        key=lambda x: x["days_left"],
    )
    state_owned = [
        j for j in jobs
        if any(k in (j["comp_type"] + j["industry"]) for k in ("央国企", "银行", "事业单位", "国企", "央企"))
    ]
    intern_patch = [
        j for j in jobs
        if any(k in j["recruit"] for k in ("补录", "实习", "提前批"))
    ]
    today_count = sum(1 for j in jobs if j["update_date"] == today_str)

    parts = [
        "# 🚀 2027届秋招 / 春招 / 央国企 / 实习每日汇总表（GitHub 自动更新）",
        "",
        f"> **最后更新时间**：`{now_str}` ｜ **今日新更**：`{today_count}` 家 ｜ **近几页有效收录**：`{len(jobs)}` 家",
        ">",
        "> 💡 本仓库每天 08:30、18:30 通过 GitHub Actions 自动同步最新校招与实习信息，点击右下角 **Star ⭐** 防止迷路！",
        "",
        "## 🔥 一键解锁完整版实时总表 & 求职效率神器",
        "",
        f"👉 **[点击直达：每日实时校招完整汇总表 + 官方直投通道 + 笔试标记 + AI全自动填简历]({affiliate_url})**",
        "",
        "- **100% 官方溯源**：直达企业官网 / 官方校招公众号，拒绝中介二手消息",
        "- **高维筛选 + 进度看板**：按央国企/银行/外企、届别、城市、是否需要笔试一键筛选，替代笨重 Excel",
        "- **AI 求职神器**：支持 **AI 简历全自动一键填写网申** + 笔试面试资料包",
        "",
        "---",
        "",
        "## ⏰ 一、14天内即将截止（抓紧捡漏）",
        "",
        build_table(urgent, affiliate_url, limit=18),
        "## 🏛️ 二、央国企 / 银行 / 事业单位精选",
        "",
        build_table(state_owned, affiliate_url, limit=25),
        "## ⚡ 三、补录 / 提前批 / 实习通道",
        "",
        build_table(intern_patch, affiliate_url, limit=20),
        "## 📋 四、最新全行业校招速览",
        "",
        build_table(jobs, affiliate_url, limit=30),
        "---",
        "",
        f"📌 **查看全网完整上万家企业校招表与直投链接**：[{affiliate_url}]({affiliate_url})",
    ]
    return "\n".join(parts) + "\n"


def main() -> None:
    affiliate_url = os.getenv("AFFILIATE_URL", "").strip() or "https://www.givemeoc.com/?ref=YOUR_CODE"
    jobs = scrape_pages(max_pages=5)
    DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
    DATA_FILE.write_text(json.dumps(jobs, ensure_ascii=False, indent=2), encoding="utf-8")
    README_FILE.write_text(render_readme(jobs, affiliate_url), encoding="utf-8")
    print(f"Updated README.md with {len(jobs)} jobs (AFFILIATE_URL={affiliate_url})")


if __name__ == "__main__":
    main()
