"""Works out what a part is from the seller's words, and whether parts fit together.

Anything the text doesn't say stays unknown and is reported as "check", never as a fit.
"""
import re
import unicodedata
from functools import lru_cache

CHIPSETS = {
    "AM4": "A320 B350 X370 B450 X470 A520 B550 X570",
    "AM5": "A620 B650 X670 B840 B850 X870",
    "LGA1155": "H61 H67 P67 Z68 B75 H77 Z77",
    "LGA1150": "H81 B85 H87 Z87 H97 Z97",
    "LGA1151 (6th/7th gen)": "H110 B150 H170 Z170 B250 H270 Z270",
    "LGA1151 (8th/9th gen)": "H310 B360 B365 H370 Z370 Z390",
    "LGA1200": "H410 B460 H470 Z490 H510 B560 H570 Z590",
    "LGA1700": "H610 B660 H670 Z690 B760 H770 Z790",
    "LGA1851": "H810 B860 Z890",
}
CHIP_SOCKET = {c: s for s, cs in CHIPSETS.items() for c in cs.split()}
CHIP_RE = re.compile(r"(?<![A-Z0-9])(" + "|".join(CHIP_SOCKET) + r")(?!\d)", re.I)
SOCKET_DDR = {"AM4": 4, "AM5": 5, "LGA1200": 4, "LGA1851": 5, "LGA1155": 3, "LGA1150": 3,
              "LGA1151 (8th/9th gen)": 4}
INTEL_GEN = {2: "LGA1155", 3: "LGA1155", 4: "LGA1150",
             6: "LGA1151 (6th/7th gen)", 7: "LGA1151 (6th/7th gen)",
             8: "LGA1151 (8th/9th gen)", 9: "LGA1151 (8th/9th gen)",
             10: "LGA1200", 11: "LGA1200", 12: "LGA1700", 13: "LGA1700", 14: "LGA1700"}

# Typical graphics card power draw in watts, for a rough power supply estimate
GPU_WATTS = {
    "RTX": {"5090": 575, "5080": 360, "5070TI": 300, "5070": 250, "5060TI": 180, "5060": 145, "5050": 130,
            "4090": 450, "4080SUPER": 320, "4080": 320, "4070TISUPER": 285, "4070TI": 285, "4070SUPER": 220,
            "4070": 200, "4060TI": 165, "4060": 115, "3090TI": 450, "3090": 350, "3080TI": 350, "3080": 320,
            "3070TI": 290, "3070": 220, "3060TI": 200, "3060": 170, "3050": 130, "2080TI": 260,
            "2080SUPER": 250, "2080": 225, "2070SUPER": 215, "2070": 185, "2060SUPER": 175, "2060": 160},
    "GTX": {"1660TI": 120, "1660SUPER": 125, "1660": 120, "1650SUPER": 100, "1650": 75, "1080TI": 250,
            "1080": 180, "1070TI": 180, "1070": 150, "1060": 120, "1050TI": 75, "1050": 75},
    "RX": {"9070XT": 304, "9070": 220, "9060XT": 180, "7900XTX": 355, "7900XT": 315, "7900GRE": 260,
           "7800XT": 263, "7700XT": 245, "7600XT": 190, "7600": 165, "6950XT": 335, "6900XT": 300,
           "6800XT": 300, "6800": 250, "6750XT": 250, "6700XT": 230, "6700": 175, "6650XT": 180,
           "6600XT": 160, "6600": 132, "6500XT": 107, "6400": 53, "5700XT": 225, "5700": 180,
           "5600XT": 150, "5500XT": 130, "590": 225, "580": 185, "570": 150, "480": 150, "470": 120},
    "ARC": {"B580": 190, "B570": 150, "A770": 225, "A750": 225, "A580": 185, "A380": 75, "A310": 75},
}
# Graphics memory in GB, only for models that were sold with one size
GPU_VRAM = {f"{family} {model}": gb for gb, families in {
    4: {"GTX": "1650 1650SUPER 1050TI", "RX": "6400", "ARC": "A310"},
    6: {"GTX": "1660 1660TI 1660SUPER", "RX": "5600XT", "ARC": "A380"},
    8: {"RTX": "5060 5050 4060 3070 3070TI 3060TI 2080 2080SUPER 2070 2070SUPER 2060SUPER",
        "GTX": "1080 1070 1070TI", "RX": "7600 6650XT 6600XT 6600 5700XT 5700", "ARC": "A750 A580"},
    10: {"RX": "6700", "ARC": "B570"},
    11: {"RTX": "2080TI", "GTX": "1080TI"},
    12: {"RTX": "5070 4070 4070SUPER 4070TI 3080TI", "RX": "7700XT 6750XT 6700XT", "ARC": "B580"},
    16: {"RTX": "5080 5070TI 4080 4080SUPER 4070TISUPER",
         "RX": "9070XT 9070 7900GRE 7800XT 7600XT 6950XT 6900XT 6800XT 6800"},
    20: {"RX": "7900XT"}, 24: {"RTX": "4090 3090 3090TI", "RX": "7900XTX"}, 32: {"RTX": "5090"},
}.items() for family, models in families.items() for model in models.split()}
GPU_BRAND = {"RTX": "NVIDIA", "GTX": "NVIDIA", "RX": "AMD", "ARC": "Intel"}
ACCESSORY = re.compile(r"\b(brackets?|backplates?|io shield|extension|waterblock|adapter|adaptor|"
                       r"controller|mining rig|cable kit|dock|enclosure)\b", re.I)
