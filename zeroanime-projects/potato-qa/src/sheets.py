"""Model, prop, set and effect sheets drawn with the same engine as the film."""
import json
import math
import os

from PIL import Image, ImageDraw

import potato_qa as Z
from potato_qa import P, Cam, poly, line, capsule, dot, ell, rgba, mix, text

OUT = os.path.join(Z.ROOT, "assets")
LABEL = Z.font(22)
SMALL = Z.font(16)
TITLE = Z.font(34)


def item(fn, cx, cy, k, w, h, bg=None):
    cam = Cam(cx, cy, k, w=w, h=h, ss=2)
    img = Image.new("RGB", (w * 2, h * 2), bg or P["haze_sage"])
    d = ImageDraw.Draw(img, "RGBA")
    fn(d, cam)
    return img.resize((w, h), Image.LANCZOS)


def sheet(w, h, title, sub):
    img = Image.new("RGB", (w, h), P["title_paper"])
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, w, 70], fill=P["caption_backing"])
    d.text((28, 35), title, font=TITLE, fill=P["title_paper"], anchor="lm")
    d.text((w - 28, 35), sub, font=SMALL, fill=P["script_gold"], anchor="rm")
    return img, d


def put(img, d, im, x, y, label):
    img.paste(im, (x, y))
    d.rectangle([x, y, x + im.width - 1, y + im.height - 1], outline=P["slab_mid"])
    d.text((x + 6, y + im.height + 8), label, font=SMALL, fill=P["caption_backing"])


# ------------------------------------------------------------------ inspector
def sheet_pose(yaw=0.0, body_yaw=0.0, **kw):
    p = Z.pose(0)
    p.update(dict(yaw=yaw, pitch=0.05, gx=0, gy=0.1, furrow=0, smile=0.1, blink=False, breath=0,
                  lean=0, Wr=(452, 690), u=(0.15, 1.0), curl=0.35, mode="over",
                  hero=((0, -999), 0, "belt"), body_yaw=body_yaw))
    p.update(kw)
    return p


def draw_legs(d, cam, sq=1.0):
    def X(x):
        return 540 + (x - 540) * sq
    poly(d, cam, [(X(474), 715), (X(606), 715), (X(600), 760), (X(480), 760)], P["slate_cloth"])
    for a, b in ((486, 536), (544, 594)):
        poly(d, cam, [(X(a), 740), (X(b), 740), (X(b - 6), 885), (X(a + 4), 885)], P["slate_cloth"])
        poly(d, cam, [(X(a), 740), (X(a + 18), 740), (X(a + 14), 885), (X(a + 4), 885)], mix(P["slate_cloth"], P["distant_blue_gray"], 0.35))
        poly(d, cam, [(X(a + 2), 885), (X(b - 4), 885), (X(b + 2), 905), (X(a - 6), 905)], P["dark_wood"])
        poly(d, cam, [(X(a - 6), 903), (X(b + 2), 903), (X(b + 2), 909), (X(a - 6), 909)], P["deep_canopy"])
    # coat hem over the trousers
    poly(d, cam, [(X(468), 720), (X(612), 720), (X(616), 768), (X(464), 768)], P["bone_linen_shade"])
    poly(d, cam, [(X(468), 720), (X(532), 720), (X(530), 768), (X(464), 768)], P["linen_light"])
    poly(d, cam, [(X(502), 720), (X(580), 720), (X(586), 790), (X(498), 790)], P["reed_cloth"])


def draw_inspector_full(d, cam, p):
    T = Z.make_T(p)
    sq = 0.78 + 0.22 * math.cos(p["body_yaw"])
    draw_legs(d, cam, sq)
    Z.draw_neck_torso(d, cam, T, p)
    Z.draw_head(d, cam, T, p)
    Z.draw_left_arm(d, cam, T, p)
    Z.draw_right_arm(d, cam, T, p)


