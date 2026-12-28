#!/usr/bin/env python3
# Apology line publisher: validate first, persist atomically, then confirm.
# The brain may mark it sent; this script actually sends it to disk.
import os
import sys
import tempfile
MESSAGE = (
    "Sorry, I read your message in the shower, composed a brilliant "
    "reply in my head, and then my brain marked it as sent."
)
LIMIT = 160
DEFAULT_OUT = "/output"
FILE_NAME = "entry.txt"
class EntryProblem(Exception):
    """Raised when the apology cannot be published as-is."""
def sanitise(text):
    if text is None:
        raise EntryProblem("missing text")
    value = text.strip()
    if len(value) == 0:
        raise EntryProblem("text is empty")
    if len(value) > LIMIT:
        raise EntryProblem("text is longer than the allowed limit")
    if value.count("\n") or value.count("\r"):
        raise EntryProblem("text must be a single line")
    return value
def resolve_directory():
    configured = os.getenv("MAKEFUN_OUTPUT_DIR")
    chosen = configured.strip() if configured and configured.strip() else DEFAULT_OUT
    os.makedirs(chosen, exist_ok=True)
    return chosen

def store_atomically(directory, text):
    final_path = os.path.join(directory, FILE_NAME)
    descriptor, scratch = tempfile.mkstemp(dir=directory, prefix="tmp-entry-")
    try:
        with os.fdopen(descriptor, "wb") as stream:
            stream.write(text.encode("utf-8") + b"\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.chmod(scratch, 0o644)
        os.rename(scratch, final_path)
    except BaseException:
        if os.path.exists(scratch):
            os.remove(scratch)
        raise
    os.chmod(final_path, 0o644)
    return final_path

def confirm(path, text):
    with open(path, "r", encoding="utf-8") as stream:
        seen = stream.read()
    if seen != text + "\n":
        raise EntryProblem("stored content differs from intended text")
    if (os.stat(path).st_mode & 0o777) != 0o644:
        raise EntryProblem("stored file permissions are not 0644")

def run():
    text = sanitise(MESSAGE)
    confirm(store_atomically(resolve_directory(), text), text)
    print(len(text))
    return 0

if __name__ == "__main__":
    try:
        sys.exit(run())
    except (EntryProblem, OSError) as problem:
        print("failed:", problem, file=sys.stderr)
        sys.exit(1)
