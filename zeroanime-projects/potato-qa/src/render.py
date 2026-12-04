"""Render all 240 frames in parallel, then the storyboard and contact sheet."""
import os, sys
from multiprocessing import Pool
from PIL import Image, ImageDraw
import potato_qa as Z

FR = os.path.join(Z.ROOT, "build", "frames")


def one(f):
    path = os.path.join(FR, f"f{f:04d}.png")
    Z.render_frame(f).save(path)
    return f


def boards():
    from sheets import sheet, SMALL
    beats = [(0, "S010 open: belt runs, she watches upstream"), (48, "S010 eyes lead to the green potato"),
             (71, "S010 last frame"), (72, "S020 first frame (match)"), (90, "S020 reach, fingers open"),
             (100, "S020 grip on the belt"), (122, "S020 lift to chest"), (131, "S020 last frame"),
             (132, "S030 first frame (match)"), (156, "S030 patch and sprouts face her"), (172, "S030 frown, head shake"),
             (191, "S030 eyes to bin, anticipation"), (192, "S040 first frame (match)"), (203, "S040 release"),
             (210, "S040 lands in bin"), (239, "S040 nod done, glance upstream")]
    img, d = sheet(8 * 250 + 20, 2 * 380 + 100, "potato-qa — storyboard / key poses", "24 fps · 240 frames · 960×1280")
    for i, (f, lab) in enumerate(beats):
        im = Image.open(os.path.join(FR, f"f{f:04d}.png")).resize((240, 320))
        x, y = 10 + (i % 8) * 250, 90 + (i // 8) * 380
        img.paste(im, (x, y))
        d.text((x, y + 326), f"F{f:03d}", font=SMALL, fill=Z.P["terra_cotta_cloth"])
        d.text((x, y + 346), lab[:27], font=SMALL, fill=Z.P["caption_backing"])
    img.save(os.path.join(Z.ROOT, "editorial", "storyboard.png"))
    # contact sheet: assets + cut frames
    sheets = ["characters/inspector-sheet.png", "props/potatoes-sheet.png", "props/reject-bin-sheet.png",
              "props/clipboard-sheet.png", "environments/factory-sheet.png", "effects/light-dust-sheet.png"]
    cs, d = sheet(2040, 1500, "potato-qa — contact sheet (locked assets + cut frames)", Z.STYLE_ID)
    for i, s in enumerate(sheets):
        im = Image.open(os.path.join(Z.ROOT, "assets", s)); im.thumbnail((640, 440))
        x, y = 20 + (i % 3) * 670, 90 + (i // 3) * 480
        cs.paste(im, (x, y)); d.text((x, y + im.height + 6), s, font=SMALL, fill=Z.P["caption_backing"])
    for i, f in enumerate([0, 71, 72, 131, 132, 191, 192, 239]):
        im = Image.open(os.path.join(FR, f"f{f:04d}.png")).resize((180, 240))
        x = 20 + i * 250 - (0 if i % 2 == 0 else 60)
        cs.paste(im, (x, 1060)); d.text((x, 1306), f"F{f:03d} {Z.shot_for(f)['id']}", font=SMALL, fill=Z.P["caption_backing"])
    cs.save(os.path.join(Z.ROOT, "assets", "contact-sheet.png"))


if __name__ == "__main__":
    os.makedirs(FR, exist_ok=True)
    with Pool(4) as pool:
        for f in pool.imap_unordered(one, range(Z.N)):
            pass
    boards()
    print("frames + boards done")
