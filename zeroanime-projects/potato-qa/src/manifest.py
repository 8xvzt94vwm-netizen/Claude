import hashlib, json, os
import potato_qa as Z
R = Z.ROOT
def lock(rel):
    return {"path": rel, "sha256": hashlib.sha256(open(os.path.join(R, rel), "rb").read()).hexdigest()}
src = "src/potato_qa.py"
A = {
 "inspector": ("character", "assets/characters/inspector-sheet.png", ["assets/characters/inspector-source.json", src]),
 "potatoes": ("prop", "assets/props/potatoes-sheet.png", ["assets/props/potatoes-source.json", src]),
 "reject_bin": ("prop", "assets/props/reject-bin-sheet.png", ["assets/props/reject-bin-source.json", src]),
 "clipboard": ("prop", "assets/props/clipboard-sheet.png", ["assets/props/clipboard-source.json", src]),
 "factory": ("set", "assets/environments/factory-sheet.png", ["assets/environments/factory-source.json", "assets/environments/factory-plate.png", src]),
 "light_dust": ("effect", "assets/effects/light-dust-sheet.png", ["assets/effects/light-dust-source.json", src]),
}
assets = {k: {"kind": kd, "sheet": lock(sh), "sources": [lock(s) for s in ss]} for k, (kd, sh, ss) in A.items()}
GAP = "No reference MCP configured; run the query listed in references/motion-notes.md and compare phases"
def tr(id_, kind, checks, search=None):
    t = {"id": id_, "kind": kind, "checks": [{"start": a, "end": b, "state": s, "note": n} for a, b, s, n in checks]}
    if search: t["catalog_search"] = search
    return t
shots = []
for s in Z.SHOTS:
    a, b = s["start"], s["end"]
    tracks = [
      tr("camera.lock", "camera", [(a, b, "held", f"Locked camera at world centre/scale {s['cam']}; verified fixed in every rendered frame (no transform keyed)")]),
      tr("body.upper", "body", [(a, b, "review", f"Lean, breath and head yaw/pitch. {GAP}: 3D Valley 'standing idle breathing' / 'reach forward pick up object waist height' not searched")],
         "Not run: 3D Valley MCP unavailable in this session"),
      tr("body.arm_r", "body", [(a, b, "review", f"Right arm rest/reach/grip/lift/lob/return. {GAP}: 'pick up small object from table', 'underhand toss'")],
         "Not run: 3D Valley MCP unavailable in this session"),
      tr("detail.face", "detail", [(a, b, "review", f"Eyes lead head, blinks, brow furrow, mouth, shake, nod. {GAP}")]),
      tr("detail.hand_r", "detail", [(a, b, "review", f"Finger curl, over-grip to cradle switch, release. {GAP}")]),
      tr("detail.clipboard_arm", "detail", [(a, b, "held", "Left arm and clipboard fixed to the torso; moves only with lean/breath transform, ticks unchanged (checked F000/F239)")]),
      tr("effect.belt", "effect", [(a, b, "review", f"Belt slats and potatoes translate 4 px/frame on 1s, wrap off-screen. {GAP}: 'potato sorting conveyor belt'")]),
      tr("effect.dust", "effect", [(a, b, "review", f"Motes rise and sway in the shaft on 1s. {GAP}: 'dust motes in sunbeam'")]),
    ]
    hero = []
    if a <= 99: hero.append((a, min(b, 99), "review", f"Hero travels with the belt, far lane. {GAP}"))
    if b >= 100 and a <= 209: hero.append((max(a, 100), min(b, 209), "review", f"Hero in hand (attached every frame) then parabolic flight F203-209. {GAP}"))
    if b >= 210: hero.append((max(a, 210), b, "review" if a <= 214 else "held", f"Landing F210, 3 px bounce to F214, then held at (354,637) behind the bin front. {GAP}"))
    tracks.append(tr("effect.hero", "effect", hero))
    used = ["inspector", "potatoes", "reject_bin", "clipboard", "factory", "light_dust"]
    shots.append({"id": s["id"], "start": a, "end": b, "camera": s["camera"], "assets": used, "tracks": tracks})
prod = {"format": {"width": 960, "height": 1280, "fps": 24, "frames": 240, "video_codec": "h264", "audio": "required"},
        "style": lock("assets/style-lock.md"), "assets": assets, "references": {}, "shots": shots, "movie": "renders/film.mp4",
        "status": "review", "notes": "Review cut: no motion-reference MCP (3D Valley, GitHub/CMU, Mixamo, footage) was available; see references/motion-notes.md"}
json.dump(prod, open(os.path.join(R, "production.json"), "w"), indent=2)
print("manifest written")
