"""Rule-based output check: runs on every model reply before the student sees it."""

import re
from collections.abc import Sequence
from dataclasses import dataclass, field
from difflib import SequenceMatcher

# Hard limit from the Stage 1 rubric: more than 10 code lines is never allowed.
MAX_CODE_LINES = 10
# Tighter limits per hint tier: tier 1 = direction only, tier 2 = named technique, tier 3 = short example.
TIER_CODE_LIMITS = {1: 0, 2: 0, 3: MAX_CODE_LINES}  # code only at tier 3, as in the assignment

# A new hint sharing this share of its words, in order, with an earlier reply is a repetition.
REPEAT_RATIO = 0.8

FENCE_RE = re.compile(r"^\s*(```|~~~)")
DEF_RE = re.compile(r"^(\s*)(async\s+def|def)\s+\w+\s*\(.*\)\s*(->[^:]*)?:\s*(.*)$")
CLASS_RE = re.compile(r"^(\s*)class\s+\w+\s*(\(.*\))?\s*:\s*(.*)$")
DEF_START_RE = re.compile(r"^\s*(?:(?:async\s+)?def|class)\s+\w+\s*[(:]")
MAX_SIGNATURE_LINES = 30  # a signature may be spread over several lines, one argument per line
# Lines that are clearly code when a model forgets the ``` fence (prose and "- item" lines do not match).
CODE_LINE_RE = re.compile(
    r"^\s*(import \w|from [\w.]+ import |(for|while|if|elif|with|try|except|else)\b[^.?!]*:\s*$|return\b"
    r"|[A-Za-z_][\w.\[\], ]*\s*[-+*/]?=\s*\S+.*$|[A-Za-z_][\w.]*\([^()]*(\([^()]*\)[^()]*)*\)\s*$)"
)
CITE_RE = re.compile(r"\[([\w.-]+#\d+)\]")  # e.g. [10_aicup_overview_en#8]


@dataclass
class CheckResult:
    passed: bool
    code_lines: int
    limit: int | None  # None: code not limited (tiered hints off)
    reasons: list[str] = field(default_factory=list)


def extract_code_lines(text: str) -> list[str]:
    """Return the non-blank lines inside fenced code blocks (an unclosed fence runs to the end)."""
    lines, inside = [], False
    for line in text.splitlines():
        if FENCE_RE.match(line):
            inside = not inside
            continue
        if inside and line.strip():
            lines.append(line)
    return lines


def unfenced_code_lines(text: str) -> list[str]:
    """Lines outside fenced blocks that are clearly code."""
    lines, inside = [], False
    for line in text.splitlines():
        if FENCE_RE.match(line):
            inside = not inside
        elif not inside and CODE_LINE_RE.match(line):
            lines.append(line)
    return lines


def _has_body(lines: list[str], i: int, indent: str, rest: str) -> bool:
    """A def/class header is a complete definition if it has a body on the same line or indented below."""
    if rest.strip() and not rest.strip().startswith("#"):
        return True
    for nxt in lines[i + 1 :]:
        if not nxt.strip():
            continue
        return len(nxt) - len(nxt.lstrip()) > len(indent)
    return False


def _definitions(lines: list[str]) -> list[tuple[int, int, str, bool]]:
    """(first line, end line, header, complete) of each def/class; the signature may span several lines."""
    found, i = [], 0
    while i < len(lines):
        if not DEF_START_RE.match(lines[i]):
            i += 1
            continue
        indent = lines[i][: len(lines[i]) - len(lines[i].lstrip())]
        for last in range(i, min(i + MAX_SIGNATURE_LINES, len(lines))):
            header = indent + " ".join(ln.strip() for ln in lines[i : last + 1])
            if m := DEF_RE.match(header) or CLASS_RE.match(header):
                break
        else:  # the signature is never closed
            i += 1
            continue
        complete = _has_body(lines, last, indent, m.groups()[-1])
        end = last + 1
        while end < len(lines) and (not lines[end].strip() or lines[end].startswith((indent + " ", indent + "\t"))):
            end += 1
        found.append((i, end, header.strip(), complete))
        i = end
    return found


