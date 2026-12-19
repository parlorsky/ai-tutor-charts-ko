"""Rebuild the two Korean charts or check the published files offline."""
import argparse
import csv
from fractions import Fraction
from pathlib import Path
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parent
FONT = "Apple SD Gothic Neo,Malgun Gothic,Noto Sans CJK KR,Noto Sans KR,sans-serif"
NAVY, TEAL, CORAL = "#162c43", "#036c72", "#b34835"
CASES = {
    "A": ("모의시험 합격률", [("A1", 0, 100, 25), ("A2", 70, 100, 5)]),
    "B": ("신청서 반려율", [("B", 20, 40, 5)]),
}


def load():
    groups = {key: [] for key in CASES}
    with (ROOT / "data.csv").open(encoding="utf-8", newline="") as table:
        for row in csv.DictReader(table):
            n, total = int(row["events"]), int(row["total"])
            if not 0 < n <= total:
                raise ValueError(row)
            groups[row["case"]].append((row["label"], n, total, Fraction(100*n, total)))
    return groups


def label(parent, x, y, s, size=20, color=NAVY, anchor="middle", weight="500"):
    ET.SubElement(parent, "text", x=str(x), y=str(y), fill=color, **{
        "text-anchor": anchor, "font-size": str(size), "font-weight": weight
    }).text = s


def draw(key, rows):
    name, views = CASES[key]
    width = 464 * len(views) + 32
    svg = ET.Element("svg", xmlns="http://www.w3.org/2000/svg", width=str(width),
                     height="486", viewBox=f"0 0 {width} 486", role="img",
                     **{"aria-labelledby": "title desc", "font-family": FONT,
                        "xml:lang": "ko"})
    ET.SubElement(svg, "title", id="title").text = name + " · 가상 자료"
    ET.SubElement(svg, "desc", id="desc").text = " ".join(
        [f"{k} 세로축 {lo}%~{hi}%." for k, lo, hi, _ in views]
        + [f"{t} 전체 {d} 중 {n}, {p}%." for t, n, d, p in rows]
    )
    ET.SubElement(svg, "rect", width=str(width), height="486", fill="#edf3f6", rx="20")
    label(svg, 32, 45, name, 27, anchor="start", weight="700")
    label(svg, width-32, 43, "가상 자료", 17, "#40556b", "end")
    for j, (panel, low, high, step) in enumerate(views):
        group = ET.SubElement(svg, "g", transform=f"translate({24+464*j} 0)")
        ET.SubElement(group, "rect", y="70", width="448", height="394", fill="white", rx="14")
        label(group, 24, 107, panel, 24, TEAL, "start", "700")
        label(group, 422, 106, f"세로축  {low}–{high}%", 18, "#415770", "end")
        scale = Fraction(240, high-low)
        for v in range(low, high+1, step):
            y = 376 - (v-low) * scale
            label(group, 75, y+6, f"{v}%", 17, "#415770", "end")
            ET.SubElement(group, "line", x1="88", x2="422", y1=str(y), y2=str(y),
                          stroke="#718599" if v == 0 else "#d2dee5", **{"stroke-width": "1.5"})
        for col, (t, n, d, p) in enumerate(rows):
            h = (p-low)*scale
            if not 0 < h <= 240 or h.denominator != 1 or p.denominator != 1:
                raise ValueError("These plots require visible integer heights and rates")
            x = 172 + 162*col
            color = [TEAL, CORAL][col]
            ET.SubElement(group, "rect", id=f"{panel}-{col}", x=str(x-49), width="98",
                          y=str(376-h), height=str(h), fill=color)
            ET.SubElement(group, "rect", x=str(x-35), y=str(343-h), width="70",
                          height="31", fill="white")
            label(group, x, 366-h, f"{p}%", 22, color, weight="700")
            label(group, x, 408, t, 20, weight="700")
            label(group, x, 438, f"{n} / {d}", 17, "#40556b")
    ET.indent(svg)
    return ET.tostring(svg, encoding="unicode") + "\n"


def verify(key, rows, source):
    # Independent reference values for the Korean answer key.
    (first, n1, d1, a), (second, n2, d2, b) = rows
    if (d1, d2) != {"A": (200, 200), "B": (200, 300)}[key]:
        raise ValueError(f"{key}: populations disagree with the answer key")
    delta = (b-a, (b/a-1)*100, (Fraction(n2, n1)-1)*100)
    if (first, second, a, b, *delta) != {
        "A": ("1차", "2차", 75, 90, 15, 20, 20),
        "B": ("3월", "4월", 30, 24, -6, -20, 20),
    }[key]:
        raise ValueError(f"{key}: data disagree with the answer key")
    svg = ET.fromstring(source)
    for panel, *_ in CASES[key][1]:
        bars = [svg.find(f".//*[@id='{panel}-{i}']") for i in range(2)]
        heights = [int(b.get("height")) for b in bars]
        if heights != {"A1": [180, 216], "A2": [40, 160], "B": [120, 48]}[panel]:
            raise ValueError(f"{panel}: bar heights disagree")
        if any(int(bar.get("y"))+height != 376 for bar, height in zip(bars, heights)):
            raise ValueError(f"{panel}: bar base shifted")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="regenerate SVGs")
    write = parser.parse_args().write
    for key, rows in load().items():
        file = ROOT / f"{key}.svg"
        expected = draw(key, rows)
        verify(key, rows, expected)
        if write:
            file.write_text(expected, encoding="utf-8")
        if file.read_text(encoding="utf-8") != expected:
            raise SystemExit(f"{file.name}: mismatch. Check edits before using --write.")
        print(f"{key}: OK")


if __name__ == "__main__":
    main()
