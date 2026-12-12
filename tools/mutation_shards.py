"""Mutant-name patterns for one nightly mutation shard: the whole backend in one job overruns the
runner's limit. The last shard is computed, so a new module is never left out of the mutation."""

import fnmatch
import json
import re
import sys
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from typing import TextIO

PACKAGE = Path(__file__).resolve().parent.parent / "backend" / "astrolog"
# Score per shard of a complete night; the night fails only below it.
REFERENCE = Path(__file__).resolve().parent / "mutation_reference.json"
FRONTEND = "frontend"
FRONTEND_DIR = PACKAGE.parent.parent / "frontend"
# ~13 mutants a minute on the runner: 10 parts end well under the 160-minute stop.
FRONTEND_SHARDS = 10
DICTIONARY = re.compile(r"[a-z]{2}(-[a-z]+)?\.ts")  # i18n/it-meteo.ts; not index.ts, the logic

# mutmut 3 and Stryker statuses, others not run; invalid and ignored outside score, not "not run":
# https://stryker-mutator.io/docs/mutation-testing-elements/mutant-states-and-metrics/
DETECTED = {"killed", "timeout", "segfault", "caught by type check", "Killed", "Timeout"}
MISSED = {"survived", "no tests", "suspicious", "Survived", "NoCoverage"}
INVALID_OR_IGNORED = {"skipped", "RuntimeError", "CompileError", "Ignored"}

# Split by package; anything these miss falls into the computed rest shard.
FIXED = {
    "api": ["astrolog.api.*"],
    # a-m in one job overran its 120 minutes: 737 mutants never reached (night of 15/11/2026)
    "spine-a-f": ["astrolog.spine.[_a-f]*"],
    "spine-g-m": ["astrolog.spine.[g-m]*"],
    "spine-n-z": ["astrolog.spine.[n-z]*"],
}
REST = "rest"
# rest in one job: 9695 of 20763 mutants not run, ~7 a minute in the pipeline tail (#87)
REST_PARTS = 6
REST_SHARDS = [f"{REST}-{k}" for k in range(REST_PARTS)]
FILTER = "--filter"
ONLY_MUTATE = "--only-mutate"
REOPEN = "--reopen"
DROP_BROKEN = "--drop-broken"
DROP_TIMEOUTS = "--drop-timeouts"
REMEMBER = "--remember"
KNOWN = "known-"
MUTANT = re.compile(r"\S+__mutmut_\d+")
# mutmut exit codes of a final verdict (mutmut/stats.py): killed, skipped, timeout, type check
FINAL = {1, 3, 34, 36, 37, 24, -24, 152, 255, -9, -11}


def names_of(path: Path, package: Path) -> list[str]:
    """Dotted names as mutmut writes them; a package's `__init__` both ways, since mutmut drops
    it from some names and not others."""
    parts = path.relative_to(package.parent).with_suffix("").parts
    return [".".join(parts)] + ([".".join(parts[:-1])] if parts[-1] == "__init__" else [])


def modules(package: Path = PACKAGE) -> list[str]:
    return [name for path in sorted(package.rglob("*.py")) for name in names_of(path, package)]


def probes(module: str) -> list[str]:
    """One mutant name per kind mutmut makes in `module`: a function and a method."""
    return [f"{module}.x_f__mutmut_1", f"{module}.x\u01c1C\u01c1m__mutmut_1"]


def matches(name: str, patterns: list[str]) -> bool:
    return any(fnmatch.fnmatchcase(name, p) for p in patterns)


