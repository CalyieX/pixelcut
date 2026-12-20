"""Second ring of tests: analytic geometry (close and odd angles), the numbers printed by --verify, gap/edge widths, input
conversions with known results, key/trace/upscale details, manifest handling and the download guard."""
import json
import os
import math
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np
import pytest
from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parent.parent
EX = EX_DIR = ROOT / "examples"
sys.path.insert(0, str(ROOT))


def cli(*args, check=True):
    return subprocess.run([sys.executable, str(ROOT / "pixelcut.py"), *map(str, args)], capture_output=True, text=True, check=check)


def fails(*args):
    r = cli(*args, check=False)
    assert r.returncode != 0 and "Traceback" not in r.stderr and r.stderr.strip(), (args, r.stderr)
    return r.stderr


def rgba_of(path):
    return np.array(Image.open(path).convert("RGBA"))


def owners(out, n):
    stack = np.stack([rgba_of(out / ("part_%d.png" % k))[:, :, 3] > 0 for k in range(n)])
    return stack.argmax(0), stack.sum(0)


def over_white(parts):
    acc = np.full(parts[0].shape[:2] + (3,), 255.0)
    for p in parts:
        al = p[:, :, 3:4] / 255.0
        acc = acc * (1 - al) + p[:, :, :3] * al
    return acc


def printed(out, label):
    return float(out.split(label)[1].split("/")[0].replace(":", "").strip())


# --------------------------------------------------------------------------- geometry
def expected_owner(shape, centre, angles):
    h, w = shape
    yy, xx = np.mgrid[0:h, 0:w]
    ang = (np.degrees(np.arctan2(yy - centre[1], xx - centre[0])) + 360) % 360
    starts = sorted(v % 360 for v in angles)
    own = np.full((h, w), len(starts) - 1)
    for k, s in enumerate(starts):
        own[ang >= s] = k
    dist = np.min([np.abs(((ang - s) + 180) % 360 - 180) for s in starts], axis=0)
    return own, dist


@pytest.mark.parametrize("angles", ["10,30,200", "0,20,40,180", "0,10,20", "-90,90", "360,180,90", "5,15,25,35,45,55,65,75,85,95"])
def test_ownership_matches_the_analytic_geometry(tmp_path, angles):
    out = tmp_path / "o"
    cli("split", EX / "photo_cat.png", out, "--opaque", "--angles=" + angles, "--depth", "0", "--gap", "0", "--edge", "0", "--centre", "200,150")
    n = len(angles.split(","))
    got, count = owners(out, n)
    assert count.min() == 1 and count.max() == 1
    want, dist = expected_owner(got.shape, (200, 150), [float(v) for v in angles.split(",")])
    far = dist > 1.0                                              # a pixel right on a line may go either way
    assert (got[far] != want[far]).sum() == 0


def test_negative_and_full_turn_angles_equal_their_normal_form(tmp_path):
    for a, b in (("-90,90", "270,90"), ("360,180", "0,180")):
        cli("split", EX / "demo.png", tmp_path / "a", "--angles=" + a, "--depth", "0", "--gap", "0", "--edge", "0", "--centre", "300,240")
        cli("split", EX / "demo.png", tmp_path / "b", "--angles=" + b, "--depth", "0", "--gap", "0", "--edge", "0", "--centre", "300,240")
        ma = json.loads((tmp_path / "a" / "parts.json").read_text())
        for k in range(2):
            assert (rgba_of(tmp_path / "a" / ("part_%d.png" % k)) == rgba_of(tmp_path / "b" / ("part_%d.png" % k))).all()
        assert [p["starts_at_angle"] for p in ma["parts"]] == sorted(p["starts_at_angle"] for p in ma["parts"])


def test_unsorted_angles_give_the_same_parts(tmp_path):
    for name, angles in (("s", "20,110,200,290"), ("u", "290,20,200,110")):
        cli("split", EX / "photo_cat.png", tmp_path / name, "--opaque", "--angles", angles, "--depth", "0", "--gap", "0", "--edge", "0", "--centre", "225,150")
    for k in range(4):
        assert (rgba_of(tmp_path / "s" / ("part_%d.png" % k)) == rgba_of(tmp_path / "u" / ("part_%d.png" % k))).all()
    assert [p["starts_at_angle"] for p in json.loads((tmp_path / "u" / "parts.json").read_text())["parts"]] == [20, 110, 200, 290]


def test_zigzag_phase_of_the_second_line(tmp_path):
    """Line 1 (110 degrees) has its teeth shifted by a quarter period: at along = 101.5 px it stands at +depth."""
    a = math.radians(110)
    x, y = 225 + 101.5 * math.cos(a) - 4.5 * math.sin(a), 150 + 101.5 * math.sin(a) + 4.5 * math.cos(a)
    res = {}
    for name, depth in (("zig", "9"), ("straight", "0")):
        cli("split", EX / "photo_cat.png", tmp_path / name, "--opaque", "--angles", "20,110,200,290", "--depth", depth, "--tooth", "14",
            "--gap", "0", "--edge", "0", "--centre", "225,150")
        res[name] = [k for k in range(4) if rgba_of(tmp_path / name / ("part_%d.png" % k))[int(round(y)), int(round(x)), 3] > 0]
    assert res["straight"] == [1] and res["zig"] == [0]


def test_auto_centre_is_the_centroid_of_the_non_white_area(tmp_path):
    cli("split", EX / "demo.png", tmp_path / "o")
    m = json.loads((tmp_path / "o" / "parts.json").read_text())
    rgb = np.array(Image.open(EX / "demo.png").convert("RGB"))
    ys, xs = np.nonzero(rgb.min(2) < 250)
    assert abs(m["centre"][0] - xs.mean()) < 0.01 and abs(m["centre"][1] - ys.mean()) < 0.01


def test_gap_and_edge_have_the_requested_width(tmp_path):
    cli("split", EX / "photo_cat.png", tmp_path / "g", "--opaque", "--angles", "0,180", "--depth", "0", "--gap", "8", "--edge", "0", "--centre", "225,150")
    parts = [rgba_of(tmp_path / "g" / ("part_%d.png" % k)) for k in range(2)]
    for y in (147, 150, 153):
        assert all(p[y, 300, 3] == 0 for p in parts), y            # inside the slit (|perp| < 4)
    for y in (145, 155):
        assert sum(int(p[y, 300, 3] > 0) for p in parts) == 1, y   # outside: owned by exactly one part
    cli("split", EX / "photo_cat.png", tmp_path / "e", "--opaque", "--angles", "0,180", "--depth", "0", "--gap", "4", "--edge", "3", "--centre", "225,150")
    parts = [rgba_of(tmp_path / "e" / ("part_%d.png" % k)) for k in range(2)]
    orig = np.array(Image.open(EX / "photo_cat.png").convert("RGB"))
    owner = [p for p in parts if p[153, 300, 3] > 0][0]
    assert tuple(owner[153, 300, :3]) == (20, 16, 14) and owner[153, 300, 3] == 255      # ink edge 2..5 px from the line
    owner = [p for p in parts if p[157, 300, 3] > 0][0]
    assert tuple(owner[157, 300, :3]) == tuple(orig[157, 300])                           # beyond the edge: original pixel


def test_verify_numbers_are_measured_not_made_up(tmp_path):
    out = cli("split", EX / "demo.png", tmp_path / "x", "--gap", "0", "--edge", "0", "--depth", "0", "--verify").stdout
    parts = [rgba_of(tmp_path / "x" / ("part_%d.png" % k)).astype(float) for k in range(4)]
    orig = np.array(Image.open(EX / "demo.png").convert("RGB")).astype(float)
    measured = np.abs(over_white(parts) - orig).max()
    assert measured > 0.1                                           # the colour-to-alpha rounding is real, so a constant 0 would be a lie
    assert abs(printed(out, "without slit:") - measured) < 0.02
    assert abs(printed(out, "saved files joined over white:") - measured) < 0.02
    out = cli("split", EX / "demo.png", tmp_path / "y", "--verify").stdout
    parts = [rgba_of(tmp_path / "y" / ("part_%d.png" % k)).astype(float) for k in range(4)]
    assert abs(printed(out, "saved files joined over white:") - np.abs(over_white(parts) - orig).max()) < 0.02
    assert printed(out, "saved files joined over white:") > 5      # with the default slit the files are not the original


def test_alpha_verify_is_measured(tmp_path):
    out = cli("alpha", EX / "demo.png", tmp_path / "a.png", "--verify").stdout
    rgba = rgba_of(tmp_path / "a.png").astype(float)
    orig = np.array(Image.open(EX / "demo.png").convert("RGB")).astype(float)
    assert abs(printed(out, "over white:") - np.abs(over_white([rgba]) - orig).max()) < 0.02


def test_simplify_changes_the_polygon(tmp_path):
    cli("split", EX / "photo_cat.png", tmp_path / "a", "--opaque", "--simplify", "0.5")
    cli("split", EX / "photo_cat.png", tmp_path / "b", "--opaque", "--simplify", "25")
    na = len(json.loads((tmp_path / "a" / "parts.json").read_text())["parts"][0]["polygon"])
    nb = len(json.loads((tmp_path / "b" / "parts.json").read_text())["parts"][0]["polygon"])
    assert na > nb >= 3


# --------------------------------------------------------------------------- input conversions with known results
def test_rgba_goes_over_white_not_black(tmp_path):
    rgba = np.zeros((20, 20, 4), np.uint8)
    rgba[:] = (255, 0, 0, 128)
    Image.fromarray(rgba, "RGBA").save(tmp_path / "a.png")
    Image.fromarray(np.full((20, 20, 3), (255, 127, 127), np.uint8)).save(tmp_path / "ref.png")      # red at 50 % over white
    assert "max |diff| 0" in cli("compare", tmp_path / "a.png", tmp_path / "ref.png").stdout or \
        int(cli("compare", tmp_path / "a.png", tmp_path / "ref.png").stdout.split("max |diff|")[1]) <= 1


def test_16bit_divides_by_257(tmp_path):
    cv2.imwrite(str(tmp_path / "d.png"), np.full((20, 20, 3), 65280, np.uint16))
    Image.fromarray(np.full((20, 20, 3), 254, np.uint8)).save(tmp_path / "ref.png")                # 65280 / 257 = 254.0 (/256 would give 255)
    assert "max |diff| 0" in cli("compare", tmp_path / "d.png", tmp_path / "ref.png").stdout


def test_16bit_rgba_is_composited_over_white(tmp_path):
    bgra = np.zeros((20, 20, 4), np.uint16)                                                       # fully transparent black
    cv2.imwrite(str(tmp_path / "d.png"), bgra)
    Image.fromarray(np.full((20, 20, 3), 255, np.uint8)).save(tmp_path / "white.png")
    assert "max |diff| 0" in cli("compare", tmp_path / "d.png", tmp_path / "white.png").stdout


# --------------------------------------------------------------------------- key
def _key_image(tmp_path):
    im = np.full((100, 100, 3), 120, np.uint8)
    im[20:40, 30:50] = (220, 20, 20)
    Image.fromarray(im).save(tmp_path / "k.png")
    return im


def test_key_scale_is_applied(tmp_path):
    _key_image(tmp_path)
    cli("key", tmp_path / "k.png", tmp_path / "half", "--box", "10,10,90,50", "--scale", "0.5", "--to", "70,70")
    cli("key", tmp_path / "k.png", tmp_path / "full", "--box", "10,10,90,50", "--scale", "1", "--to", "70,70")
    half, full = [int((rgba_of(tmp_path / n / "element.png")[:, :, 3] > 128).sum()) for n in ("half", "full")]
    assert 80 <= half <= 130 and 300 <= full <= 500


def test_key_default_target_is_the_box_centre(tmp_path):
    _key_image(tmp_path)
    cli("key", tmp_path / "k.png", tmp_path / "o", "--box", "10,10,90,50", "--scale", "1")
    prev = np.array(Image.open(tmp_path / "o" / "preview.png").convert("RGB")).astype(int)
    assert np.abs(prev[30, 55] - (220, 20, 20)).max() <= 3        # box centre is (50,30): the element sits 10 px right of where it was
    assert np.abs(prev[30, 33] - 120).max() <= 3                  # and its old left edge is healed


def test_key_rejects_bad_numbers(tmp_path):
    _key_image(tmp_path)
    for extra in (["--close", "0"], ["--close", "-3"], ["--threshold", "-1"]):
        fails("key", tmp_path / "k.png", tmp_path / "o", "--box", "10,10,90,50", *extra)


# --------------------------------------------------------------------------- trace / upscale
def test_trace_writes_an_svg(tmp_path):
    cli("trace", EX / "demo.png", tmp_path / "o.svg")
    svg = (tmp_path / "o.svg").read_text()
    assert svg.lstrip().startswith(("<?xml", "<svg")) and "<path" in svg and len(svg) > 500


@pytest.mark.parametrize("extra", [["--speckle", "-1"], ["--colors", "0"], ["--colors", "9"], ["--layers", "-2"]])
def test_trace_rejects_bad_numbers(tmp_path, extra):
    fails("trace", EX / "demo.png", tmp_path / "o.svg", *extra)


def test_trace_rejects_a_missing_output_folder(tmp_path):
    fails("trace", EX / "demo.png", tmp_path / "nix" / "o.svg")


@pytest.mark.parametrize("scale", ["0", "100000", "-2"])
def test_upscale_rejects_silly_scales(tmp_path, scale):
    fails("upscale", EX / "demo.png", tmp_path / "u.png", "--scale", scale, "--bin", str(tmp_path / "none.exe"))


# --------------------------------------------------------------------------- manifest / output folder
def _split(tmp_path):
    out = tmp_path / "p"
    cli("split", EX / "demo.png", out, "--gap", "0", "--edge", "0", "--depth", "0")
    return out


@pytest.mark.parametrize("bad", ['[1,2]', '{"files":5}', '{"files":[1,null],"parts":[{},{}],"size":[600,480]}', '{"parts":[{}],"size":[]}',
                                 '{"parts":[{}],"size":[100]}', '{"parts":[{}],"size":[600,480],"files":["../x.png"]}'])
def test_broken_manifest_never_crashes(tmp_path, bad):
    out = _split(tmp_path)
    (out / "parts.json").write_text(bad)
    fails("join", out, tmp_path / "x.png")
    r = cli("split", EX / "demo.png", out, check=False)                    # second split into the folder: clean message or clean success
    assert "Traceback" not in r.stderr


def test_split_refuses_to_overwrite_a_foreign_part(tmp_path):
    out = tmp_path / "o"
    out.mkdir()
    (out / "part_0.png").write_bytes(b"my own picture")
    assert "part_0.png" in fails("split", EX / "demo.png", out)
    assert (out / "part_0.png").read_bytes() == b"my own picture"


def test_split_leaves_no_staging_folder_and_old_parts_survive_a_failed_run(tmp_path):
    out = _split(tmp_path)
    before = (out / "part_0.png").read_bytes()
    fails("split", EX / "demo.png", out, "--gap", "nan")
    assert (out / "part_0.png").read_bytes() == before
    assert not (out / ".pixelcut_new").exists()


@pytest.mark.parametrize("flag", ["--gap", "--edge", "--depth", "--tooth"])
@pytest.mark.parametrize("value", ["nan", "inf", "-1"])
def test_numbers_must_be_finite_and_not_negative(tmp_path, flag, value):
    fails("split", EX / "demo.png", tmp_path / "o", flag + "=" + value)


def test_join_without_manifest_needs_every_part(tmp_path):
    out = _split(tmp_path)
    (out / "parts.json").unlink()
    (out / "part_1.png").unlink()
    assert "part_1.png" in fails("join", out, tmp_path / "x.png")


def test_join_checks_the_size_in_the_manifest(tmp_path):
    out = _split(tmp_path)
    m = json.loads((out / "parts.json").read_text())
    m["size"] = [10, 10]
    (out / "parts.json").write_text(json.dumps(m))
    assert "size" in fails("join", out, tmp_path / "x.png")


def test_animated_gif_is_announced(tmp_path):
    frames = [Image.new("RGB", (20, 20), c) for c in ("red", "blue")]
    frames[0].save(tmp_path / "a.gif", save_all=True, append_images=frames[1:])
    assert "2 frames" in cli("compare", tmp_path / "a.gif", tmp_path / "a.gif").stderr


# --------------------------------------------------------------------------- the download guard
def test_download_checksum_and_zip_slip(tmp_path, monkeypatch, capsys):
    import hashlib
    import platform
    import shutil
    import urllib.request
    import zipfile

    import pixelcut
    monkeypatch.setattr(Path, "home", classmethod(lambda cls: tmp_path))
    monkeypatch.setattr(shutil, "which", lambda *a, **k: None)
    monkeypatch.setattr(platform, "machine", lambda: "x86_64")
    monkeypatch.setattr(sys, "platform", "linux")
    cache = tmp_path / ".cache" / "pixelcut" / "realesrgan"

    def good_zip(url, dest, extra=()):
        with zipfile.ZipFile(dest, "w") as z:
            z.writestr("pkg/realesrgan-ncnn-vulkan", "#!/bin/sh")
            for name in extra:
                z.writestr(name, "x")

    # 1. a perfectly valid archive with the WRONG checksum must be rejected before anything is extracted
    monkeypatch.setattr(urllib.request, "urlretrieve", lambda url, dest: good_zip(url, dest))
    assert pixelcut.ensure_esrgan() is None
    assert "checksum does not match" in capsys.readouterr().out
    assert not list(cache.rglob("realesrgan-ncnn-vulkan*"))

    # 2. right checksum, but the archive tries to leave the folder -> refused, nothing extracted
    class AnyHash(dict):
        def __getitem__(self, key):
            return hashlib.sha256((cache / "release.zip").read_bytes()).hexdigest()
    monkeypatch.setattr(pixelcut, "ESRGAN_SHA256", AnyHash())
    monkeypatch.setattr(urllib.request, "urlretrieve", lambda url, dest: good_zip(url, dest, ("../evil.txt",)))
    assert pixelcut.ensure_esrgan() is None
    assert "unsafe path" in capsys.readouterr().out
    assert not list(cache.rglob("realesrgan-ncnn-vulkan*"))

    # 3. the same archive without the bad member works - so the refusal above was really about the path
    monkeypatch.setattr(urllib.request, "urlretrieve", lambda url, dest: good_zip(url, dest))
    assert pixelcut.ensure_esrgan() is not None


