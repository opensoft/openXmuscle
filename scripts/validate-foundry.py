#!/usr/bin/env python3
"""Verify the managed execution dependency without using a sibling checkout."""

from pathlib import Path
import subprocess
import sys

from repo_shape import Refusal, load_yaml

ROOT = Path(__file__).resolve().parents[1]
MOUNT = "components/openXfoundry"
PRODUCT = "openXfoundry"


def git(root, *args):
    return subprocess.check_output(["git", *args], cwd=root, text=True).strip()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def check_mounts(root, expected):
    """Match paths and URLs exactly, including the absence of duplicate selectors."""
    sections = git(root, "config", "--no-includes", "--file", ".gitmodules",
                   "--null", "--list").rstrip("\0").split("\0")
    fields = []
    for path, project in expected.items():
        fields.extend([f"submodule.{path}.path\n{path}",
                       f"submodule.{path}.url\nhttps://github.com/opensoft/{project}.git"])
    require(sorted(sections) == sorted(fields), f"{root.name} has unexpected .gitmodules entries")
    links = {}
    for line in git(root, "ls-files", "--stage", "-z").split("\0"):
        if line.startswith("160000 "):
            meta, path = line.split("\t", 1)
            _, commit, stage = meta.split()
            require(stage == "0", f"{path} has an unresolved gitlink")
            links[path] = commit
    require(links.keys() == expected.keys(), f"{root.name} has unexpected or missing gitlinks")
    for path, commit in links.items():
        child = root / path
        require(child.resolve() == child and (child / ".git").exists(),
                f"{path} is missing. Run git submodule update --init --recursive")
        require(Path(git(child, "rev-parse", "--show-toplevel")).resolve() == child,
                f"{path} is not its own checkout")
        require(git(child, "rev-parse", "HEAD") == commit, f"{path} differs from the gitlink")
        require(not git(child, "status", "--porcelain", "--ignore-submodules=none"),
                f"{path} contains uncommitted changes")
    return links


def verify():
    pin = load_yaml(ROOT / "contracts/openxfoundry-pin.yaml")
    require(load_yaml(ROOT / "project.yaml")["neutral_product_pins"] == [PRODUCT],
            "Declare exactly one neutral product, openXfoundry")
    fields = {"product": PRODUCT, "source_repository": "opensoft/" + PRODUCT,
              "submodule_path": MOUNT, "materialization": "submodule",
              "kind": "pinned_contract_manifest", "pin_role": "neutral-product",
              "revision_kind": "commit", "digest_algorithm": "sha256",
              "digest_definition": "sorted-ls-tree-r-v1"}
    for key, expected in fields.items():
        require(pin.get(key) == expected, f"Unexpected Foundry pin field {key}")
    links = check_mounts(ROOT, {"spec": "openXmuscle-spec", "code": "openXmuscle-code",
                                MOUNT: PRODUCT})
    require(links[MOUNT] == pin["commit"], "Foundry pin and gitlink disagree")
    foundry = ROOT / MOUNT
    child = load_yaml(foundry / "project.yaml")
    require(child["id"] == "openxfoundry" and child["visibility"] == "public" and
            not child.get("neutral_product_pins"), "Unexpected Foundry assembly or dependency")
    check_mounts(foundry, {"spec": "openXfoundry-spec", "code": "openXfoundry-code"})
    # Explicit product selection takes precedence over any sibling or fallback.
    subprocess.run([sys.executable, "scripts/validate-pins.py",
                    "--pin-source", f"{PRODUCT}={MOUNT}"], cwd=ROOT, check=True)
    subprocess.run([sys.executable, "scripts/validate-manifest.py"], cwd=foundry, check=True)
    subprocess.run([sys.executable, "scripts/validate-pins.py"], cwd=foundry, check=True)


if __name__ == "__main__":
    try:
        verify()
    except (OSError, Refusal, KeyError, ValueError, subprocess.CalledProcessError) as error:
        sys.exit(f"Foundry verification failed: {error}")
    print("Foundry assembly and nested legs verified.")
