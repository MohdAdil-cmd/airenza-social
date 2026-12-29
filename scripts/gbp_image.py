"""Google Business Profile post image for Airenza Aircon, in the same style as the
earlier hand-made posts: navy panel on the left with logo, keyword headline (gold
"IN ULWE NAVI MUMBAI"), subtitle, price, 3 ticks, a white "Why our Services is best
in Ulwe" box, a realistic photo on the right and the address bar at the bottom.

Photo: Cloudflare Workers AI (free tier) or PHOTO_URL if given; gradient if both fail.
Env: TITLE, KWLINE, SUB, PRICE, BULLETS (a|b|c), WHY, SCENE, SLUG, PHOTO_URL,
     CF_ACCOUNT_ID, CF_API_TOKEN, LOGO_URL
Output: gbp/<SLUG>.jpg (1200x900)
"""
import base64
import io
import os
import sys

import requests
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
F_BOLD = os.path.join(ROOT, "fonts", "Poppins-Bold.ttf")
F_MED = os.path.join(ROOT, "fonts", "Poppins-Medium.ttf")
F_REG = os.path.join(ROOT, "fonts", "Poppins-Regular.ttf")

W, H = 1200, 900
BAR = 70                      # bottom address bar height
NAVY = (8, 38, 72)
NAVY2 = (14, 74, 128)
SKY = (52, 170, 230)
LIGHT = (150, 214, 250)
GOLD = (246, 184, 46)
WHITE = (255, 255, 255)
INK = (10, 40, 70)
ADDRESS = "Shop no - 03, Krishna Kunj, Plot no 87, Sector 17, Ulwe, Gavthan, Maharashtra 410206"
LOGO_URL = "https://airenza.in/wp-content/uploads/2026/09/airenza-aircon-logo.webp"


def font(path, size):
    return ImageFont.truetype(path, size)


def get_image(url):
    if os.path.exists(url):
        return Image.open(url)
    try:
        r = requests.get(url, timeout=40, headers={"User-Agent": "Mozilla/5.0"})
        if r.status_code == 200:
            return Image.open(io.BytesIO(r.content))
        print("download", r.status_code, url[:80])
    except Exception as e:  # noqa: BLE001
        print("download error", e)
    return None


def ai_photo(scene):
    acc, tok = os.environ.get("CF_ACCOUNT_ID"), os.environ.get("CF_API_TOKEN")
    if not acc or not tok:
        return None
    prompt = (scene + ". Realistic professional photograph, Indian apartment in Navi Mumbai, natural daylight, "
              "technician in navy blue uniform, sharp focus. The AC or appliance is plain white and completely unbranded. "
              "No text, no letters, no numbers, no brand names, no logos, no watermark.")
    url = f"https://api.cloudflare.com/client/v4/accounts/{acc}/ai/run/@cf/black-forest-labs/flux-1-schnell"
    for _ in range(3):
        try:
            r = requests.post(url, headers={"Authorization": f"Bearer {tok}"},
                              json={"prompt": prompt, "steps": 8}, timeout=90)
            if r.status_code == 200 and r.json().get("result", {}).get("image"):
                return Image.open(io.BytesIO(base64.b64decode(r.json()["result"]["image"])))
            print("Cloudflare", r.status_code, r.text[:300])
        except Exception as e:  # noqa: BLE001
            print("Cloudflare error", e)
    return None


def cover(img, w, h):
    img = img.convert("RGB")
    s = max(w / img.width, h / img.height)
    img = img.resize((int(img.width * s) + 1, int(img.height * s) + 1), Image.LANCZOS)
    x, y = (img.width - w) // 2, (img.height - h) // 2
    return img.crop((x, y, x + w, y + h))


def wrap(d, text, fnt, max_w):
    words, lines, cur = text.split(), [], ""
    for w in words:
        test = (cur + " " + w).strip()
        if d.textlength(test, font=fnt) <= max_w:
            cur = test
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def fit(d, text, path, max_w, max_lines, start, min_size):
    size = start
    while size > min_size:
        f = font(path, size)
        lines = wrap(d, text, f, max_w)
        if len(lines) <= max_lines:
            return f, lines
        size -= 2
    f = font(path, min_size)
    return f, wrap(d, text, f, max_w)[:max_lines]


def tick(d, x, y, r=11):
    d.ellipse([x, y, x + 2 * r, y + 2 * r], fill=GOLD)
    d.line([(x + r * 0.55, y + r * 1.05), (x + r * 0.9, y + r * 1.4), (x + r * 1.5, y + r * 0.65)], fill=NAVY, width=3)