@pytest.mark.parametrize("angles", ["0,20,200", "10,25,40,190"])
def test_zigzag_does_not_disturb_close_lines(tmp_path, angles):
    out = tmp_path / "z"
    depth = 8
    cli("split", EX / "photo_cat.png", out, "--opaque", "--angles=" + angles, "--depth", str(depth), "--tooth", "40", "--gap", "0", "--edge", "0", "--centre", "200,150")
    vals = [float(v) for v in angles.split(",")]
    got, count = owners(out, len(vals))
    assert count.min() == 1 and count.max() == 1
    want, _ = expected_owner(got.shape, (200, 150), vals)
    h, w = got.shape
    yy, xx = np.mgrid[0:h, 0:w]
    r = np.hypot(xx - 200, yy - 150)
    ang = (np.degrees(np.arctan2(yy - 150, xx - 200)) + 360) % 360
    ray = []                                                      # distance of every pixel to every line (a ray, not an endless line)
    for s in vals:
        d = np.abs(((ang - s) + 180) % 360 - 180)
        ray.append(np.where(d < 90, r * np.sin(np.radians(d)), r))
    far = np.min(ray, axis=0) > depth + 3
    assert far.sum() > 1000
    assert (got[far] != want[far]).sum() == 0


def test_colour_key_transparency_is_composited_over_white(tmp_path):
    im = Image.new("RGB", (4, 4), (0, 0, 0))
    im.save(tmp_path / "k.png", transparency=(0, 0, 0))
    r = cli("alpha", tmp_path / "k.png", tmp_path / "k_out.png")
    assert "transparency" in r.stderr
    assert rgba_of(tmp_path / "k_out.png")[:, :, 3].max() == 0     # black was the transparent key, white remains -> nothing left


def test_join_refuses_duplicate_part_names(tmp_path):
    out = tmp_path / "d"
    cli("split", EX / "photo_cat.png", out, "--opaque", "--angles", "0,90,180,270", "--gap", "0", "--edge", "0")
    m = json.loads((out / "parts.json").read_text())
    m["files"] = ["part_0.png"] * 4
    (out / "parts.json").write_text(json.dumps(m))
    assert "damaged" in fails("join", out, tmp_path / "j.png")


def test_split_rolls_back_when_the_swap_is_interrupted(tmp_path, monkeypatch):
    import os
    import pixelcut
    out = tmp_path / "r"
    cli("split", EX / "photo_cat.png", out, "--opaque", "--angles", "0,180", "--gap", "0", "--edge", "0")
    before = {f.name: f.read_bytes() for f in out.iterdir()}
    real, calls = os.replace, {"n": 0}

    def flaky(a, b):
        if Path(a).parent.name == ".pixelcut_new":
            calls["n"] += 1
            if calls["n"] == 2:
                raise OSError("disk went away")
        return real(a, b)
    monkeypatch.setattr(os, "replace", flaky)
    monkeypatch.setattr(sys, "argv", ["pixelcut", "split", str(EX / "photo_cat.png"), str(out), "--opaque", "--angles", "0,90,180", "--gap", "0", "--edge", "0"])
    with pytest.raises(SystemExit):
        pixelcut.main()
    after = {f.name: f.read_bytes() for f in out.iterdir()}
    assert after == before                                         # old set intact, no staging/backup left over


def test_interrupted_swap_is_restored_not_deleted(tmp_path):
    out = tmp_path / "i"
    cli("split", EX / "photo_cat.png", out, "--opaque", "--angles", "0,180", "--gap", "0", "--edge", "0")
    before = {f.name: f.read_bytes() for f in out.iterdir()}
    old = out / ".pixelcut_old"                                    # simulate a crash right after the old set was moved aside
    old.mkdir()
    for n in ("part_0.png", "part_1.png", "parts.json"):
        (out / n).replace(old / n)
    (out / "part_0.png").write_bytes(b"half written new file")
    r = cli("split", EX / "photo_cat.png", out, "--opaque", "--angles", "0,180", "--gap", "0", "--edge", "0")
    assert "rolled back" in r.stderr
    assert not old.exists() and not (out / ".pixelcut_new").exists()
    assert {f.name: f.read_bytes() for f in out.iterdir()} == before


def test_bright_but_not_white_image_can_be_cut_opaque(tmp_path):
    Image.new("RGB", (40, 30), (254, 254, 254)).save(tmp_path / "w.png")
    cli("split", tmp_path / "w.png", tmp_path / "o", "--opaque", "--angles", "0,180", "--gap", "0", "--edge", "0")
    assert (tmp_path / "o" / "parts.json").exists()
    cli("split", tmp_path / "w.png", tmp_path / "o3", "--angles", "0,180", "--gap", "0", "--edge", "0")   # faint alpha is still alpha
    Image.new("RGB", (40, 30), (255, 255, 255)).save(tmp_path / "pure.png")
    assert "completely white" in fails("split", tmp_path / "pure.png", tmp_path / "o2")


def test_upscale_no_ai_works_offline(tmp_path):
    Image.new("RGB", (10, 8), "red").save(tmp_path / "s.png")
    cli("upscale", tmp_path / "s.png", tmp_path / "b.png", "--scale", "3", "--no-ai")
    assert Image.open(tmp_path / "b.png").size == (30, 24)


def test_trace_render_never_overwrites_input(tmp_path):
    Image.new("RGB", (20, 20), "black").save(tmp_path / "x.png")
    assert "different file" in fails("trace", tmp_path / "x.png", tmp_path / "x.svg", "--render", tmp_path / "x.png")


def test_rollback_after_a_failed_backup_step_keeps_unmoved_originals(tmp_path, monkeypatch):
    import os
    import pixelcut
    out = tmp_path / "b"
    cli("split", EX / "photo_cat.png", out, "--opaque", "--angles", "0,90,180", "--gap", "0", "--edge", "0")
    before = {f.name: f.read_bytes() for f in out.iterdir()}
    real, calls = os.replace, {"n": 0}

    def flaky(a, b):
        if Path(b).parent.name == ".pixelcut_old" and Path(b).name != ".journal.json":             # the SECOND backup move fails: one original is still in place
            calls["n"] += 1
            if calls["n"] == 2:
                raise OSError("disk went away")
        return real(a, b)
    monkeypatch.setattr(os, "replace", flaky)
    monkeypatch.setattr(sys, "argv", ["pixelcut", "split", str(EX / "photo_cat.png"), str(out), "--opaque", "--angles", "0,90,180", "--gap", "0", "--edge", "0"])
    with pytest.raises(SystemExit):
        pixelcut.main()
    assert {f.name: f.read_bytes() for f in out.iterdir()} == before


def test_recovery_leaves_foreign_files_alone(tmp_path):
    out = tmp_path / "f"
    out.mkdir()
    (out / "notes.txt").write_text("mine")
    old = out / ".pixelcut_old"
    old.mkdir()
    (old / "notes.txt").write_text("not pixelcut's")
    assert "did not put there" in fails("split", EX / "photo_cat.png", out, "--opaque", "--angles", "0,180")
    assert (out / "notes.txt").read_text() == "mine" and (old / "notes.txt").exists()


def test_only_inside_on_a_blank_image(tmp_path):
    Image.new("RGB", (40, 30), (255, 255, 255)).save(tmp_path / "w.png")
    cli("split", tmp_path / "w.png", tmp_path / "o", "--opaque", "--only-inside", "--angles", "0,180", "--gap", "0", "--edge", "0")
    assert (tmp_path / "o" / "parts.json").exists()


def test_foreign_manifest_is_never_touched(tmp_path):
    out = tmp_path / "m"
    out.mkdir()
    (out / "parts.json").write_text("not json at all")
    assert "not a pixelcut manifest" in fails("split", EX / "photo_cat.png", out, "--opaque", "--angles", "0,180")
    assert (out / "parts.json").read_text() == "not json at all"
    (out / "parts.json").write_text('{"mine": 1}')
    assert "not a pixelcut manifest" in fails("split", EX / "photo_cat.png", out, "--opaque", "--angles", "0,180")
    assert (out / "parts.json").read_text() == '{"mine": 1}'


def test_crash_while_growing_the_set_restores_the_old_one(tmp_path):
    out = tmp_path / "g"
    cli("split", EX / "photo_cat.png", out, "--opaque", "--angles", "0,180", "--gap", "0", "--edge", "0")
    before = {f.name: f.read_bytes() for f in out.iterdir()}
    old = out / ".pixelcut_old"                                    # crash while swapping 2 -> 4 parts: part_2 already installed
    old.mkdir()
    for n in ("part_0.png", "part_1.png", "parts.json"):
        (out / n).replace(old / n)
    (old / ".journal.json").write_text(json.dumps(["part_0.png", "part_2.png"]))
    (out / "part_0.png").write_bytes(b"new")
    (out / "part_2.png").write_bytes(b"new")
    cli("split", EX / "photo_cat.png", out, "--opaque", "--angles", "0,90,180,270", "--gap", "0", "--edge", "0")
    assert len(list(out.glob("part_*.png"))) == 4                  # the retry worked: part_2 was not mistaken for a foreign file


def test_crash_after_first_backup_step_keeps_the_unmoved_original(tmp_path):
    out = tmp_path / "u"
    cli("split", EX / "photo_cat.png", out, "--opaque", "--angles", "0,180", "--gap", "0", "--edge", "0")
    before = {f.name: f.read_bytes() for f in out.iterdir()}
    old = out / ".pixelcut_old"                                    # crash after moving ONLY part_0 aside; part_1 + parts.json still original
    old.mkdir()
    (out / "part_0.png").replace(old / "part_0.png")
    (old / ".journal.json").write_text("[]")
    cli("split", EX / "photo_cat.png", out, "--opaque", "--angles", "0,180", "--gap", "0", "--edge", "0")
    assert {f.name: f.read_bytes() for f in out.iterdir()} == before


def test_finished_swap_with_interrupted_cleanup_is_not_rolled_back(tmp_path):
    out = tmp_path / "c"
    cli("split", EX / "photo_cat.png", out, "--opaque", "--angles", "0,180", "--gap", "0", "--edge", "0")
    before = {f.name: f.read_bytes() for f in out.iterdir()}
    done = out / ".pixelcut_done"                                  # crash while deleting the committed backup: half-empty
    done.mkdir()
    (done / "part_1.png").write_bytes(b"old leftover")
    cli("split", EX / "photo_cat.png", out, "--opaque", "--angles", "0,180", "--gap", "0", "--edge", "0")
    assert not done.exists()
    assert {f.name: f.read_bytes() for f in out.iterdir()} == before


def test_manifest_from_before_the_files_field_can_be_recut(tmp_path):
    out = tmp_path / "l"
    cli("split", EX / "photo_cat.png", out, "--opaque", "--angles", "0,180", "--gap", "0", "--edge", "0")
    m = json.loads((out / "parts.json").read_text())
    del m["files"]
    (out / "parts.json").write_text(json.dumps(m))
    cli("split", EX / "photo_cat.png", out, "--opaque", "--angles", "0,90,180", "--gap", "0", "--edge", "0")
    assert len(list(out.glob("part_*.png"))) == 3


def test_foreign_done_folder_is_never_deleted(tmp_path):
    out = tmp_path / "x"
    cli("split", EX / "photo_cat.png", out, "--opaque", "--angles", "0,180", "--gap", "0", "--edge", "0")
    (out / ".pixelcut_done").mkdir()
    (out / ".pixelcut_done" / "notes.txt").write_text("mine")
    assert "did not put there" in fails("split", EX / "photo_cat.png", out, "--opaque", "--angles", "0,180")
    assert (out / ".pixelcut_done" / "notes.txt").read_text() == "mine"


@pytest.mark.parametrize("manifest", ['{"parts": []}', '{"parts": [{}], "files": ["part_0.png"]}',
                                      '{"parts": [{"part": 0, "starts_at_angle": 0}], "size": [10, 10], "centre": [1, 1], "files": ["part_0.png", "part_0.png"]}',
                                      '[1, 2]'])
def test_lookalike_manifests_are_not_ours(tmp_path, manifest):
    out = tmp_path / "n"
    out.mkdir()
    (out / "parts.json").write_text(manifest)
    (out / "part_0.png").write_bytes(b"someone elses picture")
    assert "not a pixelcut manifest" in fails("split", EX / "photo_cat.png", out, "--opaque", "--angles", "0,180")
    assert (out / "part_0.png").read_bytes() == b"someone elses picture" and (out / "parts.json").read_text() == manifest


def test_failing_rollback_is_finished_by_the_next_run(tmp_path, monkeypatch):
    import os
    import pixelcut
    out = tmp_path / "d"
    cli("split", EX / "photo_cat.png", out, "--opaque", "--angles", "0,180", "--gap", "0", "--edge", "0")
    before = {f.name: f.read_bytes() for f in out.iterdir()}
    real, st = os.replace, {"installs": 0}
    real_unlink = Path.unlink

    def flaky_replace(a, b):                                       # growing 2 -> 4 parts: the 3rd install fails ...
        if Path(a).parent.name == ".pixelcut_new":
            st["installs"] += 1
            if st["installs"] == 3:
                raise OSError("install failed")
        return real(a, b)

    def flaky_unlink(self, *a, **k):                               # ... and then taking the first new file back fails too
        if self.name == "part_0.png" and st["installs"] == 3 and self.parent == out:
            st["installs"] = 99
            raise OSError("rollback failed")
        return real_unlink(self, *a, **k)
    monkeypatch.setattr(os, "replace", flaky_replace)
    monkeypatch.setattr(Path, "unlink", flaky_unlink)
    monkeypatch.setattr(sys, "argv", ["pixelcut", "split", str(EX / "photo_cat.png"), str(out), "--opaque", "--angles", "0,90,180,270", "--gap", "0", "--edge", "0"])
    with pytest.raises(BaseException):
        pixelcut.main()
    monkeypatch.undo()
    cli("split", EX / "photo_cat.png", out, "--opaque", "--angles", "0,180", "--gap", "0", "--edge", "0")   # next run recovers, then works
    assert {f.name: f.read_bytes() for f in out.iterdir()} == before


def test_empty_part_has_no_fattest_point(tmp_path):
    Image.new("RGB", (40, 30), (254, 254, 254)).save(tmp_path / "w.png")
    cli("split", tmp_path / "w.png", tmp_path / "o", "--angles", "0,180", "--gap", "0", "--edge", "0")
    m = json.loads((tmp_path / "o" / "parts.json").read_text())
    assert all(x["fattest_point"] is None and x["polygon"] == [] for x in m["parts"])


@pytest.mark.parametrize("scratch", [".pixelcut_new", ".pixelcut_done", ".pixelcut_old"])
def test_a_folder_named_like_a_part_is_foreign(tmp_path, scratch):
    out = tmp_path / "s"
    out.mkdir()
    sub = out / scratch / "part_0.png"                             # a DIRECTORY with a part name, holding someone's file
    sub.mkdir(parents=True)
    (sub / "foreign.txt").write_text("keep me")
    assert "pixelcut" in fails("split", EX / "photo_cat.png", out, "--opaque", "--angles", "0,180")
    assert (sub / "foreign.txt").read_text() == "keep me"


def test_unprintable_characters_in_a_path_do_not_fail_the_job(tmp_path):
    import os
    target = tmp_path / "Prüfung 空 Rundlauf"
    env = dict(os.environ, PYTHONIOENCODING="cp1252")
    r = subprocess.run([sys.executable, str(Path(__file__).parent.parent / "pixelcut.py"), "split", str(EX / "photo_cat.png"), str(target),
                        "--opaque", "--angles", "0,180", "--gap", "0", "--edge", "0"], capture_output=True, env=env)   # bytes: the console is cp1252 on purpose
    assert r.returncode == 0, r.stderr.decode("cp1252", "replace")
    assert (target / "parts.json").exists()


def test_abort_between_backup_move_and_bookkeeping_loses_nothing(tmp_path, monkeypatch):
    import os
    import pixelcut
    out = tmp_path / "k"
    cli("split", EX / "photo_cat.png", out, "--opaque", "--angles", "0,180", "--gap", "0", "--edge", "0")
    before = {f.name: f.read_bytes() for f in out.iterdir()}
    real, st = os.replace, {"hit": False}

    def interrupt_after_first_backup_move(a, b):
        r = real(a, b)
        if Path(b).parent.name == ".pixelcut_old" and Path(b).name.startswith("part_") and not st["hit"]:
            st["hit"] = True
            raise KeyboardInterrupt                                # the file is already in the backup, the bookkeeping never ran
        return r
    monkeypatch.setattr(os, "replace", interrupt_after_first_backup_move)
    monkeypatch.setattr(sys, "argv", ["pixelcut", "split", str(EX / "photo_cat.png"), str(out), "--opaque", "--angles", "0,90,180", "--gap", "0", "--edge", "0"])
    with pytest.raises(KeyboardInterrupt):
        pixelcut.main()
    assert st["hit"]
    assert {f.name: f.read_bytes() for f in out.iterdir()} == before


@pytest.mark.parametrize("scratch", [".pixelcut_old", ".pixelcut_new", ".pixelcut_done"])
def test_scratch_folder_that_is_a_link_is_refused(tmp_path, scratch):
    out = tmp_path / "j"
    out.mkdir()
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    (out / "part_0.png").write_bytes(b"not pixelcut's")             # a foreign file the run must not move
    if sys.platform == "win32":
        r = subprocess.run(["cmd", "/c", "mklink", "/J", str(out / scratch), str(elsewhere)], capture_output=True)
        if r.returncode != 0:
            pytest.skip("cannot create a junction here")
    else:
        os.symlink(elsewhere, out / scratch)
    err = fails("split", EX / "photo_cat.png", out, "--opaque", "--angles", "0,180")
    assert "link" in err or "pixelcut" in err
    assert (out / "part_0.png").read_bytes() == b"not pixelcut's"
    assert not list(elsewhere.iterdir())


