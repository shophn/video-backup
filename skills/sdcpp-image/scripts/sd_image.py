#!/usr/bin/env python3
"""Generate one image offline on CPU with stable-diffusion.cpp + FLUX.2 [klein] 4B (Apache-2.0). No API, no account.

Drop-in for Lemo-Opuscar's core/image/gen_image.py (same arguments, output and exit codes), so a style marked ✦
can use it as "another image tool" (core/README.md, "Image generation"): call this script where the style says
gen_image.py.

  sd_image.py --check
      Are sd-cli and the three model files in place? Exit 0 if so, 4 if not.
  sd_image.py "<prompt>" [--aspect 16:9] [--ref <image> ...] [--edit] [--out <dir>] [--name <base>]
              [--seed N] [--steps 4] [--size WxH] [--threads N] [--retries 1] [--timeout 1800]
      Saves <out>/<name>_<date-time>.png (+ .json with prompt, seed, model, timing) and prints its path.

- --aspect picks a size of about 0.6 MP (16:9 → 1024x576, 9:16 → 576x1024, 1:1 → 768x768); --size overrides it.
- --ref adds a reference image (repeatable; FLUX.2 multi-reference): a character or prop sheet the drawing must
  match. References are downscaled to --ref-max (768 px) first: each one adds its pixels to the work. Say in the prompt what each reference is for; composition comes from the prompt, not the reference.
- --edit changes an existing image: the first --ref is the image to edit, the others are references.
- --seed fixes the noise (same prompt + seed + refs → same image); default: a new seed each run, recorded in the .json.
- A retry uses seed+1. Exit codes: 0 ok · 2 no image · 3 wrong aspect · 4 setup problem (missing binary, model,
  reference, or a bad argument).

Environment: SDCPP_BIN (sd-cli path), SDCPP_MODELS (model folder), SDCPP_THREADS.
"""
import argparse, atexit, hashlib, json, os, random, shutil, struct, subprocess, sys, tempfile, time

HOME = os.path.expanduser("~")
BIN = os.environ.get("SDCPP_BIN", f"{HOME}/.local/share/sdcpp/src/build/bin/sd-cli")
MODELS = os.environ.get("SDCPP_MODELS", f"{HOME}/.local/share/sdcpp/models")
FILES = {"diffusion": "flux-2-klein-4b-Q8_0.gguf", "llm": "Qwen3-4B-Q8_0.gguf", "vae": "flux2-klein-4b-vae.safetensors"}
MIN_BYTES = 8 * 1024
ASPECT_TOL = 0.05
AREA = 1024 * 576
INSTALL = "bash ~/.claude/skills/sdcpp-image/scripts/install.sh"
EDIT_HEAD = ("Edit the first reference image: change only what is described below and keep everything else exactly "
             "as it is. Further reference images show what the change must look like. ")


class Parser(argparse.ArgumentParser):
    def error(self, message):  # a bad argument is a setup problem: exit 4, as in gen_image.py
        self.print_usage(sys.stderr)
        print(f"{self.prog}: error: {message}", file=sys.stderr)
        sys.exit(4)


def md5(path):
    h = hashlib.md5()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def png_size(path):
    with open(path, "rb") as f:
        head = f.read(24)
    return struct.unpack(">II", head[16:24]) if head[:8] == b"\x89PNG\r\n\x1a\n" else None


def parse_aspect(s):
    try:
        w, h = s.split(":")
        v = float(w) / float(h)
        if v > 0:
            return v
    except (ValueError, ZeroDivisionError):
        pass
    print(f"--aspect is width:height, e.g. 16:9, 2.35:1, 1:1; got {s}", file=sys.stderr)
    sys.exit(4)


def size_for(aspect):
    """About AREA pixels at this width:height, both sides multiples of 16."""
    w = (AREA * aspect) ** 0.5
    return max(256, int(round(w / 16)) * 16), max(256, int(round(w / aspect / 16)) * 16)


def model_paths():
    return {k: os.path.join(MODELS, v) for k, v in FILES.items()}


def version():
    try:
        out = subprocess.run([BIN, "--version"], capture_output=True, text=True, timeout=30)
        return (out.stdout or out.stderr).strip().splitlines()[0]
    except (OSError, IndexError, subprocess.TimeoutExpired):
        return "sd-cli"


def check(quiet=False):
    missing = []
    if not os.access(BIN, os.X_OK):
        missing.append(f"sd-cli ({BIN})")
    for k, p in model_paths().items():
        if not os.path.isfile(p) or os.path.getsize(p) < 1 << 20:
            missing.append(f"{k} model ({p})")
    if missing:
        print("✗ not ready: missing " + "; ".join(missing) + f". Run `{INSTALL}`.", file=sys.stderr)
        return 4
    if not quiet:
        try:
            avail = int([l for l in open("/proc/meminfo") if l.startswith("MemAvailable")][0].split()[1]) // 1024
        except (OSError, IndexError):
            avail = None
        note = f", {avail} MB RAM free (a 1024x576 image peaks near 5 GB, a scene with a reference near 5.5 GB)" if avail else ""
        print(f"✓ {version()} with FLUX.2 [klein] 4B Q8_0 + Qwen3-4B Q8_0, offline on CPU{note}. Apache-2.0, "
              "commercial use allowed.")
    return 0


