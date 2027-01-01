#!/usr/bin/env python3
"""Render original 16:9 vector illustrations for the first 12 scene prompts."""

from __future__ import annotations

import argparse
import csv
import html
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PREVIEW_DIR = ROOT / "output" / "1971_meghna" / "preview_00-01"
WIDTH = 1920
HEIGHT = 1080
STYLE_ANCHOR = "2D editorial documentary illustration"
KARGIL_RE = re.compile(r"\b(?:kargil|tololing|operation\s+vijay)\b", re.IGNORECASE)

PALETTE = {
    "night": "#182d3b",
    "night2": "#314a52",
    "ink": "#263c43",
    "paper": "#e9d8b7",
    "paper_light": "#f4e9d1",
    "sand": "#c5a77b",
    "rust": "#a65f49",
    "river": "#4d8992",
    "river_light": "#78aeb0",
    "leaf": "#82906a",
    "gold": "#d3ad68",
    "cream": "#f6edda",
    "muted": "#9eac9f",
}


def esc(value: str) -> str:
    return html.escape(value, quote=True)


def text(
    x: int,
    y: int,
    value: str,
    size: int = 34,
    fill: str | None = None,
    anchor: str = "start",
    weight: int = 600,
    letter_spacing: int = 0,
) -> str:
    fill = fill or PALETTE["ink"]
    return (
        f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-family="sans-serif" '
        f'font-size="{size}" font-weight="{weight}" letter-spacing="{letter_spacing}" '
        f'fill="{fill}">{esc(value)}</text>'
    )


