"""Update the README and SVGs from the configured competitive programming accounts."""

import json
import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path

PLATFORMS = (("codeforces", "cf"), ("atcoder", "atcoder"))
HANDLE = "HelloMySweetSy"
START = "<!-- XCPC-TRAINING-STATS:START -->"
END = "<!-- XCPC-TRAINING-STATS:END -->"
SVG = "{http://www.w3.org/2000/svg}svg"
ROOT = Path(__file__).resolve().parents[1]


def xcpc(*args):
    result = subprocess.run(
        ["xcpc", *args],
        cwd=ROOT,
        check=True,
        stdout=subprocess.PIPE,
        encoding="utf-8",
    )
    if "--json" in args:
        return json.loads(result.stdout)
    print(result.stdout.strip(), flush=True)


def render_svg(platform, tool, *inputs):
    result = xcpc(
        "tool", "run", f"profile-card:{tool}",
        "--input", f"platform={platform}",
        "--input", f"handle={HANDLE}",
        *inputs, "--json",
    )
    for block in result["blocks"]:
        if block["type"] == "svg":
            svg = block["svg"]
            if ET.fromstring(svg).tag == SVG:
                return svg.rstrip() + "\n"
    raise ValueError(f"{platform}: {tool} did not return valid SVG")


def training_markdown(dashboard):
    if not dashboard["ok"]:
        raise ValueError("The training dashboard returned ok=false")

    kpi = dashboard["kpi"]
    lines = [
        "| 累计 AC | 近 30 天 AC | 近 7 天 AC | 当前连击 | 最长连击 |",
        "| ---: | ---: | ---: | ---: | ---: |",
        f"| {kpi['total_ac']:,} | {kpi['month_ac']:,} | {kpi['week_ac']:,} | "
        f"{kpi['streak_days']} 天 | {kpi['longest_streak_days']} 天 |",
    ]

    buckets = [bucket for bucket in dashboard["difficulty_buckets"] if bucket["ac_count"]]
    if buckets:
        lines.extend([
            "", "### 近 30 天难度分布", "",
            "| 统一 Rating | AC 数 |", "| --- | ---: |",
        ])
        for bucket in buckets:
            lines.append(f"| {bucket['label']} | {bucket['ac_count']:,} |")

    tags = dashboard["tag_distribution"][:8]
    if tags:
        lines.extend([
            "", "### 近 30 天高频算法标签", "",
            "| 标签 | AC 数 | 平均 Rating |", "| --- | ---: | ---: |",
        ])
        for tag in tags:
            rating = tag["avg_rating"]
            lines.append(
                f"| {tag['tag']} | {tag['ac_count']:,} | "
                f"{rating if rating is not None else '—'} |"
            )

    return "\n".join(lines)


def main():
    readme_path = ROOT / "README.md"
    readme = readme_path.read_text(encoding="utf-8")
    before, after_start = readme.split(START, 1)
    _, after = after_start.split(END, 1)

    for platform, _ in PLATFORMS:
        xcpc("sync", "handle", platform, HANDLE)
    xcpc("sync")
    stats = training_markdown(xcpc("training", "dashboard", "--window", "30d", "--json"))

    assets = {}
    for platform, prefix in PLATFORMS:
        assets[f"{prefix}-badge-flat.svg"] = render_svg(
            platform, "render_badge", "--input", "style=flat", "--input", "refresh=true",
        )
        assets[f"{prefix}-badge.svg"] = render_svg(
            platform, "render_badge", "--input", "style=for-the-badge",
        )
        assets[f"{prefix}-card.svg"] = render_svg(
            platform, "render_card", "--input", "show_timestamp=false",
        )

    asset_dir = ROOT / "assets"
    asset_dir.mkdir(exist_ok=True)
    for name, svg in assets.items():
        (asset_dir / name).write_text(svg, encoding="utf-8", newline="\n")
    updated = f"{before}{START}\n{stats}\n{END}{after}"
    readme_path.write_text(updated, encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