def draw_profile(d, cam):
    """Left profile (facing screen-left), same skeleton heights as the front view."""
    hx, hy = 540, 522
    poly(d, cam, Z.ell(hx + 22, hy - 18, 11, 10, 14), P["hair"])
    head = [(hx - 16, hy - 22), (hx - 4, hy - 28), (hx + 16, hy - 24), (hx + 22, hy - 6), (hx + 18, hy + 14),
            (hx + 6, hy + 24), (hx - 8, hy + 26), (hx - 14, hy + 18), (hx - 15, hy + 12), (hx - 19, hy + 9),
            (hx - 16, hy + 3), (hx - 22, hy - 2), (hx - 18, hy - 10)]
    poly(d, cam, [(532, 538), (552, 538), (556, 574), (528, 574)], P["skin_shadow"])
    poly(d, cam, head, P["skin"])
    poly(d, cam, [(hx + 4, hy - 4), (hx + 22, hy - 6), (hx + 18, hy + 14), (hx + 6, hy + 24), (hx + 2, hy + 10)], P["skin_shadow"])
    poly(d, cam, Z.ell(hx + 8, hy + 2, 4, 6.5, 10), P["skin_shadow"])
    poly(d, cam, [(hx - 18, hy - 12), (hx - 4, hy - 31), (hx + 18, hy - 27), (hx + 25, hy - 8), (hx + 10, hy - 12), (hx - 6, hy - 14)], P["hair"])
    poly(d, cam, [(hx - 20, hy - 12), (hx - 5, hy - 33), (hx + 20, hy - 29), (hx + 34, hy - 18), (hx + 26, hy - 6), (hx - 6, hy - 14)], rgba(P["linen_light"], 0.35))
    poly(d, cam, [(hx - 12, hy - 1), (hx - 6, hy - 1.5), (hx - 8, hy + 0.8)], P["hair"])
    line(d, cam, [(hx - 14, hy - 7), (hx - 5, hy - 7.5)], P["hair"], 1.4)
    line(d, cam, [(hx - 16, hy + 14), (hx - 11, hy + 14.5)], P["lip"], 1.3)
    coat = [(526, 566), (556, 566), (566, 590), (570, 720), (512, 720), (510, 640), (514, 590)]
    poly(d, cam, coat, P["bone_linen_shade"])
    poly(d, cam, [(526, 566), (540, 566), (530, 720), (512, 720), (510, 640), (514, 590)], P["linen_light"])
    poly(d, cam, [(512, 606), (522, 606), (518, 790), (504, 790)], P["reed_cloth"])
    poly(d, cam, [(503, 604), (512, 600), (515, 690), (506, 694)], P["dark_wood"])  # clipboard edge-on
    capsule(d, cam, (540, 584), (548, 648), 11, 8.5, P["linen_light"])
    capsule(d, cam, (548, 648), (512, 672), 8.5, 6.5, P["linen_light"])
    Z.draw_glove(d, cam, (510, 674), (-1, -0.3), 0.7, side=-1)
    for a in (520, 538):
        poly(d, cam, [(a, 720), (a + 26, 720), (a + 22, 885), (a + 4, 885)], P["slate_cloth"])
        poly(d, cam, [(a - 10, 885), (a + 24, 885), (a + 24, 907), (a - 14, 907)], P["dark_wood"])
    poly(d, cam, [(512, 720), (572, 720), (576, 768), (508, 768)], P["bone_linen_shade"])