def scene_art(scene: int) -> str:
    p = PALETTE
    if scene == 1:
        shapes = f"""
        <rect y="560" width="1920" height="520" fill="{p['night2']}"/>
        <path d="M0 770 Q380 690 770 760 T1510 735 T1920 770 V1080 H0Z" fill="{p['sand']}"/>
        <path d="M0 875 Q470 805 930 875 T1920 845" fill="none" stroke="{p['rust']}" stroke-width="36"/>
        <path d="M0 920 Q470 850 930 920 T1920 890" fill="none" stroke="{p['paper_light']}" stroke-width="4" opacity=".8"/>
        <g fill="{p['paper']}">
          <path d="M150 560h100v210H150zM176 500h48v60h-48zM540 600h125v180H540z"/>
          <path d="M900 540h90v235h-90zM920 470h50v70h-50zM1450 590h120v180h-120z"/>
          <path d="M1660 530h70v240h-70zM1678 460h34v70h-34z"/>
        </g>
        <g fill="{p['gold']}">
          <circle cx="200" cy="650" r="8"/><circle cx="600" cy="660" r="8"/>
          <circle cx="945" cy="640" r="8"/><circle cx="1500" cy="650" r="8"/>
        </g>
        <g fill="{p['ink']}">
          <circle cx="410" cy="825" r="14"/><path d="M397 840h26l14 65h-54z"/>
          <circle cx="480" cy="820" r="13"/><path d="M468 834h24l12 66h-48z"/>
          <circle cx="1150" cy="815" r="14"/><path d="M1137 830h26l14 68h-54z"/>
          <circle cx="1220" cy="820" r="13"/><path d="M1208 835h24l12 62h-48z"/>
        </g>
        <path d="M0 0H1920V470Q1440 390 970 455T0 430Z" fill="{p['night']}"/>
        <circle cx="1530" cy="210" r="65" fill="{p['gold']}" opacity=".8"/>
        """
    elif scene == 2:
        shapes = f"""
        <rect width="1920" height="1080" fill="{p['paper']}"/>
        <path d="M300 180 Q640 110 880 205 L1000 300 940 390 1040 470 980 560
        1100 650 1040 760 870 820 740 930 570 850 490 720 380 660 330 520 230 440Z"
        fill="{p['leaf']}" stroke="{p['ink']}" stroke-width="8"/>
        <path d="M710 150 Q780 270 730 380 T770 590 T710 820 M850 220 Q790 360
        910 450 T850 680 T900 870 M470 360 Q590 430 710 420 M520 650 Q650 610
        770 680 M750 390 Q880 370 1000 470" fill="none" stroke="{p['river']}"
        stroke-width="24" stroke-linecap="round"/>
        <path d="M710 150 Q780 270 730 380 T770 590 T710 820" fill="none"
        stroke="{p['river_light']}" stroke-width="8" opacity=".8"/>
        <circle cx="885" cy="560" r="17" fill="{p['rust']}"/>
        <circle cx="885" cy="560" r="37" fill="none" stroke="{p['rust']}" stroke-width="4"/>
        {text(1120, 340, "BENGAL DELTA", 44, p["ink"], letter_spacing=3)}
        {text(1120, 405, "SCHEMATIC MAP", 22, p["rust"], letter_spacing=4)}
        {text(920, 615, "MEGHNA", 27, p["cream"])}
        {text(935, 550, "DHAKA", 25, p["cream"])}
        <path d="M1200 700h350" stroke="{p['river']}" stroke-width="6"/>
        <path d="M1200 750h250" stroke="{p['leaf']}" stroke-width="6"/>
        <circle cx="1215" cy="700" r="10" fill="{p['river']}"/>
        <circle cx="1215" cy="750" r="10" fill="{p['leaf']}"/>
        """
    elif scene == 3:
        shapes = f"""
        <rect width="1920" height="430" fill="{p['night2']}"/>
        <circle cx="1510" cy="190" r="74" fill="{p['gold']}" opacity=".8"/>
        <path d="M0 500 Q360 430 650 510 T1280 495 T1920 520 V1080 H0Z" fill="{p['river']}"/>
        <path d="M0 760 Q320 670 610 745 L720 1080H0Z" fill="{p['leaf']}"/>
        <path d="M1350 680 Q1630 610 1920 700 V1080H1450Z" fill="{p['sand']}"/>
        <path d="M0 735 Q330 655 650 735 M1380 680 Q1650 610 1920 690"
        fill="none" stroke="{p['paper_light']}" stroke-width="10" opacity=".75"/>
        <path d="M790 610 Q1030 575 1230 615 L1190 700 850 700Z" fill="{p['rust']}"/>
        <path d="M835 607l62-92h182l91 92Z" fill="{p['paper']}"/>
        <rect x="920" y="530" width="80" height="65" fill="{p['night2']}"/>
        <rect x="1015" y="530" width="65" height="65" fill="{p['night2']}"/>
        <path d="M750 720l280 40 270-36" fill="none" stroke="{p['gold']}" stroke-width="5" opacity=".8"/>
        <g fill="{p['ink']}">
          <circle cx="930" cy="580" r="12"/><path d="M920 592h20v42h-20z"/>
          <circle cx="1060" cy="580" r="12"/><path d="M1050 592h20v42h-20z"/>
        </g>
        """
    elif scene == 4:
        shapes = f"""
        <rect width="1920" height="1080" fill="{p['night2']}"/>
        <path d="M0 590 Q260 480 530 580T1050 570T1510 520T1920 570V1080H0Z" fill="{p['leaf']}"/>
        <path d="M0 700 Q420 570 820 680T1560 620T1920 650" fill="none" stroke="{p['river']}" stroke-width="120"/>
        <path d="M280 630 L1580 630 L1860 1030 L70 1030Z" fill="{p['ink']}"/>
        <path d="M440 670 L1430 670 L1630 940 L260 940Z" fill="{p['paper_light']}"/>
        <path d="M750 705 Q830 770 790 830T860 900 M1120 700 Q1050 770 1130 820T1080 915"
        fill="none" stroke="{p['river']}" stroke-width="30"/>
        <path d="M560 810 Q850 760 1110 820" fill="none" stroke="{p['rust']}" stroke-width="5" stroke-dasharray="18 15"/>
        <circle cx="1050" cy="800" r="18" fill="{p['rust']}"/>
        <path d="M1460 735l60 98h-120z" fill="{p['gold']}"/>
        {text(960, 1000, "FIELD MAP · RECREATION", 24, p["paper_light"], "middle", 500, 3)}
        """
    elif scene == 5:
        shapes = f"""
        <rect width="1920" height="1080" fill="{p['paper']}"/>
        <g transform="translate(170 230)">
          <rect width="470" height="620" rx="22" fill="{p['paper_light']}" stroke="{p['ink']}" stroke-width="5"/>
          <path d="M60 210 Q160 120 240 210T410 210 M60 270 Q160 180 240 270T410 270"
          fill="none" stroke="{p['river']}" stroke-width="24" stroke-linecap="round"/>
          <path d="M80 420h310" stroke="{p['leaf']}" stroke-width="12"/>
          {text(235, 520, "GEOGRAPHY", 30, p["ink"], "middle", 700, 3)}
        </g>
        <g transform="translate(725 230)">
          <rect width="470" height="620" rx="22" fill="{p['paper_light']}" stroke="{p['ink']}" stroke-width="5"/>
          <path d="M120 275h230l-25 150H145z" fill="{p['sand']}" stroke="{p['ink']}" stroke-width="6"/>
          <path d="M145 260v-70h180v70" fill="none" stroke="{p['rust']}" stroke-width="18"/>
          <circle cx="190" cy="485" r="28" fill="{p['river']}"/><circle cx="285" cy="485" r="28" fill="{p['river']}"/>
          {text(235, 560, "LOGISTICS", 30, p["ink"], "middle", 700, 3)}
        </g>
        <g transform="translate(1280 230)">
          <rect width="470" height="620" rx="22" fill="{p['paper_light']}" stroke="{p['ink']}" stroke-width="5"/>
          <circle cx="235" cy="300" r="130" fill="{p['night2']}"/>
          <path d="M235 175l32 92 96 33-96 32-32 96-32-96-96-32 96-33z" fill="{p['gold']}"/>
          {text(235, 560, "COMMAND", 30, p["ink"], "middle", 700, 3)}
        </g>
        """
    elif scene == 6:
        shapes = f"""
        <rect width="1920" height="1080" fill="{p['night']}"/>
        <path d="M350 150 Q620 100 840 200 L920 350 850 480 970 620 850 760 700 900 520 780 440 640 330 500Z"
        fill="{p['leaf']}" stroke="{p['paper']}" stroke-width="6"/>
        <path d="M650 170 Q720 310 680 430T720 600T650 820 M480 420Q600 480 700 450
        M600 700Q680 640 810 700" fill="none" stroke="{p['river_light']}" stroke-width="22"/>
        <g fill="{p['paper_light']}" stroke="{p['gold']}" stroke-width="4">
          <rect x="1110" y="245" width="490" height="145" rx="18"/>
          <rect x="1110" y="470" width="490" height="145" rx="18"/>
          <rect x="1110" y="695" width="490" height="145" rx="18"/>
        </g>
        <circle cx="1190" cy="317" r="30" fill="{p['river']}"/>
        <path d="M1155 540h70l-35-55z" fill="{p['rust']}"/>
        <rect x="1155" y="740" width="70" height="70" rx="12" fill="{p['leaf']}"/>
        {text(1270, 325, "RIVER SYSTEM", 28, p["ink"], letter_spacing=2)}
        {text(1270, 550, "POLITICAL CONTEXT", 28, p["ink"], letter_spacing=2)}
        {text(1270, 780, "MILITARY CONTEXT", 28, p["ink"], letter_spacing=2)}
        {text(420, 965, "EASTERN THEATER · SCHEMATIC", 23, p["paper"], letter_spacing=3)}
        """
    elif scene == 7:
        shapes = f"""
        <rect width="1920" height="1080" fill="{p['night']}"/>
        <path d="M0 520H1920V1080H0Z" fill="{p['night2']}"/>
        <path d="M210 530V320Q210 110 420 110T630 320V530 M690 530V320Q690 110 900 110T1110 320V530
        M1170 530V320Q1170 110 1380 110T1590 320V530" fill="none" stroke="{p['gold']}" stroke-width="18"/>
        <g fill="{p['ink']}">
          <path d="M270 560h130v80H270zM500 560h130v80H500zM730 560h130v80H730zM960 560h130v80H960zM1190 560h130v80h-130z"/>
          <path d="M230 700h160v65H230zM470 700h160v65H470zM710 700h160v65H710zM950 700h160v65H950zM1190 700h160v65h-160z"/>
        </g>
        <g transform="rotate(-8 1030 850)">
          <rect x="840" y="700" width="680" height="300" rx="12" fill="{p['paper_light']}" stroke="{p['sand']}" stroke-width="8"/>
          <path d="M900 760h560 M900 820h470 M900 880h510" stroke="{p['sand']}" stroke-width="10"/>
          <circle cx="1350" cy="920" r="36" fill="none" stroke="{p['rust']}" stroke-width="8"/>
          <path d="M1325 920l20 20 40-48" fill="none" stroke="{p['rust']}" stroke-width="8"/>
        </g>
        <path d="M120 1020H1800" stroke="{p['gold']}" stroke-width="3" opacity=".5"/>
        """
    elif scene == 8:
        shapes = f"""
        <rect width="1920" height="1080" fill="{p['paper']}"/>
        <path d="M620 190 Q770 120 880 220 L930 360 860 480 950 600 850 770 740 900 640 780 590 620 520 500 570 340Z"
        fill="{p['leaf']}" stroke="{p['ink']}" stroke-width="8"/>
        <path d="M570 330 Q420 270 340 350 L300 450 370 520 500 500Z" fill="{p['rust']}" stroke="{p['ink']}" stroke-width="7"/>
        <path d="M920 170 Q1080 130 1230 230 L1340 340 1270 480 1120 510 980 430Z" fill="{p['rust']}" stroke="{p['ink']}" stroke-width="7"/>
        <path d="M1070 640 Q1210 570 1370 640 L1470 760 1390 870 1190 890 1070 790Z"
        fill="{p['river']}" stroke="{p['ink']}" stroke-width="7"/>
        <path d="M590 540Q790 500 950 540" fill="none" stroke="{p['paper_light']}" stroke-width="8" stroke-dasharray="14 14"/>
        {text(350, 285, "WEST", 28, p["cream"], "middle", 700, 3)}
        {text(1140, 265, "EAST", 28, p["cream"], "middle", 700, 3)}
        {text(720, 580, "INDIA", 36, p["cream"], "middle", 700, 4)}
        {text(1260, 760, "BENGAL DELTA", 22, p["cream"], "middle", 700, 2)}
        {text(1500, 955, "SCHEMATIC · NOT TO SCALE", 22, p["rust"], "middle", 500, 3)}
        """
    elif scene == 9:
        shapes = f"""
        <rect width="1920" height="1080" fill="{p['night2']}"/>
        <rect x="260" y="150" width="1400" height="780" rx="30" fill="{p['paper_light']}" stroke="{p['gold']}" stroke-width="8"/>
        <g transform="rotate(-6 610 545)">
          <rect x="410" y="300" width="380" height="500" rx="12" fill="{p['paper']}" stroke="{p['sand']}" stroke-width="8"/>
          <path d="M480 390h230M480 455h200M480 520h230" stroke="{p['sand']}" stroke-width="12"/>
          <circle cx="510" cy="650" r="28" fill="none" stroke="{p['river']}" stroke-width="8"/>
          <path d="M494 650l14 14 28-34" fill="none" stroke="{p['river']}" stroke-width="8"/>
        </g>
        {text(1120, 330, "1970 ELECTION", 45, p["ink"], "middle", 700, 5)}
        {text(1120, 410, "AWAMI LEAGUE · MAJORITY", 27, p["rust"], "middle", 600, 2)}
        <path d="M900 530h530M900 610h410M900 690h470" stroke="{p['sand']}" stroke-width="18" stroke-linecap="round"/>
        <circle cx="1490" cy="790" r="72" fill="none" stroke="{p['rust']}" stroke-width="9"/>
        <path d="M1450 790l26 26 58-70" fill="none" stroke="{p['rust']}" stroke-width="10"/>
        {text(1120, 835, "SOURCE CHECK · NO SEAT TOTALS SHOWN", 20, p["ink"], "middle", 500, 2)}
        """
    elif scene == 10:
        shapes = f"""
        <rect width="1920" height="1080" fill="{p['night']}"/>
        <path d="M0 520H1920V1080H0Z" fill="{p['night2']}"/>
        <path d="M280 510V330Q280 170 470 170T660 330V510M710 510V330Q710 170 900 170T1090 330V510
        M1140 510V330Q1140 170 1330 170T1520 330V510" fill="none" stroke="{p['sand']}" stroke-width="15"/>
        <g fill="{p['ink']}">
          <path d="M300 550h280v70H300zM680 550h280v70H680zM1060 550h280v70h-280z"/>
          <path d="M250 670h370v60H250zM650 670h370v60H650zM1050 670h370v60h-370z"/>
        </g>
        <rect x="690" y="760" width="750" height="210" rx="10" fill="{p['paper_light']}"/>
        <path d="M760 825h550M760 880h420" stroke="{p['sand']}" stroke-width="13"/>
        <path d="M1340 760l80 80-80 80" fill="none" stroke="{p['rust']}" stroke-width="12"/>
        <circle cx="1510" cy="895" r="22" fill="{p['gold']}"/>
        """
    elif scene == 11:
        shapes = f"""
        <rect width="1920" height="1080" fill="{p['paper']}"/>
        <g transform="rotate(-4 880 530)">
          <rect x="360" y="160" width="1050" height="700" fill="{p['paper_light']}" stroke="{p['sand']}" stroke-width="8"/>
          <path d="M510 300Q710 220 860 340T1180 300M490 470Q710 390 900 500T1240 460
          M510 650Q720 570 900 690T1190 630" fill="none" stroke="{p['river']}" stroke-width="20"/>
          <path d="M530 250L1210 760M1160 240L580 770" stroke="{p['rust']}" stroke-width="4" opacity=".4"/>
          <path d="M680 210v560M920 190v620M1080 200v560" stroke="{p['leaf']}" stroke-width="3" opacity=".55"/>
        </g>
        <g transform="rotate(7 1430 700)">
          <rect x="1320" y="360" width="390" height="500" fill="{p['night2']}" stroke="{p['ink']}" stroke-width="8"/>
          <rect x="1360" y="400" width="310" height="420" fill="{p['paper']}"/>
          <path d="M1400 470h220M1400 520h190M1400 570h220M1400 620h180M1400 670h215"
          stroke="{p['sand']}" stroke-width="12"/>
        </g>
        <circle cx="530" cy="320" r="19" fill="{p['rust']}"/>
        {text(420, 930, "EAST PAKISTAN · SCHEMATIC", 24, p["ink"], letter_spacing=3)}
        """
    else:
        shapes = f"""
        <rect width="1920" height="1080" fill="{p['night']}"/>
        <path d="M0 600H1920V1080H0Z" fill="{p['night2']}"/>
        <path d="M720 1080L880 560H1100L1330 1080Z" fill="{p['ink']}"/>
        <path d="M0 1080L470 650H700L540 1080ZM1920 1080L1450 650H1220L1380 1080Z" fill="{p['night2']}"/>
        <g fill="{p['paper']}">
          <path d="M130 430h230v350H130zM170 350h150v80H170zM390 520h180v270H390z"/>
          <path d="M1430 480h210v330h-210zM1660 370h170v430h-170z"/>
        </g>
        <g fill="{p['gold']}">
          <rect x="195" y="465" width="22" height="90"/><rect x="275" y="465" width="22" height="90"/>
          <rect x="1480" y="520" width="20" height="80"/><rect x="1550" y="520" width="20" height="80"/>
          <rect x="1700" y="435" width="22" height="95"/><rect x="1775" y="435" width="22" height="95"/>
        </g>
        <path d="M840 540l-70 540M1090 540l90 540" stroke="{p['river']}" stroke-width="9" opacity=".7"/>
        <circle cx="960" cy="405" r="92" fill="{p['gold']}" opacity=".65"/>
        <path d="M0 260H1920" stroke="{p['rust']}" stroke-width="2" opacity=".4"/>
        """
    return shapes