FAN_ONLY = re.compile(r"\bfans?\b|\bLL1[24]0\b|\bQL ?120\b|\bSP120\b", re.I)
COOLER = re.compile(r"\bcooler\b|\baio\b|\bliquid\b|\bnh-|\bkraken\b|\bh\d{2,3}i\b|\bfreezer\b", re.I)
LIQUID = re.compile(r"\baio\b|\bliquid\b|coreliquid|\bkraken\b|\bh\d{2,3}i\b|\bml\d{3}\b|all-in-one", re.I)


def clean(text):
    text = unicodedata.normalize("NFKC", text or "").replace("™", " ").replace("®", " ")
    return re.sub(r"(?<=\w)TM\b", " ", text)


def cpu(text):
    s = {}
    m = re.search(r"\b(?:(?:ryzen|r)\s*[3579]\s*(?:pro\s*)?)?([1-9]\d00|\d{2}[05]0|\d{3}[0-9])\s?(x3d|xt|x|gt|ge|g|f)?\b(?!\s*(?:mhz|w\b))",
                  re.sub(r"(?i)\bam[45]\b", " ", text), re.I)
    amd = re.search(r"ryzen|\bamd\b|\br[3579]\b|\bam[45]\b", text, re.I) or \
        (m and re.search(r"x3d|x\b|xt\b", m[2] or "", re.I) and not re.search(r"\bi[3579]\b|intel", text, re.I))
    if re.search(r"threadripper|epyc|xeon", text, re.I):
        return s
    if amd and m:
        n, suffix = int(m[1]), (m[2] or "").upper()
        if 1000 <= n < 6000:
            s = {"socket": "AM4", "ryzen": n, "graphics": suffix.startswith("G"), "apu": suffix.startswith("G")}
        elif 7000 <= n < 10000:
            s = {"socket": "AM5", "ryzen": n, "graphics": suffix != "F"}
            if n == 8700 and suffix == "F":
                s["graphics"] = False
        if s:
            s["watts"] = 230 if n % 1000 >= 900 and n >= 7000 else 145 if n % 1000 >= 700 else 90
        return s
    m = re.search(r"\bultra\s*[3579]?\s*(2\d\d)\s*([a-z]*)", text, re.I)
    if m:
        return {"socket": "LGA1851", "graphics": "F" not in m[2].upper(), "watts": 200}
    m = re.search(r"\bi([3579])[\s-]*(\d{4,5})\s?([a-z]{0,2})\b", text, re.I) or \
        re.search(r"()\b(1[0-4]\d{3})\s?(kf|ks|k|f|t)?\b", text, re.I)
    if m:
        n, suffix = m[2], (m[3] or "").upper()
        gen = int(n[:2]) if len(n) == 5 else int(n[0])
        if suffix in ("H", "HK", "HX", "HQ", "MQ", "U", "P", "X", "XE") or \
                (len(n) == 4 and n[1] in "89" and n[0] in "34567"):
            return {}  # laptop and workstation chips use other sockets
        if gen not in INTEL_GEN:
            return {}
        high = "K" in suffix
        watts = {"9": 250, "7": 200}.get(m[1], 150) if high else 100 if suffix == "T" else 200 if m[1] in ("7", "9") else 120
        return {"socket": INTEL_GEN[gen], "intel": gen, "graphics": "F" not in suffix, "watts": watts}
    if re.search(r"\bG(59|64|65|66)\d\d\b", text, re.I):
        return {"socket": "LGA1200", "graphics": True, "watts": 60}
    return s


