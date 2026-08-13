#!/usr/bin/env python3
"""
Generate a data infographic (bar, line, or stat-callout chart) from JSON input.

Usage:
    python tools/generate_infographic.py --input chart_spec.json --output .tmp/chart.png

Input JSON schema:
{
  "type": "bar" | "line" | "stat_grid",
  "title": "Chart title",
  "subtitle": "Optional subtitle / source line",
  "labels": ["Q1", "Q2", "Q3"],          # bar/line only
  "series": [{"name": "Revenue", "values": [10, 20, 30]}],  # bar/line only
  "stats": [{"label": "Users", "value": "1.2M", "delta": "+14%"}],  # stat_grid only
  "source": "Source: example.com, 2026"
}
"""

import argparse
import json
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

# Brand-neutral palette (swap for your own brand colors).
COLORS = ["#4C6EF5", "#12B886", "#F59F00", "#E8590C", "#7048E8", "#1098AD"]
BG = "#FFFFFF"
TEXT = "#1A1A1A"
MUTED = "#6B7280"
GRID = "#E5E7EB"


def style_axes(ax):
    ax.set_facecolor(BG)
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)
    for spine in ("left", "bottom"):
        ax.spines[spine].set_color(GRID)
    ax.tick_params(colors=MUTED, labelsize=10)
    ax.grid(axis="y", color=GRID, linewidth=0.8, zorder=0)
    ax.set_axisbelow(True)


def render_bar(ax, spec):
    labels = spec["labels"]
    series = spec["series"]
    n = len(series)
    width = 0.8 / max(n, 1)
    x = range(len(labels))
    for i, s in enumerate(series):
        offset = (i - (n - 1) / 2) * width
        xs = [xi + offset for xi in x]
        ax.bar(xs, s["values"], width=width, label=s["name"],
               color=COLORS[i % len(COLORS)], zorder=3)
    ax.set_xticks(list(x))
    ax.set_xticklabels(labels)
    if n > 1:
        ax.legend(frameon=False, labelcolor=TEXT, fontsize=10)
    style_axes(ax)


def render_line(ax, spec):
    labels = spec["labels"]
    series = spec["series"]
    x = range(len(labels))
    for i, s in enumerate(series):
        ax.plot(x, s["values"], marker="o", linewidth=2.5,
                color=COLORS[i % len(COLORS)], label=s["name"], zorder=3)
    ax.set_xticks(list(x))
    ax.set_xticklabels(labels)
    if len(series) > 1:
        ax.legend(frameon=False, labelcolor=TEXT, fontsize=10)
    style_axes(ax)


def render_stat_grid(fig, spec):
    stats = spec["stats"]
    n = len(stats)
    cols = min(n, 4)
    rows = (n + cols - 1) // cols
    fig.set_size_inches(3 * cols, 2.2 * rows + 1)
    for i, stat in enumerate(stats):
        ax = fig.add_subplot(rows, cols, i + 1)
        ax.axis("off")
        color = COLORS[i % len(COLORS)]
        ax.text(0.5, 0.62, stat["value"], ha="center", va="center",
                fontsize=30, fontweight="bold", color=color, transform=ax.transAxes)
        ax.text(0.5, 0.30, stat["label"], ha="center", va="center",
                fontsize=12, color=TEXT, transform=ax.transAxes)
        delta = stat.get("delta")
        if delta:
            ax.text(0.5, 0.08, delta, ha="center", va="center",
                    fontsize=11, color=MUTED, transform=ax.transAxes)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, help="Path to chart spec JSON")
    parser.add_argument("--output", required=True, help="Path to write PNG")
    args = parser.parse_args()

    with open(args.input) as f:
        spec = json.load(f)

    chart_type = spec.get("type")
    if chart_type not in ("bar", "line", "stat_grid"):
        print(f"Unsupported chart type: {chart_type!r}. Must be bar, line, or stat_grid.", file=sys.stderr)
        sys.exit(1)

    fig = plt.figure(figsize=(8, 5), dpi=200, facecolor=BG)

    if chart_type == "stat_grid":
        render_stat_grid(fig, spec)
        fig.subplots_adjust(top=0.78, bottom=0.08)
        title_y, subtitle_y = 0.97, 0.87
    else:
        ax = fig.add_subplot(111)
        if chart_type == "bar":
            render_bar(ax, spec)
        else:
            render_line(ax, spec)
        fig.subplots_adjust(top=0.82, bottom=0.15)
        title_y, subtitle_y = 0.98, 0.90

    if spec.get("title"):
        fig.suptitle(spec["title"], fontsize=16, fontweight="bold", color=TEXT, y=title_y)
    if spec.get("subtitle"):
        fig.text(0.5, subtitle_y, spec["subtitle"], ha="center", fontsize=11, color=MUTED)
    if spec.get("source"):
        fig.text(0.02, 0.02, spec["source"], fontsize=8, color=MUTED)

    fig.savefig(args.output, facecolor=BG, bbox_inches="tight")
    print(f"Wrote {args.output}")


if __name__ == "__main__":
    main()