def test_upscale_abort_keeps_the_existing_result(tmp_path, monkeypatch):
    import pixelcut
    Image.new("RGB", (10, 8), "red").save(tmp_path / "s.png")
    good = tmp_path / "b.png"
    Image.new("RGB", (30, 24), "blue").save(good)
    keep = good.read_bytes()
    real = Image.Image.save

    def partial(self, fp, *a, **k):
        if Path(str(fp)).parent.name.startswith(".pixelcut_"):                # the private scratch folder beside the target
            Path(fp).write_bytes(b"PARTIAL PNG")
            raise KeyboardInterrupt
        return real(self, fp, *a, **k)
    monkeypatch.setattr(Image.Image, "save", partial)
    monkeypatch.setattr(sys, "argv", ["pixelcut", "upscale", str(tmp_path / "s.png"), str(good), "--scale", "3", "--no-ai"])
    with pytest.raises(KeyboardInterrupt):
        pixelcut.main()
    assert good.read_bytes() == keep
    assert not list(tmp_path.glob(".pixelcut_*"))


def test_trace_refuses_same_input_and_output(tmp_path):
    Image.new("RGB", (20, 20), "black").save(tmp_path / "x.png")
    keep = (tmp_path / "x.png").read_bytes()
    assert "different file" in fails("trace", tmp_path / "x.png", tmp_path / "x.png")
    assert (tmp_path / "x.png").read_bytes() == keep
    assert "different file" in fails("trace", tmp_path / "x.png", tmp_path / "x.svg", "--render", tmp_path / "x.svg")


def test_a_file_named_like_the_old_temp_name_survives(tmp_path):
    Image.new("RGB", (8, 8), "white").save(tmp_path / ".pixelcut_tmp_r.png")
    keep = (tmp_path / ".pixelcut_tmp_r.png").read_bytes()
    cli("alpha", tmp_path / ".pixelcut_tmp_r.png", tmp_path / "r.png")
    assert (tmp_path / ".pixelcut_tmp_r.png").read_bytes() == keep


def _key_input(tmp_path):
    img = np.full((60, 80, 3), 235, np.uint8)
    img[20:40, 30:50] = (200, 30, 30)
    Image.fromarray(img).save(tmp_path / "k.png")
    return tmp_path / "k.png"


def test_key_refuses_read_only_results_before_touching_anything(tmp_path):
    import stat
    k = _key_input(tmp_path)
    out = tmp_path / "ko"
    cli("key", k, out, "--box", "10,10,70,50")
    before = {f.name: f.read_bytes() for f in out.iterdir()}
    (out / "element.png").chmod(stat.S_IREAD)
    try:
        err = fails("key", k, out, "--box", "10,10,70,50", "--scale", "0.8")
        assert "read-only" in err
        assert {f.name: f.read_bytes() for f in out.iterdir()} == before
    finally:
        (out / "element.png").chmod(stat.S_IWRITE | stat.S_IREAD)


def test_key_interrupt_during_publish_restores_the_old_set(tmp_path, monkeypatch):
    import pixelcut
    k = _key_input(tmp_path)
    out = tmp_path / "ko"
    cli("key", k, out, "--box", "10,10,70,50")
    before = {f.name: f.read_bytes() for f in out.iterdir()}
    real, st = os.replace, {"n": 0}

    def flaky(a, b):
        if Path(b).parent.resolve() == out.resolve() and Path(a).parent.resolve() != out.resolve():
            st["n"] += 1
            if st["n"] == 2:                                       # second NEW file going into place
                raise KeyboardInterrupt
        return real(a, b)
    monkeypatch.setattr(os, "replace", flaky)
    monkeypatch.setattr(sys, "argv", ["pixelcut", "key", str(k), str(out), "--box", "10,10,70,50", "--scale", "0.8"])
    with pytest.raises(KeyboardInterrupt):
        pixelcut.main()
    monkeypatch.undo()
    assert st["n"] >= 2
    assert {f.name: f.read_bytes() for f in out.iterdir()} == before


def test_web_copy_is_the_same_file():
    root = Path(__file__).parent.parent
    assert (root / "docs" / "pixelcut.py").read_bytes() == (root / "pixelcut.py").read_bytes(), "run: copy pixelcut.py docs/pixelcut.py"


def test_key_never_deletes_a_folder_that_has_a_result_name(tmp_path):
    k = _key_input(tmp_path)
    out = tmp_path / "ko"
    (out / "base.png").mkdir(parents=True)
    (out / "base.png" / "mine.txt").write_text("keep me")
    err = fails("key", k, out, "--box", "10,10,70,50")
    assert "not a plain file" in err
    assert (out / "base.png" / "mine.txt").read_text() == "keep me"
    assert not (out / "element.png").exists()


def test_publish_interrupt_right_after_moving_an_old_file_aside_loses_nothing(tmp_path, monkeypatch):
    import pixelcut
    d = tmp_path / "p"
    d.mkdir()
    names = ["a", "b", "c"]
    for n in names:
        (d / n).write_text("old " + n)
        (tmp_path / (n + ".new")).write_text("new " + n)
    pairs = [(tmp_path / (n + ".new"), d / n) for n in names]
    real = os.replace
    for hit in range(1, 7):                                         # an interrupt AFTER the n-th real move, wherever it falls
        for n in names:
            (d / n).write_text("old " + n)
            (tmp_path / (n + ".new")).write_text("new " + n)
        calls = {"n": 0}

        def flaky(a, b, calls=calls, hit=hit):
            r = real(a, b)
            calls["n"] += 1
            if calls["n"] == hit:
                raise KeyboardInterrupt
            return r
        monkeypatch.setattr(os, "replace", flaky)
        try:
            pixelcut.publish(pairs)
        except KeyboardInterrupt:
            pass
        monkeypatch.undo()
        state = {n: (d / n).read_text() if (d / n).exists() else None for n in names}
        assert set(state.values()) in ({"old a", "old b", "old c"}, {"new a", "new b", "new c"}), (hit, state)
        assert not [f for f in d.glob(".pixelcut_*") if f.name != ".pixelcut_lock"] and not list(tmp_path.glob(".pixelcut_*")), hit   # the lock file stays by design


def test_publish_keeps_the_old_files_when_the_rollback_itself_fails(tmp_path, monkeypatch, capsys):
    import pixelcut
    d = tmp_path / "q"
    d.mkdir()
    for n in ("a", "b"):
        (d / n).write_text("old " + n)
        (tmp_path / (n + ".new")).write_text("new " + n)
    pairs = [(tmp_path / (n + ".new"), d / n) for n in ("a", "b")]
    real, st = os.replace, {"n": 0}

    def flaky(a, b):
        st["n"] += 1
        if st["n"] == 4:                                            # 2 moves aside, 1st install fine, 2nd install fails
            raise OSError("install failed")
        if st["n"] >= 5:                                            # ... and every restore fails (antivirus lock)
            raise PermissionError("locked")
        return real(a, b)
    monkeypatch.setattr(os, "replace", flaky)
    with pytest.raises(OSError):
        pixelcut.publish(pairs)
    monkeypatch.undo()
    kept = [f for f in d.glob(".pixelcut_*/*") if f.name.isdigit()]       # the backups; publish.json / installing are bookkeeping
    assert {f.read_text() for f in kept} == {"old a", "old b"}      # the only copies of the old files still exist
    assert "previous files are kept in" in capsys.readouterr().err


def test_outputs_may_never_be_inputs(tmp_path):
    Image.new("RGB", (10, 8), "red").save(tmp_path / "o.png")
    keep = (tmp_path / "o.png").read_bytes()
    assert "also an input" in fails("upscale", tmp_path / "o.png", tmp_path / "o.png", "--no-ai")
    assert "also an input" in fails("alpha", tmp_path / "o.png", tmp_path / "o.png")
    assert (tmp_path / "o.png").read_bytes() == keep
    out = tmp_path / "pp"
    cli("split", EX / "photo_cat.png", out, "--opaque", "--angles", "0,180", "--gap", "0", "--edge", "0")
    assert "also an input" in fails("join", out, out / "part_0.png")
    assert (out / "part_0.png").exists() and json.loads((out / "parts.json").read_text())["files"]
    assert "does not exist" in fails("alpha", tmp_path / "o.png", tmp_path / "nope" / "x.png")


def test_exif_rotation_is_applied_with_a_notice(tmp_path):
    im = Image.new("RGB", (100, 40), "white")
    ex = im.getexif()
    ex[274] = 6                                                     # camera held upright: stored sideways, viewers turn it
    im.save(tmp_path / "phone.jpg", exif=ex)
    r = cli("alpha", tmp_path / "phone.jpg", tmp_path / "up.png")
    assert "EXIF orientation" in r.stderr
    assert Image.open(tmp_path / "up.png").size == (40, 100)


def test_python_api_roundtrip_is_exact_and_quiet(tmp_path, capsys):
    import pixelcut
    src = EX / "photo_cat.png"
    parts = tmp_path / "pp"
    info = pixelcut.split(src, parts, opaque=True, angles=[0, 120, 240], gap=0, edge=0)
    assert len(info["files"]) == 3 and info["size"]
    out = pixelcut.join(parts, tmp_path / "back.png")
    r = pixelcut.compare(src, out)
    assert r["max_diff"] == 0 and r["ssim"] == 1.0
    assert capsys.readouterr().out == ""                            # a library does not print


def test_python_api_raises_instead_of_exiting(tmp_path):
    import pixelcut
    with pytest.raises(pixelcut.PixelcutError, match="angles"):
        pixelcut.split(EX / "photo_cat.png", tmp_path / "x", angles="5")
    with pytest.raises(pixelcut.PixelcutError, match="unrecognized"):
        pixelcut.split(EX / "photo_cat.png", tmp_path / "a", nonsense=1)
    with pytest.raises(pixelcut.PixelcutError, match="different sizes"):
        Image.new("RGB", (5, 5)).save(tmp_path / "s.png")
        pixelcut.compare(EX / "photo_cat.png", tmp_path / "s.png")


def test_grid_and_strips_are_exact_for_any_size(tmp_path):
    import pixelcut
    rng = np.random.RandomState(5)
    for (w, h, grid) in [(97, 61, "4x3"), (50, 40, "1x7"), (50, 40, "9x1"), (13, 11, "13x11"), (200, 120, "10x10")]:
        Image.fromarray((rng.rand(h, w, 3) * 255).astype("uint8")).save(tmp_path / "g.png")
        out = tmp_path / ("g_" + grid)
        info = pixelcut.split(tmp_path / "g.png", out, grid=grid)
        cols, rows = (int(v) for v in grid.split("x"))
        assert len(info["files"]) == cols * rows and info["grid"] == [cols, rows]
        masks = [np.array(Image.open(out / f).getchannel("A")) > 0 for f in info["files"]]
        assert (np.sum(masks, axis=0) == 1).all()                   # every pixel in exactly one cell
        assert all(m.any() for m in masks)                          # no empty cell
        pixelcut.join(out, tmp_path / "j.png")
        assert pixelcut.compare(tmp_path / "g.png", tmp_path / "j.png")["max_diff"] == 0


def test_grid_rejects_nonsense(tmp_path):
    import pixelcut
    Image.new("RGB", (20, 10), "red").save(tmp_path / "g.png")
    for bad, word in [("1x1", "two cells"), ("abc", "must look like"), ("30x1", "does not fit"), ("0x5", "two cells"), ("40x40", "at most")]:
        with pytest.raises(pixelcut.PixelcutError, match=word):
            pixelcut.split(tmp_path / "g.png", tmp_path / "o", grid=bad)


def test_label_map_roundtrip_and_arbitrary_shapes(tmp_path):
    import pixelcut
    rng = np.random.RandomState(9)
    w, h = 71, 53
    Image.fromarray((rng.rand(h, w, 3) * 255).astype("uint8")).save(tmp_path / "o.png")
    # 1. the map of a grid, then split along it: identical to --grid
    pixelcut.labels(tmp_path / "o.png", tmp_path / "map.png", grid="5x4")
    assert np.array(Image.open(tmp_path / "map.png")).max() == 19
    a = pixelcut.split(tmp_path / "o.png", tmp_path / "a", from_labels=tmp_path / "map.png")
    b = pixelcut.split(tmp_path / "o.png", tmp_path / "b", grid="5x4")
    assert len(a["files"]) == len(b["files"]) == 20 and a["from_labels"] is True
    for f in a["files"]:
        assert (tmp_path / "a" / f).read_bytes() == (tmp_path / "b" / f).read_bytes()
    # 2. a free-form map (random blobs, non-consecutive numbers, 16 bit): exact
    blobs = (rng.rand(h, w) * 7).astype(np.uint16) * 300 + 5
    Image.fromarray(blobs).save(tmp_path / "blobs.png")
    info = pixelcut.split(tmp_path / "o.png", tmp_path / "c", from_labels=tmp_path / "blobs.png")
    masks = [np.array(Image.open(tmp_path / "c" / f).getchannel("A")) > 0 for f in info["files"]]
    assert len(masks) == 7 and (np.sum(masks, axis=0) == 1).all()
    pixelcut.join(tmp_path / "c", tmp_path / "j.png")
    assert pixelcut.compare(tmp_path / "o.png", tmp_path / "j.png")["max_diff"] == 0


def test_label_map_rejects_nonsense(tmp_path):
    import pixelcut
    Image.new("RGB", (20, 10), "red").save(tmp_path / "o.png")
    Image.new("RGB", (20, 10), "blue").save(tmp_path / "colour.png")
    Image.new("L", (19, 10), 0).save(tmp_path / "wrongsize.png")
    Image.new("L", (20, 10), 3).save(tmp_path / "one.png")
    (tmp_path / "junk.png").write_text("no picture")
    for m, word in [("colour.png", "grey picture"), ("wrongsize.png", "must match"), ("one.png", "only one value"), ("junk.png", "cannot read")]:
        with pytest.raises(pixelcut.PixelcutError, match=word):
            pixelcut.split(tmp_path / "o.png", tmp_path / "x", from_labels=tmp_path / m)
    with pytest.raises(pixelcut.PixelcutError, match="not both"):
        pixelcut.split(tmp_path / "o.png", tmp_path / "x", grid="2x2", from_labels=tmp_path / "one.png")
    with pytest.raises(pixelcut.PixelcutError, match="is also an input"):
        pixelcut.labels(tmp_path / "o.png", tmp_path / "o.png", grid="2x2")


def test_input_inside_a_work_folder_is_refused_and_kept(tmp_path):
    import pixelcut
    for work in (".pixelcut_new", ".pixelcut_done", ".pixelcut_old"):
        out = tmp_path / ("o" + work)
        (out / work).mkdir(parents=True)
        Image.new("RGB", (30, 20), "red").save(out / work / "part_0.png")
        with pytest.raises(pixelcut.PixelcutError, match="work folder"):
            pixelcut.split(out / work / "part_0.png", out, grid="2x2")
        assert (out / work / "part_0.png").exists(), work


def test_join_and_verify_hold_one_picture_not_all_parts(tmp_path):
    import pixelcut
    Image.fromarray((np.random.RandomState(3).rand(40, 60, 3) * 255).astype("uint8")).save(tmp_path / "o.png")
    pixelcut.split(tmp_path / "o.png", tmp_path / "p", grid="8x5", opaque=True, verify=True)
    calls = []
    real = pixelcut.over_white

    def watch(it):
        assert not isinstance(it, list)                             # a generator: parts are produced one at a time
        calls.append(1)
        return real(it)
    pixelcut.over_white = watch
    try:
        pixelcut.join(tmp_path / "p", tmp_path / "j.png")
    finally:
        pixelcut.over_white = real
    assert calls and pixelcut.compare(tmp_path / "o.png", tmp_path / "j.png")["max_diff"] == 0


def test_labels_refuses_lossy_formats(tmp_path):
    import pixelcut
    Image.new("RGB", (32, 32), "red").save(tmp_path / "o.png")
    with pytest.raises(pixelcut.PixelcutError, match="lossless"):
        pixelcut.labels(tmp_path / "o.png", tmp_path / "m.jpg", grid="8x8")
    assert not (tmp_path / "m.jpg").exists()


def _png_with_exif(path, arr16, orient):
    """Real 16-bit RGB PNG with an EXIF orientation: Pillow cannot write 16-bit RGB, so the eXIf chunk is inserted by hand."""
    import struct
    import zlib
    cv2.imencode(".png", arr16)[1].tofile(str(path))
    ex = Image.Exif()
    ex[274] = orient
    payload = ex.tobytes()
    payload = payload[6:] if payload.startswith(b"Exif\x00\x00") else payload
    chunk = struct.pack(">I", len(payload)) + b"eXIf" + payload + struct.pack(">I", zlib.crc32(b"eXIf" + payload) & 0xffffffff)
    raw = Path(path).read_bytes()
    cut = 8 + 4 + 4 + 13 + 4                                      # signature + IHDR chunk
    Path(path).write_bytes(raw[:cut] + chunk + raw[cut:])


def test_exif_rotation_also_for_16_bit_png(tmp_path):
    import pixelcut
    for orient in (2, 3, 4, 5, 6, 7, 8):
        a16 = (np.arange(6 * 10 * 3).reshape(6, 10, 3) * 300).astype(np.uint16)
        _png_with_exif(tmp_path / "e.png", a16, orient)
        assert cv2.imdecode(np.fromfile(str(tmp_path / "e.png"), np.uint8), cv2.IMREAD_UNCHANGED).dtype == np.uint16   # really 16 bit
        want = np.array(ImageOps.exif_transpose(Image.open(tmp_path / "e.png")).convert("RGB"))
        got = pixelcut.load_rgb(tmp_path / "e.png")
        assert got.shape == want.shape, orient
        pixelcut.labels(tmp_path / "e.png", tmp_path / "m.png", grid="2x2")
        pixelcut.split(tmp_path / "e.png", tmp_path / ("s%d" % orient), from_labels=tmp_path / "m.png", opaque=True)