def board(text):
    s = {}
    m = CHIP_RE.search(text)
    if m:
        chip = m[1].upper()
        s.update(chip=chip, socket=CHIP_SOCKET[chip])
        after = text[m.end():m.end() + 3].upper()
        if re.search(r"\bITX\b", text, re.I) or re.match(r"-?I(?![A-Z])", after):
            s["size"] = "ITX"
        elif re.search(r"m-?atx|micro", text, re.I) or re.match(r"\s?M(?![A-Z])", after) or re.match(r"-G ", after):
            s["size"] = "mATX"
        elif re.search(r"\be-?atx\b", text, re.I):
            s["size"] = "E-ATX"
        elif re.search(r"\batx\b", text, re.I):
            s["size"] = "ATX"
    ddr = memory_type(text) or SOCKET_DDR.get(s.get("socket"))
    if ddr:
        s["ddr"] = ddr
    if re.search(r"\blaptop\b|\bTUFF? Gaming A1\d\b", text, re.I):
        s["accessory"] = True
    return s


def memory_type(text):
    m = re.search(r"\bddr\s*([2345])|\bD([45])\b|\bPC([345])L?[-\s]", text, re.I)
    return int(next(g for g in m.groups() if g)) if m else None


def memory(text):
    s = {}
    ddr = memory_type(text)
    if ddr:
        s["ddr"] = ddr
    if re.search(r"so-?dimm|laptop", text, re.I):
        s["laptop"] = True
    if re.search(r"\b(lr|r)dimm|\becc\b", text, re.I):
        s["server"] = True
    kits = [(int(a), int(b)) for a, b in re.findall(r"(?<!\d)(\d{1,2})\s*[x*×]\s*(\d{1,3})\s*gb?\b", text, re.I)] or \
        [(int(a), int(b)) for a, b in re.findall(r"(?<!\d)(\d{1,3})\s*gb\s*[x*×]\s*(\d{1,2})\b", text, re.I)]
    one = re.search(r"(?<!\d)(\d{1,3})\s*gb\b", text, re.I)
    if kits or one:
        s["gb"] = sum(a * b for a, b in kits) or int(one[1])
    for pattern in (r"(?<!\d)(\d{3,4})\s*(?:mhz?|mt/?s)", r"\b(?:ddr[2-5]L?|pc[45]|F[45])[\s-]*(\d{3,4})(?!\d|\s*[gm]b)",
                    r"(?<!\d)(\d{4})\s*ddr[2-5]"):
        m = re.search(pattern, text, re.I)
        if m and 800 <= int(m[1]) < 10000:
            s["speed"] = int(m[1])
            break
    return s


def gpu_name(family, model):
    name = re.sub(r"(TI|SUPER|XTX|XT|GRE)", r" \1", model).replace("TI", "Ti").replace("SUPER", "Super")
    return f"{'Arc' if family == 'ARC' else family} {name}"


GPU_NAMES = {gpu_name(f, m): w for f, models in GPU_WATTS.items() for m, w in models.items()}


def gpu_specs(family, model, text):
    s = {"watts": GPU_WATTS[family][model], "model": gpu_name(family, model), "brand": GPU_BRAND[family]}
    m = re.search(r"(?<!\d)(2|3|4|6|8|10|11|12|16|20|24|32) ?G(?:B|IG)?(?![A-Z])", text)
    vram = GPU_VRAM.get(f"{family} {model}") or (m and int(m[1]))
    return {**s, "vram": vram} if vram else s


