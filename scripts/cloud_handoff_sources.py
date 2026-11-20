"""Prepare exact Git-derived deployable archives/inventory; never contacts AWS.

The prior deployment used a bounded archive excluding evaluation assets. Reuse
its reviewed path inventory, require all runtime/migration sources, and derive
both release contents from Git. Never copy files/credentials from a working tree.
"""

import argparse
import hashlib
import io
import json
import subprocess
import tarfile
from pathlib import Path, PurePosixPath


def files(tag: str, names: list[str]) -> dict[str, bytes]:
    required = set(
        subprocess.check_output(
            ["git", "ls-tree", "-r", "--name-only", tag, "src", "migrations"], text=True
        ).splitlines()
    )
    required = {p for p in required if not p.startswith("src/pib/evaluation/")}
    if required - set(names):
        raise ValueError("Prior archive lacks runtime/migration sources")
    request = "".join(tag + ":" + name + "\n" for name in names).encode()
    result = subprocess.run(
        ["git", "cat-file", "--batch"], input=request, capture_output=True, check=True
    )
    stream = io.BytesIO(result.stdout)
    output = {}
    for name in names:
        header = stream.readline().decode().split()
        if len(header) != 3 or header[1] != "blob":
            raise ValueError("Expected tracked regular source file")
        output[name] = stream.read(int(header[2]))
        assert stream.read(1) == b"\n"
    return output


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--previous-tag", required=True)
    parser.add_argument("--tag", required=True)
    parser.add_argument("--prior-archive", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    for tag in (args.previous_tag, args.tag):
        if subprocess.check_output(["git", "rev-parse", tag], text=True).strip() != tag:
            raise ValueError("Exact commit SHA required")
    with tarfile.open(args.prior_archive) as archive:
        names = sorted(m.name.removeprefix("./") for m in archive.getmembers() if m.isfile())
    if (
        not names
        or len(set(names)) != len(names)
        or any(
            PurePosixPath(p).is_absolute()
            or ".." in PurePosixPath(p).parts
            or "\\" in p
            or "\n" in p
            for p in names
        )
    ):
        raise ValueError("Unsafe or duplicate archive inventory")
    args.output.mkdir(parents=True, exist_ok=True)
    inventory = {}
    for tag in (args.previous_tag, args.tag):
        contents = files(tag, names)
        inventory[tag] = {
            name: hashlib.sha256(value).hexdigest() for name, value in contents.items()
        }
        with (
            (args.output / (tag + ".tar.gz")).open("xb") as raw,
            tarfile.open(fileobj=raw, mode="w:gz") as archive,
        ):
            for name, value in contents.items():
                entry = tarfile.TarInfo(name)
                entry.size = len(value)
                entry.mode = 0o644
                archive.addfile(entry, io.BytesIO(value))
    raw = json.dumps(inventory, sort_keys=True, separators=(",", ":")).encode()
    with (args.output / "source-inventory.json").open("xb") as stream:
        stream.write(raw)
    print(
        json.dumps(
            {
                "inventory_sha256": hashlib.sha256(raw).hexdigest(),
                "files_per_release": len(names),
                "candidate": args.tag,
            }
        )
    )


if __name__ == "__main__":
    main()