def test_part_names_beyond_1023_are_protected_and_bmp_labels_refused(tmp_path):
    import pixelcut
    out = tmp_path / "o"
    out.mkdir()
    Image.new("RGB", (30, 20), "red").save(out / "part_1024.png")
    with pytest.raises(pixelcut.PixelcutError, match="split writes"):
        pixelcut.split(out / "part_1024.png", out, grid="2x2")
    assert (out / "part_1024.png").exists()
    Image.new("RGB", (40, 40), "red").save(tmp_path / "o.png")
    with pytest.raises(pixelcut.PixelcutError, match="lossless"):
        pixelcut.labels(tmp_path / "o.png", tmp_path / "m.bmp", grid="2x2")
    with pytest.raises(pixelcut.PixelcutError, match="at most"):
        pixelcut.split(tmp_path / "o.png", tmp_path / "w", angles=list(range(1025)), opaque=True)


def test_compare_bomb_is_a_pixelcut_error(tmp_path):
    import pixelcut
    Image.new("RGB", (20, 20), "red").save(tmp_path / "o.png")
    old = Image.MAX_IMAGE_PIXELS
    Image.MAX_IMAGE_PIXELS = 10
    try:
        with pytest.raises(pixelcut.PixelcutError):
            pixelcut.compare(tmp_path / "o.png", tmp_path / "o.png")
    finally:
        Image.MAX_IMAGE_PIXELS = old


def test_api_negative_angles_quiet_and_clean_errors(tmp_path, capsys):
    import pixelcut
    Image.new("RGBA", (40, 30), (255, 0, 0, 128)).save(tmp_path / "t.png")
    info = pixelcut.split(tmp_path / "t.png", tmp_path / "n", angles=[-90, 90], gap=0, edge=0, opaque=True)
    assert len(info["files"]) == 2
    pixelcut.alpha(tmp_path / "t.png", tmp_path / "a.png")
    captured = capsys.readouterr()
    assert captured.out == "" and captured.err == ""                # not even the transparency note
    with pytest.raises(pixelcut.PixelcutError):
        pixelcut.compare(tmp_path / "missing.png", tmp_path / "t.png")
    assert type(pixelcut.compare(tmp_path / "t.png", tmp_path / "t.png")["ssim"]) is float


def test_join_refuses_lossy_output_and_foreign_zero_padded_parts(tmp_path):
    import pixelcut
    Image.fromarray((np.random.RandomState(4).rand(20, 30, 3) * 255).astype("uint8")).save(tmp_path / "o.png")
    pixelcut.split(tmp_path / "o.png", tmp_path / "p", grid="2x1", opaque=True)
    for bad in ("back.jpg", "back.webp", "back"):
        with pytest.raises(pixelcut.PixelcutError, match="lossless"):
            pixelcut.join(tmp_path / "p", tmp_path / bad)
        assert not (tmp_path / bad).exists()
    Image.new("RGB", (30, 20), "black").save(tmp_path / "p" / "part_01.png")      # not a name split writes
    (tmp_path / "p" / "parts.json").unlink()
    pixelcut.join(tmp_path / "p", tmp_path / "ok.png")
    assert pixelcut.compare(tmp_path / "o.png", tmp_path / "ok.png")["max_diff"] == 0


def test_lossy_label_map_is_refused(tmp_path):
    import pixelcut
    Image.new("RGB", (40, 40), "red").save(tmp_path / "o.png")
    Image.new("L", (40, 40), 0).save(tmp_path / "m.jpg", quality=90)
    with pytest.raises(pixelcut.PixelcutError, match="lossy"):
        pixelcut.split(tmp_path / "o.png", tmp_path / "x", from_labels=tmp_path / "m.jpg")


def test_version_flag_matches_pyproject_and_ignored_flags_are_announced(tmp_path):
    import pixelcut
    root = Path(__file__).resolve().parent.parent
    assert 'version = "%s"' % pixelcut.__version__ in (root / "pyproject.toml").read_text(encoding="utf-8")
    assert pixelcut.__version__ in cli("--version").stdout
    Image.new("RGB", (40, 40), "red").save(tmp_path / "o.png")
    r = cli("split", tmp_path / "o.png", tmp_path / "g", "--grid", "2x2", "--gap", "20", "--centre", "5,5")
    assert "--centre, --gap ignored with --grid" in r.stderr


def test_fully_opaque_rgba_gives_no_transparency_note(tmp_path):
    Image.new("RGBA", (10, 10), (255, 0, 0, 255)).save(tmp_path / "solid.png")
    Image.new("RGBA", (10, 10), (255, 0, 0, 100)).save(tmp_path / "see.png")
    assert "transparency" not in cli("alpha", tmp_path / "solid.png", tmp_path / "a.png").stderr
    assert "transparency" in cli("alpha", tmp_path / "see.png", tmp_path / "b.png").stderr


def test_alpha_refuses_lossy_output(tmp_path):
    Image.fromarray((np.random.RandomState(5).rand(20, 30, 3) * 255).astype("uint8")).save(tmp_path / "o.png")
    for bad in ("a.webp", "a.gif", "a.bmp", "a.jpg", "a"):
        r = cli("alpha", tmp_path / "o.png", tmp_path / bad, check=False)
        assert r.returncode != 0 and "alpha must write" in r.stderr, bad
        assert not (tmp_path / bad).exists()
    cli("alpha", tmp_path / "o.png", tmp_path / "ok.tif")


def test_read_only_old_part_does_not_block_the_next_split(tmp_path):
    import stat
    Image.fromarray((np.random.RandomState(6).rand(20, 30, 3) * 255).astype("uint8")).save(tmp_path / "o.png")
    cli("split", tmp_path / "o.png", tmp_path / "ro", "--grid", "2x1", "--opaque")
    os.chmod(tmp_path / "ro" / "part_0.png", stat.S_IREAD)
    try:
        cli("split", tmp_path / "o.png", tmp_path / "ro", "--grid", "2x1", "--opaque")
    finally:
        for f in (tmp_path / "ro").glob("part_*.png"):
            os.chmod(f, stat.S_IWRITE | stat.S_IREAD)
    assert not (tmp_path / "ro" / ".pixelcut_done").exists() and not (tmp_path / "ro" / ".pixelcut_new").exists()
    cli("join", tmp_path / "ro", tmp_path / "j.png")


def test_ignored_note_not_followed_by_an_error_and_missing_input_is_clean(tmp_path):
    Image.new("RGB", (40, 40), "red").save(tmp_path / "o.png")
    r = cli("split", tmp_path / "o.png", tmp_path / "g", "--grid", "2x2", "--gap", "-1", check=False)
    assert r.returncode != 0 and "ignored" not in r.stderr
    r = cli("split", tmp_path / "missing.png", tmp_path / "g2", "--grid", "2x2", check=False)
    assert r.returncode != 0 and "does not exist" in r.stderr and "Errno" not in r.stderr


def test_browser_page_matches_cli_rules():
    html = (Path(__file__).resolve().parent.parent / "docs" / "index.html").read_text(encoding="utf-8")
    assert r"part_(0|[1-9]\d*)\.png" in html                      # same names as split writes
    assert "numeric: true" in html and 're.split(r"(\\\\d+)"' in html   # part_2 before part_10; inside a JS template `\d` would lose its backslash


def test_jpeg_compressed_tiff_label_map_is_refused(tmp_path):
    rng = np.random.RandomState(8)
    Image.new("RGB", (64, 64), "red").save(tmp_path / "o.png")
    Image.fromarray(((rng.rand(64, 64) > .5) * 255).astype("uint8")).save(tmp_path / "m.tif", compression="jpeg")
    r = cli("split", tmp_path / "o.png", tmp_path / "x", "--from-labels", tmp_path / "m.tif", check=False)
    assert r.returncode != 0 and "lossy" in r.stderr and not (tmp_path / "x").exists()


def test_join_gap_check_is_cheap_for_huge_numbers(tmp_path):
    import tracemalloc
    d = tmp_path / "p"
    d.mkdir()
    Image.new("RGB", (1, 1), "red").save(d / "part_0.png")
    Image.new("RGB", (1, 1), "red").save(d / "part_1000000.png")
    r = cli("join", d, tmp_path / "j.png", check=False)
    assert r.returncode != 0 and "missing part_1.png" in r.stderr
    import pixelcut
    tracemalloc.start()
    with pytest.raises(pixelcut.PixelcutError, match="gap"):
        pixelcut.join(d, tmp_path / "j2.png")
    peak = tracemalloc.get_traced_memory()[1]
    tracemalloc.stop()
    assert peak < 5_000_000, peak


def test_alpha_verify_measures_the_saved_file(tmp_path):
    Image.fromarray((np.random.RandomState(2).rand(20, 30, 3) * 255).astype("uint8")).save(tmp_path / "o.png")
    r = cli("alpha", tmp_path / "o.png", tmp_path / "a.png", "--verify")
    assert "saved file" in r.stdout and float(r.stdout.split("white:")[1].split("/")[0]) < 1


def test_zip_order_code_in_the_browser_page_really_sorts_naturally(tmp_path):
    """Runs the Python the page ships (after JS template-literal unescaping), not just greps it."""
    html = (Path(__file__).resolve().parent.parent / "docs" / "index.html").read_text(encoding="utf-8")
    src = html.split("def zip_dir", 1)[1].split("`);", 1)[0]
    src = "import os, re, zipfile\ndef zip_dir" + src.replace("\\\\", "\\")            # what JS makes of the template literal
    ns = {}
    exec(src, ns)
    folder = tmp_path / "parts"
    folder.mkdir()
    for k in range(12):
        (folder / ("part_%d.png" % k)).write_bytes(b"x")
    ns["zip_dir"](str(folder), str(tmp_path / "z.zip"))
    import zipfile
    assert zipfile.ZipFile(tmp_path / "z.zip").namelist() == ["part_%d.png" % k for k in range(12)]


def test_sibling_commands_give_plain_messages_for_folders_and_readonly_outputs(tmp_path):
    import stat
    Image.new("RGB", (20, 20), "red").save(tmp_path / "o.png")
    (tmp_path / "adir").mkdir()
    for args in (("alpha", "adir", "x.png"), ("labels", "adir", "x.png", "--grid", "2x2"), ("compare", "o.png", "adir"),
                 ("trace", "adir", "x.svg"), ("upscale", "adir", "x.png", "--no-ai")):
        r = subprocess.run([sys.executable, str(ROOT / "pixelcut.py")] + [str(tmp_path / a) if a in ("adir", "o.png") else a for a in args],
                           capture_output=True, text=True, cwd=tmp_path)
        assert r.returncode != 0 and "is a folder" in r.stderr and "Errno" not in r.stderr, (args, r.stderr)
    ro = tmp_path / "ro.png"
    Image.new("RGB", (20, 20), "blue").save(ro)
    os.chmod(ro, stat.S_IREAD)
    try:
        for args in (("alpha", "o.png", "ro.png"), ("labels", "o.png", "ro.png", "--grid", "2x2"),
                     ("upscale", "o.png", "ro.png", "--no-ai")):
            r = subprocess.run([sys.executable, str(ROOT / "pixelcut.py")] + [str(tmp_path / a) if a == "o.png" else a for a in args],
                               capture_output=True, text=True, cwd=tmp_path)
            assert r.returncode != 0 and "read-only" in r.stderr and "WinError" not in r.stderr, (args, r.stderr)
    finally:
        os.chmod(ro, stat.S_IWRITE | stat.S_IREAD)


def test_trace_refuses_wrong_endings(tmp_path):
    Image.new("RGB", (20, 20), "red").save(tmp_path / "o.png")
    r = cli("trace", tmp_path / "o.png", tmp_path / "t.png", check=False)
    assert r.returncode != 0 and "*.svg" in r.stderr and not (tmp_path / "t.png").exists()
    r = cli("trace", tmp_path / "o.png", tmp_path / "t.svg", "--render", tmp_path / "r.jpg", check=False)
    assert r.returncode != 0 and "*.png" in r.stderr and not (tmp_path / "t.svg").exists()


def test_upscale_api_warns_when_it_falls_back(tmp_path):
    import pixelcut
    Image.new("RGB", (10, 10), "red").save(tmp_path / "o.png")
    with pytest.warns(UserWarning, match="Lanczos"):
        pixelcut.upscale(tmp_path / "o.png", tmp_path / "u.png", scale=2, bin=str(tmp_path / "nope.exe"))
    assert Image.open(tmp_path / "u.png").size == (20, 20)


def test_publish_recovers_after_a_hard_abort(tmp_path):
    import json as _json
    import pixelcut
    for state in ("moving", "installing", "committed"):
        d = tmp_path / state
        d.mkdir()
        new = [d / "new_a.tmp", d / "new_b.tmp"]
        dests = [d / "a.png", d / "b.png"]
        (d / "b.png").write_bytes(b"OLD-B")
        aside = d / ".pixelcut_crash"
        aside.mkdir()
        import hashlib
        (aside / "publish.json").write_text(_json.dumps({"dests": [str(x.resolve()) for x in dests],
                                                         "hashes": [hashlib.sha256(b"NEW-A").hexdigest(), hashlib.sha256(b"NEW-B").hexdigest()]}))
        (aside / "lock").write_bytes(b"1")
        if state == "moving":                                  # a.png was moved aside, b.png not yet
            (aside / "0").write_bytes(b"OLD-A")
        else:                                                   # every old file is aside, new files partly installed
            (aside / "0").write_bytes(b"OLD-A")
            (aside / "1").write_bytes(b"OLD-B")
            (d / "b.png").write_bytes(b"NEW-B")
            (d / "a.png").write_bytes(b"NEW-A")
            (aside / "installing").write_text("1")
            if state == "committed":
                (aside / "committed").write_text("1")
        pixelcut.recover_publish(d)
        assert not aside.exists(), state
        if state == "committed":
            assert (d / "a.png").read_bytes() == b"NEW-A" and (d / "b.png").read_bytes() == b"NEW-B"
        else:
            assert (d / "a.png").read_bytes() == b"OLD-A" and (d / "b.png").read_bytes() == b"OLD-B", state


def test_jpeg2000_label_map_is_refused(tmp_path):
    Image.new("RGB", (64, 64), "red").save(tmp_path / "o.png")
    try:
        Image.fromarray(((np.random.RandomState(1).rand(64, 64) > .5) * 255).astype("uint8")).save(tmp_path / "m.jp2", irreversible=True)
    except Exception:
        pytest.skip("this Pillow cannot write JPEG 2000")
    r = cli("split", tmp_path / "o.png", tmp_path / "x", "--from-labels", tmp_path / "m.jp2", check=False)
    assert r.returncode != 0 and "lossy" in r.stderr


def _crashed_aside(folder, dests_names, installing=True, committed=False, dests_override=None):
    import json as _json
    aside = folder / ".pixelcut_dead"
    aside.mkdir()
    (aside / "lock").write_bytes(b"1")
    dests = dests_override or [str((folder / n).resolve()) for n in dests_names]
    (aside / "publish.json").write_text(_json.dumps({"dests": dests, "hashes": [__import__("hashlib").sha256(b"NEW-" + n.encode()).hexdigest() for n in dests_names]}))
    for i, n in enumerate(dests_names):
        (aside / str(i)).write_bytes(b"OLD-" + n.encode())
        (folder / n).write_bytes(b"NEW-" + n.encode())
    if installing:
        (aside / "installing").write_text("1")
    if committed:
        (aside / "committed").write_text("1")
    return aside


def test_a_second_run_in_a_busy_folder_is_refused_for_split_and_key(tmp_path):
    import pixelcut
    Image.new("RGB", (30, 30), "red").save(tmp_path / "o.png")
    out = tmp_path / "o_parts"
    cli("split", tmp_path / "o.png", out, "--grid", "2x1", "--opaque")
    before = {f.name: f.read_bytes() for f in out.glob("part_*.png")}
    held = []
    assert pixelcut.lock_folder(out, held) is True               # a run of ours is "working" in this folder
    try:
        r = cli("split", tmp_path / "o.png", out, "--grid", "2x1", "--opaque", check=False)
        assert r.returncode != 0 and "another pixelcut run" in r.stderr
        assert {f.name: f.read_bytes() for f in out.glob("part_*.png")} == before      # nothing touched
        with pytest.raises(SystemExit):
            pixelcut.lock_folder(out, [])                          # also not from inside the same process
    finally:
        for f in held:
            f.close()
    cli("split", tmp_path / "o.png", out, "--grid", "2x1", "--opaque")                 # free again


def test_without_a_working_lock_recovery_touches_nothing_and_says_so(tmp_path, capsys):
    import pixelcut
    aside = _crashed_aside(tmp_path, ["a.png"])
    pixelcut.recover_publish(tmp_path, locked=False)
    assert aside.exists() and (tmp_path / "a.png").read_bytes() == b"NEW-a.png"
    assert "cannot tell whether it is still running" in capsys.readouterr().err


def test_half_written_publish_json_without_backups_is_removed(tmp_path):
    import pixelcut
    d = tmp_path / ".pixelcut_half"
    d.mkdir()
    (d / "publish.json").write_text('{"dests": ["')
    pixelcut.recover_publish(tmp_path)
    assert not d.exists()


def test_read_only_image_formats_are_refused_as_output(tmp_path):
    Image.new("RGB", (10, 10), "red").save(tmp_path / "o.png")
    r = cli("upscale", tmp_path / "o.png", tmp_path / "x.psd", "--no-ai", check=False)
    assert r.returncode != 0 and "cannot write .psd" in r.stderr and "DEBUG" not in r.stderr


def test_two_overlapping_publishes_never_empty_the_folder(tmp_path):
    import pixelcut
    for n in ("a.png", "b.png"):
        (tmp_path / n).write_bytes(b"OLD")
    pairs = []
    for n in ("a.png", "b.png"):
        (tmp_path / (n + ".new")).write_bytes(b"NEW1")
        pairs.append((tmp_path / (n + ".new"), tmp_path / n))
    real = os.replace
    state = {"inner": False}

    def during(a, b):
        r = real(a, b)
        if not state["inner"] and str(b).endswith("a.png"):          # a second run starts while the first is installing
            state["inner"] = True
            for n in ("a.png", "b.png"):
                (tmp_path / (n + ".new2")).write_bytes(b"NEW2")
            pixelcut.publish([(tmp_path / (n + ".new2"), tmp_path / n) for n in ("a.png", "b.png")])
        return r
    pixelcut.os.replace = during
    try:
        try:
            pixelcut.publish(pairs)
        except BaseException:
            pass
    finally:
        pixelcut.os.replace = real
    assert (tmp_path / "a.png").exists() and (tmp_path / "b.png").exists()


