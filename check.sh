#!/bin/sh
# The one check.sh for every Gates repo. Its home is tools/pr-check/check.sh on main of tgphoto/how-we-code, and a repo's check.sh is a byte-for-byte copy of it (docs/pr-check.md).
# It runs every lanes/*.sh, up to PR_CHECK_LANES at one time (a whole number from 1 to 32; else the number in lanes/at-once.txt, which a repo keeps at 1 when its lanes share a file; else 4). It prints each lane whole, in name order, and every red lane is listed at the end.
# With more than one lane at a time each lane runs in its own copy of the work tree, removed when it ends, so no two lanes share a file they write (PR_CHECK_PRIVATE=0 turns it off). The copy of a git worktree shares the worktree's git state, so a lane must not write git state.
# lanes/slow.txt names lanes that start first, one name a line, no .sh. PR_CHECK_FAILFAST=1 starts no lane after a lane that sorts earlier has failed.
# lanes/no-docs.txt names lanes that see no doc file. They run in a copy of the tree with the doc files left out, and a run whose changed paths are all doc paths skips them. lanes/docs-paths.txt lists the doc paths as globs, one a line (docs/*, *.md when it is absent).
# loop/lane-wrap.sh is an optional hook: `sh loop/lane-wrap.sh run LOGDIR LANE` runs one lane, and `sh loop/lane-wrap.sh after LOGDIR` runs once after the last lane and exits 1 to fail the check. A lane of no-docs.txt runs in its copy and does not go through `run`.
# A file named FAIL at the repo root forces a red check. With no GITHUB_EVENT_NAME and an origin/main in a full clone, it fetches origin/main and runs as a pull request against it. A shallow clone fetches nothing, skips no lane as docs only and exports PR_CHECK_SHALLOW=1, so a lane that needs the merge base can fail closed.
# A check makes no model call: each model command on PATH is shimmed to log and fail.
cd "$(dirname "$0")" || exit 1

ver=$(python3 -c 'import sys; print("%d.%d" % sys.version_info[:2])' 2>/dev/null) || { echo "check: python3 not found" >&2; exit 1; }
if [ "${ver%%.*}" -lt 3 ] || { [ "${ver%%.*}" -eq 3 ] && [ "${ver#*.}" -lt 9 ]; }; then
  echo "check: needs Python 3.9 or newer; found $ver" >&2
  exit 1
fi

trip="$(mktemp -d)"
trap 'rm -rf "$trip"' EXIT
: > "$trip/calls.log"
for name in claude agy ollama gemini codex grok; do
  real="$(command -v "$name" 2>/dev/null)" || continue
  cat > "$trip/$name" <<SHIM
#!/bin/sh
case "\$1" in --help|-h|--version|-v) exec "$real" "\$@";; esac
echo "$name \$*" >> "$trip/calls.log"
echo "check: $name is a model command, and a check runs none" >&2
exit 97
SHIM
  chmod +x "$trip/$name"
done
PATH="$trip:$PATH"
export PR_CHECK_TRIP="$trip"

echo "head: $(git rev-parse HEAD 2>/dev/null || echo none)"
echo "tree: $(if [ -n "$(git status --porcelain 2>/dev/null)" ]; then echo dirty; else echo clean; fi)"

if [ -z "${GITHUB_EVENT_NAME:-}" ] && git rev-parse -q --verify 'origin/main^{commit}' >/dev/null 2>&1; then
  if [ "$(git rev-parse --is-shallow-repository)" = true ]; then
    echo "check: this clone is shallow, so the check does not fetch origin/main and leaves no lane out as docs only"
    PR_CHECK_SHALLOW=1
    export PR_CHECK_SHALLOW
  else
    fetched=""
    python3 -c 'import subprocess, sys
try:
    sys.exit(subprocess.run(["git", "fetch", "origin", "main"], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=60).returncode)
except subprocess.TimeoutExpired:
    sys.exit(1)' || fetched=", not fetched"
    echo "check: comparing with origin/main $(git rev-parse --short=12 'origin/main^{commit}')${fetched}"
    PR_CHECK_BASE=origin/main
    export PR_CHECK_BASE
  fi
fi

LC_ALL=C python3 - <<'PY'
import fnmatch
import os
import shutil
import subprocess
import sys
import tempfile
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

default = Path("lanes/at-once.txt")
asked = os.environ.get("PR_CHECK_LANES") or (default.read_text(encoding="utf-8").strip() if default.exists() else "4")
if not (asked.isascii() and asked.isdigit() and 1 <= int(asked) <= 32):
    sys.exit(f"check: PR_CHECK_LANES or lanes/at-once.txt is {asked!r}, not a whole number from 1 to 32, so no lane ran")
failfast = os.environ.get("PR_CHECK_FAILFAST") == "1"
private = int(asked) > 1 and os.environ.get("PR_CHECK_PRIVATE") != "0"
trip = Path(os.environ["PR_CHECK_TRIP"])
lanes = sorted(Path("lanes").glob("*.sh"), key=lambda lane: lane.name.encode())
if not lanes:
    sys.exit("check: FAIL no lanes found in lanes/")
names = {lane.stem for lane in lanes}


def listed(file):
    path = Path("lanes", file)
    return path.read_text(encoding="utf-8").split() if path.exists() else []


slow, nodocs = listed("slow.txt"), set(listed("no-docs.txt"))
wrong = sorted({n for n in slow if slow.count(n) > 1 or n not in names} | {n for n in nodocs if n not in names})
if wrong:
    sys.exit(f"check: lanes/slow.txt or lanes/no-docs.txt names {', '.join(wrong)} twice or with no file lanes/<name>.sh, so no lane ran")
patterns = [p for p in listed("docs-paths.txt")] or ["docs/*", "*.md"]


