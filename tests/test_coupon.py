import re
import subprocess
import sys
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path
from xml.etree import ElementTree as ET

from kerf_fit_comb import DRAWN_TAB_WIDTH, KERF, cut_slot_width, cut_tab_width


SVG = "{http://www.w3.org/2000/svg}"
PROJECT = Path(__file__).resolve().parents[1]


def contour_points(path):
    tokens = iter(re.findall(r"[A-Za-z]|-?\d+(?:\.\d+)?", path))
    if next(tokens) != "M":
        raise ValueError("Contour must start with M")
    x, y = Decimal(next(tokens)), Decimal(next(tokens))
    points = [(x, y)]

    for command in tokens:
        if command == "H":
            x = Decimal(next(tokens))
        elif command == "V":
            y = Decimal(next(tokens))
        elif command == "Z" and next(tokens, None) is None:
            return points + [points[0]]
        else:
            raise ValueError(f"Unexpected contour command: {command}")
        points.append((x, y))

    raise ValueError("Contour must end with Z")


def horizontal_spans(points, height):
    return sorted(
        tuple(sorted((x1, x2)))
        for (x1, y1), (x2, y2) in zip(points, points[1:])
        if y1 == y2 == height and x1 != x2
    )


class CouponTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        directory = tempfile.TemporaryDirectory()
        cls.addClassCleanup(directory.cleanup)
        cls.output = Path(directory.name) / "output"
        subprocess.run(
            [
                sys.executable,
                "-B",
                str(PROJECT / "kerf_fit_comb.py"),
                "--output-dir",
                str(cls.output),
            ],
            check=True,
        )
        cls.cut = ET.parse(cls.output / "coupon.cut.svg").getroot()
        cls.preview = ET.parse(cls.output / "coupon.preview.svg").getroot()
        cls.contours = {path.get("id"): path for path in cls.cut.iter(SVG + "path")}

    def test_equal_drawn_widths_leave_twice_the_kerf(self):
        tab = cut_tab_width(DRAWN_TAB_WIDTH, KERF)
        slot = cut_slot_width(DRAWN_TAB_WIDTH, KERF)
        self.assertEqual(tab, Decimal("9.80"))
        self.assertEqual(slot, Decimal("10.20"))
        self.assertEqual(slot - tab, Decimal("0.40"))

    def test_cut_svg_has_two_unfilled_contours_at_millimetre_scale(self):
        self.assertEqual(self.cut.tag, SVG + "svg")
        self.assertEqual(self.cut.get("width"), "128mm")
        self.assertEqual(self.cut.get("height"), "32mm")
        self.assertEqual(self.cut.get("viewBox").split(), ["0", "0", "128", "32"])
        self.assertCountEqual(
            [path.get("id") for path in self.cut.iter(SVG + "path")], ("comb", "key")
        )
        group = self.cut.find(SVG + "g")
        self.assertEqual(group.get("fill"), "none")
        self.assertEqual(list(group), list(self.contours.values()))
        self.assertEqual(list(self.cut.iter(SVG + "text")), [])

    def test_contours_give_six_clearances_with_one_key(self):
        comb = contour_points(self.contours["comb"].get("d"))
        key = contour_points(self.contours["key"].get("d"))
        self.assertEqual((min(x for x, _ in comb), max(x for x, _ in comb)), (4, 94))
        self.assertEqual((min(y for _, y in comb), max(y for _, y in comb)), (4, 28))
        self.assertEqual((min(x for x, _ in key), max(x for x, _ in key)), (104, 124))
        self.assertEqual((min(y for _, y in key), max(y for _, y in key)), (4, 20))
        self.assertEqual(horizontal_spans(key, 10), [(104, 109), (119, 124)])
        (tip,) = horizontal_spans(key, 4)
        self.assertEqual(tip, (109, 119))

        slots = horizontal_spans(comb, 12)
        self.assertEqual(
            [(left + right) / 2 for left, right in slots], [14, 28, 42, 56, 70, 84]
        )
        drawn_slots = [right - left for left, right in slots]
        self.assertEqual(
            drawn_slots, list(map(Decimal, ("9.50", "9.60", "9.70", "9.80", "9.90", "10.00")))
        )
        tab = cut_tab_width(tip[1] - tip[0], KERF)
        clearances = [cut_slot_width(width, KERF) - tab for width in drawn_slots]
        self.assertEqual(
            clearances, list(map(Decimal, ("-0.10", "0.00", "0.10", "0.20", "0.30", "0.40")))
        )

    def test_preview_uses_cut_paths_at_millimetre_scale(self):
        self.assertEqual(self.preview.tag, SVG + "svg")
        self.assertEqual(self.preview.get("width"), "128mm")
        self.assertEqual(self.preview.get("height"), "56mm")
        self.assertEqual(self.preview.get("viewBox").split(), ["0", "0", "128", "56"])

        parents = {child: parent for parent in self.preview.iter() for child in parent}
        for identifier, cut_path in self.contours.items():
            preview_path = self.preview.find(f".//{SVG}path[@id='{identifier}']")
            self.assertIsNotNone(preview_path)
            self.assertEqual(preview_path.get("d"), cut_path.get("d"))
            self.assertEqual(parents[preview_path].get("transform"), "translate(0 14)")

        bar = self.preview.find(f".//{SVG}path[@id='scale-bar']")
        self.assertIsNotNone(bar)
        horizontal = re.search(r"M\s+([.\d]+)\s+[.\d]+\s+H\s+([.\d]+)", bar.get("d"))
        self.assertIsNotNone(horizontal)
        left, right = map(Decimal, horizontal.groups())
        self.assertEqual(right - left, 10)

    def test_preview_labels_each_slot_with_clearance_and_drawn_width(self):
        expected = {
            "clearance-labels": ["−0.10", "0.00", "+0.10", "+0.20", "+0.30", "+0.40"],
            "slot-width-labels": ["9.50", "9.60", "9.70", "9.80", "9.90", "10.00"],
        }
        for group, labels in expected.items():
            with self.subTest(group=group):
                items = self.preview.findall(f".//{SVG}g[@id='{group}']/{SVG}text")
                self.assertEqual([item.text for item in items], labels)
                self.assertEqual(
                    [Decimal(item.get("x")) for item in items], [14, 28, 42, 56, 70, 84]
                )
