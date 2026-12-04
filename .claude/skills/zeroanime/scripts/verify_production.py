#!/usr/bin/env python3
"""Check the locked artwork, shot coverage, evidence records, and encoded film."""

import argparse
from fractions import Fraction
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import sys


def require(condition, message):
    if not condition:
        raise ValueError(message)


def field(record, key, value_type, label):
    require(isinstance(record, dict), f"{label}: expected an object")
    value = record.get(key)
    require(isinstance(value, value_type) and not isinstance(value, bool),
            f"{label}.{key}: expected {value_type.__name__}")
    if value_type is str:
        require(bool(value.strip()), f"{label}.{key}: enter a nonempty value")
    return value


def project_file(root, value, label):
    relative = Path(value)
    path = (root / relative).resolve()
    require(not relative.is_absolute() and path.is_relative_to(root),
            f"{label}: use a project-relative path within the project")
    require(path.is_file(), f"{label}: file is missing ({relative})")
    return path


def check_lock(root, record, label):
    path = project_file(root, field(record, "path", str, label), label)
    checksum = field(record, "sha256", str, label)
    require(re.fullmatch(r"[a-fA-F0-9]{64}", checksum) is not None,
            f"{label}: use a SHA-256 checksum")
    digest = sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    require(digest.hexdigest() == checksum.lower(),
            f"{label}: the locked file has changed ({path.relative_to(root)})")


def check_assets(root, production):
    check_lock(root, field(production, "style", dict, "production"), "style")
    assets = field(production, "assets", dict, "production")
    require(bool(assets), "assets: add the character, object, set or effect sheets")
    for asset_id, asset in assets.items():
        label = f"assets.{asset_id}"
        kind = field(asset, "kind", str, label)
        require(kind in {"character", "prop", "set", "effect"},
                f"{label}: unknown asset kind {kind!r}")
        check_lock(root, field(asset, "sheet", dict, label), f"{label}.sheet")
        sources = field(asset, "sources", list, label)
        require(bool(sources), f"{label}: add at least one locked artwork source")
        for index, source in enumerate(sources):
            check_lock(root, source, f"{label}.sources[{index}]")
    return assets


def check_contiguous(items, start, end, label):
    require(bool(items), f"{label}: add an inclusive frame range")
    next_start = start
    for index, item in enumerate(items):
        context = f"{label}[{index}]"
        first = field(item, "start", int, context)
        last = field(item, "end", int, context)
        require(first == next_start and first <= last <= end,
                f"{context}: expected start frame {next_start} and end within {end}, got {first}–{last}")
        next_start = last + 1
    require(next_start == end + 1, f"{label}: missing coverage from {next_start} through {end}")


def check_references(production):
    references = field(production, "references", dict, "production")
    for ref_id, source in references.items():
        label = f"references.{ref_id}"
        for key in ("provider", "provenance", "locator", "segment", "observation"):
            field(source, key, str, label)
        method = field(source, "method", str, label)
        require(method in {"mcp", "direct"}, f"{label}: expected method mcp or direct")
    return references


def check_tracks(shot, shot_id, references):
    label = f"shots.{shot_id}.tracks"
    tracks = field(shot, "tracks", list, f"shots.{shot_id}")
    require(bool(tracks), f"{label}: record the visible motion and hold tracks")
    by_id = {}
    dependencies = {}
    pending_checks = 0
    for track in tracks:
        track_id = field(track, "id", str, label)
        context = f"{label}.{track_id}"
        require(track_id not in by_id, f"{context}: duplicate track ID")
        by_id[track_id] = track
        dependencies[track_id] = set()
        kind = field(track, "kind", str, context)
        require(kind in {"body", "detail", "effect", "camera", "graphic"},
                f"{context}: unknown track kind {kind!r}")
        checks = field(track, "checks", list, context)
        check_contiguous(checks, shot["start"], shot["end"], f"{context}.checks")
        for check in checks:
            interval = f"{context} frames {check['start']}–{check['end']}"
            state = field(check, "state", str, interval)
            field(check, "note", str, interval)
            require(state in {"verified", "derived", "held", "hidden", "review"},
                    f"{interval}: unknown check state {state!r}")
            ref_ids = check.get("refs", [])
            require(isinstance(ref_ids, list)
                    and all(isinstance(ref_id, str) and ref_id in references for ref_id in ref_ids),
                    f"{interval}: refs must list known reference IDs")
            if state == "verified":
                mcp_sources = {
                    references[ref_id]["provenance"].strip().casefold()
                    for ref_id in ref_ids if references[ref_id]["method"] == "mcp"
                }
                require(bool(mcp_sources), f"{interval}: add a reviewed MCP reference")
                if kind == "body":
                    field(track, "catalog_search", str, context)
                    require(len(mcp_sources) >= 2,
                            f"{interval}: add two independent MCP motion sources")
            elif state == "derived":
                driver_ids = field(check, "drivers", list, interval)
                require(bool(driver_ids) and all(isinstance(driver, str) for driver in driver_ids),
                        f"{interval}: enter one or more driver track IDs")
                dependencies[track_id].update(driver_ids)
            elif state == "review":
                pending_checks += 1

    for track_id, drivers in dependencies.items():
        require(drivers <= by_id.keys(), f"{label}.{track_id}: unknown drivers {drivers - by_id.keys()}")

    remaining = set(by_id)
    while remaining:
        ready = {track_id for track_id in remaining if not dependencies[track_id] & remaining}
        require(bool(ready), f"{label}: cyclic motion dependencies in {sorted(remaining)}")
        remaining -= ready

    for track_id, track in by_id.items():
        for check in track["checks"]:
            if check["state"] != "derived":
                continue
            interval = f"{label}.{track_id} frames {check['start']}–{check['end']}"
            for driver_id in check["drivers"]:
                for driver in by_id[driver_id]["checks"]:
                    overlaps = max(check["start"], driver["start"]) <= min(check["end"], driver["end"])
                    if overlaps:
                        require(driver["state"] not in {"review", "hidden"},
                                f"{interval}: evaluate driver {driver_id} before verifying the effect")
    return len(tracks), pending_checks