def make_svg(scene: int, prompt: str, marker: dict[str, str]) -> str:
    description = prompt.split(".", 1)[0].strip()
    verify = "[VERIFY]" in marker.get("Map_Cue", "")
    verify_badge = ""
    if verify:
        verify_badge = f"""
        <g transform="translate(1570 58)">
          <rect width="260" height="64" rx="14" fill="{PALETTE['rust']}"/>
          {text(130, 43, "[VERIFY]", 25, PALETTE["cream"], "middle", 700, 3)}
        </g>
        """
    headline = {
        1: "A DOCUMENTED HISTORICAL SETTING",
        2: "RIVER NETWORK · SCHEMATIC",
        3: "THE RIVER AS AN OBSTACLE",
        4: "FIELD MAP · RECONSTRUCTION",
        5: "GEOGRAPHY · LOGISTICS · COMMAND",
        6: "THE EASTERN THEATER",
        7: "A POLITICAL CRISIS",
        8: "TWO WINGS · ONE SUBCONTINENT",
        9: "A 1970 ELECTORAL MANDATE",
        10: "NEGOTIATION AT AN IMPASSE",
        11: "CIVIC AND POLITICAL CONTEXT",
        12: "DHAKA · NIGHT",
    }[scene]
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{HEIGHT}" viewBox="0 0 {WIDTH} {HEIGHT}">
    <defs>
      <linearGradient id="wash" x1="0" y1="0" x2="1" y2="1">
        <stop offset="0" stop-color="{PALETTE['paper_light']}" stop-opacity=".16"/>
        <stop offset="1" stop-color="{PALETTE['ink']}" stop-opacity=".06"/>
      </linearGradient>
      <pattern id="grain" width="48" height="48" patternUnits="userSpaceOnUse">
        <circle cx="4" cy="7" r="1.2" fill="{PALETTE['cream']}" opacity=".26"/>
        <circle cx="31" cy="21" r="1" fill="{PALETTE['ink']}" opacity=".2"/>
        <circle cx="17" cy="39" r="1.1" fill="{PALETTE['cream']}" opacity=".18"/>
      </pattern>
    </defs>
    <rect width="{WIDTH}" height="{HEIGHT}" fill="{PALETTE['paper']}"/>
    {scene_art(scene)}
    <rect width="{WIDTH}" height="{HEIGHT}" fill="url(#wash)"/>
    <rect width="{WIDTH}" height="{HEIGHT}" fill="url(#grain)" opacity=".42"/>
    <path d="M80 70H1840M80 1010H1840" stroke="{PALETTE['cream']}" stroke-width="2" opacity=".55"/>
    {text(95, 125, headline, 24, PALETTE['cream'], weight=700, letter_spacing=4)}
    {verify_badge}
    <title>{esc(description)}</title>
    <desc>Original stylized 2D editorial illustration based on scene prompt {scene:03}; not archival footage and not an authoritative historical map.</desc>
    </svg>"""


def load_inputs(prompts_path: Path, markers_path: Path, count: int) -> tuple[list[str], list[dict[str, str]]]:
    if not prompts_path.is_file():
        raise FileNotFoundError(f"Image prompt file not found: {prompts_path}")
    prompts = []
    for line in prompts_path.read_text(encoding="utf-8-sig").splitlines():
        match = re.match(r"^\s*\d{3}\.\s*(.*)$", line)
        if match:
            prompts.append(match.group(1).strip())
    with markers_path.open(encoding="utf-8-sig", newline="") as handle:
        markers = list(csv.DictReader(handle))
    if count < 1 or len(prompts) < count or len(markers) < count:
        raise ValueError(f"Need {count} prompt and marker rows to generate preview art.")
    if any(KARGIL_RE.search(value) for value in prompts[:count]):
        raise ValueError("Kargil-related prompt found in requested scene range.")
    if any(KARGIL_RE.search(",".join(row.values())) for row in markers[:count]):
        raise ValueError("Kargil-related marker row found in requested scene range.")
    for index, prompt in enumerate(prompts[:count], start=1):
        if STYLE_ANCHOR not in prompt:
            raise ValueError(f"Scene {index:03} prompt is missing the required style anchor.")
    return prompts[:count], markers[:count]


def generate(
    prompts_path: Path,
    markers_path: Path,
    output_dir: Path,
    chrome: str,
    count: int,
) -> list[Path]:
    prompts, markers = load_inputs(prompts_path, markers_path, count)
    if shutil.which(chrome) is None:
        raise FileNotFoundError(f"Chrome executable not found: {chrome}")
    output_dir.mkdir(parents=True, exist_ok=True)
    created = []
    with tempfile.TemporaryDirectory(prefix="meghna-vector-art-") as temp_dir:
        temp = Path(temp_dir)
        for index, (prompt, marker) in enumerate(zip(prompts, markers), start=1):
            svg_path = temp / f"{index:03}.svg"
            png_path = output_dir / f"{index:03}.png"
            svg_path.write_text(make_svg(index, prompt, marker), encoding="utf-8")
            subprocess.run(
                [
                    chrome,
                    "--headless",
                    "--no-sandbox",
                    "--disable-gpu",
                    "--disable-dev-shm-usage",
                    "--hide-scrollbars",
                    f"--screenshot={png_path}",
                    f"--window-size={WIDTH},{HEIGHT}",
                    svg_path.resolve().as_uri(),
                ],
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            header = png_path.read_bytes()[:24]
            if header[:8] != b"\x89PNG\r\n\x1a\n":
                raise RuntimeError(f"Invalid PNG created: {png_path}")
            import struct

            if struct.unpack(">II", header[16:24]) != (WIDTH, HEIGHT):
                raise RuntimeError(f"PNG has unexpected dimensions: {png_path}")
            created.append(png_path)
    return created


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prompts", type=Path, default=PREVIEW_DIR / "image_prompts.txt")
    parser.add_argument("--markers-csv", type=Path, default=PREVIEW_DIR / "marcus_markers.csv")
    parser.add_argument("--output-dir", type=Path, default=PREVIEW_DIR / "images")
    parser.add_argument("--count", type=int, default=12)
    parser.add_argument("--chrome", default=shutil.which("google-chrome") or "google-chrome")
    args = parser.parse_args()
    try:
        images = generate(args.prompts, args.markers_csv, args.output_dir, args.chrome, args.count)
    except (OSError, ValueError, RuntimeError, subprocess.CalledProcessError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    print(f"Rendered {len(images)} original 2D vector illustrations at {WIDTH}x{HEIGHT} into {args.output_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