def gpu(text):
    t = re.sub(r"[\s-]+", " ", text.upper())
    for family, start in (("RTX", "RTX"), ("GTX", "GTX"), ("RX", "(?:RX|RADEON)"), ("ARC", "ARC")):
        m = re.search(start + r" ?([AB]?\d{3,4}) ?(TI SUPER|TI|SUPER|XTX|XT|GRE)?", t)
        if m:
            model = m[1] + (m[2] or "").replace(" ", "")
            return gpu_specs(family, model, t) if model in GPU_WATTS[family] else {}
    # sellers sometimes leave out RTX or RX
    for m in re.finditer(r"\b(\d{4}) ?(TI SUPER|TI|SUPER|XTX|XT|GRE)?\b", t):
        for family, models in GPU_WATTS.items():
            model = m[1] + (m[2] or "").replace(" ", "")
            if model in models:
                return gpu_specs(family, model, t)
    return {}


def storage(text):
    s = {"sas": True} if re.search(r"\bSAS\b", text) and not re.search(r"\bSATA\b", text) else {}
    if re.search(r"nvme|pcie|\bSN\d{3}", text, re.I):
        s["kind"] = "NVMe SSD"
    elif re.search(r"\bssd", text, re.I):
        s["kind"] = "SATA SSD" if re.search(r"\bsata\b|2\.5", text, re.I) else "SSD"
    elif re.search(r"\bhdd|hard drive|3\.5\"", text, re.I):
        s["kind"] = "Hard drive"
    sizes = {round(float(n) * (1000 if u.lower() == "t" else 1))
             for n, u in re.findall(r"(?<![\d.])(\d{1,4}(?:\.\d+)?)\s*([tg])b\b", text, re.I)}
    if len(sizes) == 1:  # several sizes means several drives, so the price is for an unknown one
        s["gb"] = sizes.pop()
    return s


def psu(text):
    s = {}
    m = re.search(r"\b(\d{3,4})\s*w(?:atts?)?\b", text, re.I) or \
        re.search(r"(?<!\d)(1?\d{2}0|1[0-6]00)(?=[A-Z]{0,2}\d{0,2}[A-Z]{0,2}\b)", text)
    if m and 200 <= int(m[1]) <= 2000:
        s["watts"] = int(m[1])
    if re.search(r"\blaptop\b|\bAC adapter\b|\bDC adapter\b", text, re.I):
        s["accessory"] = True
    return s


def case(text):
    if re.search(r"\be-?atx\b|full tower", text, re.I):
        return {"max": "E-ATX"}
    without = re.sub(r"(?i)(m|micro|mini)[\s-]*(atx|itx)", " ", text)
    if re.search(r"\batx\b|mid[\s-]*tower", without, re.I):
        return {"max": "ATX"}
    if re.search(r"\bm-?atx|micro[\s-]*atx", text, re.I):
        return {"max": "mATX"}
    if re.search(r"\bitx\b", text, re.I):
        return {"max": "ITX"}
    return {}


def cooling(text):
    s = {}
    if not COOLER.search(text):
        if FAN_ONLY.search(text):
            s["accessory"] = True
    if LIQUID.search(text):
        s["kind"] = "Liquid"
    elif re.search(r"\bcooler\b(?! ?master)|\bnh-|\bwraith\b|cooler.*\btower\b|master v\d", text, re.I):
        s["kind"] = "Air"
    names = set()
    if re.search(r"\bam4\b", text, re.I):
        names |= {"AM4", "AM5"} if not re.search(r"\bam3\b", text, re.I) else {"AM4"}
    if re.search(r"\bam5\b|\bamd only\b", text, re.I):
        names |= {"AM5"} if "am5" in text.lower() else {"AM4", "AM5"}
    for n in re.findall(r"1[127]00|115[015x]|1851", text, re.I):
        # 115x and 1200 share the same cooler mounting holes
        names |= {"LGA1200", "LGA115"} if n != "1700" and n != "1851" else {"LGA1700", "LGA1851"}
    if names:
        s["sockets"] = sorted(names)
    return s


READERS = {"CPU": cpu, "Motherboard": board, "Memory": memory, "GPU": gpu,
           "Power supply": psu, "Case": case, "Storage": storage, "Cooling": cooling}


def specs(row):
    return _specs(row["type"], row["item"], row["title"], row.get("condition", ""))


