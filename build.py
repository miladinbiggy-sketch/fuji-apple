"""Build both GLBs, an editable studio scene, and an optional Cycles preview."""

from argparse import ArgumentParser
import os
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
SRC = ROOT / "src"
WORK = ROOT / "build"


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument(
        "--blender",
        default=os.environ.get("BLENDER", "blender"),
        help="Blender 4.3 executable",
    )
    parser.add_argument(
        "--render", action="store_true", help="Render the full scene with Cycles"
    )
    parser.add_argument("--width", type=int, default=2000)
    parser.add_argument("--samples", type=int, default=144)
    args = parser.parse_args()
    exe = shutil.which(args.blender)
    if not exe:
        parser.error("Set --blender to a Blender 4.3 executable")
    exe = Path(exe).resolve()
    if args.width < 64 or args.samples < 1:
        parser.error("Width must be at least 64 and sample count positive")
    for folder in (WORK, ROOT / "preview", ROOT / "models"):
        folder.mkdir(exist_ok=True)
    for module in ("peel", "plant", "norm"):
        subprocess.run([sys.executable, SRC / (module + ".py")], cwd=WORK, check=True)
    for tier in ("lite", "full"):
        env = {k: v for k, v in os.environ.items() if not k.startswith("FUJI_")}
        env.update(
            FUJI_MESH=tier, FUJI_EXPORT="1", W=str(args.width), AA=str(args.samples)
        )
        if tier == "full":
            env["FUJI_SAVE"] = "1"
            if args.render:
                env["FUJI_RENDER"] = "../preview/fuji.png"
        subprocess.run(
            [
                exe,
                "-b",
                "--factory-startup",
                "--python-exit-code",
                "1",
                "-P",
                SRC / "model.py",
            ],
            cwd=WORK,
            env=env,
            check=True,
        )
    subprocess.run([sys.executable, ROOT / "tests/verify.py"], check=True)


if __name__ == "__main__":
    main()
