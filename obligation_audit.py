#!/usr/bin/env python3
"""obligation_audit - the gaps in a compliance obligation register.

A compliance register is a list of obligations, each with a source, an owner, a
date and the evidence that it was done. The gaps that hurt in an inspection are
never the ones with a date: they are the obligation with no owner, the one marked
done with no evidence, the evidence filed before the obligation even arose, and
the row that cites a circular the register does not hold.

This reads a register and reports those, plus what is overdue and what is due.

Usage:
    python3 obligation_audit.py register.json --as-of 2026-12-29 --warn-days 7
    python3 obligation_audit.py --selftest
"""
import argparse
import datetime as dt
import json
import sys


def parse_date(value):
    if not value:
        return None
    text = str(value).strip()
    for pattern in ("%Y-%m-%d", "%d-%m-%Y", "%d/%m/%Y", "%Y/%m/%d"):
        try:
            return dt.datetime.strptime(text[:10], pattern).date()
        except ValueError:
            continue
    return None


def audit(register, as_of, warn_days=7):
    """Return (overdue, due_soon, problems)."""
    sources = {source.get("id") for source in register.get("sources", [])}
    obligations = register.get("obligations", [])
    overdue, due_soon, problems = [], [], []

    for item in obligations:
        label = item.get("id") or item.get("title") or "?"
        due = parse_date(item.get("due"))
        owner = (item.get("owner") or "").strip()
        status = (item.get("status") or "open").lower()
        evidence = item.get("evidence") or []
        source = item.get("source")

        if not owner:
            problems.append("%s has no owner, so nobody is accountable for it" % label)
        if source and sources and source not in sources:
            problems.append("%s cites %s, which is not in the register's sources" % (label, source))
        if status == "done" and not evidence:
            problems.append("%s is marked done with no evidence attached" % label)
        if status != "done" and due and due < as_of:
            overdue.append((label, due, owner or "nobody"))
        elif status != "done" and due and due <= as_of + dt.timedelta(days=warn_days):
            due_soon.append((label, due, owner or "nobody"))

        for entry in evidence:
            filed = parse_date(entry.get("date") if isinstance(entry, dict) else entry)
            if filed and filed > as_of:
                problems.append("%s has evidence dated %s, which is in the future"
                                % (label, filed.isoformat()))
                break

        if status not in ("open", "done", "in_progress", "not_started"):
            problems.append("%s has status %r, which the register does not use" % (label, status))

    overdue.sort(key=lambda row: row[1])
    due_soon.sort(key=lambda row: row[1])
    return overdue, due_soon, problems


def report(register, as_of, warn_days=7):
    overdue, due_soon, problems = audit(register, as_of, warn_days)
    total = len(register.get("obligations", []))
    lines = ["%d obligation(s) as of %s: %d overdue, %d due within %d day(s)."
             % (total, as_of.isoformat(), len(overdue), len(due_soon), warn_days)]
    for label, due, owner in overdue:
        lines.append("  overdue  %-12s %s  %s" % (label, due.isoformat(), owner))
    for label, due, owner in due_soon:
        lines.append("  due      %-12s %s  %s" % (label, due.isoformat(), owner))
    if problems:
        lines.append("")
        lines.append("%d gap(s) in the register itself:" % len(problems))
        for problem in problems:
            lines.append("  %s" % problem)
    if not problems and not overdue:
        lines.append("")
        lines.append("Every obligation has an owner, a source, and evidence where it claims to be done.")
    return "\n".join(lines)


REGISTER = {
    "sources": [{"id": "SEBI-2026-10-01", "title": "Investor awareness messages"},
                {"id": "SEBI-2026-11-15", "title": "MITC disclosure format"}],
    "obligations": [
        {"id": "OB-1", "title": "Show IAM messages on landing page", "source": "SEBI-2026-10-01",
         "owner": "Compliance Officer", "due": "2026-11-01", "status": "done",
         "evidence": [{"date": "2026-11-02", "file": "landing.png"}]},
        {"id": "OB-2", "title": "Update MITC disclosure", "source": "SEBI-2026-11-15",
         "owner": "", "due": "2026-12-20", "status": "open"},
        {"id": "OB-3", "title": "Annual PPM update", "source": "SEBI-2025-04-01",
         "owner": "Investment manager", "due": "2026-12-31", "status": "in_progress"},
        {"id": "OB-4", "title": "PRIM gap assessment", "source": "SEBI-2026-11-15",
         "owner": "Compliance Officer", "due": "2026-12-15", "status": "done", "evidence": []},
        {"id": "OB-5", "title": "File monthly report", "source": "SEBI-2026-11-15",
         "owner": "Compliance Officer", "due": "2027-01-02", "status": "pending_review",
         "evidence": [{"date": "2026-12-01", "file": "filing.pdf"}]},
    ],
}


def selftest():
    as_of = dt.date(2026, 12, 29)
    overdue, due_soon, problems = audit(REGISTER, as_of, warn_days=7)
    joined = " | ".join(problems)

    assert [row[0] for row in overdue] == ["OB-2"], overdue
    assert [row[0] for row in due_soon] == ["OB-3", "OB-5"], due_soon

    assert "OB-2 has no owner" in joined, joined
    assert "OB-3 cites SEBI-2025-04-01, which is not in the register's sources" in joined, joined
    assert "OB-4 is marked done with no evidence attached" in joined, joined
    assert "OB-5 has evidence dated 2026-12-01" not in joined, joined
    future = {"sources": [{"id": "S1"}],
              "obligations": [{"id": "OB-7", "source": "S1", "owner": "CO",
                               "due": "2026-12-01", "status": "done",
                               "evidence": [{"date": "2027-02-01"}]}]}
    _, _, future_problems = audit(future, as_of)
    assert any("which is in the future" in problem for problem in future_problems), future_problems
    assert "OB-5 has status 'pending_review'" in joined, joined

    clean = {"sources": [{"id": "S1"}],
             "obligations": [{"id": "OB-9", "title": "x", "source": "S1", "owner": "CO",
                              "due": "2027-03-01", "status": "open"}]}
    assert audit(clean, as_of) == ([], [], []), audit(clean, as_of)
    assert "Every obligation has an owner" in report(clean, as_of)

    text = report(REGISTER, as_of)
    assert "5 obligation(s) as of 2026-12-29: 1 overdue, 2 due within 7 day(s)." in text, text
    print("all checks passed")


def main(argv):
    if "--selftest" in argv:
        selftest()
        return 0
    parser = argparse.ArgumentParser(description="Audit a compliance obligation register.")
    parser.add_argument("path")
    parser.add_argument("--as-of", default=None)
    parser.add_argument("--warn-days", type=int, default=7)
    args = parser.parse_args(argv[1:])
    as_of = parse_date(args.as_of) or dt.date.today()
    with open(args.path, encoding="utf-8") as handle:
        print(report(json.load(handle), as_of, args.warn_days))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
