#!/usr/bin/env python3
"""Use the runner image's Lean toolchain and built dependencies, if they match this checkout.

The image (see `Dockerfile` in this directory) records what it was built from in
`/opt/cslib-deps`. This script compares that record with the checkout's `lean-toolchain` and
`lake-manifest.json`. On a match it bind-mounts the image's packages at `.lake/packages`, puts
elan on the path and sets the step output `matched=true`. Otherwise it sets `matched=false`, and
the job runs its ordinary setup steps.

It always exits 0: a missing or stale image costs time, never a failed job.

Usage: use_image.py [checkout]   (default: the current directory)
"""
import json
import os
import subprocess
import sys
import time
from pathlib import Path

IMAGE = Path(os.environ.get("CSLIB_DEPS_DIR", "/opt/cslib-deps"))


def revisions(manifest: Path) -> dict[str, str]:
    packages = json.loads(manifest.read_text())["packages"]
    return {package["name"]: package["rev"] for package in packages}


def compare(checkout: Path) -> str | None:
    """Return why the image cannot be used, or None when it matches."""
    if not (IMAGE / ".lake" / "packages").is_dir():
        return f"no packages at {IMAGE}"
    if (checkout / ".lake" / "packages").exists():
        return "the checkout already has .lake/packages"
    ours = (checkout / "lean-toolchain").read_text().strip()
    theirs = (IMAGE / "lean-toolchain").read_text().strip()
    if ours != theirs:
        return f"toolchain: checkout {ours}, image {theirs}"
    ours_revs = revisions(checkout / "lake-manifest.json")
    theirs_revs = revisions(IMAGE / "lake-manifest.json")
    if ours_revs != theirs_revs:
        names = sorted(
            name
            for name in ours_revs.keys() | theirs_revs.keys()
            if ours_revs.get(name) != theirs_revs.get(name)
        )
        details = ", ".join(
            f"{name}: checkout {str(ours_revs.get(name))[:7]}, image {str(theirs_revs.get(name))[:7]}"
            for name in names
        )
        return f"packages differ ({details})"
    elan = Path.home() / ".elan" / "bin" / "lake"
    if not elan.exists():
        return f"no elan at {elan.parent}"
    return None


def main() -> int:
    checkout = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
    report: dict[str, object] = {"matched": False}
    try:
        reason = compare(checkout)
        if reason is None:
            source = IMAGE / ".lake" / "packages"
            target = checkout / ".lake" / "packages"
            # The runner's root is an overlay file system, where renaming a directory of the image
            # copies it (8 GB took 519 s). A bind mount makes it visible in place at once.
            target.mkdir(parents=True)
            start = time.monotonic()
            subprocess.run(
                ["sudo", "-n", "mount", "--bind", str(source), str(target)], check=True
            )
            report["mount_seconds"] = round(time.monotonic() - start, 2)
            report["matched"] = True
            if "GITHUB_PATH" in os.environ:
                with open(os.environ["GITHUB_PATH"], "a") as path_file:
                    path_file.write(f"{Path.home() / '.elan' / 'bin'}\n")
        else:
            report["reason"] = reason
    except (OSError, ValueError, KeyError, subprocess.CalledProcessError) as error:
        report["reason"] = f"{type(error).__name__}: {error}"
    print(f"IMAGE_EXPERIMENT {json.dumps(report, sort_keys=True)}")
    if "GITHUB_OUTPUT" in os.environ:
        with open(os.environ["GITHUB_OUTPUT"], "a") as output:
            output.write(f"matched={'true' if report['matched'] else 'false'}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