def test_recovery_only_touches_its_own_folder_and_keeps_unrestored_backups(tmp_path):
    import pixelcut
    other = tmp_path / "other"
    other.mkdir()
    (other / "x.png").write_bytes(b"MINE")
    d = tmp_path / "work"
    d.mkdir()
    aside = _crashed_aside(d, ["a.png"], dests_override=[str((other / "x.png").resolve())])
    pixelcut.recover_publish(d)
    assert (other / "x.png").read_bytes() == b"MINE" and aside.exists()           # foreign destination: nothing done
    d2 = tmp_path / "work2"
    d2.mkdir()
    aside2 = _crashed_aside(d2, ["a.png", "b.png", "c.png"])
    import json as _json
    (aside2 / "publish.json").write_text(_json.dumps({"dests": [str((d2 / "a.png").resolve())]}))   # shortened list
    pixelcut.recover_publish(d2)
    assert (aside2 / "1").exists() and (aside2 / "2").exists()                     # backups that were not restored stay


def test_jpeg_output_flattens_transparency_and_unknown_endings_are_plain(tmp_path):
    Image.new("RGBA", (10, 10), (255, 0, 0, 100)).save(tmp_path / "t.png")
    r = cli("upscale", tmp_path / "t.png", tmp_path / "u.jpg", "--no-ai", "--scale", "2", check=False)
    assert r.returncode == 0 and "flattened" in r.stderr
    r = cli("upscale", tmp_path / "t.png", tmp_path / "u.svg", "--no-ai", check=False)
    assert r.returncode != 0 and "cannot write .svg" in r.stderr and "unknown file extension" not in r.stderr
    r = cli("join", tmp_path / "nothere", tmp_path / "j.png", check=False)
    assert r.returncode != 0 and "not a folder of parts" in r.stderr
    r = cli("split", tmp_path / "t.png", tmp_path / "x", "--from-labels", tmp_path / "nothere.png", check=False)
    assert r.returncode != 0 and "does not exist" in r.stderr and "Errno" not in r.stderr


def test_split_without_a_working_lock_leaves_a_foreign_backup_alone(tmp_path, monkeypatch):
    import pixelcut
    Image.new("RGB", (30, 30), "red").save(tmp_path / "o.png")
    out = tmp_path / "o_parts"
    pixelcut.split(tmp_path / "o.png", out, grid="2x1", opaque=True)
    old = out / ".pixelcut_old"
    old.mkdir()
    (old / "part_0.png").write_bytes(b"A LIVE RUN'S OLD COPY")
    monkeypatch.setattr(pixelcut, "_lock", lambda f: "unavailable")
    with pytest.raises(pixelcut.PixelcutError, match="cannot check"):
        pixelcut.split(tmp_path / "o.png", out, grid="2x1", opaque=True)
    assert (old / "part_0.png").read_bytes() == b"A LIVE RUN'S OLD COPY"


def test_join_refuses_a_folder_that_is_being_written_or_was_interrupted(tmp_path):
    import pixelcut
    Image.new("RGB", (30, 30), "red").save(tmp_path / "o.png")
    out = tmp_path / "o_parts"
    cli("split", tmp_path / "o.png", out, "--grid", "2x1", "--opaque")
    (out / "parts.json").unlink()                                   # as if a split were still installing
    (out / ".pixelcut_old").mkdir()
    r = cli("join", out, tmp_path / "j.png", check=False)
    assert r.returncode != 0 and "being written" in r.stderr and not (tmp_path / "j.png").exists()
    (out / ".pixelcut_old").rmdir()
    held = []
    import pixelcut as px
    assert px.lock_folder(out, held) is True
    try:
        r = cli("join", out, tmp_path / "j.png", check=False)
        assert r.returncode != 0 and "writing in" in r.stderr
    finally:
        for f in held:
            f.close()
    cli("join", out, tmp_path / "j.png")


def test_api_turns_backup_notes_into_warnings():
    import io
    import pixelcut
    err = io.StringIO("note: X still holds backups that belong to no file in the list - kept\nnote: harmless\n")
    with pytest.warns(UserWarning, match="still holds backups") as got:
        pixelcut._warn_about(err)
    assert len(got) == 1


def test_aside_with_only_a_half_written_note_is_removed(tmp_path):
    import pixelcut
    d = tmp_path / ".pixelcut_died"
    d.mkdir()
    (d / "publish.json.tmp").write_text("{")
    pixelcut.recover_publish(tmp_path)
    assert not d.exists()


def test_join_never_returns_a_mixed_picture_when_a_split_swaps_the_parts(tmp_path, monkeypatch):
    import pixelcut
    Image.fromarray((np.random.RandomState(11).rand(30, 40, 3) * 255).astype("uint8")).save(tmp_path / "o.png")
    out = tmp_path / "p"
    pixelcut.split(tmp_path / "o.png", out, grid="2x2", opaque=True)
    real = pixelcut.over_white

    def swapping(it):
        for k, im in enumerate(it):
            if k == 1:                                              # "another run" replaces a part while join is reading
                Image.new("RGBA", (40, 30), (1, 2, 3, 255)).save(out / "part_3.png")
            yield im
    monkeypatch.setattr(pixelcut, "over_white", lambda it: real(swapping(it)))
    with pytest.raises(pixelcut.PixelcutError, match="changed while"):
        pixelcut.join(out, tmp_path / "j.png")
    assert not (tmp_path / "j.png").exists()


def test_a_file_system_without_locks_is_announced(tmp_path, monkeypatch, capsys):
    import pixelcut
    monkeypatch.setattr(pixelcut, "_lock", lambda f: "unavailable")
    held = []
    try:
        assert pixelcut.lock_folder(tmp_path, held) is False
    finally:
        for f in held:
            f.close()
    assert "cannot lock folders" in capsys.readouterr().err


def _mk(tmp_path):
    Image.fromarray((np.random.RandomState(11).rand(30, 40, 3) * 255).astype("uint8")).save(tmp_path / "o.png")
    return tmp_path / "o.png"


def test_join_holds_the_folder_lock_while_it_reads(tmp_path, monkeypatch):
    """A split that starts while join reads (and then rolls back) must not be able to mix old and new parts."""
    import pixelcut
    out = tmp_path / "p"
    pixelcut.split(_mk(tmp_path), out, grid="2x2", opaque=True)
    real = pixelcut.over_white
    seen = {}
    def probing(it):
        seen["busy"] = pixelcut.folder_is_busy(out)
        return real(it)
    monkeypatch.setattr(pixelcut, "over_white", probing)
    pixelcut.join(out, tmp_path / "j.png")
    assert seen["busy"] is True
    assert pixelcut.folder_is_busy(out) is False                   # released again afterwards


def test_split_without_lock_never_deletes_a_foreign_scratch_folder(tmp_path, monkeypatch):
    import pixelcut
    monkeypatch.setattr(pixelcut, "_lock", lambda f: "unavailable")
    out = tmp_path / "p"
    (out / ".pixelcut_new").mkdir(parents=True)
    (out / ".pixelcut_new" / "part_0.png").write_bytes(b"x")
    with pytest.raises(pixelcut.PixelcutError, match="may belong to a run"):
        pixelcut.split(_mk(tmp_path), out, grid="2x2", opaque=True)
    assert (out / ".pixelcut_new" / "part_0.png").read_bytes() == b"x"


def test_api_warns_when_the_file_system_cannot_lock(tmp_path, monkeypatch):
    import pixelcut
    monkeypatch.setattr(pixelcut, "_lock", lambda f: "unavailable")
    with pytest.warns(UserWarning, match="cannot lock folders"):
        pixelcut.split(_mk(tmp_path), tmp_path / "p", grid="2x2", opaque=True)


def test_join_without_lock_notices_a_swap_that_was_rolled_back(tmp_path, monkeypatch):
    """Same names, sizes and times after a rollback: only the content shows that the parts were swapped while join read."""
    import pixelcut
    monkeypatch.setattr(pixelcut, "_lock", lambda f: "unavailable")
    out = tmp_path / "p"
    pixelcut.split(_mk(tmp_path), out, grid="2x2", opaque=True)
    keep = (out / "part_1.png").read_bytes()
    real = pixelcut.over_white
    def swapping(it):
        for k, im in enumerate(it):
            if k == 2:
                st = (out / "part_1.png").stat()
                (out / "part_1.png").write_bytes(b"x" * len(keep))        # "new" content ...
                (out / "part_1.png").write_bytes(keep)                    # ... rolled back: identical bytes again
                (out / "part_0.png").write_bytes((out / "part_0.png").read_bytes()[:-1] + b"\0")
                os.utime(out / "part_0.png", ns=(st.st_atime_ns, st.st_mtime_ns))
            yield im
    monkeypatch.setattr(pixelcut, "over_white", lambda it: real(swapping(it)))
    with pytest.raises(pixelcut.PixelcutError, match="changed while"):
        pixelcut.join(out, tmp_path / "j.png")


def test_trace_turns_an_exif_rotated_photo_upright_and_reports_unreadable_files(tmp_path):
    import pixelcut
    im = Image.new("RGB", (120, 80), (200, 30, 30))
    ex = im.getexif()
    ex[274] = 6
    im.save(tmp_path / "rot.jpg", exif=ex)
    pixelcut.trace(tmp_path / "rot.jpg", tmp_path / "r.svg")
    svg = (tmp_path / "r.svg").read_text()
    assert 'width="80"' in svg and 'height="120"' in svg
    (tmp_path / "bad.png").write_bytes((tmp_path / "r.svg").read_bytes()[:50])
    with pytest.raises(pixelcut.PixelcutError) as e:
        pixelcut.trace(tmp_path / "bad.png", tmp_path / "b.svg")
    assert "unwrap" not in str(e.value) and "No image file" not in str(e.value)


def test_join_notices_a_changed_manifest(tmp_path, monkeypatch):
    import pixelcut
    monkeypatch.setattr(pixelcut, "_lock", lambda f: "unavailable")
    out = tmp_path / "p"
    pixelcut.split(_mk(tmp_path), out, grid="2x2", opaque=True)
    real = pixelcut.over_white
    def touching(it):
        for k, im in enumerate(it):
            if k == 1:
                m = out / "parts.json"
                m.write_text(m.read_text() + " ")
            yield im
    monkeypatch.setattr(pixelcut, "over_white", lambda it: real(touching(it)))
    with pytest.raises(pixelcut.PixelcutError, match="changed while"):
        pixelcut.join(out, tmp_path / "j.png")


def test_trace_keeps_16_bit_grey_and_join_rejects_a_manifest_with_junk_entries(tmp_path):
    import pixelcut
    g = (np.linspace(0, 65535, 64 * 64).reshape(64, 64)).astype("uint16")
    Image.fromarray(g).save(tmp_path / "g16.png")
    pixelcut.trace(tmp_path / "g16.png", tmp_path / "g.svg")
    svg = (tmp_path / "g.svg").read_text().upper()
    assert "#FDFDFD" not in svg                                    # was one white blob: values above 255 were cut off
    out = tmp_path / "p"
    pixelcut.split(_mk(tmp_path), out, grid="2x2", opaque=True)
    m = json.loads((out / "parts.json").read_text())
    m["parts"] = [1, 1, 1, 1]
    (out / "parts.json").write_text(json.dumps(m))
    with pytest.raises(pixelcut.PixelcutError, match="damaged"):
        pixelcut.join(out, tmp_path / "j.png")


def test_upscale_hands_the_engine_upright_pixels(tmp_path, monkeypatch):
    import pixelcut, subprocess
    im = Image.new("RGB", (200, 100), (10, 20, 30))
    ex = im.getexif()
    ex[274] = 6
    im.save(tmp_path / "rot.jpg", exif=ex)
    seen = {}
    def fake_run(cmd, **kw):
        src = Path(cmd[cmd.index("-i") + 1])
        seen["size"] = Image.open(src).size
        Image.new("RGB", (10, 10)).save(cmd[cmd.index("-o") + 1])
    monkeypatch.setattr(subprocess, "run", fake_run)
    exe = tmp_path / "engine.exe"
    exe.write_bytes(b"")
    pixelcut.upscale(tmp_path / "rot.jpg", tmp_path / "u.png", scale=2, bin=str(exe))
    assert seen["size"] == (100, 200)


def test_lanczos_upscale_keeps_16_bit_grey_and_16_bit_transparency_is_scaled_not_cut(tmp_path, capsys):
    import pixelcut
    g = (np.linspace(0, 65535, 32 * 32).reshape(32, 32)).astype("uint16")
    Image.fromarray(g).save(tmp_path / "g16.png")
    pixelcut.upscale(tmp_path / "g16.png", tmp_path / "u.png", scale=2, no_ai=True)
    mean = np.array(Image.open(tmp_path / "u.png").convert("L")).mean()
    assert 100 < mean < 150                                        # was ~254: one white surface
    import cv2
    rgba = np.zeros((16, 16, 4), np.uint16)
    rgba[..., :3] = 40000
    rgba[..., 3] = 65535
    cv2.imwrite(str(tmp_path / "a16.png"), rgba)
    capsys.readouterr()
    out = pixelcut.decoded_8bit(tmp_path / "a16.png")
    assert out.mode == "RGBA" and np.array(out)[0, 0, 0] == 156 and np.array(out)[0, 0, 3] == 255
    assert "16 bit" in capsys.readouterr().err


def test_join_accepts_a_hand_made_manifest_without_centre_and_angles(tmp_path):
    import pixelcut
    out = tmp_path / "p"
    pixelcut.split(_mk(tmp_path), out, grid="2x2", opaque=True)
    m = json.loads((out / "parts.json").read_text())
    m.pop("centre", None)
    m["parts"] = [{} for _ in m["parts"]]
    (out / "parts.json").write_text(json.dumps(m))
    pixelcut.join(out, tmp_path / "j.png")
    assert (tmp_path / "j.png").exists()


def _fake_engine(tmp_path, monkeypatch, seen):
    import subprocess
    def fake_run(cmd, **kw):
        seen["scale"] = cmd[cmd.index("-s") + 1]
        src = Image.open(cmd[cmd.index("-i") + 1])
        seen["mode"] = src.mode
        Image.new(src.mode if src.mode in ("RGB", "RGBA") else "RGB", (src.width * 4, src.height * 4), (1, 2, 3)).save(cmd[cmd.index("-o") + 1], lossless=True) if cmd[cmd.index("-o") + 1].endswith(".webp") else Image.new(src.mode if src.mode in ("RGB", "RGBA") else "RGB", (src.width * 4, src.height * 4), (1, 2, 3)).save(cmd[cmd.index("-o") + 1])
    monkeypatch.setattr(subprocess, "run", fake_run)
    exe = tmp_path / "engine.exe"
    exe.write_bytes(b"")
    return str(exe)


def test_upscale_runs_the_engine_at_its_native_4x_and_resizes_to_the_wanted_factor(tmp_path, monkeypatch):
    import pixelcut
    Image.new("RGB", (30, 20), (9, 9, 9)).save(tmp_path / "a.png")
    seen = {}
    exe = _fake_engine(tmp_path, monkeypatch, seen)
    pixelcut.upscale(tmp_path / "a.png", tmp_path / "u.png", scale=2, bin=exe)
    assert seen["scale"] == "4" and Image.open(tmp_path / "u.png").size == (60, 40)
    pixelcut.upscale(tmp_path / "a.png", tmp_path / "u8.png", scale=8, bin=exe)
    assert Image.open(tmp_path / "u8.png").size == (240, 160)


def test_upscale_to_a_format_without_transparency_flattens_over_white(tmp_path, monkeypatch):
    import pixelcut
    Image.new("RGBA", (10, 10), (0, 0, 0, 0)).save(tmp_path / "t.png")
    seen = {}
    exe = _fake_engine(tmp_path, monkeypatch, seen)
    for ending in (".jpg", ".bmp"):
        pixelcut.upscale(tmp_path / "t.png", tmp_path / ("u" + ending), scale=4, bin=exe)
        assert seen["mode"] == "RGB"                                # the engine got white, not a transparent picture it cannot write as JPG
    pixelcut.upscale(tmp_path / "t.png", tmp_path / "l.bmp", scale=2, no_ai=True)
    assert Image.open(tmp_path / "l.bmp").convert("RGB").getpixel((0, 0)) == (255, 255, 255)


def test_16_bit_grey_with_a_colour_key_goes_the_same_way_as_without(tmp_path):
    import pixelcut
    g = (np.linspace(0, 65535, 32 * 32).reshape(32, 32)).astype("uint16")
    Image.fromarray(g).save(tmp_path / "g.png", transparency=0)
    a = np.array(pixelcut.decoded_8bit(tmp_path / "g.png"))
    assert a.ndim == 3 and a[16, 16].mean() > 100 and a[16, 16].mean() < 160        # a ramp, not white


def test_upscale_refuses_an_absurd_output_size_and_does_not_announce_a_fallback(tmp_path, capsys):
    import pixelcut
    Image.new("RGB", (6000, 5000), (1, 1, 1)).save(tmp_path / "big.png")
    with pytest.raises(pixelcut.PixelcutError, match="limit 600 MP"):
        pixelcut.upscale(tmp_path / "big.png", tmp_path / "o.png", scale=5, no_ai=True)
    assert "Lanczos" not in capsys.readouterr().out


def test_upscale_survives_an_engine_result_over_pillows_bomb_limit(tmp_path, monkeypatch):
    import pixelcut
    Image.new("RGB", (30, 20), (9, 9, 9)).save(tmp_path / "a.png")
    exe = _fake_engine(tmp_path, monkeypatch, {})
    monkeypatch.setattr(Image, "MAX_IMAGE_PIXELS", 500)             # the 120x80 engine result is over 2x this
    pixelcut.upscale(tmp_path / "a.png", tmp_path / "u.png", scale=2, bin=exe)
    pixelcut.upscale(tmp_path / "a.png", tmp_path / "u.tif", scale=4, bin=exe)
    assert Image.MAX_IMAGE_PIXELS == 500                            # restored
    monkeypatch.setattr(Image, "MAX_IMAGE_PIXELS", None)
    assert Image.open(tmp_path / "u.png").size == (60, 40)


