# Runs the skill's original render_annotation_preview.py unchanged, but maps its
# hard-coded Windows font (C:/Windows/Fonts/msyh.ttc) to a Linux font.
import runpy, sys
from PIL import ImageFont
_orig = ImageFont.truetype
def _tt(font=None, size=10, *a, **k):
    if isinstance(font, str) and font.startswith("C:/Windows/"):
        font = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
    return _orig(font, size, *a, **k)
ImageFont.truetype = _tt
script = sys.argv[1]; sys.argv = [script] + sys.argv[2:]
runpy.run_path(script, run_name="__main__")
