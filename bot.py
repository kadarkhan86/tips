"""Roz ek skill tip (Excel / Mobile / English) banata hai aur Instagram par carousel post karta hai.
Use:  python bot.py make      -> slides aur caption banata hai (out/)
      python bot.py publish   -> Instagram par post karta hai
"""
import datetime, json, os, pathlib, re, sys, time
import requests
from PIL import Image, ImageDraw, ImageFont, features

ROOT = pathlib.Path(__file__).parent
OUT = ROOT / "out"
HISTORY = ROOT / "history.json"
TOPICS = ["Excel", "Mobile tricks", "English speaking"]
COLORS = {"Excel": "#146C43", "Mobile tricks": "#3D348B", "English speaking": "#9A3412"}
HANDLE = os.getenv("HANDLE") or ""
IG_API = "https://graph.instagram.com/v26.0"
MODELS = [os.getenv("GEMINI_MODEL") or "gemini-3.8-flash", "gemini-3.5-flash-lite"]


def gemini(prompt):
    last = None
    for model in MODELS:
        for attempt in range(3):
            r = requests.post(
                f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
                headers={"x-goog-api-key": os.environ["GEMINI_KEY"]},
                json={"contents": [{"parts": [{"text": prompt}]}],
                      "generationConfig": {"responseMimeType": "application/json"}},
                timeout=120)
            if r.ok:
                return json.loads(r.json()["candidates"][0]["content"]["parts"][0]["text"])
            last = f"{model}: {r.status_code} {r.text[:300]}"
            if r.status_code not in (429, 500, 503):
                break
            time.sleep(20 * (attempt + 1))
    raise SystemExit("Gemini error: " + str(last))


def load_history():
    return json.loads(HISTORY.read_text(encoding="utf-8")) if HISTORY.exists() else []


def valid(p):
    return (isinstance(p, dict) and all(isinstance(p.get(k), str) and p[k].strip() for k in ("title", "caption"))
            and isinstance(p.get("slides"), list) and len(p["slides"]) == 3
            and all(isinstance(s, dict) and s.get("heading") and s.get("body") for s in p["slides"]))


def write_post(topic, used):
    prompt = f"""Tum ek Indian skill-teaching Instagram page ke writer ho.
Topic area: {topic}. Ek chhota, sach mein kaam ka tip likho, beginners ke liye.
Bhasha: aasaan Hindi (Devanagari), technical shabd aur English examples English mein. Emoji slides mein mat do.
Ye titles pehle ho chuke hain, inhe mat dohrao: {used}
Sirf JSON do:
{{"title": "max 8 shabd", "slides": [{{"heading": "max 5 shabd", "body": "max 35 shabd"}}, ... exactly 3],
  "caption": "2-3 line, aakhir mein save karne ko kaho aur 5 hashtags"}}"""
    for _ in range(3):
        post = gemini(prompt)
        if not valid(post):
            continue
        check = gemini("Is tip ke har step, formula, menu naam aur English sentence ko jaancho. "
                       'Sirf JSON do: {"ok": true/false, "reason": "..."}\n' + json.dumps(post, ensure_ascii=False))
        if check.get("ok") is True:
            return post
        print("Jaanch mein reject:", check.get("reason"))
    raise SystemExit("Sahi post nahi ban payi, aaj kuch post nahi hoga.")


def load_font(name, size):
    for d in (os.getenv("FONT_DIR"), "/usr/share/fonts/truetype/noto"):
        if d and (pathlib.Path(d) / name).exists():
            return ImageFont.truetype(str(pathlib.Path(d) / name), size)
    raise SystemExit(f"Font nahi mila: {name} (fonts-noto-core install karo)")


def font(size, bold=False):
    """(Hindi font, English font) - Noto Devanagari mein English letters nahi hote."""
    weight = "Bold" if bold else "Regular"
    return (load_font(f"NotoSansDevanagari-{weight}.ttf", size), load_font(f"NotoSans-{weight}.ttf", size))


def runs(text, f):
    for part in re.findall(r"[\u0900-\u097F\u200c\u200d]+|[^\u0900-\u097F\u200c\u200d]+", text):
        yield part, f[0] if "\u0900" <= part[0] <= "\u097f" else f[1]


def width_of(d, text, f):
    return sum(d.textlength(part, font=pf) for part, pf in runs(text, f))