def cut(items: list[list[str]], sizes: list[int], parts: int) -> list[list[str]]:
    """Items in order, cut in `parts` runs of near equal total size."""
    table: list[list[str]] = [[] for _ in range(parts)]
    total = max(sum(sizes), 1)
    done = 0
    for item, size in zip(items, sizes, strict=True):
        table[min(done * parts // total, parts - 1)].extend(item)
        done += size
    return table


def shards(package: Path = PACKAGE, parts: int = REST_PARTS) -> dict[str, list[str]]:
    """Refuses a fixed pattern that matches no module, or a rest part without one: mutmut would
    run nothing and stay green. The rest goes file by file into parts cut by size."""
    names = [name for m in modules(package) for name in probes(m)]
    for shard, patterns in FIXED.items():
        for pattern in patterns:
            if not any(fnmatch.fnmatchcase(name, pattern) for name in names):
                raise ValueError(f"shard {shard}: pattern {pattern} matches no module")
    fixed = [p for patterns in FIXED.values() for p in patterns]
    rest, sizes = [], []
    for path in sorted(package.rglob("*.py")):
        own = [
            f"{m}.x*"
            for m in names_of(path, package)
            if not all(matches(name, fixed) for name in probes(m))
        ]
        if own:
            rest.append(own)
            sizes.append(path.stat().st_size)
    table = cut(rest, sizes, parts)
    for k, patterns in enumerate(table):
        if not patterns:
            raise ValueError(f"shard {REST}-{k}: no patterns, the job would run nothing")
    return {**FIXED, **{f"{REST}-{k}": patterns for k, patterns in enumerate(table)}}


@dataclass
class Report:
    lines: list[str]
    owned: int
    total: int
    orphans: list[str]
    statuses: Counter[str] = field(default_factory=Counter)


def own_results(lines: TextIO, shard: str, table: dict[str, list[str]]) -> Report:
    """Reads `mutmut results --all true`: keeps this shard's mutants not killed, unrun ones
    included, so a shard cut short shows what it never tried; a line naming no mutant passes."""
    report = Report([], 0, 0, [])
    for line in lines:
        name, _, status = line.strip().partition(": ")
        mutant = MUTANT.fullmatch(name) is not None
        if mutant:
            report.total += 1
            if not any(matches(name, patterns) for patterns in table.values()):
                report.orphans.append(line.rstrip("\n"))
            if not matches(name, table[shard]):
                continue
            report.owned += 1
            report.statuses[status] += 1
        if not mutant or status != "killed":
            report.lines.append(line.rstrip("\n"))
    return report


def filter_results(
    shard: str, table: dict[str, list[str]], stdin: TextIO
) -> tuple[int, Counter[str]]:
    """Refuses a report where the shard owns no mutant (mutmut's names no longer match the
    patterns) and, in the rest parts alone, one with mutants no shard ever runs."""
    report = own_results(stdin, shard, table)
    sys.stdout.writelines(f"{line}\n" for line in report.lines)
    sys.stderr.write(f"shard {shard}: {report.owned} of {report.total} mutants are its own\n")
    failed = not report.owned
    if shard.startswith(f"{REST}-") and report.orphans:
        sys.stdout.writelines(f"{line}\n" for line in report.orphans)
        sys.stderr.write(f"shard {shard}: {len(report.orphans)} mutants belong to no shard\n")
        failed = True
    return (1 if failed else 0), report.statuses


def files(shard: str, table: dict[str, list[str]], package: Path = PACKAGE) -> list[str]:
    """The shard's source files as mutmut walks them; a file goes to the first shard owning one
    of its names (spine/__init__ has one in two)."""
    own = []
    for path in sorted(package.rglob("*.py")):
        names = [n for m in names_of(path, package) for n in probes(m)]
        owner = next((s for s, p in table.items() if any(matches(n, p) for n in names)), None)
        if owner == shard:
            own.append(path.relative_to(package.parent).as_posix())
    return own


def only_mutate(shard: str, pyproject: Path) -> int:
    """Restricts mutmut to the shard's files: run without names, it then tries only the mutants
    without a verdict, so a tail cut at 120 minutes runs the next night (#87)."""
    return extend_mutmut(pyproject, {"only_mutate": files(shard, shards())})


def extend_mutmut(pyproject: Path, settings: dict[str, list[str]]) -> int:
    """Adds keys to the single [tool.mutmut] of a CI checkout; refuses one already set."""
    text = pyproject.read_text(encoding="utf-8")
    header = "[tool.mutmut]\n"
    if text.count(header) != 1 or any(f"\n{key}" in text for key in settings):
        sys.stderr.write(f"{pyproject}: no single [tool.mutmut], or {list(settings)} already set\n")
        return 1
    lines = "".join(f"{key} = {json.dumps(value)}\n" for key, value in settings.items())
    pyproject.write_text(text.replace(header, header + lines), encoding="utf-8")
    return 0


def reopen(mutants: Path, own: list[str]) -> int:
    """Survivors and mutants without tests back to unchecked, so a new test can kill them; the
    killed stay killed until mutmut resets their changed function. Not while some never ran:
    reopened survivors would take the night before the tail (#87). Only the shard's `own` files:
    a cache keeps metas of files mutmut no longer walks there, never run for ever."""
    paths = [mutants / f"{f}.meta" for f in own]
    metas = {m: json.loads(m.read_text(encoding="utf-8")) for m in paths if m.is_file()}
    unrun = sum(code is None for d in metas.values() for code in d["exit_code_by_key"].values())
    if unrun:
        sys.stderr.write(f"{mutants}: {unrun} mutants never run: survivors wait\n")
        return 0
    reopened = 0
    for meta, data in metas.items():
        codes = data["exit_code_by_key"]
        for key, code in codes.items():
            if code is not None and code not in FINAL:
                codes[key] = None
                reopened += 1
        meta.write_text(json.dumps(data, indent=4), encoding="utf-8")
    sys.stderr.write(f"{mutants}: {reopened} mutants without a final verdict reopened\n")
    return 0


def frontend_shards(frontend: Path = FRONTEND_DIR) -> list[list[str]]:
    """Sources by path, cut in runs of near equal size; translation tables left out: text, a
    mutant per string no test kills. Refuses an empty part: Stryker would run nothing."""
    files = sorted(
        p.relative_to(frontend).as_posix()
        for p in (frontend / "src").rglob("*")
        if p.suffix in (".ts", ".tsx")
        and not p.name.endswith(".d.ts")
        and not (p.parent.name == "i18n" and DICTIONARY.fullmatch(p.name))
    )
    sizes = [(frontend / f).stat().st_size for f in files]
    table = cut([[f] for f in files], sizes, FRONTEND_SHARDS)
    if not all(table):
        raise ValueError("a frontend part holds no file")
    return table


def stryker_statuses(paths: list[str], parts: list[list[str]]) -> Counter[str]:
    """Statuses of the mutants in Stryker JSON reports (mutation-testing-report-schema), only of
    the files `stryker-<part>.json` mutates: the incremental cache keeps an older split's files."""
    statuses: Counter[str] = Counter()
    left_out = 0
    for path in paths:
        part = re.fullmatch(rf"(?:{KNOWN})?stryker-(\d+)\.json", Path(path).name)
        if part is None:
            raise ValueError(f"{path}: not a stryker-<part>.json report")
        own = set(parts[int(part[1])])
        files = json.loads(Path(path).read_text(encoding="utf-8"))["files"].items()
        for name, f in files:
            if name in own:
                statuses.update(m["status"] for m in f["mutants"])
            else:
                left_out += len(f["mutants"])
    sys.stderr.write(f"shard {FRONTEND}: {left_out} mutants of files outside their part left out\n")
    return statuses


def remember(report: Path) -> int:
    """Stryker cut by the time cap leaves unreached mutants out of its report, mostly known
    survivors: the score rose for nothing and fell the night they ran (Nightly 45107602197).
    `known-<report>` keeps every mutant's last verdict across nights; the score reads it."""
    known = report.with_name(f"{KNOWN}{report.name}")
    data = json.loads(report.read_text(encoding="utf-8"))
    last = json.loads(known.read_text(encoding="utf-8"))["files"] if known.exists() else {}
    kept = 0
    for name, f in data["files"].items():
        unreached = not_reached(f, last.get(name))
        f["mutants"] += unreached
        kept += len(unreached)
    known.write_text(json.dumps(data), encoding="utf-8")
    sys.stderr.write(f"{report}: {kept} mutants not reached tonight keep their last verdict\n")
    return 0


def not_reached(tonight: dict, last: dict | None) -> list[dict]:
    """Same source, same mutants: one missing tonight was not reached; in a changed file it may
    be deleted code, so a changed file keeps only tonight's."""
    if last is None or last.get("source") != tonight.get("source"):
        return []
    seen = {mutant_key(m) for m in tonight["mutants"]}
    return [m for m in last["mutants"] if mutant_key(m) not in seen]


def mutant_key(mutant: dict) -> str:
    """What names a Stryker mutant across nights; its id is renumbered every run."""
    return json.dumps([mutant["mutatorName"], mutant.get("replacement"), mutant["location"]])


def frontend(argv: list[str], reference: Path, parts: list[list[str]] | None = None) -> int:
    """`frontend <part>` prints its files for `--mutate`; `frontend --filter <report>...` scores
    every part together, so a file moving between parts never moves the score."""
    if argv[:1] == [DROP_TIMEOUTS] and len(argv) == 2:
        return drop_timeouts(Path(argv[1]))
    if argv[:1] == [REMEMBER] and len(argv) == 2:
        return remember(Path(argv[1]))
    if argv[:1] == [FILTER]:
        paths = argv[1:]
        if len(paths) != FRONTEND_SHARDS:
            sys.stderr.write(f"shard {FRONTEND}: {len(paths)} of {FRONTEND_SHARDS} shard reports\n")
            return 1
        statuses = stryker_statuses(paths, parts or frontend_shards())
        if not statuses.total():
            sys.stderr.write(f"shard {FRONTEND}: the reports hold no mutant\n")
            return 1
        report_score(FRONTEND, statuses, reference)
        return 0
    if len(argv) != 1 or argv[0] not in [str(k) for k in range(FRONTEND_SHARDS)]:
        sys.stderr.write(f"usage: mutation_shards.py {FRONTEND} {{0..{FRONTEND_SHARDS - 1}}}\n")
        return 2
    sys.stdout.write(",".join(frontend_shards()[int(argv[0])]) + "\n")
    return 0


def drop_timeouts(report: Path) -> int:
    """Incremental Stryker reuses a Timeout, one cut by a crowded runner too: dropped from the
    cache, the mutant is new again and tonight's run gives it a verdict."""
    if not report.exists():
        sys.stderr.write(f"{report}: no report, no Timeout to drop\n")
        return 0
    data = json.loads(report.read_text(encoding="utf-8"))
    dropped = 0
    for f in data["files"].values():
        kept = [m for m in f["mutants"] if m["status"] != "Timeout"]
        dropped += len(f["mutants"]) - len(kept)
        f["mutants"] = kept
    report.write_text(json.dumps(data), encoding="utf-8")
    sys.stderr.write(f"{report}: {dropped} Timeout dropped\n")
    return 0


def rest_score(paths: list[str], reference: Path) -> int:
    """`rest --filter <results-rest-k.txt>...` scores every rest part together: parts are cut by
    size, a file moving between them never moves the score. Only each part's own mutants count."""
    if len(paths) != REST_PARTS:
        sys.stderr.write(f"shard {REST}: {len(paths)} of {REST_PARTS} part reports\n")
        return 1
    table = shards()
    statuses: Counter[str] = Counter()
    for path in paths:
        part = re.fullmatch(rf"results-({REST}-\d+)\.txt", Path(path).name)
        if part is None or part[1] not in table:
            sys.stderr.write(f"{path}: not a results-{REST}-<part>.txt report\n")
            return 1
        with Path(path).open(encoding="utf-8") as lines:
            statuses += own_results(lines, part[1], table).statuses
    report_score(REST, statuses, reference)
    return 0


def report_score(shard: str, statuses: Counter[str], reference: Path) -> None:
    """Says the score against the saved one, never fails on it (ADR 0054: a trend, not a gate);
    a night cut short counts what it ran."""
    detected = sum(n for s, n in statuses.items() if s in DETECTED)
    checked = detected + sum(n for s, n in statuses.items() if s in MISSED)
    score = detected / checked if checked else 0.0
    invalid_or_ignored = sum(n for s, n in statuses.items() if s in INVALID_OR_IGNORED)
    not_run = statuses.total() - checked - invalid_or_ignored
    sys.stderr.write(
        f"shard {shard}: score {score:.4f} ({detected} of {checked} detected, {not_run} not run,"
        f" {invalid_or_ignored} invalid or ignored)\n"
    )
    saved = json.loads(reference.read_text(encoding="utf-8")).get(shard)
    if saved is None:
        sys.stderr.write(f"shard {shard}: no reference yet\n")
    elif round(score, 4) > saved:
        sys.stderr.write(f"shard {shard}: raise the reference to {score:.4f}\n")
    elif round(score, 4) < saved:
        sys.stderr.write(f"shard {shard}: under the reference {saved:.4f}\n")


def drop_broken(mutants: Path) -> int:
    """mutmut writes a .meta by truncating first: a run stopped mid-write leaves it unreadable and
    every later `mutmut` dies on it. Drops it with its module, so the next run mutates it again."""
    broken = 0
    for meta in mutants.rglob("*.py.meta"):
        try:
            json.loads(meta.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, UnicodeDecodeError):
            meta.unlink()
            meta.with_suffix("").unlink(missing_ok=True)
            broken += 1
    sys.stderr.write(f"{mutants}: {broken} broken .meta dropped\n")
    return 0


def main(
    argv: list[str],
    stdin: TextIO = sys.stdin,
    reference: Path = REFERENCE,
    parts: list[list[str]] | None = None,
) -> int:
    if argv[1:2] == [FRONTEND]:
        return frontend(argv[2:], reference, parts)
    if argv[1:3] == [REST, FILTER]:
        return rest_score(argv[3:], reference)
    if argv[1:2] == [DROP_BROKEN] and len(argv) == 3:
        return drop_broken(Path(argv[2]))
    names = [*FIXED, *REST_SHARDS]
    if len(argv) == 4 and argv[1] in names and argv[2] == REOPEN:
        return reopen(Path(argv[3]), files(argv[1], shards()))
    if len(argv) == 4 and argv[1] in names and argv[2] == ONLY_MUTATE:
        return only_mutate(argv[1], Path(argv[3]))
    if len(argv) not in (2, 3) or argv[1] not in names or argv[2:] not in ([], [FILTER]):
        sys.stderr.write(f"usage: mutation_shards.py {{{','.join(names)}}} [{FILTER}]\n")
        return 2
    table = shards()
    if argv[2:]:
        code, statuses = filter_results(argv[1], table, stdin)
        report_score(argv[1], statuses, reference)
        return code
    sys.stdout.write(" ".join(table[argv[1]]) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
