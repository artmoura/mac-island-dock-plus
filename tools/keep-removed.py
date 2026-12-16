"""Settles the merge conflicts that are only about what the fork removed from
the original: the pet (Faísca). When the original changes the pet's code, git
finds a change in lines the fork doesn't have; they stay removed.

    python tools/keep-removed.py merged-with-conflicts.wh.cpp

Run by update-upstream.sh. The file needs git's "diff3" markers (the base's
text in each conflict). Anything that isn't plainly the pet's is left as a
conflict, to be looked at. Ends with 0 when no conflict is left.
"""
import difflib
import re
import sys

PET = re.compile(r"Pet(?![a-z])|Pets(?![a-z])|(?<![a-zA-Z])pets?(?![a-z])|"
                 r"\bPET|Faísca")
# A line that only goes on with a text or a comment, or closes something.
REST = re.compile(r'\s*(L?".*|//.*|[\s{}()\[\];,]*)$')
CONFLICT = re.compile(
    r"^<{7} [^\n]*\n(?P<ours>.*?)^\|{7}[^\n]*\n(?P<base>.*?)^={7}\n"
    r"(?P<theirs>.*?)^>{7} [^\n]*\n", re.M | re.S)


def owners(lines):
    """For each line, the line that starts the function it is in (a comment
    at the file's level: the one after it)."""
    found, head = [], ""
    for at, line in enumerate(lines):
        if re.match(r"[A-Za-z]", line):
            head = line
        if line.startswith("//"):
            found.append(next((after for after in lines[at:]
                               if re.match(r"[A-Za-z]", after)), ""))
        else:
            found.append(head)
    return found


def changes(base, theirs):
    """The lines that differ, each with its function's first line."""
    heads, new_heads = owners(base), owners(theirs)
    matcher = difflib.SequenceMatcher(None, base, theirs, autojunk=False)
    for tag, a, b, c, d in matcher.get_opcodes():
        if tag != "equal":
            yield from zip(base[a:b], heads[a:b])
            yield from zip(theirs[c:d], new_heads[c:d])


def about_pet(ours, base, theirs):
    lines = [pair for pair in changes(base, theirs) if pair[0].strip()]

    # A function of its own the fork kept for something else, under a name
    # without "Pet" (PetFrameInside is FrameInside here): to be looked at.
    kept = "\n".join(ours)
    for _, head in lines:
        for name in re.findall(r"\b\w*Pet[A-Z]\w*", head.split("(")[0]):
            if re.search(rf"\b{name.replace('Pet', '')}\b", kept):
                return False

    # Each line changed is in a function of its own, names it, or goes on
    # with a text that does.
    if all(PET.search(head) or PET.search(line) or
           (REST.match(line) and PET.search(lines[0][0]))
           for line, head in lines):
        return True

    # Rows of a table, of its own and removed: what changed is inside them.
    # (Something new beside them that isn't its own leaves the conflict.)
    code = [line for line in base + theirs if not REST.match(line)]
    if kept.strip() or not code:
        return False
    indent = min(len(line) - len(line.lstrip()) for line in code)
    return all(PET.search(line) for line in code
               if len(line) - len(line.lstrip()) == indent)


def main():
    path = sys.argv[1]
    with open(path, encoding="utf-8", newline="") as file:
        text = file.read()
    crlf = "\r\n" in text
    text = text.replace("\r\n", "\n")
    settled = left = 0

    def settle(found):
        nonlocal settled, left
        sides = [found[name].splitlines() for name in
                 ("ours", "base", "theirs")]
        if not about_pet(*sides):
            left += 1
            return found[0]
        settled += 1
        return found["ours"]

    text = CONFLICT.sub(settle, text)
    with open(path, "w", encoding="utf-8", newline="") as file:
        file.write(text.replace("\n", "\r\n") if crlf else text)
    print(f"Conflitos só do pet (continua removido): {settled}; "
          f"outros: {left}")
    return 1 if left or re.search(r"^<{7} ", text, re.M) else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