@lru_cache(maxsize=4096)
def _specs(kind, item, title, condition):
    reader = READERS.get(kind)
    if not reader:
        return {}
    item, title = clean(item), clean(title)
    s = reader(item)
    if kind != "Cooling":  # the post title often adds what the item leaves out
        s = {**reader(item + " | " + title), **s}
    else:
        s = {**reader(title), **s} if not s else s
    main = re.split(r"\s\+\s|\(|\bwith\b|\bincl", item)[0]  # "Case + bracket" is still a case
    if ACCESSORY.search(main):
        s["accessory"] = True
    if re.search(r"(?<!not )(?<!nothing )\bfaulty\b|(?<!my )\bbroken\b|\bnot working\b|\bfor (parts|spares)\b",
                 f"{item} {title} {condition}", re.I):
        s["faulty"] = True
    return s


SIZES = ["ITX", "mATX", "ATX", "E-ATX"]
SINGLE = {"CPU", "GPU", "Motherboard", "Power supply", "Case"}
NEEDED = ["CPU", "Motherboard", "Memory", "Storage", "Power supply", "Case"]


def needed_watts(cpu_s, gpu_s):
    """Rough supply size: parts at full load plus 75 W for the rest and 30% headroom."""
    load = cpu_s.get("watts", 120) + gpu_s.get("watts", 0) + 75
    return -(-load * 13 // 10 // 50) * 50


def check(parts):
    """Return [{level, text}] with level problem, check or ok. Each part needs type, item, title."""
    out = []
    say = lambda level, text: out.append({"level": level, "text": text})
    known = [(p, specs(p)) for p in parts]
    pick = {}
    for p, s in known:
        if s.get("faulty"):
            say("problem", f"The seller describes this as faulty: {p['item']}")
        if s.get("accessory"):
            say("check", f"This looks like an accessory or a laptop part, not a full {p['type'].lower()}: {p['item']}")
        else:
            pick.setdefault(p["type"], []).append(s)
    one = lambda t: pick.get(t, [None])[0]
    c, b, g, w, box = (one(t) for t in ("CPU", "Motherboard", "GPU", "Power supply", "Case"))

    if c is not None and b is not None:
        cs, bs = c.get("socket"), b.get("socket")
        if not cs or not bs:
            say("check", "I couldn't tell the socket of the " +
                (" or ".join(n for n, v in (("CPU", cs), ("motherboard", bs)) if not v)) + ". Confirm they match.")
        elif cs != bs:
            say("problem", f"The CPU needs {cs}, but the motherboard is {bs}.")
        else:
            level, text = generation(c, b)
            say(level, text or f"The CPU and motherboard both use {cs}.")

    for m in pick.get("Memory", []):
        if m.get("laptop"):
            say("problem", "The memory is laptop size (SO-DIMM) and won't fit a desktop motherboard.")
        elif m.get("server"):
            say("problem", "The memory looks like server memory, which most desktop motherboards can't use.")
        elif b is not None or c is not None:
            want = (b or {}).get("ddr") or (SOCKET_DDR.get(c.get("socket")) if c and b is None else None)
            if not want or not m.get("ddr"):
                say("check", "I couldn't confirm the memory type. Check that the motherboard and memory are the same DDR version.")
            elif want != m["ddr"]:
                say("problem", f"The memory is DDR{m['ddr']}, but the motherboard needs DDR{want}." if b is not None
                    else f"The memory is DDR{m['ddr']}, but this CPU needs DDR{want}.")
            else:
                say("ok", f"The memory type matches (DDR{want}).")
    if len({m["ddr"] for m in pick.get("Memory", []) if m.get("ddr")}) > 1:
        say("problem", "You picked memory of different DDR versions. They can't be mixed.")

    if any(d.get("sas") for d in pick.get("Storage", [])):
        say("problem", "This is a SAS server drive. It needs a special controller card and won't plug into a normal motherboard.")

    if b is not None and box is not None:
        size, most = b.get("size"), box.get("max")
        if size and most and SIZES.index(size) > SIZES.index(most):
            say("problem", f"The motherboard is {size}, but the case only takes up to {most}.")
        elif size and most:
            say("ok", f"The {size} motherboard fits the case.")
        else:
            say("check", "Check that the case takes the motherboard's size. The posts don't say enough.")

    if w is not None and (c is not None or g is not None):
        have, need = w.get("watts"), needed_watts(c or {}, g or {})
        unsure = (c is not None and "watts" not in c) or (g is not None and "watts" not in g)
        if not have:
            say("check", f"I couldn't read the power supply's wattage. Aim for about {need} W or more.")
        elif have < need:
            say("problem" if have * 1.3 < need else "check",
                f"The power supply is {have} W. I estimate this build needs about {need} W.")
        elif unsure:
            say("check", "I couldn't identify the CPU or graphics card, so check the power supply is big enough.")
        else:
            say("ok", f"The {have} W power supply covers my estimate of {need} W.")
    if g is not None and box is not None:
        say("check", "Check that the graphics card's length fits the case.")

    for k in pick.get("Cooling", []):
        if c is None or k.get("accessory"):
            continue
        cs = (c.get("socket") or "").split(" ")[0]
        fits = k.get("sockets")
        if fits and cs and not any(cs.startswith(f) for f in fits):
            say("check", f"The cooler's post doesn't mention {cs}. Ask the seller about brackets.")
        elif not fits or not cs:
            say("check", f"Ask the seller whether the cooler has {cs or 'the right'} brackets.")
        else:
            say("ok", f"The cooler's post covers {cs}.")

    if c is not None and g is None and "Combo / full PC" not in pick:
        if c.get("graphics") is False:
            say("problem", "This CPU has no built-in graphics, so the PC needs a graphics card.")
        elif "graphics" not in c:
            say("check", "I couldn't tell if this CPU has built-in graphics. If not, add a graphics card.")
    if parts:
        if "Combo / full PC" in pick:
            say("check", "You picked a combo or full PC. I can't read what's inside it, so check its post before adding more parts.")
        else:
            missing = [t.lower() if t != "CPU" else t for t in NEEDED if t not in pick]
            if missing:
                say("todo", "Still needed: " + ", ".join(missing) + ".")
            if c is not None and "Cooling" not in pick:
                say("todo", "Add a CPU cooler unless the CPU comes with one.")
    return out


SOLD = re.compile(r"[(\[]\s*sold\s*[)\]]|^\W*sold\b(?! as)|[-–|:]\s*sold\W*$", re.I)


def meets(row, wants):
    """Compare a listing with the requirements: ("yes" | "check" | "no", reasons)."""
    s, kind, no, ask = specs(row), row["type"], [], []

    def need(key, ok, miss, unknown):
        if key not in s:
            ask.append(unknown)
        elif not ok(s[key]):
            no.append(miss)

    if s.get("faulty"):
        no.append("The seller describes this as faulty.")
    if s.get("accessory"):
        no.append("This looks like an accessory or a laptop part.")
    if s.get("laptop") or s.get("server") or s.get("sas"):
        no.append("This is not for a normal desktop PC.")
    if SOLD.search(row["item"]) or SOLD.search(row["title"]):
        no.append("The seller marked this as sold.")
    cap = wants.get("max", {}).get(kind)
    if cap is not None:
        if row.get("price") is None:
            ask.append("The post has no clear price.")
        elif row["price"] > cap:
            no.append("Over your price limit.")
    socket, cards = wants.get("socket"), wants.get("gpu") or []
    cards = [cards] if isinstance(cards, str) else cards  # older saved requirements hold one card
    ddr = wants.get("ddr") or SOCKET_DDR.get(socket)

    if kind in ("CPU", "Motherboard"):
        need("socket", lambda v: not socket or v == socket, f"Not {socket}.", "The post doesn't say the socket.")
    if kind == "CPU" and "none" in cards:
        need("graphics", bool, "No built-in graphics.", "The post doesn't say if it has built-in graphics.")
    if kind == "Memory" or kind == "Motherboard" and ddr:
        need("ddr", lambda v: not ddr or v == ddr, f"Not DDR{ddr}.", "The post doesn't say the memory type.")
    if kind == "Memory":
        for key, unit in (("gb", "GB"), ("speed", "MHz")):
            least = wants.get("ram_" + key)
            if least:
                need(key, lambda v: v >= least, f"Less than {least} {unit}.",
                     "The post doesn't say the " + ("size." if key == "gb" else "speed."))
    if kind == "GPU":
        if "none" in cards:
            no.append("You chose no graphics card.")
        else:
            need("model", lambda v: not cards or v in cards or s["brand"] in cards,
                 "Not a card you picked.", "I couldn't identify this card.")
    if kind == "Power supply":
        # with several cards, enough for the smallest one; suggest() checks the card it picks
        least = 0
        if cards and all(c in GPU_NAMES for c in cards):
            least = min(needed_watts({}, {"watts": GPU_NAMES[c]}) for c in cards)
        need("watts", lambda v: v >= least, f"Your graphics card needs about {least} W.",
             "The post doesn't say the wattage.")
    if kind == "Storage":
        drive = wants.get("storage_kind", "")
        need("kind", lambda v: drive in v, f"Not an {drive}.", "The post doesn't say what kind of drive this is.")
        least = wants.get("storage_gb")
        if least:
            need("gb", lambda v: v >= least, "Smaller than you want.", "The post doesn't give one clear size.")
    if kind == "Case":
        need("max", bool, "", "The post doesn't say which motherboard sizes fit.")
    if kind == "Cooling":
        need("kind", bool, "", "I couldn't tell what kind of cooler this is.")
        if socket and not any(socket.startswith(f) for f in s.get("sockets", [])):
            ask.append(f"The post doesn't mention {socket}.")
    if kind == "Combo / full PC":
        ask.append("I can't read which parts are inside. Open the post.")
    return ("no", no) if no else ("check", ask) if ask else ("yes", [])


def suggest(build, rows, wants):
    """A low-cost set for the part types still missing: (picked rows, fit notes on the whole set)."""
    # ponytail: picks the cheapest type by type, not the cheapest set overall
    if any(p["type"] == "Combo / full PC" for p in build):
        return [], []
    have, parts, picks = {p["type"] for p in build}, list(build), []
    usable = {}
    for r in sorted((r for r in rows if r["price"] and not r.get("check")), key=lambda r: r["price"]):
        if r["type"] not in have and meets(r, wants)[0] == "yes":
            usable.setdefault(r["type"], []).append(r)
    for kind in ("GPU", "CPU", "Motherboard", "Memory", "Storage", "Power supply", "Case"):
        for r in usable.get(kind, []):
            if conflicts(parts, r):
                continue
            if kind == "CPU" and "Motherboard" in usable and \
                    not any(not conflicts(parts + [r], b) for b in usable["Motherboard"]):
                continue  # nothing on the list to plug it into
            if kind == "Power supply":
                known = {p["type"]: specs(p) for p in parts}
                if specs(r)["watts"] < needed_watts(known.get("CPU", {}), known.get("GPU", {})):
                    continue
            parts.append(r)
            picks.append(r)
            break
    return picks, [m for m in check(parts) if m["level"] in ("problem", "check")] if picks else []


def generation(c, b):
    """Same socket, but some CPU and chipset pairs still don't work."""
    chip, r, i = b.get("chip"), c.get("ryzen"), c.get("intel")
    if chip is None:
        return "ok", ""
    if r and r < 6000:
        old_zen = r < 3000 or (c.get("apu") and r < 4000)
        if chip in ("A520", "B550") and old_zen:
            return "problem", f"{chip} motherboards don't support this older Ryzen CPU."
        if chip == "X570" and r < 2000:
            return "problem", "X570 motherboards don't support first-generation Ryzen CPUs."
        if r >= 4000 and chip in ("A320", "B350", "X370", "B450", "X470") or r >= 3000 and not old_zen and chip in ("A320", "B350", "X370"):
            return "check", f"Both use AM4, but the {chip} motherboard may need a BIOS update for this CPU."
    if r and r >= 9000 and chip in ("A620", "B650", "X670"):
        return "check", f"Both use AM5, but the {chip} motherboard may need a BIOS update for this CPU."
    if i == 11 and chip in ("H410", "B460"):
        return "problem", f"{chip} motherboards generally don't support 11th-generation Intel CPUs."
    if i == 11 and chip in ("H470", "Z490"):
        return "check", f"The {chip} motherboard may need a BIOS update for this CPU."
    if i in (13, 14) and chip in ("H610", "B660", "H670", "Z690"):
        return "check", f"Both use LGA1700, but the {chip} motherboard may need a BIOS update for this CPU."
    return "ok", ""


def conflicts(build, row):
    """New problems that adding this listing would cause."""
    kept = [p for p in build if not (p["type"] == row["type"] and row["type"] in SINGLE)]
    texts = lambda ps: [m["text"] for m in check(ps) if m["level"] == "problem"]
    before = texts(kept)
    return [t for t in texts(kept + [row]) if t not in before and "needs a graphics card" not in t]
