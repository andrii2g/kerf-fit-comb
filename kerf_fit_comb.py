"""Generate a six-slot laser-cut coupon using millimetre coordinates."""

import argparse
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path
from xml.etree import ElementTree as ET


KERF = Decimal("0.20")
DRAWN_TAB_WIDTH = Decimal("10.00")
TARGET_CLEARANCES = tuple(
    Decimal(value) for value in ("-0.10", "0.00", "0.10", "0.20", "0.30", "0.40")
)

COMB_X, COMB_Y = 4, 4
COMB_WIDTH, COMB_HEIGHT = 90, 24
FIRST_SLOT_CENTER, SLOT_PITCH, SLOT_DEPTH = 14, 14, 8
KEY_X, KEY_Y = 104, 4
GRIP_WIDTH, GRIP_DEPTH, TONGUE_LENGTH = 20, 10, 6
CUT_WIDTH, CUT_HEIGHT = 128, 32
SVG_NAMESPACE = "http://www.w3.org/2000/svg"


@dataclass(frozen=True)
class Slot:
    center_x: int
    drawn_width: Decimal


def cut_tab_width(drawn_width: Decimal, kerf: Decimal) -> Decimal:
    return drawn_width - kerf


def cut_slot_width(drawn_width: Decimal, kerf: Decimal) -> Decimal:
    return drawn_width + kerf


def build_slots() -> tuple[Slot, ...]:
    finished_tab = cut_tab_width(DRAWN_TAB_WIDTH, KERF)
    return tuple(
        Slot(FIRST_SLOT_CENTER + index * SLOT_PITCH, finished_tab + clearance - KERF)
        for index, clearance in enumerate(TARGET_CLEARANCES)
    )


def comb_path(slots: tuple[Slot, ...]) -> str:
    commands = [f"M {COMB_X} {COMB_Y}"]
    for slot in slots:
        half_width = slot.drawn_width / 2
        commands.extend(
            (
                f"H {slot.center_x - half_width:f}",
                f"V {COMB_Y + SLOT_DEPTH}",
                f"H {slot.center_x + half_width:f}",
                f"V {COMB_Y}",
            )
        )

    commands.extend(
        (f"H {COMB_X + COMB_WIDTH}", f"V {COMB_Y + COMB_HEIGHT}", f"H {COMB_X}", "Z")
    )
    return " ".join(commands)


def key_path() -> str:
    left_shoulder = KEY_X + (GRIP_WIDTH - DRAWN_TAB_WIDTH) / 2
    right_shoulder = left_shoulder + DRAWN_TAB_WIDTH
    shoulder_y = KEY_Y + TONGUE_LENGTH
    return (
        f"M {KEY_X} {shoulder_y} H {left_shoulder:f} V {KEY_Y} H {right_shoulder:f} "
        f"V {shoulder_y} H {KEY_X + GRIP_WIDTH} V {shoulder_y + GRIP_DEPTH} H {KEY_X} Z"
    )


def svg_document(width: int, height: int) -> ET.Element:
    return ET.Element(
        "svg",
        xmlns=SVG_NAMESPACE,
        width=f"{width}mm",
        height=f"{height}mm",
        viewBox=f"0 0 {width} {height}",
    )


def cut_svg(paths: dict[str, str]) -> ET.Element:
    root = svg_document(CUT_WIDTH, CUT_HEIGHT)
    outline = ET.SubElement(root, "g", fill="none", stroke="#000000", attrib={"stroke-width": "0.01"})
    for name, path in paths.items():
        ET.SubElement(outline, "path", id=name, d=path)
    return root


def write_svg(path: Path, svg: ET.Element) -> None:
    ET.indent(svg)
    path.write_bytes(ET.tostring(svg, encoding="utf-8", xml_declaration=True) + b"\n")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output-dir", type=Path, default=Path.cwd(), help="Directory for the generated SVG files"
    )
    args = parser.parse_args()
    slots = build_slots()
    paths = {"comb": comb_path(slots), "key": key_path()}

    try:
        args.output_dir.mkdir(parents=True, exist_ok=True)
        write_svg(args.output_dir / "coupon.cut.svg", cut_svg(paths))
    except OSError as error:
        parser.exit(1, f"{parser.prog}: {error}\n")


if __name__ == "__main__":
    main()