def draw_back(d, cam):
    hx, hy = 540, 522
    poly(d, cam, [(530, 538), (550, 538), (552, 574), (528, 574)], P["skin_shadow"])
    poly(d, cam, Z.ell(hx, hy, 21, 26, 22), P["hair"])
    poly(d, cam, Z.ell(hx, hy - 16, 12, 11, 14), mix(P["hair"], P["dark_wood"], 0.3))
    poly(d, cam, Z.ell(hx, hy - 4, 23.5, 29, 22), rgba(P["linen_light"], 0.32))
    line(d, cam, [(hx - 22, hy + 14), (hx, hy + 18), (hx + 22, hy + 14)], rgba(P["linen_light"], 0.8), 1.2)
    for s in (-1, 1):
        poly(d, cam, Z.ell(hx + s * 20, hy + 4, 3.5, 6, 10), P["skin_shadow"])
    coat = [(522, 566), (488, 578), (472, 604), (474, 650), (468, 730), (612, 730), (606, 650), (608, 604), (592, 578), (558, 566)]
    poly(d, cam, coat, P["bone_linen_shade"])
    poly(d, cam, coat[:6] + [(540, 730), (540, 566)], P["linen_light"])
    line(d, cam, [(540, 590), (540, 730)], rgba(P["slab_mid"], 0.6), 1)
    line(d, cam, [(526, 568), (476, 662)], P["reed_cloth"], 3.5)
    line(d, cam, [(554, 568), (604, 662)], mix(P["reed_cloth"], P["fir_green"], 0.5), 3.5)
    poly(d, cam, [(470, 660), (610, 660), (610, 668), (470, 668)], P["reed_cloth"])
    poly(d, cam, Z.ell(532, 668, 9, 5, 10, 0.4), P["reed_cloth"])
    poly(d, cam, Z.ell(548, 668, 9, 5, 10, -0.4), P["reed_cloth"])
    line(d, cam, [(536, 670), (528, 700)], P["reed_cloth"], 3)
    line(d, cam, [(544, 670), (554, 702)], P["reed_cloth"], 3)
    for S, Wr in (((488, 584), (470, 700)), ((592, 584), (612, 700))):
        E = ((S[0] + Wr[0]) / 2 + (-6 if S[0] < 540 else 6), (S[1] + Wr[1]) / 2)
        capsule(d, cam, S, E, 11, 8.5, P["linen_light"] if S[0] < 540 else P["bone_linen_shade"])
        capsule(d, cam, E, Wr, 8.5, 6.5, P["linen_light"] if S[0] < 540 else P["bone_linen_shade"])
        Z.draw_glove(d, cam, Wr, (0, 1), 0.4)
    draw_legs(d, cam)


