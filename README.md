# obligation_audit

The gaps in a compliance obligation register.

A register is a list of obligations, each with a source, an owner, a date and the
evidence that it was done. The rows that hurt in an inspection are rarely the
ones with a date: they are the obligation with no owner, the one marked done with
no evidence, the row citing a circular the register does not hold, and the status
someone typed that nothing else recognises.

This reads a register and reports those, plus what is overdue and what is due.

```
$ python3 obligation_audit.py register.json --as-of 2026-12-29 --warn-days 7
5 obligation(s) as of 2026-12-29: 1 overdue, 2 due within 7 day(s).
  overdue  OB-2         2026-12-20  nobody
  due      OB-3         2026-12-31  Investment manager
  due      OB-5         2027-01-02  Compliance Officer

4 gap(s) in the register itself:
  OB-2 has no owner, so nobody is accountable for it
  OB-3 cites SEBI-2025-04-01, which is not in the register's sources
  OB-4 is marked done with no evidence attached
  OB-5 has status 'pending_review', which the register does not use
```

## What it checks

| Check | Why it matters in an inspection |
| --- | --- |
| No owner | an obligation without an owner is the one that gets missed, and the register already says so |
| Source not in the register | the obligation cites a circular the register does not hold, so its applicability cannot be shown |
| Done with no evidence | the claim is unbacked, which is the first thing an inspector asks for |
| Evidence dated in the future | a date that has not happened yet is a typo or a placeholder |
| Unknown status | a status nothing else understands means the obligation is invisible to every report |
| Overdue and due soon | reported separately, with the owner, so the next action is obvious |

The as-of date is an argument, so a register and a date always produce the same
answer, which is what makes this usable in a test or a daily check.

## Run it

```
python3 obligation_audit.py register.json --as-of 2026-12-29 --warn-days 7
python3 obligation_audit.py --selftest
```

```json
{"sources": [{"id": "SEBI-2026-11-15", "title": "MITC disclosure format"}],
 "obligations": [{"id": "OB-1", "source": "SEBI-2026-11-15", "owner": "Compliance Officer",
                  "due": "2026-12-31", "status": "open", "evidence": []}]}
```

Python 3 standard library only, no dependencies.

## What it is not

It does not read the circulars, decide applicability, or judge whether the
evidence proves anything. It checks that the register can answer the four
questions an inspector asks, and names the rows that cannot.

Built by Deepak Adhikari.