def test_join_refuses_16_bit_png_parts(tmp_path):
    import pixelcut, cv2
    out = tmp_path / "p"
    out.mkdir()
    for k in range(2):
        cv2.imwrite(str(out / ("part_%d.png" % k)), np.full((8, 8, 3), 30000, np.uint16))
    with pytest.raises(pixelcut.PixelcutError, match="16 bit"):
        pixelcut.join(out, tmp_path / "j.png")


def test_upscale_leaves_pillows_global_limit_alone_and_falls_back_when_the_engine_picture_is_unreadable(tmp_path, monkeypatch):
    import pixelcut, subprocess
    Image.new("RGB", (30, 20), (9, 9, 9)).save(tmp_path / "a.png")
    def broken(cmd, **kw):
        Path(cmd[cmd.index("-o") + 1]).write_bytes(b"not a picture at all")
    monkeypatch.setattr(subprocess, "run", broken)
    exe = tmp_path / "engine.exe"
    exe.write_bytes(b"")
    before = Image.MAX_IMAGE_PIXELS
    pixelcut.upscale(tmp_path / "a.png", tmp_path / "u.png", scale=2, bin=str(exe))
    assert Image.MAX_IMAGE_PIXELS == before
    monkeypatch.setattr(Image, "MAX_IMAGE_PIXELS", None)
    assert Image.open(tmp_path / "u.png").size == (60, 40)          # plain Lanczos result


def test_upscale_with_a_huge_intermediate_goes_to_lanczos_instead_of_the_engine(tmp_path, monkeypatch):
    import pixelcut, subprocess
    Image.new("RGB", (5100, 5000), (9, 9, 9)).save(tmp_path / "big.png")        # 25.5 MP x 16 = 408 MP
    called = []
    monkeypatch.setattr(subprocess, "run", lambda *a, **k: called.append(1))
    exe = tmp_path / "engine.exe"
    exe.write_bytes(b"")
    pixelcut.upscale(tmp_path / "big.png", tmp_path / "u.png", scale=2, bin=str(exe))
    assert not called


def test_join_refuses_16_bit_tiff_parts(tmp_path):
    import pixelcut, cv2
    out = tmp_path / "p"
    out.mkdir()
    for k in range(2):
        cv2.imwrite(str(tmp_path / "x.tif"), np.full((8, 8, 3), 30000, np.uint16))
        (out / ("part_%d.png" % k)).write_bytes((tmp_path / "x.tif").read_bytes())      # a TIFF under a part name
    with pytest.raises(pixelcut.PixelcutError, match="8 bit"):
        pixelcut.join(out, tmp_path / "j.png")


def test_upscale_falls_back_when_opencv_itself_fails(tmp_path, monkeypatch):
    import pixelcut, cv2
    Image.new("RGB", (30, 20), (9, 9, 9)).save(tmp_path / "a.png")
    exe = _fake_engine(tmp_path, monkeypatch, {})
    def boom(*a, **k):
        raise cv2.error("out of memory")
    monkeypatch.setattr(cv2, "resize", boom)
    pixelcut.upscale(tmp_path / "a.png", tmp_path / "u.png", scale=2, bin=exe)
    assert Image.open(tmp_path / "u.png").size == (60, 40)


def test_upscale_writes_webp_lossless_and_jpg_without_chroma_subsampling_when_it_resizes(tmp_path, monkeypatch):
    import pixelcut
    from PIL import JpegImagePlugin
    Image.new("RGB", (30, 20), (1, 2, 3)).save(tmp_path / "a.png")
    exe = _fake_engine(tmp_path, monkeypatch, {})
    pixelcut.upscale(tmp_path / "a.png", tmp_path / "u.webp", scale=2, bin=exe)
    assert Image.open(tmp_path / "u.webp").convert("RGB").getpixel((5, 5)) == (1, 2, 3)
    pixelcut.upscale(tmp_path / "a.png", tmp_path / "u.jpg", scale=2, bin=exe)
    assert JpegImagePlugin.get_sampling(Image.open(tmp_path / "u.jpg")) == 0


def test_bleed_colour_fills_transparent_pixels_with_the_neighbouring_colour_and_keeps_alpha(tmp_path):
    import pixelcut
    a = np.zeros((40, 40, 4), np.uint8)
    a[10:30, 10:30] = (255, 255, 255, 255)
    out = np.array(pixelcut.bleed_colour(Image.fromarray(a, "RGBA")))
    assert (out[:, :, 3] == a[:, :, 3]).all()
    assert out[8, 20, :3].min() > 240 and out[20, 20, 0] == 255      # the border pixel is white now, not black


def _find_real_engine():
    import glob
    hits = glob.glob(str(Path.home() / ".cache" / "pixelcut" / "**" / "realesrgan-ncnn-vulkan*"), recursive=True)
    return next((h for h in hits if not h.endswith((".zip", ".txt"))), None)


def test_real_engine_makes_no_dark_ring_around_a_shape_on_transparency(tmp_path):
    import pixelcut
    exe = _find_real_engine()
    if not exe:
        pytest.skip("Real-ESRGAN is not installed here")
    yy, xx = np.mgrid[:48, :48]
    disc = ((yy - 24) ** 2 + (xx - 24) ** 2) < 14 ** 2
    a = np.zeros((48, 48, 4), np.uint8)                              # black under the transparent pixels
    a[disc] = (220, 30, 30, 255)
    Image.fromarray(a, "RGBA").save(tmp_path / "d.png")
    try:
        pixelcut.upscale(tmp_path / "d.png", tmp_path / "u.png", scale=4, bin=exe)
    except Exception as e:                                           # no Vulkan GPU on this machine
        pytest.skip("engine cannot run here: %s" % e)
    out = np.array(Image.open(tmp_path / "u.png").convert("RGBA"))
    assert out.shape[:2] == (192, 192)
    solid = out[:, :, 3] > 200
    assert out[solid][:, 0].min() > 190                              # without the colour fill the edge reaches ~130


def _batch_folder(tmp_path):
    src = tmp_path / "in"
    (src / "sub").mkdir(parents=True)
    for n in ("a.png", "b.jpg", "sub/c.png"):
        Image.fromarray((np.random.RandomState(1).rand(40, 60, 3) * 255).astype("uint8")).save(src / n)
    (src / "bad.png").write_bytes(b"not a picture")
    return src


def test_batch_runs_every_picture_alone_and_reports_the_bad_one(tmp_path):
    import pixelcut
    src = _batch_folder(tmp_path)
    with pytest.raises(pixelcut.PixelcutError, match=r"1 of 3 pictures failed:\n  bad.png"):
        pixelcut.batch("alpha", src, tmp_path / "out")
    assert sorted(f.name for f in (tmp_path / "out").iterdir()) == ["a.png", "b.png"]          # the good ones are done, no sub-folders without --recursive


def test_batch_skips_existing_outputs_unless_overwrite_and_keeps_the_folder_layout(tmp_path):
    import pixelcut
    src = _batch_folder(tmp_path)
    (src / "bad.png").unlink()
    pixelcut.batch("upscale", src, tmp_path / "up", recursive=True, scale=2, no_ai=True)
    assert Image.open(tmp_path / "up" / "sub" / "c.png").size == (120, 80)
    (tmp_path / "up" / "a.png").write_bytes(b"mine")
    out = pixelcut.batch("upscale", src, tmp_path / "up", recursive=True, scale=2, no_ai=True)
    assert "skipped" in out and (tmp_path / "up" / "a.png").read_bytes() == b"mine"             # never replaced without --overwrite
    pixelcut.batch("upscale", src, tmp_path / "up", recursive=True, overwrite=True, scale=2, no_ai=True)
    assert Image.open(tmp_path / "up" / "a.png").size == (120, 80)


def test_batch_split_makes_one_folder_per_picture_and_joins_exactly(tmp_path):
    import pixelcut
    src = _batch_folder(tmp_path)
    (src / "bad.png").unlink()
    pixelcut.batch("split", src, tmp_path / "sp", grid="2x2", opaque=True)
    pixelcut.join(tmp_path / "sp" / "a", tmp_path / "a_back.png")
    assert np.array_equal(np.array(Image.open(src / "a.png").convert("RGB")), np.array(Image.open(tmp_path / "a_back.png").convert("RGB")))


def test_batch_refuses_wrong_commands_same_folder_and_names_clashes(tmp_path):
    import pixelcut
    src = _batch_folder(tmp_path)
    (src / "bad.png").unlink()
    with pytest.raises(pixelcut.PixelcutError, match="batch works with"):
        pixelcut.batch("join", src, tmp_path / "o")
    with pytest.raises(pixelcut.PixelcutError, match="different folder"):
        pixelcut.batch("alpha", src, src)
    Image.new("RGB", (5, 5)).save(src / "a.jpg")                    # a.png and a.jpg would both become a.png
    with pytest.raises(pixelcut.PixelcutError, match="also the output of"):
        pixelcut.batch("alpha", src, tmp_path / "o2")
    with pytest.raises(pixelcut.PixelcutError, match="unrecognized arguments"):
        pixelcut.batch("alpha", src, tmp_path / "o3", bogus=True)               # a wrong option is reported once, not per picture


def test_batch_does_a_half_finished_split_folder_again(tmp_path):
    import pixelcut
    src = _batch_folder(tmp_path)
    (src / "bad.png").unlink()
    (tmp_path / "sp" / "a" / ".pixelcut_new").mkdir(parents=True)            # what Ctrl-C in the middle of a split leaves behind
    out = pixelcut.batch("split", src, tmp_path / "sp", grid="2x2", opaque=True)
    assert "skipped" not in out.splitlines()[0] and (tmp_path / "sp" / "a" / "parts.json").exists()
    assert not (tmp_path / "sp" / "a" / ".pixelcut_new").exists()
    assert "2 skipped" in pixelcut.batch("split", src, tmp_path / "sp", grid="2x2", opaque=True)    # a finished one is left alone


def test_batch_does_not_follow_folder_links_and_skips_hidden_files(tmp_path):
    import pixelcut, subprocess
    src = _batch_folder(tmp_path)
    (src / "bad.png").unlink()
    Image.new("RGB", (5, 5)).save(src / ".hidden.png")
    link = src / "sub" / "loop"
    r = subprocess.run(["cmd", "/c", "mklink", "/J", str(link), str(src)], capture_output=True) if os.name == "nt" else None
    if os.name != "nt":
        os.symlink(src, link, target_is_directory=True)
    elif r.returncode != 0:
        pytest.skip("cannot create a junction here")
    out = pixelcut.batch("alpha", src, tmp_path / "o", recursive=True)
    assert "3 done" in out and "loop" not in out and ".hidden" not in out


def test_batch_keeps_going_when_one_output_cannot_be_written(tmp_path):
    import pixelcut
    src = _batch_folder(tmp_path)
    (src / "bad.png").unlink()
    (tmp_path / "o").mkdir()
    (tmp_path / "o" / "sub").write_bytes(b"i am a file, not a folder")        # sub/c.png cannot get its folder
    with pytest.raises(pixelcut.PixelcutError, match=r"1 of 3 pictures failed:\n  sub/c.png"):
        pixelcut.batch("alpha", src, tmp_path / "o", recursive=True)
    assert (tmp_path / "o" / "a.png").exists() and (tmp_path / "o" / "b.png").exists()


def test_batch_shows_the_notes_of_the_single_runs_and_refuses_render(tmp_path):
    import pixelcut
    src = _batch_folder(tmp_path)
    (src / "bad.png").unlink()
    out = pixelcut.batch("upscale", src, tmp_path / "u", scale=2, bin=str(tmp_path / "nonexistent.exe"))
    assert "plain Lanczos" in out                                          # the fallback is visible, not just "ok"
    with pytest.raises(pixelcut.PixelcutError, match="--render"):
        pixelcut.batch("trace", src, tmp_path / "t", render=str(tmp_path / "r.png"))


def test_batch_names_a_folder_against_file_clash_and_is_in_all(tmp_path):
    import pixelcut
    src = _batch_folder(tmp_path)
    (src / "bad.png").unlink()
    (src / "a").mkdir()
    Image.new("RGB", (8, 8)).save(src / "a" / "b.png")
    with pytest.raises(pixelcut.PixelcutError, match="also the output of a.png"):
        pixelcut.batch("split", src, tmp_path / "sp", recursive=True, grid="2x2", opaque=True)
    assert "batch" in pixelcut.__all__


def test_batch_never_overwrites_an_input_and_refuses_abbreviated_render(tmp_path):
    import pixelcut
    d = tmp_path / "D"
    (d / "x" / "x").mkdir(parents=True)                             # output folder D is an ancestor of the input folder D/x
    Image.new("RGB", (10, 10), "red").save(d / "x" / "a.png")
    Image.new("RGB", (10, 10), "blue").save(d / "x" / "x" / "a.png")
    with pytest.raises(pixelcut.PixelcutError, match="would overwrite one of the input"):
        pixelcut.batch("upscale", d / "x", d, recursive=True, overwrite=True, scale=2, ai=False)
    assert Image.open(d / "x" / "a.png").size == (10, 10)
    src = _batch_folder(tmp_path / "s")
    with pytest.raises(pixelcut.PixelcutError, match="--render"):
        pixelcut.batch("trace", src, tmp_path / "o1", rend=str(tmp_path / "x.png"))
    (tmp_path / "o2" / "a.png").mkdir(parents=True)                 # a folder where the output file should go: not "done"
    (src / "bad.png").unlink()
    with pytest.raises(pixelcut.PixelcutError, match="failed"):
        pixelcut.batch("alpha", src, tmp_path / "o2")


def test_batch_recognises_the_same_folder_under_another_spelling(tmp_path):
    import os
    import pixelcut
    if os.name != "nt":
        pytest.skip("long-path / UNC spellings exist on Windows only")
    src = tmp_path / "in"
    src.mkdir()
    Image.new("RGB", (10, 10), "red").save(src / "a.png")
    for other in ("\\?\\" + str(src), str(src).replace("\\", "/"), "\\?\\" + str(src).replace("/", "\\")):
        with pytest.raises(pixelcut.PixelcutError):
            pixelcut.batch("upscale", src, other, overwrite=True, scale=2, ai=False)
        with pytest.raises(pixelcut.PixelcutError):
            pixelcut.batch("upscale", other, src, overwrite=True, scale=2, ai=False)
    assert Image.open(src / "a.png").size == (10, 10)


def test_batch_notes_every_multiframe_format_after_its_own_line(tmp_path):
    import subprocess
    import sys
    src = tmp_path / "in"
    src.mkdir()
    fr = [Image.new("RGB", (8, 8), c) for c in ("red", "green", "blue")]
    fr[0].save(src / "m.tif", save_all=True, append_images=fr[1:])
    fr[0].save(src / "g.gif", save_all=True, append_images=fr[1:])
    out = subprocess.run([sys.executable, str(Path(__file__).resolve().parent.parent / "pixelcut.py"), "batch", "alpha", str(src), str(tmp_path / "o")],
                         capture_output=True, text=True, check=True).stdout.splitlines()
    for name in ("m.tif", "g.gif"):
        i = next(n for n, ln in enumerate(out) if ln.endswith("%s: ok" % name) or (name in ln and ": ok" in ln))
        assert "3 frames" in out[i + 1]


def _swap_picture(tmp_path):
    """Smooth skin-like gradient with a red square at (40..51, 30..41)."""
    yy, xx = np.mgrid[0:80, 0:100]
    base = np.dstack([235 - xx * .3, 215 - yy * .2, 205 + xx * 0 + yy * 0]).astype(np.uint8)
    base[30:42, 40:52] = (220, 30, 50)
    Image.fromarray(base).save(tmp_path / "s.png")
    return base


def test_swap_removes_an_element_and_leaves_everything_far_away_untouched(tmp_path):
    import pixelcut
    base = _swap_picture(tmp_path)
    pixelcut.swap(tmp_path / "s.png", tmp_path / "o.png", at=(45, 35))
    out = np.array(Image.open(tmp_path / "o.png").convert("RGB")).astype(int)
    assert np.abs(out[28:44, 38:54] - base[28:44, 38:54].astype(int)).max() > 50          # the square changed...
    assert out[30:42, 40:52, 0].min() > 150 and out[30:42, 40:52, 1].min() > 150           # ...and is no longer red
    far = np.ones((80, 100), bool)
    far[20:52, 30:62] = False
    assert (out[far] == base[far].astype(int)).all()                                       # nothing else was touched


def test_swap_sets_a_shape_with_a_shadow_that_only_darkens_the_surface_beside_it(tmp_path):
    import pixelcut
    _swap_picture(tmp_path)
    pixelcut.swap(tmp_path / "s.png", tmp_path / "plain.png", at=(45, 35), shape="diamond", shadow=0, colour="#0000ff")
    pixelcut.swap(tmp_path / "s.png", tmp_path / "shaded.png", at=(45, 35), shape="diamond", shadow=.8, colour="#0000ff")
    p = np.array(Image.open(tmp_path / "plain.png").convert("RGB")).astype(int)
    s = np.array(Image.open(tmp_path / "shaded.png").convert("RGB")).astype(int)
    assert np.abs(p[36, 46] - [0, 0, 255]).max() <= 12 and (p[36, 46] == s[36, 46]).all()   # the shape itself is the same (bevel allowed)
    assert (s <= p).all() and (s < p).any()                                                 # the shadow only darkens
    low_right = s[42:48, 50:56].sum() - p[42:48, 50:56].sum()
    up_left = s[24:30, 36:42].sum() - p[24:30, 36:42].sum()
    assert low_right < up_left <= 0                                                         # light from the top left: more shade below right


def test_swap_cut_keeps_the_exact_pixels_and_errors_are_clear(tmp_path):
    import pixelcut
    base = _swap_picture(tmp_path)
    pixelcut.swap(tmp_path / "s.png", tmp_path / "o.png", at=(45, 35), cut=tmp_path / "e.png", grow=0)
    el = np.array(Image.open(tmp_path / "e.png").convert("RGBA"))
    assert el.shape[:2] == (12, 12) and (el[..., 3] == 255).all() and (el[..., :3] == base[30:42, 40:52]).all()
    with pytest.raises(pixelcut.PixelcutError, match="outside the picture"):
        pixelcut.swap(tmp_path / "s.png", tmp_path / "x.png", at=(500, 5))
    with pytest.raises(pixelcut.PixelcutError, match="quarter of the picture"):
        pixelcut.swap(tmp_path / "s.png", tmp_path / "x.png", at=(5, 5), tolerance=255)
    with pytest.raises(pixelcut.PixelcutError, match="--shape"):
        pixelcut.swap(tmp_path / "s.png", tmp_path / "x.png", at=(45, 35), shape="blob")
    with pytest.raises(pixelcut.PixelcutError, match="also an input"):
        pixelcut.swap(tmp_path / "s.png", tmp_path / "s.png", at=(45, 35))
    assert "swap" in pixelcut.__all__