def main():
    title = os.environ.get("TITLE", "AC Service").strip().upper()
    kwline = os.environ.get("KWLINE", "IN ULWE NAVI MUMBAI").strip().upper()
    sub = os.environ.get("SUB", "").strip()
    price = os.environ.get("PRICE", "").strip()
    bullets = [b.strip() for b in os.environ.get("BULLETS", "").split("|") if b.strip()][:3]
    why = os.environ.get("WHY", "").strip()
    scene = os.environ.get("SCENE", "An Indian AC technician servicing a split air conditioner").strip()
    slug = os.environ.get("SLUG", "test").strip()

    canvas = Image.new("RGB", (W, H), NAVY)

    # Photo on the right
    photo = None
    if os.environ.get("PHOTO_URL"):
        photo = get_image(os.environ["PHOTO_URL"])
    if photo is None:
        photo = ai_photo(scene)
    ph_x = 430
    if photo is not None:
        canvas.paste(cover(photo, W - ph_x, H - BAR), (ph_x, 0))
        source = "photo"
    else:
        g = Image.new("RGB", (W - ph_x, H - BAR), NAVY2)
        canvas.paste(g, (ph_x, 0))
        source = "gradient"

    img = canvas.convert("RGBA")
    over = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(over)

    # Navy panel with diagonal edge + accent stripes
    top_r, bot_r = 660, 560
    for y in range(H - BAR):
        t = y / (H - BAR)
        col = tuple(int(NAVY[i] * (1 - t) + NAVY2[i] * t) for i in range(3)) + (255,)
        xr = top_r + (bot_r - top_r) * t
        d.line([(0, y), (xr, y)], fill=col)
    d.polygon([(top_r, 0), (top_r + 26, 0), (bot_r + 26, H - BAR), (bot_r, H - BAR)], fill=SKY + (255,))
    d.polygon([(top_r + 40, 0), (top_r + 52, 0), (top_r + 40, 150), (top_r + 28, 150)], fill=GOLD + (255,))
    d.polygon([(top_r + 62, 0), (top_r + 70, 0), (top_r + 58, 110), (top_r + 50, 110)], fill=LIGHT + (200,))
    img = Image.alpha_composite(img, over)
    d = ImageDraw.Draw(img)

    # Logo card
    d.rounded_rectangle([34, 28, 300, 140], radius=18, fill=WHITE)
    logo_path = os.path.join(ROOT, "assets", "airenza-logo.webp")
    if os.environ.get("LOGO_B64"):
        os.makedirs(os.path.dirname(logo_path), exist_ok=True)
        with open(logo_path, "wb") as fh:
            fh.write(base64.b64decode(os.environ["LOGO_B64"]))
    logo = get_image(logo_path) if os.path.exists(logo_path) else get_image(os.environ.get("LOGO_URL", LOGO_URL))
    if logo is not None:
        logo = logo.convert("RGBA")
        s = min(230 / logo.width, 92 / logo.height)
        logo = logo.resize((int(logo.width * s), int(logo.height * s)), Image.LANCZOS)
        img.alpha_composite(logo, (167 - logo.width // 2, 84 - logo.height // 2))
    else:
        d.text((54, 62), "Airenza Aircon", font=font(F_BOLD, 30), fill=SKY)

    max_w = 520
    y = 168
    f1, l1 = fit(d, title, F_BOLD, max_w, 1, 56, 44)
    if len(wrap(d, title, f1, max_w)) > 1:
        f1, l1 = fit(d, title, F_BOLD, max_w, 2, 56, 38)
    for ln in l1:
        d.text((40, y), ln, font=f1, fill=WHITE)
        y += int(f1.size * 1.12)
    f2, l2 = fit(d, kwline, F_BOLD, max_w, 1, f1.size, 34)
    for ln in l2:
        d.text((40, y), ln, font=f2, fill=GOLD)
        y += int(f2.size * 1.15)

    if sub:
        fs, ls = fit(d, sub, F_BOLD, 500, 2, 25, 20)
        y += 6
        for ln in ls:
            d.text((40, y), ln, font=fs, fill=LIGHT)
            y += int(fs.size * 1.3)

    if price:
        fp = font(F_BOLD, 24)
        tw = d.textlength(price, font=fp)
        y += 10
        d.rounded_rectangle([40, y, 40 + tw + 40, y + 44], radius=22, fill=SKY)
        d.text((60, y + 6), price, font=fp, fill=WHITE)
        y += 58

    fb = font(F_MED, 20)
    y += 6
    for b in bullets:
        tick(d, 40, y + 2)
        d.text((72, y), wrap(d, b, fb, 440)[0], font=fb, fill=WHITE)
        y += 34

    # "Why" box, pinned above the address bar
    if why:
        fw_t, fw = font(F_BOLD, 22), font(F_REG, 17)
        lines = wrap(d, why, fw, 470)[:5]
        box_h = 54 + len(lines) * 24 + 14
        top = H - BAR - 18 - box_h
        top = max(top, y + 12)
        d.rounded_rectangle([30, top, 540, top + box_h], radius=16, fill=WHITE)
        d.text((50, top + 14), "Why our Services is best in Ulwe:", font=fw_t, fill=INK)
        yy = top + 50
        for ln in lines:
            d.text((50, yy), ln, font=fw, fill=(40, 60, 85))
            yy += 24

    # Address bar
    d.rectangle([0, H - BAR, W, H], fill=(9, 44, 82))
    cx, cy = 46, H - BAR // 2
    d.ellipse([cx - 11, cy - 15, cx + 11, cy + 7], fill=WHITE)
    d.polygon([(cx - 9, cy), (cx + 9, cy), (cx, cy + 16)], fill=WHITE)
    d.ellipse([cx - 4, cy - 8, cx + 4, cy], fill=(9, 44, 82))
    fa, la = fit(d, ADDRESS, F_MED, W - 110, 1, 25, 18)
    d.text((70, cy - fa.size * 0.62), la[0], font=fa, fill=WHITE)

    out_dir = os.path.join(ROOT, "gbp")
    os.makedirs(out_dir, exist_ok=True)
    out = os.path.join(out_dir, slug + ".jpg")
    img.convert("RGB").save(out, "JPEG", quality=90, optimize=True)
    print("saved", out, source)


if __name__ == "__main__":
    sys.exit(main())