def is_doc(path):
    return any(fnmatch.fnmatchcase(path, p) for p in patterns)


def git(*args):
    return subprocess.run(["git", *args], capture_output=True, text=True, check=True).stdout


def docs_only_head():
    base = os.environ.get("PR_CHECK_BASE")
    if not base:
        return False
    try:
        changed = git("diff", "--name-only", "--no-renames", base + "...HEAD").split() + git("diff", "--name-only", "--no-renames", "HEAD").split()
        changed += git("ls-files", "--others", "--exclude-standard").split()
    except (subprocess.CalledProcessError, OSError):
        return False
    return bool(changed) and all(is_doc(path) for path in changed)


def tree_state():
    try:
        return subprocess.run(["git", "diff", "HEAD", "--"], capture_output=True).stdout
    except OSError:
        return b""


before = tree_state()
copy = Path(tempfile.mkdtemp(prefix="pr-check-copy."))
if nodocs and docs_only_head():
    print(f"check: docs only, so {len(nodocs)} lanes that see no doc file are left out and {len(lanes) - len(nodocs)} run", flush=True)
    lanes = [lane for lane in lanes if lane.stem not in nodocs]
elif nodocs:
    tree = copy / "tree"
    own = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    own.update(GIT_AUTHOR_NAME="check", GIT_AUTHOR_EMAIL="check@example.invalid", GIT_AUTHOR_DATE="2000-01-01T00:00:00+00:00")
    own.update(GIT_COMMITTER_NAME="check", GIT_COMMITTER_EMAIL="check@example.invalid", GIT_COMMITTER_DATE="2000-01-01T00:00:00+00:00")
    try:
        files = git("ls-files", "-z", "--cached", "--others", "--exclude-standard").split("\0")
    except (subprocess.CalledProcessError, OSError):
        files = [str(p) for p in Path(".").rglob("*") if p.is_file() and ".git" not in p.parts]
    for name in filter(None, files):
        if not is_doc(name) and Path(name).exists():
            (tree / name).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(name, tree / name, follow_symlinks=False)
    for args in (["init", "-q", "--initial-branch=check-copy"], ["add", "-A"], ["commit", "-q", "--no-gpg-sign", "-m", "check: the tree with no doc file"]):
        subprocess.run(["git", *args], cwd=tree, env=own, check=True, stdout=subprocess.DEVNULL)

wrap = Path("loop/lane-wrap.sh")
logs = trip / "wrap"
logs.mkdir()
lock = threading.Lock()
failed = []


def command(lane):
    root = copy / "tree" if lane.stem in nodocs else Path(".")
    if wrap.exists() and root == Path("."):
        return ["sh", str(wrap), "run", str(logs), str(lane)]
    return ["sh", str(root / lane)]


def run(index):
    lane = lanes[index]
    with open(Path(kept, str(index)), "wb") as sink:
        with lock:
            if failfast and any(earlier < index for earlier in failed):
                return None
        own = None
        try:
            if private and lane.stem not in nodocs:
                own = Path(tempfile.mkdtemp(prefix="pr-check-lane."))
                shutil.copytree(".", own / "repo", symlinks=True)
            where = own / "repo" if own else (copy / "tree" if lane.stem in nodocs else None)
            code = subprocess.Popen(command(lane), cwd=where, stdin=subprocess.DEVNULL, stdout=sink, stderr=subprocess.STDOUT).wait()
            if own and not code and subprocess.run(["git", "diff", "HEAD", "--"], cwd=where, capture_output=True).stdout != before:
                sink.write(b"check: this lane changed tracked files of the working tree\n")
                code = 1
        except (OSError, shutil.Error) as error:
            sink.write(f"check: could not run the lane in a private copy: {error}\n".encode())
            code = 1
        finally:
            if own:
                shutil.rmtree(own, ignore_errors=True)
    if code:
        with lock:
            failed.append(index)
    return code


rank = {name: place for place, name in enumerate(slow)}
first = sorted(range(len(lanes)), key=lambda index: (rank.get(lanes[index].stem, len(rank)), index))
red = []
with tempfile.TemporaryDirectory() as kept, ThreadPoolExecutor(int(asked)) as pool:
    started = {index: pool.submit(run, index) for index in first}
    for index, lane in enumerate(lanes):
        code = started[index].result()
        print(f"== {lane}")
        sys.stdout.flush()
        if code is None:
            print(f"-- skipped {lane}")
            continue
        sys.stdout.buffer.write(Path(kept, str(index)).read_bytes())
        sys.stdout.flush()
        print(f"-- {'FAIL' if code else 'ok'} {lane}", flush=True)
        if code:
            red.append(str(lane))
shutil.rmtree(copy, ignore_errors=True)
calls = (trip / "calls.log").read_text()
if calls:
    print("check: FAIL a lane ran a model command:")
    sys.stdout.write("".join(f"  {line}\n" for line in calls.splitlines()))
    sys.exit(1)
if red:
    print(f"check: FAIL {len(lanes)} lanes, failed: {' '.join(red)}")
    sys.exit(1)
if wrap.exists() and subprocess.run(["sh", str(wrap), "after", str(logs)]).returncode:
    print("check: FAIL loop/lane-wrap.sh after")
    sys.exit(1)
if Path("FAIL").exists():
    print("check: FAIL a file named FAIL forces a red check")
    sys.exit(1)
if tree_state() != before:
    moved = subprocess.run(["git", "diff", "--name-only", "HEAD", "--"], capture_output=True, text=True).stdout
    print("check: FAIL a lane or a test changed tracked files of the working tree (a file that was already changed before the run counts when its content moved):")
    sys.stdout.write(moved)
    sys.exit(1)
print(f"check: PASS {len(lanes)} lanes")
PY
