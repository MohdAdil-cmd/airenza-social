"""Airenza Instagram automation: create a post image or a reel video, plus caption and hashtags.

Usage: python scripts/make.py post|reel
Writes the media into posts/ or reels/ and the details into out.json, and moves state.json forward.
"""
import json, os, random, re, subprocess, sys, datetime, textwrap
import requests
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
F_BOLD = os.path.join(ROOT, "fonts", "Poppins-Bold.ttf")
F_MED = os.path.join(ROOT, "fonts", "Poppins-Medium.ttf")
F_REG = os.path.join(ROOT, "fonts", "Poppins-Regular.ttf")

NAVY = (6, 42, 74)
BLUE = (13, 74, 128)
SKY = (47, 164, 231)
ICE = (220, 240, 252)
WHITE = (255, 255, 255)
PHONE = "+91 91370 12430"

FACTS = ("Airenza Aircon, Shop No. 03, Krishna Kunj, Plot 87, Sector 17, Ulwe, Navi Mumbai. "
         "Call or WhatsApp +91 91370 12430. Open 24x7. Lead technician with 25 years experience, 8,000+ ACs serviced. "
         "Prices: split AC service Rs 800, window AC service Rs 600, AC repair from Rs 599, gas top-up from Rs 1,499, "
         "full gas refill Rs 3,500, split AC installation Rs 1,500 labour only, window AC installation Rs 999, "
         "dismantle and reinstall Rs 2,200, jet service Rs 1,000, AMC Rs 1,999 a year, PCB repair from Rs 1,500, "
         "fridge and washing machine visit Rs 299 adjusted in bill. Areas: Ulwe, Kharghar, Panvel, Kamothe, Taloja, "
         "Dronagiri, Uran, Nerul, Seawoods, Vashi, CBD Belapur and all of Navi Mumbai.")


def font(path, size):
    return ImageFont.truetype(path, size)


def gradient(w, h, top, bottom):
    img = Image.new("RGB", (w, h), top)
    d = ImageDraw.Draw(img)
    for y in range(h):
        t = y / (h - 1)
        d.line([(0, y), (w, y)], fill=tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3)))
    return img


def snow(img, n, seed):
    """Light snowflake dots, matching the website's snowfall feel."""
    rnd = random.Random(seed)
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    for _ in range(n):
        x, y, r = rnd.randint(0, img.width), rnd.randint(0, img.height), rnd.choice([2, 3, 3, 4, 5])
        d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 255, 255, rnd.randint(40, 110)))
    layer = layer.filter(ImageFilter.GaussianBlur(0.6))
    img.paste(layer, (0, 0), layer)


def wrap(draw, text, fnt, max_w):
    words, lines, cur = text.split(), [], ""
    for w in words:
        test = (cur + " " + w).strip()
        if draw.textlength(test, font=fnt) <= max_w:
            cur = test
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def fit_text(draw, text, path, max_w, max_lines, start, min_size=40):
    size = start
    while size > min_size:
        f = font(path, size)
        lines = wrap(draw, text, f, max_w)
        if len(lines) <= max_lines:
            return f, lines
        size -= 4
    f = font(path, min_size)
    return f, wrap(draw, text, f, max_w)