def main():
    ap = Parser(description="One image offline with stable-diffusion.cpp + FLUX.2 klein (see the docstring).")
    ap.add_argument("prompt", nargs="?")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--aspect")
    ap.add_argument("--ref", action="append", default=[])
    ap.add_argument("--edit", action="store_true")
    ap.add_argument("--out", default=".")
    ap.add_argument("--name", default="image")
    ap.add_argument("--seed", type=int)
    ap.add_argument("--steps", type=int, default=4)
    ap.add_argument("--size", help="WxH in pixels, multiples of 16 (overrides --aspect's size)")
    ap.add_argument("--ref-max", type=int, default=512,
                    help="downscale references to this long side first (each reference adds its pixels to the work)")
    ap.add_argument("--threads", type=int, default=int(os.environ.get("SDCPP_THREADS", "0")) or os.cpu_count())
    ap.add_argument("--retries", type=int, default=1)
    ap.add_argument("--timeout", type=int, default=1800, help="seconds per attempt")
    ap.add_argument("--reasoning", help=argparse.SUPPRESS)  # accepted for gen_image.py compatibility, unused
    a = ap.parse_args()

    if a.check:
        return check()
    if not a.prompt:
        ap.error("a prompt is needed (or --check)")
    if check(quiet=True):
        return 4
    want = parse_aspect(a.aspect) if a.aspect else None
    if a.size:
        try:
            W, H = (int(v) for v in a.size.lower().split("x"))
            assert W % 16 == 0 and H % 16 == 0 and W >= 256 and H >= 256
        except (ValueError, AssertionError):
            ap.error("--size is WxH, both multiples of 16 and at least 256, e.g. 1024x576")
    else:
        W, H = size_for(want or 16 / 9)
    refs = [os.path.abspath(r) for r in a.ref]
    for r in refs:
        if not os.path.isfile(r):
            print(f"reference not found: {r}", file=sys.stderr)
            return 4
    if a.edit and not refs:
        print("--edit needs the image to edit as the first --ref", file=sys.stderr)
        return 4

    os.makedirs(a.out, exist_ok=True)
    stamp = time.strftime("%Y%m%d-%H%M%S")
    target = os.path.abspath(os.path.join(a.out, f"{a.name}_{stamp}.png"))
    prompt = (EDIT_HEAD if a.edit else "") + a.prompt
    seed = a.seed if a.seed is not None else random.randrange(1, 2**31 - 1)
    m = model_paths()
    ref_sums = {md5(r) for r in refs}
    tmp = tempfile.mkdtemp(prefix="sdref_")
    atexit.register(shutil.rmtree, tmp, True)
    use = []
    for i, r in enumerate(refs):  # smaller references keep the sequence short: same identity, much less CPU time
        size = png_size(r)
        if a.ref_max and (size is None or max(size) > a.ref_max):
            small = os.path.join(tmp, f"ref{i}.png")
            vf = f"scale='if(gt(iw,ih),{a.ref_max},-2)':'if(gt(iw,ih),-2,{a.ref_max})':flags=lanczos"
            if subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", r, "-vf", vf, small]).returncode == 0:
                r = small
        use.append(r)
    last, wrong = "", None
    for attempt in range(a.retries + 1):
        s = seed + attempt
        cmd = [BIN, "--diffusion-model", m["diffusion"], "--llm", m["llm"], "--vae", m["vae"], "-p", prompt,
               "--cfg-scale", "1.0", "--steps", str(a.steps), "--sampling-method", "euler",
               "-W", str(W), "-H", str(H), "-s", str(s), "-t", str(a.threads), "-o", target]
        for r in use:
            cmd += ["-r", r]
        t0 = time.time()
        try:
            p = subprocess.run(cmd, capture_output=True, text=True, timeout=a.timeout)
            last = (p.stderr + p.stdout).replace("\r", "\n").strip()[-800:]
        except subprocess.TimeoutExpired:
            last = f"timed out after {a.timeout} s"
        wall = round(time.time() - t0, 1)
        if os.path.isfile(target) and os.path.getsize(target) >= MIN_BYTES:
            if md5(target) in ref_sums:
                last += "\nthe result is a copy of a reference; retrying"
                os.remove(target)
                continue
            size = png_size(target)
            meta = {"prompt": a.prompt, "edit": a.edit, "seed": s, "steps": a.steps, "size": size,
                    "refs": [{"file": os.path.basename(r), "md5": md5(r)} for r in refs], "ref_max": a.ref_max,
                    "engine": version(), "models": FILES, "license": "FLUX.2 [klein] 4B: Apache-2.0; Qwen3-4B: Apache-2.0",
                    "threads": a.threads, "wall_s": wall}
            if want is not None and size and abs((size[0] / size[1]) / want - 1) > ASPECT_TOL:
                wrong = target.replace(".png", "_wrongaspect.png")
                os.replace(target, wrong)
                json.dump(meta, open(wrong + ".json", "w"), ensure_ascii=False, indent=1)
                last += f"\naspect {size[0]}x{size[1]} is not {a.aspect}; kept as {wrong}"
                continue
            json.dump(meta, open(target.replace(".png", ".json"), "w"), ensure_ascii=False, indent=1)
            print(target)
            return 0
        if os.path.isfile(target):
            os.remove(target)
            last += "\nthe result is too small to be an image"
    if wrong and os.path.isfile(wrong):
        print(f"still the wrong aspect; the image is kept at {wrong}.\n{last}", file=sys.stderr)
        return 3
    print(f"no image from sd-cli. End of its output:\n{last}", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
