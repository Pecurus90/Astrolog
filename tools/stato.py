"""Project state at every session start (SessionStart hook, ADR 0054 point 4: red first): CI,
Nightly as a report, Issues, alerts, open step, what waits for Design, unsaved changes;
offline it says so."""

import datetime as dt
import json
import os
import re
import subprocess
import sys
from collections.abc import Callable

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import piano

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# GitHub may skip a cron without telling: a nightly older than this is stopped, not green.
NIGHTLY_STALE_H = 36
QUEUE = "handoff/per-design.md"
# ADR 0054 point 4: red first is the push build; the night reports, it does not stop the plan
RULE = "Se qualcosa qui e' rosso, il lavoro di oggi e' quello; la Nightly no (ADR 0054 punto 4)."
REPORT = " (rapporto: entra nel piano, non lo ferma)"

type Run = Callable[[list[str]], str]


def _gh(args: list[str]) -> str:
    done = subprocess.run(
        ["gh", *args], capture_output=True, encoding="utf-8", cwd=ROOT, timeout=15, check=True
    )
    return done.stdout


def _hours(stamp: str, now: dt.datetime) -> int:
    return int(
        (now - dt.datetime.fromisoformat(stamp.replace("Z", "+00:00"))).total_seconds() // 3600
    )


def _runs(run: Run, workflow: str) -> list[dict]:
    fields = "conclusion,status,createdAt"
    args = ["run", "list", "--workflow", workflow, "--limit", "30", "--json", fields]
    if workflow == "AstroLog":
        args += ["--branch", "main"]
    return json.loads(run(args))


def _last_green(runs: list[dict]) -> dict | None:
    return next((r for r in runs if r["conclusion"] == "success"), None)


def _ci_line(runs: list[dict], now: dt.datetime) -> str:
    done = [r for r in runs if r["status"] == "completed"]
    if runs and runs[0]["status"] != "completed":
        before = "verde" if done and done[0]["conclusion"] == "success" else "ROSSA"
        return f"CI di main: in corso (prima {before})"
    if not runs:
        return "CI di main: mai corsa"
    if done[0]["conclusion"] == "success":
        return "CI di main: verde"
    green = _last_green(done)
    since = f"da {_hours(green['createdAt'], now)} h" if green else "da sempre"
    return f"CI di main: ROSSA {since}"


def _nightly_line(runs: list[dict], now: dt.datetime) -> str:
    if not runs:
        return "Nightly: mai corsa"
    last = runs[0]
    age = _hours(last["createdAt"], now)
    if age > NIGHTLY_STALE_H:
        return f"Nightly: FERMA, ultima corsa {age} h fa{REPORT}"
    if last["status"] != "completed":
        done = [r for r in runs if r["status"] == "completed"]
        before = "verde" if done and done[0]["conclusion"] == "success" else "ROSSA"
        return f"Nightly: in corso (prima {before}){REPORT}"
    if last["conclusion"] == "success":
        return f"Nightly: verde (ultima {age} h fa)"
    green = _last_green(runs)
    since = f"ultima verde {_hours(green['createdAt'], now)} h fa" if green else "mai verde"
    return f"Nightly: ROSSA, {since}{REPORT}"


def _issues_line(issues: list[dict], now: dt.datetime) -> str:
    oldest: dict[str, int] = {}
    count: dict[str, int] = {}
    for issue in issues:
        for label in issue["labels"] or [{"name": "senza etichetta"}]:
            name = label["name"]
            count[name] = count.get(name, 0) + 1
            oldest[name] = max(oldest.get(name, 0), _hours(issue["createdAt"], now))
    if not count:
        return "Issue aperte: nessuna"
    parts = [f"{n} {count[n]} (la piu' vecchia {oldest[n] // 24} g)" for n in sorted(count)]
    return "Issue aperte: " + ", ".join(parts)


def count_pages(out: str) -> int:
    """`gh api --paginate --jq length` prints one count per page; a plain list counts itself."""
    try:
        value = json.loads(out)
        return len(value) if isinstance(value, list) else int(value)
    except ValueError:
        return sum(int(x) for x in out.split())


_FAILED = (OSError, subprocess.SubprocessError, ValueError)


def _alerts(run: Run, kind: str) -> str:
    path = f"repos/{{owner}}/{{repo}}/{kind}/alerts?state=open&per_page=100"
    try:
        return str(count_pages(run(["api", "--paginate", path, "--jq", "length"])))
    except _FAILED:  # feature off or token without scope: unknown, not zero
        return "non so"