def pill(draw, x, y, text, fnt, bg, fg, pad_x=26, pad_y=12):
    w = draw.textlength(text, font=fnt)
    h = fnt.size
    draw.rounded_rectangle([x, y, x + w + pad_x * 2, y + h + pad_y * 2], radius=(h + pad_y * 2) // 2, fill=bg)
    draw.text((x + pad_x, y + pad_y - fnt.size * 0.12), text, font=fnt, fill=fg)
    return x + w + pad_x * 2, y + h + pad_y * 2


def check(draw, x, y, s):
    draw.ellipse([x, y, x + s, y + s], fill=SKY)
    draw.line([(x + s * .27, y + s * .52), (x + s * .44, y + s * .69), (x + s * .74, y + s * .35)], fill=WHITE, width=max(4, s // 9))


def brand_footer(draw, w, h, y0):
    draw.rectangle([0, y0, w, h], fill=WHITE)
    f1, f2 = font(F_BOLD, 46), font(F_MED, 30)
    draw.text((60, y0 + 34), "Airenza Aircon", font=f1, fill=NAVY)
    fp = font(F_BOLD, 38)
    tw = draw.textlength(PHONE, font=fp)
    pill(draw, w - tw - 60 - 52, y0 + 30, PHONE, fp, NAVY, WHITE)
    draw.text((60, y0 + 112), "Shop 03, Sector 17, Ulwe, Navi Mumbai  ·  Open 24x7  ·  airenza.in", font=f2, fill=BLUE)


def make_post(t, path, seed):
    W, H = 1080, 1350
    img = gradient(W, H, NAVY, BLUE)
    snow(img, 70, seed)
    d = ImageDraw.Draw(img)
    fh, lines = fit_text(d, t["headline"], F_BOLD, W - 120, 3, 100)
    fp = font(F_MED, 46)
    pts = [wrap(d, p, fp, W - 200) for p in t["points"]]
    block = 80 + len(lines) * int(fh.size * 1.18) + 60 + sum(62 * len(x) + 40 for x in pts) + (130 if t.get("price") else 0)
    top = max(60, (H - 220 - block) // 2)
    pill(d, 60, top, t["tag"], font(F_BOLD, 32), SKY, WHITE)
    y = top + 100
    for ln in lines:
        d.text((60, y), ln, font=fh, fill=WHITE)
        y += int(fh.size * 1.18)
    y += 50
    for pl in pts:
        check(d, 60, y + 8, 50)
        for i, ln in enumerate(pl):
            d.text((134, y + i * 62), ln, font=fp, fill=ICE)
        y += 62 * len(pl) + 40
    if t.get("price"):
        y += 20
        pill(d, 60, y, t["price"], font(F_BOLD, 52), WHITE, NAVY, 34, 16)
    brand_footer(d, W, H, H - 200)
    img.save(path, "JPEG", quality=92)


def reel_frame(kind, t, idx, path, seed):
    W, H = 1080, 1920
    img = gradient(W, H, NAVY, BLUE)
    snow(img, 110, seed + idx)
    d = ImageDraw.Draw(img)
    pill(d, 70, 150, t["tag"], font(F_BOLD, 36), SKY, WHITE)
    if kind == "hook":
        fh, lines = fit_text(d, t["hook"], F_BOLD, W - 140, 5, 120)
        y = (H - len(lines) * fh.size * 1.2) / 2 - 80
        for ln in lines:
            d.text((70, y), ln, font=fh, fill=WHITE)
            y += fh.size * 1.2
        d.text((70, y + 40), "Watch till the end", font=font(F_MED, 44), fill=ICE)
    elif kind == "point":
        p = t["points"][idx - 1]
        d.text((70, 420), f"0{idx}", font=font(F_BOLD, 220), fill=SKY)
        fh, lines = fit_text(d, p, F_BOLD, W - 140, 5, 104)
        y = 760
        for ln in lines:
            d.text((70, y), ln, font=fh, fill=WHITE)
            y += fh.size * 1.2
    else:  # cta
        fh, lines = fit_text(d, t["headline"], F_BOLD, W - 140, 4, 96)
        y = 520
        for ln in lines:
            d.text((70, y), ln, font=fh, fill=WHITE)
            y += fh.size * 1.2
        y += 50
        if t.get("price"):
            pill(d, 70, y, t["price"], font(F_BOLD, 64), WHITE, NAVY, 40, 20)
            y += 170
        d.text((70, y), "Call or WhatsApp", font=font(F_MED, 52), fill=ICE)
        pill(d, 70, y + 90, PHONE, font(F_BOLD, 70), SKY, WHITE, 40, 22)
    d.text((70, H - 230), "Airenza Aircon", font=font(F_BOLD, 54), fill=WHITE)
    d.text((70, H - 160), "Sector 17, Ulwe, Navi Mumbai  ·  24x7", font=font(F_MED, 36), fill=ICE)
    img.save(path, "PNG")


def make_reel(t, path, seed, tmp):
    frames = [("hook", 0), ("point", 1), ("point", 2), ("point", 3), ("cta", 4)]
    durs = [2.8, 2.6, 2.6, 2.6, 3.6]
    files = []
    for i, (k, idx) in enumerate(frames):
        fp = os.path.join(tmp, f"f{i}.png")
        reel_frame(k, t, idx, fp, seed)
        files.append(fp)
    # Gentle zoom on each frame, then crossfades, plus a silent audio track (music is added in the app).
    inputs, filters = [], []
    for i, f in enumerate(files):
        inputs += ["-loop", "1", "-t", str(durs[i] + 0.5), "-i", f]
        frames_n = int((durs[i] + 0.5) * 30)
        filters.append(f"[{i}:v]scale=1188:2112,zoompan=z='min(zoom+0.0007,1.06)':d={frames_n}:s=1080x1920:fps=30,setsar=1[v{i}]")
    chain, last, offset = [], "v0", 0.0
    for i in range(1, len(files)):
        offset += durs[i - 1]
        out = f"x{i}"
        chain.append(f"[{last}][v{i}]xfade=transition=fade:duration=0.5:offset={offset:.2f}[{out}]")
        last = out
    total = sum(durs) + 0.5
    cmd = ["ffmpeg", "-y", *inputs, "-f", "lavfi", "-t", f"{total:.2f}", "-i", "anullsrc=r=44100:cl=stereo",
           "-filter_complex", ";".join(filters + chain), "-map", f"[{last}]", "-map", f"{len(files)}:a",
           "-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "medium", "-crf", "21", "-r", "30",
           "-c:a", "aac", "-b:a", "128k", "-shortest", "-movflags", "+faststart", path]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def hashtags(seed):
    h = json.load(open(os.path.join(ROOT, "content", "hashtags.json")))
    rnd = random.Random(seed)
    tags = ["#ulwe", "#navimumbai"] + rnd.sample([x for x in h["local"] if x not in ("#ulwe", "#navimumbai")], 4)
    tags += rnd.sample(h["service"], 8) + rnd.sample(h["broad"], 3) + h["brand"]
    return " ".join(dict.fromkeys(tags))


def caption(t, kind):
    key = os.environ.get("GEMINI_KEY", "")
    prompt = (
        f"Write an Instagram {'reel' if kind == 'reel' else 'post'} caption for Airenza Aircon, an AC repair and service shop in Ulwe, Navi Mumbai.\n"
        f"Topic: {t['headline']}. Key points: {'; '.join(t['points'])}. {('Price: ' + t['price'] + '.') if t.get('price') else ''}\n"
        f"Facts you may use (do not invent anything else): {FACTS}\n"
        "Rules: simple friendly English for Indian homeowners, 60 to 110 words, short lines, start with a hook line, "
        "1 to 3 emojis max, never use the em dash or en dash character, no hashtags, "
        f"end with: Call or WhatsApp {PHONE} and the line 'Link in bio: airenza.in'."
    )
    if key:
        base = "https://generativelanguage.googleapis.com/v1beta/models"
        hdr = {"x-goog-api-key": key, "Content-Type": "application/json"}
        models = [m for m in [os.environ.get("GEMINI_MODEL"), "gemini-flash-latest"] if m]
        try:  # add whatever flash models this key can use right now, newest first
            ms = requests.get(base, headers=hdr, params={"pageSize": 200}, timeout=30).json().get("models", [])
            names = [m["name"].split("/")[-1] for m in ms if "generateContent" in m.get("supportedGenerationMethods", [])]
            flash = [n for n in names if "flash" in n and not any(b in n for b in ("image", "tts", "audio", "live", "exp", "preview", "lite", "omni"))]
            models += sorted(flash, reverse=True)
        except Exception as e:
            print("Could not list Gemini models:", e)
        import time
        for attempt in range(4):  # Gemini free tier is sometimes busy (503/429), so wait and retry
            if attempt:
                time.sleep(20 * attempt)
            txt = None
            for m in list(dict.fromkeys(models))[:5]:
                txt = try_model(base, hdr, m, prompt)
                if txt:
                    return txt
    return template_caption(t)


def try_model(base, hdr, m, prompt):
    if True:
            try:
                r = requests.post(f"{base}/{m}:generateContent", headers=hdr,
                                  json={"contents": [{"parts": [{"text": prompt}]}]}, timeout=60)
                if r.status_code != 200:
                    print("Gemini", m, r.status_code)
                    return None
                txt = r.json()["candidates"][0]["content"]["parts"][0]["text"].strip()
                txt = txt.replace("\u2014", ",").replace("\u2013", "-")
                txt = re.sub(r"(?m)^\s*#\S+.*$", "", txt).strip()
                if len(txt) > 40:
                    print("Caption written by", m)
                    return txt
            except Exception as e:
                print("Gemini failed:", m, e)
    return None


def template_caption(t):
    lines = [t["hook"], "", *[f"✅ {p}" for p in t["points"]]]
    if t.get("price"):
        lines += ["", f"💰 {t['price']}"]
    lines += ["", "Airenza Aircon, Sector 17, Ulwe. Open 24x7.", f"📞 Call or WhatsApp {PHONE}", "Link in bio: airenza.in"]
    return "\n".join(lines)


def main():
    kind = sys.argv[1] if len(sys.argv) > 1 else "post"
    topics = json.load(open(os.path.join(ROOT, "content", "topics.json")))
    sp = os.path.join(ROOT, "state.json")
    state = json.load(open(sp)) if os.path.exists(sp) else {"post": 0, "reel": 7}
    i = state.get(kind, 0) % len(topics)
    t = topics[i]
    state[kind] = i + 1
    today = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d")
    slug = re.sub(r"[^a-z0-9]+", "-", t["headline"].lower()).strip("-")[:40]
    seed = int(datetime.datetime.now(datetime.timezone.utc).timestamp()) // 3600
    if kind == "post":
        rel = f"posts/{today}-{slug}.jpg"
        make_post(t, os.path.join(ROOT, rel), seed)
    else:
        rel = f"reels/{today}-{slug}.mp4"
        tmp = os.path.join(ROOT, ".tmp")
        os.makedirs(tmp, exist_ok=True)
        make_reel(t, os.path.join(ROOT, rel), seed, tmp)
    cap = caption(t, kind)
    tags = hashtags(seed)
    out = {"kind": kind, "file": rel, "caption": cap, "hashtags": tags, "headline": t["headline"]}
    json.dump(out, open(os.path.join(ROOT, "out.json"), "w"), ensure_ascii=False, indent=1)
    json.dump(state, open(sp, "w"), indent=1)
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
