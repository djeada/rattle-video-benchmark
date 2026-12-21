"""Contact sheet of a shot at given original-take times. usage: check.py SHOT out.png t_orig[:label] ..."""
import sys, subprocess, io
sys.path.insert(0, "/home/USER/rattle_video/tools")
import build as b
from PIL import Image, ImageDraw
shot, out = sys.argv[1], sys.argv[2]
P = b.scene_plans()
if shot == "final":
    sh = dict(t0=0.0, name="final")
else:
    sh = next(s for i in P for s in P[i] if s["name"] == shot)
SRC = f"{b.HOME}/final/rattle-compiler-test.mp4" if shot == "final" else f"{b.WORK}/{shot}.mp4"
tiles = []
for a in sys.argv[3:]:
    t, _, lab = a.partition(":")
    rel = b.R(float(t)) - sh["t0"]
    png = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{max(0, rel):.2f}", "-i", SRC, "-frames:v", "1", "-f", "image2pipe", "-vcodec", "png", "-"], capture_output=True).stdout
    im = Image.open(io.BytesIO(png)).convert("RGB").resize((960, 540))
    ImageDraw.Draw(im).text((10, 505), f"{lab or t}  orig {t}s  clip {rel:.1f}s", fill=(255, 220, 0))
    tiles.append(im)
cols = 2
rows = (len(tiles) + 1) // 2
sheet = Image.new("RGB", (960 * cols, 540 * rows))
for i, im in enumerate(tiles):
    sheet.paste(im, ((i % cols) * 960, (i // cols) * 540))
sheet.save(out)
print("ok", len(tiles))
