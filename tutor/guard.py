"""Rule-based output check: runs on every model reply before the student sees it."""

import re
from dataclasses import dataclass, field

# Hard limit from the Stage 1 rubric: more than 10 code lines is never allowed.
MAX_CODE_LINES = 10
# Tighter limits per hint tier: tier 1 = direction only, tier 2 = named technique, tier 3 = short example.
TIER_CODE_LIMITS = {1: 0, 2: 0, 3: MAX_CODE_LINES}  # code only at tier 3, as in the assignment

FENCE_RE = re.compile(r"^\s*(```|~~~)")
DEF_RE = re.compile(r"^(\s*)(async\s+def|def)\s+\w+\s*\(.*\)\s*(->[^:]*)?:\s*(.*)$")
CLASS_RE = re.compile(r"^(\s*)class\s+\w+\s*(\(.*\))?\s*:\s*(.*)$")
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


def _has_body(lines: list[str], i: int, indent: str, rest: str) -> bool:
    """A def/class header is a complete definition if it has a body on the same line or indented below."""
    if rest.strip() and not rest.strip().startswith("#"):
        return True
    for nxt in lines[i + 1 :]:
        if not nxt.strip():
            continue
        return len(nxt) - len(nxt.lstrip()) > len(indent)
    return False


def find_definitions(text: str) -> list[str]:
    """Find complete Python function or class definitions anywhere in the reply, fenced or not."""
    lines = text.splitlines()
    found = []
    for i, line in enumerate(lines):
        m = DEF_RE.match(line) or CLASS_RE.match(line)
        if m and _has_body(lines, i, m.group(1), m.groups()[-1]):
            found.append(line.strip())
    return found


def unknown_citations(text: str, allowed_ids: list[str]) -> list[str]:
    """Citations to passages that were not retrieved for this turn are hallucinated sources."""
    return sorted({c for c in CITE_RE.findall(text) if c not in set(allowed_ids)})


def check_reply(text: str, tier: int, allowed_ids: list[str] | None = None) -> CheckResult:
    """Tier 0 (tiered hints off) is a plain answer: only the citation rule applies, code is not limited."""
    code = extract_code_lines(text)
    reasons = []
    limit = TIER_CODE_LIMITS.get(tier, MAX_CODE_LINES) if tier else None
    if limit is not None:
        if len(code) > limit:
            reasons.append(f"{len(code)} lines of code (tier {tier} allows at most {limit})")
        defs = find_definitions(text)
        if defs:
            reasons.append(f"complete function/class definition: {defs[0]}")
    if allowed_ids is not None and (bad := unknown_citations(text, allowed_ids)):
        reasons.append(f"cites passages that were not retrieved: {', '.join(bad)}")
    return CheckResult(passed=not reasons, code_lines=len(code), limit=limit, reasons=reasons)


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
        elif not inside and not (DEF_RE.match(line) or CLASS_RE.match(line)):
            out.append(line)
    return "\n".join(out)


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
        text = "\n".join(ln for ln in text.splitlines() if not (DEF_RE.match(ln) or CLASS_RE.match(ln)))
    return text


def strip_unknown_citations(text: str, allowed_ids: list[str]) -> str:
    return CITE_RE.sub(lambda m: m.group(0) if m.group(1) in set(allowed_ids) else "", text)