def put(d, x, y, text, f, fill, align="left"):
    """y = line ka upar wala kinara."""
    if align != "left":
        x -= width_of(d, text, f) / (1 if align == "right" else 2)
    baseline = y + f[1].size
    for part, pf in runs(text, f):
        d.text((x, baseline), part, font=pf, fill=fill, anchor="ls")
        x += d.textlength(part, font=pf)


def wrap(draw, text, f, width):
    lines, line = [], ""
    for word in str(text).split():
        trial = (line + " " + word).strip()
        if line and width_of(draw, trial, f) > width:
            lines.append(line)
            line = word
        else:
            line = trial
    return lines + [line]


def slide(topic, heading, body, number, total, path):
    img = Image.new("RGB", (1080, 1350), COLORS[topic])
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((50, 170, 1030, 1210), radius=40, fill="#FFFDF7")
    put(d, 60, 70, topic.upper(), font(44, True), "white")
    put(d, 1020, 70, f"{number}/{total}", font(40), "white", "right")
    size = 84
    while True:  # lamba text ho to font chhota karo
        hf, bf = font(size, True), font(int(size * 0.62))
        head, text = wrap(d, heading, hf, 860), wrap(d, body, bf, 860) if body else []
        height = len(head) * int(size * 1.45) + 50 + len(text) * int(size * 1.02)
        widest = max([width_of(d, x, hf) for x in head] + [width_of(d, x, bf) for x in text])
        if (height <= 960 and widest <= 880) or size <= 36:
            break
        size -= 4
    y = 690 - height // 2
    for x in head:
        put(d, 110, y, x, hf, COLORS[topic])
        y += int(size * 1.45)
    y += 50
    for x in text:
        put(d, 110, y, x, bf, "#1F2933")
        y += int(size * 1.02)
    footer = HANDLE or "Roz ek nayi skill"
    put(d, 540, 1248, footer, font(38), "white", "center")
    img.save(path, "JPEG", quality=92)


def render(topic, post):
    OUT.mkdir(exist_ok=True)
    pages = [(post["title"], "Swipe karke seekho")] + [(s["heading"], s["body"]) for s in post["slides"]]
    files = []
    for i, (h, b) in enumerate(pages, 1):
        files.append(f"slide{i}.jpg")
        slide(topic, h, b, i, len(pages), OUT / files[-1])
    return files


def make():
    if not features.check("raqm"):
        raise SystemExit("Hindi text ke liye libraqm / libfribidi chahiye.")
    history = load_history()
    topic = TOPICS[len(history) % len(TOPICS)]
    post = write_post(topic, [h["title"] for h in history][-90:])
    post.update(topic=topic, files=render(topic, post))
    (OUT / "post.json").write_text(json.dumps(post, ensure_ascii=False, indent=2), encoding="utf-8")
    print(topic, "|", post["title"])


def ig(method, path, **params):
    params["access_token"] = os.environ["IG_ACCESS_TOKEN"]
    kw = {"params": params} if method == "GET" else {"data": params}
    r = requests.request(method, f"{IG_API}/{path}", timeout=60, **kw)
    if not r.ok:
        raise SystemExit(f"Instagram error {r.status_code}: {r.text[:400]}")
    return r.json()


def wait_ready(cid):
    for _ in range(30):
        status = ig("GET", cid, fields="status_code").get("status_code")
        if status == "FINISHED":
            return
        if status in ("ERROR", "EXPIRED"):
            raise SystemExit(f"Media {cid} fail: {status}")
        time.sleep(10)
    raise SystemExit("Instagram media time par ready nahi hua.")


def publish():
    post = json.loads((OUT / "post.json").read_text(encoding="utf-8"))
    base = os.environ["MEDIA_BASE_URL"].rstrip("/")
    user = os.environ["IG_USER_ID"]
    children = []
    for name in post["files"]:
        cid = ig("POST", f"{user}/media", image_url=f"{base}/{name}", is_carousel_item="true")["id"]
        wait_ready(cid)
        children.append(cid)
    box = ig("POST", f"{user}/media", media_type="CAROUSEL", children=",".join(children),
             caption=post["caption"], is_ai_generated="true")["id"]
    wait_ready(box)
    media = ig("POST", f"{user}/media_publish", creation_id=box)["id"]
    history = load_history() + [{"date": datetime.date.today().isoformat(), "topic": post["topic"],
                                 "title": post["title"], "media_id": media}]
    HISTORY.write_text(json.dumps(history, ensure_ascii=False, indent=2), encoding="utf-8")
    print("Post ho gaya:", media)


if __name__ == "__main__":
    {"make": make, "publish": publish}[sys.argv[1]]()