def test_regions_numbers_the_distinct_elements_and_swap_can_use_the_point(tmp_path):
    import json
    import pixelcut
    base = _swap_picture(tmp_path)
    regs = pixelcut.regions(tmp_path / "s.png", tmp_path / "r", min_area=20)
    hit = [r for r in regs if 40 <= int(r["at"].split(",")[0]) <= 51 and 30 <= int(r["at"].split(",")[1]) <= 41]
    assert hit and hit[0]["colour"].startswith("#d") and hit[0]["area"] >= 100                       # the red square is one numbered element
    assert Image.open(tmp_path / "r" / "regions.png").size[0] >= 100
    assert json.loads((tmp_path / "r" / "regions.json").read_text())["size"] == [100, 80]
    pixelcut.swap(tmp_path / "s.png", tmp_path / "o.png", at=hit[0]["at"])                          # the id's point feeds swap directly
    out = np.array(Image.open(tmp_path / "o.png").convert("RGB")).astype(int)
    assert out[30:42, 40:52, 1].min() > 150


def test_tools_prints_every_command_as_a_tool_definition(tmp_path):
    import json
    out = subprocess.run([sys.executable, str(Path(__file__).resolve().parent.parent / "pixelcut.py"), "tools"], capture_output=True, text=True, check=True).stdout
    names = {t["name"] for t in json.loads(out)["tools"]}
    assert {"pixelcut_swap", "pixelcut_regions", "pixelcut_split", "pixelcut_join", "pixelcut_batch", "pixelcut_alpha"} <= names
    swap = next(t for t in json.loads(out)["tools"] if t["name"] == "pixelcut_swap")
    assert "at" in swap["input_schema"]["properties"] and "region" in swap["input_schema"]["properties"] and swap["input_schema"]["properties"]["shadow"]["type"] == "number"


def test_swap_reports_how_much_of_the_picture_stayed_identical(tmp_path):
    out = subprocess.run([sys.executable, str(Path(__file__).resolve().parent.parent / "pixelcut.py"), "swap", str(_swap_pic_path(tmp_path)), str(tmp_path / "o.png"), "--at", "45,35", "--shape", "diamond"],
                         capture_output=True, text=True, check=True).stdout
    assert "check:" in out and "identical to the original" in out and "shading kept" in out


def _swap_pic_path(tmp_path):
    _swap_picture(tmp_path)
    return tmp_path / "s.png"


def _dome_picture(tmp_path):
    """A surface that turns away to the right (brightness falls off strongly) with a red square on it."""
    yy, xx = np.mgrid[0:80, 0:100]
    lum = 1.0 - ((xx - 20) / 90.0) ** 2 * .9
    base = np.dstack([235 * lum, 215 * lum, 205 * lum]).astype(np.uint8)
    base[30:42, 40:52] = (220, 30, 50)
    Image.fromarray(base).save(tmp_path / "d.png")
    return base


def test_swap_detects_a_curved_surface_by_itself_and_bends_the_shape(tmp_path):
    import pixelcut
    _dome_picture(tmp_path)
    said = subprocess.run([sys.executable, str(ROOT / "pixelcut.py"), "swap", str(tmp_path / "d.png"), str(tmp_path / "bent.png"), "--at", "45,35", "--shape", "diamond"], capture_output=True, text=True).stdout
    assert "surface: curved" in said
    pixelcut.swap(tmp_path / "d.png", tmp_path / "flat.png", at=(45, 35), shape="diamond", flat_surface=True)
    bent = np.array(Image.open(tmp_path / "bent.png").convert("RGB")).astype(int)
    flat = np.array(Image.open(tmp_path / "flat.png").convert("RGB")).astype(int)
    red = lambda im: ((im[..., 0] - im[..., 1]) > 60).sum()
    assert red(bent) < red(flat)                                  # foreshortened: less area than the flat version


def test_swap_leaves_a_flat_picture_flat_without_being_told(tmp_path):
    import pixelcut
    _swap_picture(tmp_path)
    said = subprocess.run([sys.executable, str(ROOT / "pixelcut.py"), "swap", str(tmp_path / "s.png"), str(tmp_path / "o.png"), "--at", "45,35", "--shape", "diamond"], capture_output=True, text=True).stdout
    assert "surface: flat" in said


def test_swap_keeps_what_lies_in_front_of_the_element_in_front(tmp_path):
    import pixelcut
    base = _swap_picture(tmp_path)
    base[24:48, 45:47] = (40, 40, 40)                             # a dark strand lying across the red square
    Image.fromarray(base).save(tmp_path / "h.png")
    for shape in ("none", "diamond"):
        r = cli("swap", tmp_path / "h.png", tmp_path / ("o_%s.png" % shape), "--at", "42,35", "--shape", shape)
        assert "depth:" in r.stdout and "stay in front" in r.stdout
        out = np.array(Image.open(tmp_path / ("o_%s.png" % shape)).convert("RGB")).astype(int)
        assert np.abs(out[31:41, 45:47] - base[31:41, 45:47].astype(int)).max() <= 8   # the strand stays (a faint cast shadow on the new shape may darken it slightly)


def test_swap_reports_no_depth_layer_when_nothing_is_in_front(tmp_path):
    _swap_picture(tmp_path)
    r = cli("swap", tmp_path / "s.png", tmp_path / "o.png", "--at", "45,35")
    assert "analysis:" in r.stdout and "nothing lies in front" in r.stdout


def test_swap_tells_a_cover_from_a_shadow_by_itself_on_a_picture_it_has_never_seen(tmp_path):
    """Opaque cover (dull colour of its own) stays as it was; the element's own shadow (same saturation, only darker) is not kept as a line."""
    import pixelcut
    img = np.full((90, 110, 3), (246, 226, 224), np.uint8)
    img[30:62, 30:62] = (30, 160, 70)                            # a green square, not a heart: nothing here is tuned to one picture
    for i in range(32):                                          # its own shadow: a darker green diagonal band (same saturation)
        img[30 + i, max(30, 62 - i - 3):62 - i] = (10, 95, 40)
    cover = np.zeros((90, 110), bool)
    for i in range(40):                                          # opaque dull violet-grey strand across it and out of it
        cover[26 + i, 70 - i] = True
    img[cover] = (88, 80, 96)
    Image.fromarray(img).save(tmp_path / "g.png")
    pixelcut.swap(tmp_path / "g.png", tmp_path / "o.png", at=(37, 37))
    out = np.array(Image.open(tmp_path / "o.png").convert("RGB")).astype(int)
    shadow_px = np.zeros((90, 110), bool)
    for i in range(32):
        shadow_px[30 + i, max(30, 62 - i - 3):62 - i] = True
    shadow_px &= ~cover
    sat = (out.max(2) - out.min(2)) / np.maximum(out.max(2), 1)
    assert (sat[shadow_px] < .35).all()                          # no green shadow line is left behind
    inside = cover & (np.arange(90)[:, None] >= 30) & (np.arange(90)[:, None] < 62) & (np.arange(110)[None, :] >= 30) & (np.arange(110)[None, :] < 62)
    assert (out[inside] == img[inside]).mean() > .9              # the strand over the element is still the original


def test_recovery_repeated_after_a_kill_keeps_restored_originals(tmp_path):
    import pixelcut
    d = tmp_path
    aside = _crashed_aside(d, ["a.png", "b.png"])
    real = pixelcut.os.replace
    calls = []

    def killing(src, dst, *a, **k):
        r = real(src, dst, *a, **k)
        if Path(src).parent == aside:
            calls.append(src)
            if len(calls) == 1:
                raise KeyboardInterrupt                      # hard stop right after the first original was put back
        return r
    pixelcut.os.replace = killing
    try:
        try:
            pixelcut.recover_publish(d)
        except KeyboardInterrupt:
            pass
    finally:
        pixelcut.os.replace = real
    pixelcut.recover_publish(d)                              # the repeat must not delete what the first pass restored
    assert (d / "a.png").read_bytes() == b"OLD-a.png" and (d / "b.png").read_bytes() == b"OLD-b.png"
    assert not aside.exists()


def test_recovery_never_deletes_foreign_folders_or_unrelated_files(tmp_path):
    import json as _json
    import pixelcut
    foreign = tmp_path / ".pixelcut_foreign"
    foreign.mkdir()
    (foreign / "publish.json").write_text("{broken")
    (foreign / "family.txt").write_text("mine")
    only_tmp = tmp_path / ".pixelcut_tmp"
    only_tmp.mkdir()
    (only_tmp / "publish.json.tmp").write_text("x")
    note = tmp_path / ".pixelcut_note"
    note.mkdir()
    (note / "publish.json").write_text("{broken")           # our own half-written note and nothing else: may go
    pixelcut.recover_publish(tmp_path)
    assert (foreign / "family.txt").read_text() == "mine" and (foreign / "publish.json").exists()
    assert not only_tmp.exists() and not note.exists()
    victim = tmp_path / "family.txt"
    victim.write_text("keep")
    forged = tmp_path / ".pixelcut_forged"
    forged.mkdir()
    (forged / "publish.json").write_text(_json.dumps({"dests": [str(victim.resolve())]}))
    (forged / "installing").write_text("1")
    pixelcut.recover_publish(tmp_path)
    assert victim.read_text() == "keep"                     # a note without matching hashes never deletes
    forged.mkdir(exist_ok=True)
    (forged / "publish.json").write_text(_json.dumps({"dests": [str(victim.resolve())], "hashes": ["0" * 64]}))
    (forged / "installing").write_text("1")
    pixelcut.recover_publish(tmp_path)
    assert victim.read_text() == "keep"                     # content differs: not the file that was installed


def test_a_kill_while_the_finished_backup_is_cleaned_up_keeps_the_new_files(tmp_path):
    import pixelcut
    (tmp_path / "a.png").write_bytes(b"OLD-A")
    (tmp_path / "a.new").write_bytes(b"NEW-A")
    real = pixelcut.shutil.rmtree

    def dying(path, *a, **k):
        for f in sorted(Path(path).iterdir())[:1]:          # cleanup dies after removing the first entry only
            f.unlink()
        raise KeyboardInterrupt
    pixelcut.shutil.rmtree = dying
    try:
        try:
            pixelcut.publish([(tmp_path / "a.new", tmp_path / "a.png")])
        except KeyboardInterrupt:
            pass
    finally:
        pixelcut.shutil.rmtree = real
    pixelcut.recover_publish(tmp_path)
    assert (tmp_path / "a.png").read_bytes() == b"NEW-A"
    assert not [x for x in tmp_path.glob(".pixelcut_*") if x.name != ".pixelcut_lock"]


def test_recovery_does_not_overwrite_what_is_there_and_ignores_odd_slot_names(tmp_path):
    import json as _json
    import pixelcut
    precious = tmp_path / "important.txt"
    precious.write_text("PRECIOUS")
    evil = tmp_path / ".pixelcut_evil"
    evil.mkdir()
    (evil / "publish.json").write_text(_json.dumps({"dests": [str(precious.resolve())]}))
    (evil / "0").write_text("junk")
    (evil / "\u00b2").write_text("odd")                     # superscript two: isdigit() but no slot
    pixelcut.recover_publish(tmp_path)
    assert precious.read_text() == "PRECIOUS" and (evil / "0").exists()
    d = tmp_path / "w"
    d.mkdir()
    aside = _crashed_aside(d, ["a.png"], installing=False, committed=False)
    (aside / "committed").write_text("")                    # empty marker from a failed write: not committed
    (d / "a.png").unlink()                                  # the old file was moved aside, nothing is there now
    pixelcut.recover_publish(d)
    assert (d / "a.png").read_bytes() == b"OLD-a.png"


def _publish_with_kill(tmp_path, kill_at):
    """publish two files; the Nth os.replace/unlink/rmtree call raises KeyboardInterrupt (a hard stop). Returns the call count."""
    import pixelcut
    (tmp_path / "a.png").write_bytes(b"OLD-A")
    (tmp_path / "b.png").write_bytes(b"OLD-B")
    (tmp_path / "a.new").write_bytes(b"NEW-A")
    (tmp_path / "b.new").write_bytes(b"NEW-B")
    names = ("replace", "unlink", "rmdir")
    real = {n: getattr(pixelcut.os, n) for n in ("replace", "unlink", "rmdir")}
    real_rmtree = pixelcut.shutil.rmtree
    count = [0]

    def wrap(fn):
        def inner(*a, **k):
            count[0] += 1
            if count[0] == kill_at:
                raise KeyboardInterrupt
            return fn(*a, **k)
        return inner

    def tree(path, *a, **k):
        count[0] += 1
        if count[0] == kill_at:                              # dies after removing the first entry only
            for f in sorted(Path(path).iterdir())[:1]:
                f.unlink()
            raise KeyboardInterrupt
        return real_rmtree(path, *a, **k)
    for n in names:
        setattr(pixelcut.os, n, wrap(real[n]))
    pixelcut.shutil.rmtree = tree
    try:
        try:
            pixelcut.publish([(tmp_path / "a.new", tmp_path / "a.png"), (tmp_path / "b.new", tmp_path / "b.png")])
        except KeyboardInterrupt:
            pass
    finally:
        for n in names:
            setattr(pixelcut.os, n, real[n])
        pixelcut.shutil.rmtree = real_rmtree
    return count[0]


def test_two_hard_stops_in_a_row_never_lose_both_sets(tmp_path):
    import pixelcut
    (tmp_path / "probe").mkdir()
    total = _publish_with_kill(tmp_path / "probe", 10 ** 6)
    assert total > 5
    for first in range(1, total + 1):
        for second in (1, 2, 3, 4, 5, 6):
            d = tmp_path / ("r%d_%d" % (first, second))
            d.mkdir()
            _publish_with_kill(d, first)
            import pixelcut as pc
            real = {n: getattr(pc.os, n) for n in ("replace", "unlink", "rmdir")}
            real_rmtree = pc.shutil.rmtree
            n = [0]

            def wrap(fn):
                def inner(*a, **k):
                    n[0] += 1
                    if n[0] == second:
                        raise KeyboardInterrupt
                    return fn(*a, **k)
                return inner

            def tree(path, *a, **k):
                n[0] += 1
                if n[0] == second:
                    for f in sorted(Path(path).iterdir())[:1]:
                        f.unlink()
                    raise KeyboardInterrupt
                return real_rmtree(path, *a, **k)
            for name in real:
                setattr(pc.os, name, wrap(real[name]))
            pc.shutil.rmtree = tree
            try:
                try:
                    pc.recover_publish(d)
                except KeyboardInterrupt:
                    pass
            finally:
                for name in real:
                    setattr(pc.os, name, real[name])
                pc.shutil.rmtree = real_rmtree
            pc.recover_publish(d)
            got = ((d / "a.png").read_bytes() if (d / "a.png").exists() else None, (d / "b.png").read_bytes() if (d / "b.png").exists() else None)
            assert got in ((b"OLD-A", b"OLD-B"), (b"NEW-A", b"NEW-B")), (first, second, got)


def test_a_failed_commit_rename_goes_back_to_the_old_set(tmp_path):
    import pixelcut
    (tmp_path / "a.png").write_bytes(b"OLD-A")
    (tmp_path / "a.new").write_bytes(b"NEW-A")
    real = pixelcut.os.replace

    def failing(src, dst, *a, **k):
        if Path(dst).name.startswith(".pixelcut_gone_"):
            raise OSError("no rename today")
        return real(src, dst, *a, **k)
    pixelcut.os.replace = failing
    try:
        try:
            pixelcut.publish([(tmp_path / "a.new", tmp_path / "a.png")])
        except OSError:
            pass
    finally:
        pixelcut.os.replace = real
    assert (tmp_path / "a.png").read_bytes() == b"OLD-A"


def test_swap_reports_a_photon_check_for_the_shadow_it_found(tmp_path):
    """The light direction follows from the shadow's direction; the swap says which side the light comes from."""
    img = np.full((90, 110, 3), (246, 226, 224), np.uint8)
    img[30:62, 30:62] = (30, 160, 70)
    for i in range(32):
        img[30 + i, max(30, 62 - i - 3):62 - i] = (10, 95, 40)
    for i in range(40):
        img[26 + i, 70 - i] = (88, 80, 96)
    Image.fromarray(img).save(tmp_path / "g.png")
    out = cli("swap", str(tmp_path / "g.png"), str(tmp_path / "o.png"), "--at", "37,37")
    assert "photon check: light from the" in out.stdout


def test_a_briefly_blocked_commit_rename_is_retried(tmp_path):
    import pixelcut
    (tmp_path / "a.png").write_bytes(b"OLD-A")
    (tmp_path / "a.new").write_bytes(b"NEW-A")
    real = pixelcut.os.replace
    fails = [2]

    def flaky(src, dst, *a, **k):
        if Path(dst).name.startswith(".pixelcut_gone_") and fails[0]:
            fails[0] -= 1
            raise PermissionError("a scanner holds a file")
        return real(src, dst, *a, **k)
    pixelcut.os.replace = flaky
    try:
        pixelcut.publish([(tmp_path / "a.new", tmp_path / "a.png")])
    finally:
        pixelcut.os.replace = real
    assert (tmp_path / "a.png").read_bytes() == b"NEW-A" and fails[0] == 0


def test_recovery_leaves_an_empty_pixelcut_folder_of_a_running_command_alone(tmp_path):
    import pixelcut
    scratch = tmp_path / ".pixelcut_running"
    scratch.mkdir()                                          # e.g. another command's scratch folder, still empty
    pixelcut.recover_publish(tmp_path)
    assert scratch.is_dir()


