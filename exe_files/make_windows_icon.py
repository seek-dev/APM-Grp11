from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


icon_path = Path(__file__).resolve().parent.parent / "static" / "assets" / "apm-icon.ico"
size = 256
image = Image.new("RGBA", (size, size), (0, 0, 0, 0))
draw = ImageDraw.Draw(image)
draw.rounded_rectangle((8, 8, size - 8, size - 8), radius=52, fill="#c62236")

try:
    font = ImageFont.truetype("arialbd.ttf", 68)
except OSError:
    font = ImageFont.load_default()

text = "APM"
left, top, right, bottom = draw.textbbox((0, 0), text, font=font)
draw.text(
    ((size - (right - left)) / 2 - left, (size - (bottom - top)) / 2 - top),
    text,
    font=font,
    fill="#faf8eb",
)
image.save(icon_path, format="ICO", sizes=[(16, 16), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