def check_shots(production, assets, references, frame_count):
    shots = field(production, "shots", list, "production")
    check_contiguous(shots, 0, frame_count - 1, "shots")
    shot_ids = set()
    track_count = 0
    pending_checks = 0
    for shot in shots:
        shot_id = field(shot, "id", str, "shots")
        label = f"shots.{shot_id}"
        require(shot_id not in shot_ids, f"{label}: duplicate shot ID")
        shot_ids.add(shot_id)
        field(shot, "camera", str, label)
        used = field(shot, "assets", list, label)
        require(bool(used)
                and all(isinstance(asset_id, str) and asset_id in assets for asset_id in used),
                f"{label}: reference known, locked asset IDs")
        count, pending = check_tracks(shot, shot_id, references)
        track_count += count
        pending_checks += pending
    return len(shots), track_count, pending_checks


def check_movie(root, production, settings, frame_count):
    movie = project_file(root, field(production, "movie", str, "production"), "movie")
    width = field(settings, "width", int, "format")
    height = field(settings, "height", int, "format")
    fps_value = settings.get("fps")
    require(isinstance(fps_value, (int, str)) and not isinstance(fps_value, bool),
            "format.fps: use an integer or exact fraction string")
    fps = Fraction(fps_value)
    require(width > 0 and height > 0 and fps > 0, "format: dimensions and frame rate must be positive")
    codec = settings.get("video_codec", "h264")
    audio = settings.get("audio", "optional")
    require(audio in {"required", "silent", "optional"}, "format.audio: unknown audio policy")

    probe = subprocess.run(
        ["ffprobe", "-v", "error", "-count_frames", "-show_streams", "-of", "json", str(movie)],
        capture_output=True, text=True, check=True,
    )
    streams = json.loads(probe.stdout)["streams"]
    visuals = [stream for stream in streams if stream.get("codec_type") == "video"
               and not stream.get("disposition", {}).get("attached_pic")]
    require(len(visuals) == 1, "movie: expected exactly one primary video stream")
    video = visuals[0]
    require((video.get("width"), video.get("height")) == (width, height),
            f"movie: expected dimensions {width} × {height}")
    require(video.get("codec_name") == codec, f"movie: expected codec {codec}")
    require(Fraction(video["r_frame_rate"]) == fps and Fraction(video["avg_frame_rate"]) == fps,
            f"movie: expected frame rate {fps}")
    require(video.get("nb_read_frames") == str(frame_count),
            f"movie: expected {frame_count} displayed frames, found {video.get('nb_read_frames')}")
    has_audio = any(stream.get("codec_type") == "audio" for stream in streams)
    if audio == "required":
        require(has_audio, "movie: missing required audio track")
    elif audio == "silent":
        require(not has_audio, "movie: silent delivery should omit the audio stream")
    return movie


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--assets-only", action="store_true", help="Check the art lock before animation.")
    mode.add_argument("--review", action="store_true", help="Allow declared reference gaps in a review cut.")
    args = parser.parse_args()

    try:
        manifest = args.manifest.resolve()
        root = manifest.parent
        production = json.loads(manifest.read_text(encoding="utf-8"))
        assets = check_assets(root, production)
        if args.assets_only:
            print(f"Asset check passed for the style lock and {len(assets)} assets.")
            return 0

        settings = field(production, "format", dict, "production")
        frame_count = field(settings, "frames", int, "format")
        require(frame_count > 0, "format.frames: use a positive frame count")
        references = check_references(production)
        shots, tracks, pending = check_shots(production, assets, references, frame_count)
        require(args.review or pending == 0,
                f"{pending} motion check interval(s) need review. Use --review for a provisional cut.")
        movie = check_movie(root, production, settings, frame_count)
    except (OSError, ValueError, TypeError, KeyError, ZeroDivisionError, subprocess.CalledProcessError) as error:
        print(f"Zeroanime validation failed: {error}", file=sys.stderr)
        return 1

    status = "Review" if args.review else "Final"
    print(f"{status} file passed for {shots} shot(s), {tracks} track(s), "
          f"{frame_count} frames and {pending} pending interval(s).")
    print(movie)
    return 0


if __name__ == "__main__":
    sys.exit(main())
