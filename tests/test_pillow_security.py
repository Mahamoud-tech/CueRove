"""Regression coverage for Pillow's native ImageMath overflow fix."""
from pathlib import Path
import subprocess
import sys
import unittest
from setup_worker import environment_ready


class PillowSecurityTests(unittest.TestCase):
    def test_native_division_and_modulo_boundary(self):
        # Run native operations separately so a regressed extension cannot kill the test runner.
        code = """from PIL import Image, ImageMath
a = Image.new("I", (1, 1), -(2**31))
b = Image.new("I", (1, 1), -1)
assert ImageMath.lambda_eval(lambda x: x["a"] / x["b"], a=a, b=b).getpixel((0, 0)) == -(2**31)
assert ImageMath.lambda_eval(lambda x: x["a"] % x["b"], a=a, b=b).getpixel((0, 0)) == 0
"""
        result = subprocess.run([sys.executable, "-I", "-c", code], capture_output=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stderr.decode(errors="replace"))

    def test_setup_checks_installed_wheel_provenance(self):
        requirements = (Path(__file__).resolve().parents[1] / "src/cuerove/requirements.txt").read_text()
        pin = next(line for line in requirements.splitlines() if line.startswith("Pillow @ "))
        self.assertTrue(environment_ready(sys.executable, pin))
        wrong_hash = pin.split("#sha256=")[0] + "#sha256=" + "0" * 64
        self.assertFalse(environment_ready(sys.executable, wrong_hash))
        self.assertFalse(environment_ready(sys.executable, pin.split("#")[0]))
        self.assertFalse(environment_ready(sys.executable, pin.replace("https:", "http:", 1)))


if __name__ == "__main__":
    unittest.main()