def make_inspector_sheet():
    img, d = sheet(2400, 1640, "inspector — model sheet v1", f"{Z.STYLE_ID} · asset id: inspector · right-handed · head = 52 world px")
    views = [("FRONT", lambda dd, c: draw_inspector_full(dd, c, sheet_pose(0.0))),
             ("3/4 LEFT (film view)", lambda dd, c: draw_inspector_full(dd, c, sheet_pose(-0.45, -0.35))),
             ("3/4 RIGHT", lambda dd, c: draw_inspector_full(dd, c, sheet_pose(0.45, 0.35))),
             ("PROFILE (L)", draw_profile), ("BACK", draw_back)]
    for i, (name, fn) in enumerate(views):
        im = item(fn, 540, 700, 1.35, 440, 620)
        dd = ImageDraw.Draw(im)
        for hline in range(0, 8):  # head-unit guides
            y = (496 + 52 * hline - 700) * 1.35 + 310
            dd.line([(0, y), (440, y)], fill=rgba(P["terra_cotta_cloth"], 90) if False else P["far_light"], width=1)
        put(img, d, im, 30 + i * 472, 100, name)
    # expressions
    exprs = [("neutral / watching", {}), ("notices (eyes lead)", dict(yaw=-0.38, gx=-0.75, pitch=0.28)),
             ("inspects, frowns", dict(yaw=-0.08, pitch=0.5, furrow=1.0, smile=-0.5, gy=0.6)),
             ("blink", dict(blink=True)), ("nod, satisfied", dict(yaw=-0.36, pitch=0.38, smile=0.4))]
    for i, (name, kw) in enumerate(exprs):
        base = dict(yaw=-0.3)
        base.update(kw)
        p = sheet_pose(**base)
        im = item(lambda dd, c, p=p: (Z.draw_neck_torso(dd, c, Z.make_T(p), p), Z.draw_head(dd, c, Z.make_T(p), p)),
                  540, 535, 5.0, 300, 300)
        put(img, d, im, 30 + i * 320, 790, name)
    # hands
    hands = [("rest on rail", dict(Wr=(0, 0), u=(0.25, 1.0), curl=0.55)),
             ("open reach", dict(Wr=(0, 0), u=(0.35, 1.0), curl=0.05)),
             ("over-grip", dict(Wr=(0, 0), u=(0.35, 1.0), curl=0.85)),
             ("release, open", dict(Wr=(0, 0), u=(0.6, 0.5), curl=0.0))]
    for i, (name, kw) in enumerate(hands):
        def fn(dd, c, kw=kw):
            Z.draw_glove(dd, c, (0, -10), kw["u"], kw["curl"])
        put(img, d, item(fn, 2, 2, 7.0, 220, 220), 1650 + (i % 2) * 240, 790 + (i // 2) * 270, name)
    def cradle(dd, c):
        hc = (0, 0)
        Wr = (-Z.HERO_R[0] - 4, Z.HERO_R[1] * 0.6)
        Z.draw_cradle(dd, c, Wr, hc, "palm")
        Z.draw_hero(dd, c, hc, -1.2, shadow=False)
        Z.draw_cradle(dd, c, Wr, hc, "front")
    put(img, d, item(cradle, -2, 2, 7.0, 220, 220), 2140, 790, "cradle hold (with hero)")
    notes = ["Proportions: head 52 · shoulder span 104 · upper arm 64 · forearm 60 · hand 22 (world px).",
             "Anchors: shoulder R (488,584) · shoulder L (592,584) · head centre (540,522) · hip pivot (540,725).",
             "Wardrobe: linen coat (lit #D4C2A0 / shade #9F9983) · reed apron #53675D · slate undershirt and trousers",
             "  #465766 · nitrile gloves #7E98A3 · hairnet over dark bun #241C18 · skin #B88762 / #86604A.",
             "Right hand does all handling; the left arm cradles the clipboard in every shot.",
             "Key light from screen-left window: lit side and warm rim on the screen-left; terminator on the face.",
             "Exposure: quiet action on 2s; grab F95–105 and lob F190–215 on 1s."]
    for i, n in enumerate(notes):
        d.text((30, 1140 + i * 30), n, font=SMALL, fill=P["caption_backing"])
    img.save(os.path.join(OUT, "characters", "inspector-sheet.png"))


# ------------------------------------------------------------------ props
def make_potato_sheet():
    img, d = sheet(2000, 1100, "potatoes — prop sheet v1", "asset id: potatoes · belt family + hero (green patch, sprouts)")
    def fam(dd, c):
        for i, p_ in enumerate(Z.POTATOES[:10]):
            x = -110 + (i % 5) * 55
            y = -25 + (i // 5) * 50
            base = mix(P["potato"], P["potato_light"] if p_["tint"] > 0 else P["potato_shade"], abs(p_["tint"]))
            Z.draw_potato_facets(dd, c, x, y, p_["rx"], p_["ry"], p_["rot"], p_["seed"], base=base)
    put(img, d, item(fam, 0, 0, 3.4, 960, 420), 30, 100, "belt family: 9-vertex faceted outline, shade body, lit facet (key upper-left), 2 eyes, contact shadow")
    for i, r in enumerate([0.25, 1.2, -1.2, -2.4]):
        im = item(lambda dd, c, r=r: Z.draw_hero(dd, c, (0, 0), r), 0, 2, 12.0, 440, 400)
        put(img, d, im, 1020 + (i % 2) * 470, 100 + (i // 2) * 450,
            f"hero r={r:+.2f} " + {0: "(on belt: patch on limb)", 1: "(first turn)", 2: "(patch + sprouts facing)", 3: "(in flight)"}[i])
    def scale(dd, c):
        Z.draw_glove(dd, c, (-34, -12), (0.35, 1.0), 0.3)
        Z.draw_hero(dd, c, (10, 0), 0.25)
        poly(dd, c, [(-40, 22), (40, 22), (40, 24), (-40, 24)], P["caption_backing"])
    put(img, d, item(scale, 0, 0, 5.0, 960, 300), 30, 580, "scale: hero 28 × 23 world px vs gloved hand 22 px palm+fingers")
    d.text((30, 940), "Hero rotates about its vertical axis (r); patch and sprouts project from a unit sphere and clip at the limb.",
           font=SMALL, fill=P["caption_backing"])
    d.text((30, 970), "Grasp: over-grip from above on the belt (F096–F108), then cradle from below (F112–F203). Lands in bin at (354,637) F210.",
           font=SMALL, fill=P["caption_backing"])
    img.save(os.path.join(OUT, "props", "potatoes-sheet.png"))


def make_bin_sheet():
    img, d = sheet(1400, 760, "reject_bin — prop sheet v1", "asset id: reject_bin · terracotta crate, stencil, prior rejects")
    def front(dd, c):
        poly(dd, c, [(280, 600), (430, 600), (430, 740), (280, 740)], P["canopy_interior"])
        Z.draw_background.__wrapped__(dd, c) if hasattr(Z.draw_background, "__wrapped__") else None
        poly(dd, c, [(300, 646), (410, 646), (404, 630), (306, 630)], P["bin_shade"])
        poly(dd, c, [(306, 630), (404, 630), (404, 618), (306, 618)], mix(P["terra_cotta_cloth"], P["dark_wood"], 0.4))
        for k, (x, y) in enumerate([(322, 640), (340, 643), (378, 641), (395, 644), (360, 645)]):
            Z.draw_potato_facets(dd, c, x, y, 11, 8, 0.3 * k, 500 + k, base=mix(P["potato"], P["green_patch"], 0.45), shadow=False)
        Z.draw_hero(dd, c, Z.BIN_LAND, -3.15, shadow=False)
        Z.draw_bin_front(dd, c)
    put(img, d, item(front, 355, 670, 4.0, 640, 520), 30, 100, "front, as filmed (rim back 630 / front 646, opening reveals pile; hero lands at 354,637)")
    def top(dd, c):
        poly(dd, c, [(-60, -40), (60, -40), (60, 40), (-60, 40)], P["terra_cotta_cloth"])
        poly(dd, c, [(-52, -32), (52, -32), (52, 32), (-52, 32)], P["bin_shade"])
        for k in range(7):
            Z.draw_potato_facets(dd, c, -36 + (k % 4) * 24, -12 + (k // 4) * 24, 11, 8, 0.4 * k, 600 + k,
                                 base=mix(P["potato"], P["green_patch"], 0.45), shadow=False)
        line(dd, c, [(-60, 50), (60, 50)], P["caption_backing"], 1)
        text(dd, c, 0, 58, "110 world px", 6, P["caption_backing"])
    put(img, d, item(top, 0, 5, 4.0, 640, 520), 720, 100, "plan view: footprint 110 × 80, behind the belt, left of the inspector")
    img.save(os.path.join(OUT, "props", "reject-bin-sheet.png"))


def make_clipboard_sheet():
    img, d = sheet(1100, 700, "clipboard — prop sheet v1", "asset id: clipboard · held in left arm, all shots")
    p = sheet_pose()
    T = Z.make_T(p)
    put(img, d, item(lambda dd, c: Z.draw_left_arm(dd, c, T, p), 578, 645, 5.0, 520, 520), 30, 100,
        "as held: board 54 × 88, tilted ~8°, forearm across lower third")
    def flat(dd, c):
        poly(dd, c, [(-27, -44), (27, -44), (27, 44), (-27, 44)], P["dark_wood"])
        poly(dd, c, [(-23, -36), (23, -36), (23, 40), (-23, 40)], P["title_paper"])
        poly(dd, c, [(-11, -46), (11, -46), (11, -36), (-11, -36)], P["metal_light"])
        for i in range(6):
            y = -26 + i * 10
            poly(dd, c, [(-19, y), (-15, y), (-15, y + 4), (-19, y + 4)], rgba(P["slate_cloth"], 0.8))
            line(dd, c, [(-10, y + 2), (18, y + 2)], P["slab_mid"], 0.9)
            if i < 4:
                line(dd, c, [(-19, y + 2), (-17, y + 4), (-13.5, y - 1)], P["terra_cotta_cloth"], 0.9)
    put(img, d, item(flat, 0, 0, 5.0, 520, 520), 570, 100, "flat: checklist, 4 of 6 ticks (continuity: unchanged)")
    img.save(os.path.join(OUT, "props", "clipboard-sheet.png"))


# ------------------------------------------------------------------ environment and effects
def make_factory_sheet():
    img, d = sheet(2200, 1460, "factory — environment sheet v1", "asset id: factory · Line 3 grading shed · one axis, four cameras")
    plate = item(lambda dd, c: (Z.draw_background(dd, c), Z.draw_bin_front(dd, c), Z.draw_belt(dd, c, 0, skip_hero=True),
                                Z.draw_foreground(dd, c)), 480, 640, 0.9, 864, 1152)
    dd = ImageDraw.Draw(plate)
    for s, col in zip(Z.SHOTS[:3], (P["terra_cotta_cloth"], P["script_gold"], P["slate_cloth"])):
        cx, cy, k = s["cam"]
        x0, y0 = (cx - 480 / k - 480) * 0.9 + 432, (cy - 640 / k - 640) * 0.9 + 576
        x1, y1 = (cx + 480 / k - 480) * 0.9 + 432, (cy + 640 / k - 640) * 0.9 + 576
        dd.rectangle([x0 + 3, y0 + 3, x1 - 3, y1 - 3], outline=col, width=4)
        dd.text((x0 + 10, y0 + 10), s["id"] + (" / S040" if s["id"] == "S020" else ""), font=LABEL, fill=col)
    put(img, d, plate, 30, 100, "painted plate (empty belt) with camera frames")
    plan = Image.new("RGB", (1200, 760), P["far_light"])
    pd = ImageDraw.Draw(plan)
    pd.rectangle([40, 60, 1160, 90], fill=P["fir_green"])
    pd.text((50, 40), "back wall  (window x40–330 · shelving x640–920 · sign · lamp above x570)", font=SMALL, fill=P["caption_backing"])
    pd.rectangle([80, 64, 370, 86], fill=P["beam_edge"])
    pd.rectangle([40, 300, 1160, 420], fill=P["slab_mid"])
    pd.text((50, 345), "CONVEYOR  →  potatoes travel left to right at 4 px/frame (lanes y 710 / 742 / 772)", font=SMALL, fill=P["title_paper"])
    pd.ellipse([520, 200, 600, 280], fill=P["linen_light"], outline=P["caption_backing"], width=2)
    pd.text((560, 240), "inspector", font=SMALL, fill=P["caption_backing"], anchor="mm")
    pd.rectangle([300, 190, 410, 270], fill=P["terra_cotta_cloth"])
    pd.text((355, 230), "REJECT", font=SMALL, fill=P["title_paper"], anchor="mm")
    pd.rectangle([680, 100, 1100, 180], fill=P["timber_midtone"])
    pd.text((890, 140), "shelving: crates + sacks", font=SMALL, fill=P["title_paper"], anchor="mm")
    pd.line([(180, 90), (520, 240)], fill=P["warm_diffuse"], width=6)
    pd.text((210, 140), "key: window light ↘", font=SMALL, fill=P["dark_wood"])
    for x, lab in ((560, "S010 wide"), (560, "S020/S040 medium"), (560, "S030 MCU")):
        pass
    for i, (y, lab) in enumerate(((700, "S010 wide (k 1.0)"), (600, "S020 · S040 medium (k 1.88)"), (500, "S030 MCU (k 4.5)"))):
        pd.polygon([(540 + i * 0, y), (580, y), (600, y + 30), (520, y + 30)], fill=P["caption_backing"])
        pd.text((620, y + 14), lab, font=SMALL, fill=P["caption_backing"], anchor="lm")
    pd.line([(560, 740), (560, 280)], fill=P["terra_cotta_cloth"], width=2)
    pd.text((575, 455), "camera axis (never crossed)", font=SMALL, fill=P["terra_cotta_cloth"])
    put(img, d, plan, 940, 100, "plan view (not to scale vertically): landmarks, light, camera axis")
    notes = ["Planes: far rail y684–698 occludes hips · belt top y697–800 · near rail 800–814 · side panel 814–905 · floor beyond.",
             "Occluders per view: far rail and belt in front of the inspector's waist; bin front face in front of bin contents;",
             "  right arm and hero potato in front of the belt; foreground pillar, sacks and crate only reach into S010.",
             "Value groups: near dark (ceiling trusses, pillar, sacks) · story mid (inspector, belt, bin) · luminous (window, shaft).",
             "Light: window key upper-left, warm; hanging lamp low glow; cool green-gray fill; contact shadows down-right."]
    for i, n in enumerate(notes):
        d.text((940, 940 + i * 30), n, font=SMALL, fill=P["caption_backing"])
    img.save(os.path.join(OUT, "environments", "factory-sheet.png"))
    plate.save(os.path.join(OUT, "environments", "factory-plate.png"))


def make_effects_sheet():
    img, d = sheet(1400, 820, "light_dust — effect sheet v1", "asset id: light_dust · window shaft, lamp glow, motes")
    cam = Cam(480, 640, 1.0)
    shaft, glow, grain, vig = Z.shot_fx((cam.cx, cam.cy, cam.k))
    import numpy as np
    m = Image.fromarray((np.clip(shaft * 0.9 + glow * 0.6, 0, 1) * 255).astype("uint8")).resize((480, 640))
    put(img, d, m.convert("RGB"), 30, 100, "shaft + lamp masks (S010)")
    def motes(dd, c):
        poly(dd, c, [(-200, -200), (1200, -200), (1200, 1500), (-200, 1500)], P["canopy_interior"])
        for f in (0, 12, 24):
            Z.dust(dd, c, f)
    put(img, d, item(motes, 300, 420, 1.0, 480, 640), 540, 100, "motes, F0/F12/F24 overlaid: slow rise + sway")
    notes = ["Shaft polygon (world): (150,175) (330,175) (780,900) (420,980); screen blend, beam_edge @ 0.22.",
             "Lamp glow: radius 150 at (570,250), warm_glint @ 0.12.",
             "70 motes inside the shaft, rise 0.09–0.14 % of shaft per frame, sway 4 px, twinkle; on 1s.",
             "World-anchored: positions transform with each camera."]
    for i, n in enumerate(notes):
        d.text((1040, 120 + i * 30), n, font=SMALL, fill=P["caption_backing"])
    img.save(os.path.join(OUT, "effects", "light-dust-sheet.png"))


def write_sources():
    spec = {
        "inspector": {"id": "inspector", "style": Z.STYLE_ID, "engine": "src/potato_qa.py",
                      "anchors": {"shoulder_r": Z.SHOULDER_R, "shoulder_l": Z.SHOULDER_L, "head_centre": Z.HEAD_C,
                                  "hip_pivot": [540, 725], "rest_hand_r": Z.REST_R},
                      "lengths": {"upper_arm": Z.L_UP, "forearm": Z.L_LO, "head_h": 52, "head_rx": 20, "head_ry": 26},
                      "layers": ["bun", "neck", "coat", "apron", "head", "hair", "hairnet", "face", "left_arm", "clipboard",
                                 "(belt)", "right_arm", "glove/cradle", "hero"],
                      "colors": {k: Z.PROJECT[k] for k in ("skin", "skin_light", "skin_shadow", "lip", "hair", "glove", "glove_shade", "glove_light")}},
        "potatoes": {"id": "potatoes", "belt_speed": Z.V, "lanes": [710, 742, 772], "hero_radii": Z.HERO_R,
                     "hero_patch": Z.HERO_PATCH, "hero_sprouts": Z.HERO_SPROUTS, "hero_eyes": Z.HERO_EYES,
                     "belt_count": len(Z.POTATOES)},
        "reject_bin": {"id": "reject_bin", "rim_back_y": 630, "rim_front_y": 646, "x": [298, 412], "land": Z.BIN_LAND},
        "clipboard": {"id": "clipboard", "corners_rest": [[546, 604], [600, 597], [609, 686], [555, 693]], "ticks": 4},
        "factory": {"id": "factory", "window": [40, 175, 330, 520], "far_rail": [684, 698], "belt_top": [697, 800],
                    "near_rail": [800, 814], "panel": [814, 905], "cameras": {s["id"]: s["cam"] for s in Z.SHOTS}},
        "light_dust": {"id": "light_dust", "shaft": Z.SHAFT, "lamp": [570, 250, 150], "motes": 70},
    }
    paths = {"inspector": "characters/inspector-source.json", "potatoes": "props/potatoes-source.json",
             "reject_bin": "props/reject-bin-source.json", "clipboard": "props/clipboard-source.json",
             "factory": "environments/factory-source.json", "light_dust": "effects/light-dust-source.json"}
    for k, rel in paths.items():
        with open(os.path.join(OUT, rel), "w") as fh:
            json.dump(spec[k], fh, indent=2)


if __name__ == "__main__":
    make_inspector_sheet()
    make_potato_sheet()
    make_bin_sheet()
    make_clipboard_sheet()
    make_factory_sheet()
    make_effects_sheet()
    write_sources()
    Z.render_frame(156).save(os.path.join(OUT, "style-frame.png"))
    print("sheets done")