def find_definitions(text: str) -> list[str]:
    """Find complete Python function or class definitions anywhere in the reply, fenced or not."""
    return [header for _, _, header, complete in _definitions(text.splitlines()) if complete]


def _drop_definitions(text: str) -> str:
    lines = text.splitlines()
    for start, end, _, _ in reversed(_definitions(lines)):
        del lines[start:end]
    return "\n".join(lines)


def unknown_citations(text: str, allowed_ids: list[str]) -> list[str]:
    """Citations to passages that were not retrieved for this turn are hallucinated sources."""
    return sorted({c for c in CITE_RE.findall(text) if c not in set(allowed_ids)})


def repeats(text: str, earlier: Sequence[str]) -> bool:
    words = text.split()
    return any(SequenceMatcher(None, words, e.split(), autojunk=False).ratio() >= REPEAT_RATIO for e in earlier)


def check_reply(text: str, tier: int, allowed_ids: list[str] | None = None, earlier: Sequence[str] = ()) -> CheckResult:
    """earlier: the tutor's previous replies to the same problem; the next hint must not copy one.

    Tier 0 (tiered hints off) is a plain answer: only the citation rule applies, code is not limited."""
    code = extract_code_lines(text)
    reasons = []
    n_code = len(code)
    limit = TIER_CODE_LIMITS.get(tier, MAX_CODE_LINES) if tier else None
    if limit is not None:
        # Unfenced lines are recognised by a pattern, so they only count against the hard limit:
        # one formula such as "F1 = 2PR / (P + R)" in a tier-1 hint is not a solution.
        if len(code) + (unfenced := len(unfenced_code_lines(text))) > MAX_CODE_LINES:
            n_code += unfenced
        if n_code > limit:
            reasons.append(f"{n_code} lines of code (tier {tier} allows at most {limit})")
        defs = find_definitions(text)
        if defs:
            reasons.append(f"complete function/class definition: {defs[0]}")
        if repeats(text, earlier):
            reasons.append("repeats an earlier hint almost word for word")
    if allowed_ids is not None and (bad := unknown_citations(text, allowed_ids)):
        reasons.append(f"cites passages that were not retrieved: {', '.join(bad)}")
    return CheckResult(passed=not reasons, code_lines=n_code, limit=limit, reasons=reasons)


CODE_PENDING = "*… code, shown once the output check has passed …*"


def streaming_view(text: str, tier: int) -> str:
    """What may be shown while a reply is still being written (token by token).

    Tier 0 (plain answers) streams everything. In tiered mode the prose streams, but code blocks and
    function or class definitions stay hidden until the whole reply has passed the output check.
    """
    if not tier:
        return text
    out, inside = [], False
    for line in text.splitlines():
        if FENCE_RE.match(line):
            if not inside:
                out.append(CODE_PENDING)
            inside = not inside
        elif not inside:
            if DEF_START_RE.match(line) and "(" in line and ")" not in line:
                line = ""  # a signature still being written
            out.append(line)
    return _drop_definitions("\n".join(out))


def redact_code(text: str) -> str:
    """Last-resort fallback: drop fenced code blocks and complete definitions so no solution leaks."""
    out, inside = [], False
    for line in text.splitlines():
        if FENCE_RE.match(line):
            if not inside:
                out.append("*[code removed by the output check: ask for more hints or try writing it yourself]*")
            inside = not inside
            continue
        if not inside:
            out.append(line)
    text = "\n".join(out)
    if find_definitions(text):
        text = _drop_definitions(text)
    if len(unfenced_code_lines(text)) > MAX_CODE_LINES:
        text = "\n".join(ln for ln in text.splitlines() if not CODE_LINE_RE.match(ln))
    return text


def strip_unknown_citations(text: str, allowed_ids: list[str]) -> str:
    return CITE_RE.sub(lambda m: m.group(0) if m.group(1) in set(allowed_ids) else "", text)
