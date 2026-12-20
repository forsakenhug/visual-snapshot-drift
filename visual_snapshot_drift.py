"""Flag explicitly watched Git paths changed since a committed screenshot."""
import argparse
import json
from pathlib import Path, PurePosixPath
import subprocess
import sys


def git(repo, *args, allow_missing=False):
    result = subprocess.run(["git", "-C", str(repo), "--literal-pathspecs", *args],
                            capture_output=True, timeout=30)
    if result.returncode:
        if allow_missing and result.returncode == 128:
            return None
        raise ValueError(result.stderr.decode("utf-8", "replace").strip() or "Git command failed")
    return result.stdout


def rel_path(raw):
    if not raw or raw.startswith(("/", "-")) or "\\" in raw or ":" in raw or any(
        part in ("", ".", "..") for part in raw.split("/")
    ):
        raise ValueError("use a repository-relative path with forward slashes")
    return PurePosixPath(raw).as_posix()


def check(repo, image, watched):
    root = Path(git(repo, "rev-parse", "--show-toplevel").decode("utf-8").rstrip("\r\n"))
    if git(root, "rev-parse", "--is-shallow-repository").strip() != b"false":
        raise ValueError("full Git history is required")
    head = git(root, "rev-parse", "HEAD").decode("ascii").strip()
    image = rel_path(image)
    watch = list(dict.fromkeys(map(rel_path, watched)))
    if image in watch or any(image.startswith(path + "/") for path in watch):
        raise ValueError("watched paths cannot include the snapshot itself")
    if git(root, "cat-file", "-t", f"{head}:{image}", allow_missing=True) != b"blob\n":
        raise ValueError("snapshot must be a tracked file at HEAD")
    basis = git(root, "log", "-1", "--format=%H", head, "--", image).decode("ascii").strip()
    if not basis:
        raise ValueError("snapshot history is unavailable")
    for path in watch:
        if not any(git(root, "cat-file", "-t", f"{revision}:{path}", allow_missing=True)
                   for revision in (basis, head)):
            raise ValueError(f"watched path did not exist at either revision: {path}")
    changed = git(root, "diff", "--no-ext-diff", "--no-textconv", "--name-only", "--no-renames",
                  "-z", basis, head, "--", *watch)
    names = [name.decode("utf-8", "replace") for name in changed.split(b"\0") if name]
    return {"snapshot": image, "snapshot_commit": basis, "head": head,
            "changed": names, "review_needed": bool(names)}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("snapshot")
    p.add_argument("--repo", type=Path, default=Path.cwd())
    p.add_argument("--watch", action="append", required=True)
    args = p.parse_args()
    try:
        result = check(args.repo, args.snapshot, args.watch)
    except (OSError, ValueError, subprocess.TimeoutExpired) as error:
        print(str(error), file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2))
    return int(result["review_needed"])


if __name__ == "__main__":
    sys.exit(main())