def test_swap_keeps_a_light_strand_over_a_dark_ground_and_removes_only_the_element(tmp_path):
    import pixelcut
    base = np.full((80, 100, 3), (90, 90, 93), np.uint8)
    base[28:44, 38:54] = (60, 110, 230)                                                       # blue square on a dark grey ground
    for y in range(10, 70):                                                                    # a light 2 px strand crosses it
        x = 30 + (y - 10) // 2
        base[y, x:x + 2] = (230, 220, 214)
    Image.fromarray(base).save(tmp_path / "l.png")
    pixelcut.swap(tmp_path / "l.png", tmp_path / "o.png", at=(51, 41))
    out = np.array(Image.open(tmp_path / "o.png").convert("RGB")).astype(int)
    assert (out[30:42, 40:52, 2] - out[30:42, 40:52, 0]).max() < 40                              # the blue is gone (no pixel is bluer than red)
    inside = [y for y in range(30, 42) if out[y, 30 + (y - 10) // 2: 32 + (y - 10) // 2].min() > 190]
    assert len(inside) >= 10                                                                   # the light strand is still there over the old element


def test_swap_says_in_one_line_whether_it_is_sure(tmp_path):
    _swap_picture(tmp_path)
    said = subprocess.run([sys.executable, str(Path(__file__).resolve().parent.parent / "pixelcut.py"), "swap", str(tmp_path / "s.png"), str(tmp_path / "o.png"), "--at", "45,35"],
                          capture_output=True, text=True, check=True).stdout.strip().splitlines()
    assert said[-1].startswith("verdict: ok")                                                 # a plain red square on skin is a clean case, and the verdict is the last line, where a person looks


def test_swap_takes_an_element_by_its_region_number_and_strict_gives_an_exit_code(tmp_path):
    _swap_picture(tmp_path)
    exe = str(Path(__file__).resolve().parent.parent / "pixelcut.py")
    run = lambda *args: subprocess.run([sys.executable, exe, *args], capture_output=True, text=True)
    r = run("regions", str(tmp_path / "s.png"), str(tmp_path / "reg"))
    assert r.returncode == 0
    regs = json.loads((tmp_path / "reg" / "regions.json").read_text(encoding="utf-8"))["regions"]
    red = [g for g in regs if g["box"][0] <= 45 <= g["box"][2] and g["box"][1] <= 35 <= g["box"][3] and g["area"] < 2000][0]       # the small element that holds the point 45,35
    ok = run("swap", str(tmp_path / "s.png"), str(tmp_path / "o1.png"), "--region", str(red["id"]), "--regions-dir", str(tmp_path / "reg"), "--strict")
    assert ok.returncode == 0 and ok.stdout.strip().splitlines()[-1].startswith("verdict: ok")        # by number, no coordinates, and a sure verdict exits 0
    bad = run("swap", str(tmp_path / "s.png"), str(tmp_path / "o2.png"), "--region", "999", "--regions-dir", str(tmp_path / "reg"))
    assert bad.returncode != 0 and "no element 999" in bad.stderr
    none = run("swap", str(tmp_path / "s.png"), str(tmp_path / "o3.png"))
    assert none.returncode != 0 and "--region" in none.stderr                                       # the error names both ways, it does not tell the person to tune a number


def _joint_under_element():
    """Grey wall with a light joint (3 px wide, vertical) that runs under a purple square: the real-photo bench case 'brick'."""
    rng = np.random.default_rng(3)
    rgb = (np.full((70, 70, 3), 110.0) + rng.normal(0, 2, (70, 70, 1))).clip(0, 255)
    rgb[:, 33:36] = 190                                                                         # the joint, top to bottom
    picked = np.zeros((70, 70), bool); picked[22:46, 22:46] = True
    filled = rgb.copy()                                                                         # what a good fill does: the joint goes on through
    cut = rgb.copy(); cut[22:46, 22:46] = 110                                                   # what the silent failure did: plain wall, the joint stops at the border
    rgb[picked] = (150, 80, 200)
    return rgb.astype(np.uint8), filled.astype(np.uint8), cut.astype(np.uint8), picked


def test_swap_verdict_says_when_a_line_under_the_element_is_cut_off():
    import pixelcut
    rgb, filled, cut, picked = _joint_under_element()
    word, why = pixelcut.swap_verdict(rgb, cut, picked, np.array([150, 80, 200], np.float32))
    assert word == "uncertain" and any("stop at its border" in w for w in why)                 # 1.9.15 said "ok" here: the joint ends at the hole
    assert "2 lines or edges" in " ".join(why)                                                  # one stub above, one below the element
    word, why = pixelcut.swap_verdict(rgb, filled, picked, np.array([150, 80, 200], np.float32))
    assert not any("border" in w for w in why)                                                  # the joint continued: no complaint about it


def test_swap_verdict_sees_cut_joints_in_a_wall_full_of_joints():
    """Regression for the first blind set (03.12.2026): in a brick wall the joints ARE the usual texture, a threshold at the 90th
    percentile of the surroundings sat above the joints themselves and nothing was reported (found by Spock as surviving mutant)."""
    import pixelcut
    rng = np.random.default_rng(3)
    wall = (np.full((70, 70, 3), 110.0) + rng.normal(0, 2, (70, 70, 1))).clip(0, 255)
    for y in range(4, 70, 12):
        wall[y:y + 2, :] = 190                                                                  # bed joints every 12 px
    for j, y in enumerate(range(4, 70, 12)):
        for x in range(6 if j % 2 else 0, 70, 12):
            wall[y:y + 12, x:x + 2] = 190                                                       # head joints, offset row by row
    picked = np.zeros((70, 70), bool); picked[22:46, 22:46] = True
    rgb = wall.copy(); rgb[picked] = (150, 80, 200)
    cut = wall.copy(); cut[picked] = 110
    f = rgb.astype(np.float32)
    assert pixelcut.swap_lines_cut(f, cut.astype(np.float32), picked) >= 1                      # the joints stop at the hole
    assert pixelcut.swap_lines_cut(f, wall.astype(np.float32), picked) == 0                     # the joints go on: nothing to report


def test_swap_verdict_ignores_a_line_running_along_the_border():
    import pixelcut
    rng = np.random.default_rng(4)
    rgb = (np.full((70, 70, 3), 110.0) + rng.normal(0, 2, (70, 70, 1))).clip(0, 255)
    rgb[16:19, 10:60] = 190                                                                     # a joint parallel to the element's top edge, 4-6 px away
    picked = np.zeros((70, 70), bool); picked[22:46, 22:46] = True
    out = rgb.copy(); out[22:46, 22:46] = 110
    rgb[picked] = (150, 80, 200)
    assert pixelcut.swap_lines_cut(rgb.astype(np.float32), out.astype(np.float32), picked) == 0     # it never ran into the element, nothing was cut off


def test_swap_heal_stays_fast_on_a_huge_hole(monkeypatch):
    import pixelcut
    seen = []
    real = pixelcut.cv2.inpaint
    monkeypatch.setattr(pixelcut.cv2, "inpaint", lambda im, m, r, f: seen.append((int(m.sum()), r)) or real(im, m, 2, f))
    rgb = np.zeros((480, 600, 3), np.uint8)
    for side in (100, 150, 350):
        hole = np.zeros((480, 600), bool)
        hole[10:10 + side, 10:10 + side] = True
        pixelcut.swap_heal(rgb, hole)
    assert [r for _, r in seen[:2]] == [18, 27]                  # small holes keep their radius
    assert seen[2][0] * seen[2][1] ** 2 <= pixelcut.HEAL_WORK


def test_swap_flat_fill_continues_two_flat_colours_with_a_sharp_edge():
    import pixelcut
    rgb = np.full((60, 60, 3), (250, 245, 240), np.uint8)
    yy, xx = np.mgrid[0:60, 0:60]
    rgb[xx > yy] = (225, 160, 160)                                 # two flat areas, one diagonal border
    truth = rgb.copy()
    hole = (xx - 30) ** 2 + (yy - 30) ** 2 <= 100
    rgb[hole] = (220, 30, 50)
    out = pixelcut.swap_flat_fill(rgb, hole)
    diff = np.abs(out - truth.astype(float)).max(2)
    assert diff[hole & (np.abs(xx - yy) > 2)].max() < 8            # clean on both sides, right up to the border
    assert np.array_equal(out[~hole], rgb[~hole].astype(np.float32))


def _strand_over_disc(shadow_on_surface):
    """A photo-like surface (gradient + fine noise), a yellow disc, a dark strand across it that throws its shadow on the disc - and,
    if asked, on the surface around it too. Returns (picture, picture without the disc, disc mask, a point on the disc)."""
    rng = np.random.default_rng(7)
    h, w, r, cx, cy = 108, 120, 24, 58.0, 52.0
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    bg = np.array([205, 170, 150], np.float32) - np.stack([xx / w * 30, yy / h * 36, xx / w * 24], -1)
    bg = bg + cv2.GaussianBlur(rng.normal(0, 7, (h, w, 3)).astype(np.float32), (0, 0), 1.1)
    ss = 4
    def soft(draw):
        m = np.zeros((h * ss, w * ss), np.uint8)
        draw(m)
        return cv2.resize(m, (w, h), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
    disc = soft(lambda m: cv2.circle(m, (int(cx * ss), int(cy * ss)), r * ss, 255, -1, cv2.LINE_AA))
    p0, p1 = (int((cx - 50) * ss), int((cy + 44) * ss)), (int((cx + 50) * ss), int((cy - 44) * ss))
    strand = soft(lambda m: cv2.line(m, p0, p1, 255, int(2.4 * ss), cv2.LINE_AA))
    cast = cv2.warpAffine(strand, np.float32([[1, 0, 5], [0, 1, 3]]), (w, h)) * (1 - strand)
    col, hair, k = np.float32([230, 190, 40]), np.float32([70, 50, 56]), .4
    surf = bg * (1 - (k * cast)[..., None]) if shadow_on_surface else bg
    img = surf * (1 - disc[..., None]) + col * disc[..., None] * (1 - (k * cast * disc)[..., None])
    img = img * (1 - strand[..., None]) + hair * strand[..., None]
    truth = surf * (1 - strand[..., None]) + hair * strand[..., None]
    q = lambda a: np.clip(a, 0, 255).round().astype(np.uint8)
    return q(img), q(truth), disc, (int(cx) - 14, int(cy) - 6)


def _swap_none_in_process(tmp_path, img, at, monkeypatch, style=None):
    import pixelcut
    if style is not None:
        monkeypatch.setattr(pixelcut, "swap_style", lambda *a, **k: style)
    Image.fromarray(img).save(tmp_path / "s.png")
    monkeypatch.setattr(sys, "argv", ["pixelcut", "swap", str(tmp_path / "s.png"), str(tmp_path / "o.png"), "--at", "%d,%d" % at, "--shape", "none"])
    pixelcut.main()
    return np.array(Image.open(tmp_path / "o.png").convert("RGB")).astype(np.float32)


def test_swap_none_in_a_photo_invents_no_strand_shadow_on_the_surface(tmp_path, monkeypatch):
    """The strand's shadow lay on the disc only (the surface beside the strand outside the disc is unshaded): after the removal the surface
    where the disc was must not get a dark smudge beside the strand. Until 1.9.16 the photo path drew it anyway (it was hidden because almost
    every photo was taken for a drawing)."""
    img, truth, disc, at = _strand_over_disc(False)
    out = _swap_none_in_process(tmp_path, img, at, monkeypatch, style="photo")
    lum = lambda a: a @ np.float32([.299, .587, .114])
    inner = (disc > .99)
    darker = lum(truth.astype(np.float32)) - lum(out)
    assert float(np.percentile(darker[inner], 95)) < 12              # with the invented shadow: 20+ in a band beside the strand


def test_swap_surface_cast_reads_the_shadow_only_where_the_picture_shows_it():
    import pixelcut
    got = []
    for on_surface in (False, True):
        img, truth, disc, at = _strand_over_disc(on_surface)
        picked, t = pixelcut.swap_pick_region(img, [at], None)
        picked = pixelcut.swap_add_tinted(img, pixelcut.swap_join_split(img, picked, t))
        region = cv2.dilate(picked.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))) > 0
        occ = pixelcut.swap_remove(img, picked, region, img[picked].astype(np.float32).mean(0))[2]
        got.append(pixelcut.swap_surface_cast(img, picked, occ, pixelcut.swap_cast_fit(img, picked, occ)))
    assert got[0] == 0.0 and got[1] > .15, got                       # no shadow beside the strand outside: none; a 40 % shadow there: read


def test_swap_style_tells_a_grey_or_small_photo_from_a_drawing():
    """Style by flat areas (Athitsos 1997, Chen 2006), not by counting colours: a grey photo (gravel, brick) and a small photo crop have few
    colour steps but no exactly flat areas - they are photos. Until 1.9.16 both were taken for drawings and got the hard drawing fill."""
    import pixelcut
    rng = np.random.default_rng(3)
    grey = np.clip(128 + cv2.GaussianBlur(rng.normal(0, 18, (90, 100)).astype(np.float32), (0, 0), 1.2), 0, 255).astype(np.uint8)
    grey = np.stack([grey] * 3, -1)
    small = np.clip(np.array([190, 150, 120], np.float32) + rng.normal(0, 5, (40, 44, 3)), 0, 255).astype(np.uint8)
    drawing = np.full((90, 100, 3), (252, 238, 232), np.uint8)
    cv2.circle(drawing, (40, 45), 22, (236, 60, 90), -1, cv2.LINE_AA)
    cv2.line(drawing, (0, 80), (99, 10), (70, 50, 56), 2, cv2.LINE_AA)
    el = np.zeros((90, 100), bool)
    el[30:50, 60:80] = True
    for pic in (grey, small):
        pic = pic.copy()
        pic[30:50, 30:44] = (230, 190, 40)                          # the element itself is one flat colour in any picture: it is left out
        ex = np.zeros(pic.shape[:2], bool)
        ex[30:50, 30:44] = True
        assert pixelcut.swap_style(pic, ex) == "photo"
    assert pixelcut.swap_style(drawing) == "drawing"


def _glow_heart():
    """A soft sticker heart (08.12.2026, Calyie's manga cheek): red heart with a white glow around it on pink-white skin, the whole picture
    soft as after enlarging. The colour pick stops where the red fades, so the fade and the glow lie outside it."""
    h, w, s = 120, 130, 8
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    skin = np.stack([248 - xx * .05, 228 - yy * .12 - xx * .05, 226 - yy * .1 - xx * .05], -1)
    m = np.zeros((h * s, w * s), np.uint8)
    t = np.linspace(0, 2 * math.pi, 240)
    hx, hy = 16 * np.sin(t) ** 3, 13 * np.cos(t) - 5 * np.cos(2 * t) - 2 * np.cos(3 * t) - np.cos(4 * t)
    cv2.fillPoly(m, [np.array(list(zip((62 + hx / 17 * 30) * s, (60 - hy / 17 * 30) * s)), np.int32)], 255, cv2.LINE_AA)
    heart = cv2.resize(m, (w, h), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
    glow = np.clip(cv2.GaussianBlur(cv2.dilate(heart, np.ones((9, 9), np.uint8)), (0, 0), 2.5) * 1.2, 0, 1) * .85
    img = skin * (1 - glow[..., None]) + np.float32([255, 255, 255]) * glow[..., None]
    img = img * (1 - heart[..., None]) + np.float32([230, 60, 85]) * heart[..., None]
    soft = lambda a: np.clip(cv2.GaussianBlur(a, (0, 0), 1.6), 0, 255).round().astype(np.uint8)
    return soft(img), soft(skin), heart


def test_swap_takes_the_soft_rim_and_glow_of_the_element_along(tmp_path):
    """1.9.17 healed only the picked colour: the fade and the glow stayed as a pink-white outline of the old heart, and the fill was taken
    from them (a pink ghost). Measured against the skin without the heart: 1.9.17 ring 9.2 / inside 16.4 dE, 1.9.18 1.2 / 2.0."""
    import pixelcut
    img, truth, heart = _glow_heart()
    Image.fromarray(img).save(tmp_path / "g.png")
    pixelcut.swap(tmp_path / "g.png", tmp_path / "o.png", at=(62, 62))
    out = np.array(Image.open(tmp_path / "o.png").convert("RGB"))
    lab = lambda a: cv2.cvtColor(a, cv2.COLOR_RGB2LAB).astype(np.float32)
    de = np.linalg.norm(lab(out) - lab(truth), axis=2)
    d = cv2.distanceTransform((heart < .5).astype(np.uint8), cv2.DIST_L2, 5)
    ring = (heart < .5) & (d >= 1) & (d <= 12)
    assert de[ring].mean() < 3 and np.percentile(de[ring], 95) < 6                                 # no outline of the old heart around the place
    assert de[heart > .5].mean() < 4                                                                # and no pink ghost inside it
    far = d > 25
    assert (out[far] == img[far]).all()                                                             # the rest of the picture is untouched


def test_swap_verdict_for_a_new_shape_is_never_better_than_the_heal_it_leaves_free(tmp_path):
    """1.9.17 judged a replacement only on the new shape: with --shape diamond it said 'ok' while the healed rest of the old element
    beside the diamond was visibly wrong (the same picture with --shape none: 'uncertain'). A light joint runs under a wide purple
    element; the small diamond covers only its middle, the joint is cut at the element's border."""
    rng = np.random.default_rng(3)
    rgb = (np.full((80, 110, 3), 110.0) + rng.normal(0, 2, (80, 110, 1))).clip(0, 255)
    rgb[:, 24:27] = 190                                                                         # the joint, top to bottom, under the left end of the element
    rgb[28:52, 18:92] = (150, 80, 200)
    Image.fromarray(rgb.astype(np.uint8)).save(tmp_path / "j.png")
    said_none = cli("swap", tmp_path / "j.png", tmp_path / "n.png", "--at", "55,40").stdout
    said = cli("swap", tmp_path / "j.png", tmp_path / "d.png", "--at", "55,40", "--shape", "diamond", "--size", ".4").stdout
    verdict = lambda text: text.strip().splitlines()[-1]
    assert verdict(said_none).startswith("verdict: uncertain")
    assert verdict(said).startswith("verdict: uncertain") and "outside the new shape" in verdict(said)