def _proposals_line(run: Run, now: dt.datetime) -> str:
    # patch and minor merge by themselves (ADR 0040): one still open is a major, a defect
    args = ["pr", "list", "--state", "open", "--app", "dependabot", "--limit", "1000"]
    args += ["--json", "createdAt"]
    try:
        prs = json.loads(run(args))
    except _FAILED:
        return "Proposte di Dependabot aperte: non so"
    if not prs:
        return "Proposte di Dependabot aperte: nessuna"
    oldest = max(_hours(p["createdAt"], now) for p in prs) // 24
    return f"Proposte di Dependabot aperte: {len(prs)} (la piu' vecchia {oldest} g)"


def github_lines(run: Run, now: dt.datetime) -> list[str]:
    """Each line stands alone: one failing call says 'non so', never hides a red already read."""
    try:
        lines = [_ci_line(_runs(run, "AstroLog"), now)]
    except _FAILED:
        return ["GitHub non raggiungibile: stato da controllare a mano"]
    try:
        lines.append(_nightly_line(_runs(run, "Nightly"), now))
    except _FAILED:
        lines.append("Nightly: non so")
    try:
        args = ["issue", "list", "--state", "open", "--limit", "1000", "--json", "labels,createdAt"]
        lines.append(_issues_line(json.loads(run(args)), now))
    except _FAILED:
        lines.append("Issue aperte: non so")
    lines.append(_proposals_line(run, now))
    dependabot, codeql = _alerts(run, "dependabot"), _alerts(run, "code-scanning")
    lines.append(f"Avvisi di sicurezza: Dependabot {dependabot}, CodeQL {codeql}")
    return lines


def _plan_line() -> str:
    with open(os.path.join(ROOT, piano.PATH), encoding="utf-8") as h:
        plan = json.load(h)
    return "\n".join(piano.next_lines(plan))


def _dirty_line() -> str:
    try:
        out = subprocess.run(
            ["git", "status", "--porcelain"], capture_output=True, encoding="utf-8", cwd=ROOT,
            timeout=15, check=True,
        ).stdout  # fmt: skip
    except (OSError, subprocess.SubprocessError):
        return "Modifiche non salvate: non so"
    n = len(out.splitlines())
    return f"Modifiche non salvate: {n} file" + (" (un lavoro in volo: si chiede)" if n else "")


def design_lines(queue: str, last_delivery: str, dirty: bool) -> list[str]:
    """What waits to be given to Design, and whether a delivery under handoff/design is new."""
    to_give = len(re.findall(r"^- \[da dare\]", queue, re.M))
    given = len(re.findall(r"^- \[data\b", queue, re.M))
    first = "Per Design: niente da dare"
    if to_give or given:
        first = f"Per Design: {to_give} voci da dare, {given} data in attesa della consegna"
        first += f" ({QUEUE})"
    match = re.search(r"^Consegna controllata: ([0-9a-f]{7,40})\b", queue, re.M)
    checked = match[1] if match else ""
    if not checked and re.search(r"^Consegna controllata:", queue, re.M):
        return [first, f"Consegna di Design: la riga Consegna controllata di {QUEUE}"
                " non porta l'hash della consegna"]  # fmt: skip
    same = bool(checked and last_delivery) and (
        last_delivery.startswith(checked) or checked.startswith(last_delivery)
    )
    second = "Consegna di Design: " + (
        "nessuna nuova" if same and not dirty else "NUOVA, da controllare voce per voce"
    )
    return [first, second]


def _git(args: list[str]) -> str:
    done = subprocess.run(
        ["git", *args], capture_output=True, encoding="utf-8", cwd=ROOT, timeout=15, check=True
    )
    return done.stdout.strip()


DELIVERY = re.compile(
    r"^([0-9a-f]{7,40}) docs\((?:design|handoff)\): (?:Design (?:delivery|export)|install) v\d",
    re.M,
)


def last_delivery(log: str) -> str:
    """Newest Design delivery in `git log --format='%h %s'`; our own fixes there do not count."""
    match = DELIVERY.search(log)
    return match[1] if match else ""


def _design_lines() -> list[str]:
    try:
        with open(os.path.join(ROOT, QUEUE), encoding="utf-8") as h:
            queue = h.read()
        last = last_delivery(_git(["log", "--format=%h %s", "--", "handoff/design"]))
        dirty = bool(_git(["status", "--porcelain", "--", "handoff/design"]))
    except (OSError, subprocess.SubprocessError):
        return [f"Per Design: non so ({QUEUE} o git illeggibili)"]
    return design_lines(queue, last, dirty)


def report(run: Run, now: dt.datetime) -> str:
    head = ["Stato di AstroLog:", *github_lines(run, now), _plan_line(), *_design_lines()]
    return "\n".join([*head, _dirty_line(), RULE])


if __name__ == "__main__":
    print(report(_gh, dt.datetime.now(dt.UTC)))
