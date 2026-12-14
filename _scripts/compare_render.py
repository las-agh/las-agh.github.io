"""Compare checked-in and rebuilt Pages output across render environments."""

import re
import sys
from hashlib import md5
from pathlib import Path


BOOTSTRAP = re.compile(r"(site_libs/bootstrap/bootstrap(?:-dark)?)-([0-9a-f]{32})(\.min\.css)")
BOOTSTRAP_HREF = re.compile(r'(<link\b[^>]*\bhref="(?:\.\.?/)*)(site_libs/bootstrap/bootstrap(?:-dark)?-[0-9a-f]{32}\.min\.css)(")')


def snapshot(root):
    files = {}
    bootstrap_paths = {}
    for path in sorted(root.rglob("*")):
        if not path.is_file() or path.name == ".DS_Store":
            continue
        relative = path.relative_to(root).as_posix()
        data = path.read_bytes()
        stylesheet = BOOTSTRAP.fullmatch(relative)
        if stylesheet:
            # Quarto hashes the compiled CSS, which can differ between platforms.
            digest = md5(data, usedforsecurity=False).hexdigest()
            if digest != stylesheet[2]:
                raise ValueError(f"{path}: Bootstrap filename does not match its content")
            key = stylesheet[1] + stylesheet[3]
            if key in files:
                raise ValueError(f"{path}: multiple generated copies of {key}")
            bootstrap_paths[relative] = key
            files[key] = None
        else:
            files[relative] = data

    for relative, data in files.items():
        if relative.endswith(".html"):
            html = data.decode("utf-8")
            files[relative] = BOOTSTRAP_HREF.sub(
                lambda match: match[1] + bootstrap_paths[match[2]] + match[3], html
            ).encode("utf-8")
    return files


def main(tracked, rebuilt):
    left = snapshot(tracked)
    right = snapshot(rebuilt)
    differences = [
        path for path in sorted(left.keys() | right.keys())
        if path not in left or path not in right or left[path] != right[path]
    ]
    if differences:
        raise ValueError("Tracked output differs from a clean render:\n" + "\n".join(differences))
    print(f"OK: {len(left)} files match after accounting for generated Bootstrap stylesheets.")


if __name__ == "__main__":
    try:
        main(*map(Path, sys.argv[1:]))
    except (OSError, KeyError, ValueError) as error:
        sys.exit(f"ERROR: {error}")
