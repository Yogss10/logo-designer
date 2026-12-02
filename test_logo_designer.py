"""Tests for the non-graphical parts of logo_designer.  Run:  python3 -m unittest"""
import os
import tempfile
import unittest
import zlib

import logo_designer as ld

HERE = os.path.dirname(os.path.abspath(__file__))


class TestLogoFile(unittest.TestCase):
    def setUp(self):
        self.logos = ld.read_logo_file(os.path.join(HERE, "logos.txt"))

    def test_reads_all_logos(self):
        names = [logo["name"] for logo in self.logos]
        self.assertEqual(names, ["Alliance Healthcare", "Farrer Park Hospital", "NUHS"])

    def test_polygons_are_closed(self):
        # each edge must start where the previous one ended
        for logo in self.logos:
            for polygon in logo["polygons"]:
                edges = polygon["edges"]
                for a, b in zip(edges, edges[1:] + edges[:1]):
                    self.assertEqual(a[-1], b[0], logo["name"])

    def test_save_and_reload_round_trip(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "out.txt")
            with open(path, "w") as file:
                file.write(ld.logo_to_text(self.logos[2]))
            self.assertEqual(ld.read_logo_file(path)[0], self.logos[2])

    def test_bad_line_is_reported(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "bad.txt")
            with open(path, "w") as file:
                file.write("logo X\npolygon red\n1,2 3\nend\n")
            with self.assertRaisesRegex(ValueError, "line 3"):
                ld.read_logo_file(path)


class TestTransforms(unittest.TestCase):
    def assertPoint(self, actual, expected):
        self.assertAlmostEqual(actual[0], expected[0])
        self.assertAlmostEqual(actual[1], expected[1])

    def test_rotate_90(self):
        M = ld.build_matrix([("rotate", 90.0)], (0, 0))
        self.assertPoint(ld.apply_matrix(M, (1, 0)), (0, 1))

    def test_centre_stays_fixed(self):
        M = ld.build_matrix([("rotate", 33.0), ("scale", 2.0, 3.0), ("shear", 0.5, 0.0)], (50, 70))
        self.assertPoint(ld.apply_matrix(M, (50, 70)), (50, 70))

    def test_translate_then_scale_about_moved_centre(self):
        M = ld.build_matrix([("translate", 10.0, 0.0), ("scale", 2.0, 2.0)], (0, 0))
        self.assertPoint(ld.apply_matrix(M, (1, 0)), (12, 0))

    def test_reflect(self):
        M = ld.build_matrix([("reflect", "x")], (0, 0))
        self.assertPoint(ld.apply_matrix(M, (3, 4)), (3, -4))


class TestPng(unittest.TestCase):
    def test_fill_and_write_png(self):
        size = 10
        pixels = [bytearray(size * 4) for _ in range(size)]
        ld.fill_polygon(pixels, size, [(2, 2), (8, 2), (8, 8), (2, 8)], bytes([255, 0, 0, 255]))
        self.assertEqual(pixels[5][5 * 4:5 * 4 + 4], bytes([255, 0, 0, 255]))   # inside
        self.assertEqual(pixels[0][0:4], bytes(4))                              # outside
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "t.png")
            ld.write_png(path, pixels, size, size)
            data = open(path, "rb").read()
        self.assertTrue(data.startswith(b"\x89PNG\r\n\x1a\n"))
        idat = data.index(b"IDAT")
        length = int.from_bytes(data[idat - 4:idat], "big")
        raw = zlib.decompress(data[idat + 4:idat + 4 + length])
        self.assertEqual(len(raw), size * (1 + size * 4))


if __name__ == "__main__":
    unittest.main()
