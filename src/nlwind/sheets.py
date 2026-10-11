"""Contact sheets for visual checking: one row per case, one crop per photo year.

Different years have different sun angles, so a small turbine's pole and rotor shadow is
usually readable in at least one of them. Known turbines can be marked in cyan; with
`grid=True` each crop gets 10 m ticks so a base offset can be read off.
"""
import math
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from scipy.spatial import cKDTree

from .imagery import fetch


def panel(x, y, year, half, px, font, markers=None, grid=False):
    try:
        image = fetch(x, y, half, year, px)
    except Exception as error:   # missing year or coverage stays visibly missing
        image = Image.new('RGB', (px, px), 'gray')
        ImageDraw.Draw(image).text((8, px // 2), f'unavailable: {type(error).__name__}', fill='white', font=font)
    draw = ImageDraw.Draw(image)
    scale = px / (2 * half)
    draw.ellipse((px / 2 - 15 * scale, px / 2 - 15 * scale, px / 2 + 15 * scale, px / 2 + 15 * scale),
                 outline=(255, 255, 0), width=2)   # 30 m diameter target circle
    if grid:
        for m in range(-int(half) // 10 * 10, int(half) + 1, 10):
            p = px / 2 + m * scale
            for line in ((p, 0, p, 8), (p, px - 8, p, px), (0, p, 8, p), (px - 8, p, px, p)):
                draw.line(line, fill=(255, 255, 0) if m == 0 else (255, 255, 255), width=2)
    if markers is not None:
        for i in markers.query_ball_point((x, y), half * 1.42):
            mx, my = markers.data[i]
            u, v = px / 2 + (mx - x) * scale, px / 2 - (my - y) * scale
            draw.ellipse((u - 5, v - 5, u + 5, v + 5), outline=(0, 255, 255), width=2)
    draw.text((6, px - 24), str(year), fill='yellow', font=font)
    return image


def render(cases, out, years=(2026, 2025, 2024), half=50, px=300, rows=4, cols=1, markers=None, grid=False):
    """cases: DataFrame with case, x, y and optional note. Writes out/sheet_NNN.jpg."""
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    font = ImageFont.load_default(size=20)
    tree = cKDTree(markers) if markers is not None and len(markers) else None
    records = list(cases.itertuples(index=False))

    def crops(case):
        return [panel(case.x, case.y, year, half, px, font, tree, grid) for year in years]

    with ThreadPoolExecutor(8) as pool:
        panels = list(pool.map(crops, records))
    case_w, row_h, per = len(years) * px, px + 26, rows * cols
    for page in range(math.ceil(len(records) / per)):
        sheet = Image.new('RGB', (cols * case_w + (cols - 1) * 8, rows * row_h), 'black')
        draw = ImageDraw.Draw(sheet)
        chunk = slice(page * per, (page + 1) * per)
        for i, (case, images) in enumerate(zip(records[chunk], panels[chunk])):
            left, top = (i % cols) * (case_w + 8), (i // cols) * row_h
            draw.text((left + 6, top + 2), f"{case.case}  {getattr(case, 'note', '')}"[:60], fill='white', font=font)
            for k, image in enumerate(images):
                sheet.paste(image, (left + k * px, top + 26))
        sheet.save(out / f'sheet_{page:03d}.jpg', quality=88)
    return math.ceil(len(records) / per)
