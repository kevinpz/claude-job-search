#!/usr/bin/env python3
"""
jobs_db.py — CLI utility for managing jobs.json

Usage:
  python3 jobs_db.py add --title "..." --company "..." --url "..." --score 8 --status new --source indeed [options]
  python3 jobs_db.py update <job_id> <field> <value>
  python3 jobs_db.py delete <job_id>
  python3 jobs_db.py status
  python3 jobs_db.py list <status>
  python3 jobs_db.py exists-indeed <indeed_id>
  python3 jobs_db.py get <job_id>
  python3 jobs_db.py find <company> <title>
  python3 jobs_db.py set-interview <job_id> <datetime>
  python3 jobs_db.py get-interview <job_id>

Job ID format:  <company-slug>-<title-slug>-<date_seen>
  e.g.  mastercard-lead-software-engineer-kubernetes-platform-engineer-2026-03-04

Examples:
  python3 jobs_db.py add \\
      --title "Cloud Architect" --company "ACME" --url "https://..." \\
      --score 8 --status new --source indeed --indeed-id e58fe6248ff26e24 \\
      --location "Vancouver, BC" --salary "$120k-$140k" --work-model hybrid \\
      --reasons "Azure match" "Terraform match" \\
      --missing-skills "GCP experience" --notes "Looks great"

  python3 jobs_db.py exists-indeed "e58fe6248ff26e24"
  python3 jobs_db.py exists "mastercard-lead-software-engineer-kubernetes-platform-engineer-2026-03-04"
  python3 jobs_db.py update "mastercard-lead-software-engineer-kubernetes-platform-engineer-2026-03-04" status applied
  python3 jobs_db.py find "Mastercard" "Lead Software Engineer (Kubernetes Platform Engineer)"
  python3 jobs_db.py set-interview "mastercard-lead-software-engineer-kubernetes-platform-engineer-2026-03-04" "2026-03-09 11:30"
  python3 jobs_db.py status
  python3 jobs_db.py list interviewing
"""

import argparse
import json
import re
import sys
import os
from datetime import date

DB_PATH = os.path.join(os.path.dirname(__file__), "..", "db", "jobs.json")

VALID_STATUSES = {"new", "skipped", "tailored", "applied", "rejected", "interviewing"}


# ── helpers ──────────────────────────────────────────────────────────────────

def slugify(text):
    """Convert text to a lowercase hyphen slug (URL-safe, human-readable)."""
    text = text.lower()
    text = re.sub(r"[&/\\|,.'\"()\[\]{}+*#@!?=<>~`^$%;:]", " ", text)
    text = re.sub(r"[\s_]+", "-", text)
    text = re.sub(r"[^a-z0-9-]", "", text)
    text = re.sub(r"-+", "-", text)
    return text.strip("-")


def make_job_id(company, title, date_seen):
    return f"{slugify(company)}-{slugify(title)}-{date_seen}"


def load():
    if not os.path.exists(DB_PATH):
        return []
    with open(DB_PATH) as f:
        return json.load(f)


def save(jobs):
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    with open(DB_PATH, "w") as f:
        json.dump(jobs, f, indent=2, ensure_ascii=False)


def find_by_id(jobs, job_id):
    return next((j for j in jobs if j["job_id"] == job_id), None)


def find_by_company_title(jobs, company, title):
    c, t = company.strip().lower(), title.strip().lower()
    return next(
        (j for j in jobs
         if j.get("company", "").strip().lower() == c
         and j.get("title", "").strip().lower() == t),
        None,
    )


def find_by_indeed_id(jobs, indeed_id):
    return next((j for j in jobs if j.get("indeed_id") == indeed_id), None)


# ── commands ─────────────────────────────────────────────────────────────────

def cmd_add(args):
    p = argparse.ArgumentParser(prog="jobs_db.py add")
    p.add_argument("--title",          required=True)
    p.add_argument("--company",        required=True)
    p.add_argument("--url",            required=True)
    p.add_argument("--score",          required=True, type=int)
    p.add_argument("--status",         required=True, choices=VALID_STATUSES)
    p.add_argument("--source",         required=True, choices=["indeed", "manual"])
    p.add_argument("--indeed-id",      default=None)
    p.add_argument("--location",       default="")
    p.add_argument("--salary",         default="")
    p.add_argument("--work-model",     default="", dest="work_model",
                   choices=["remote", "hybrid", "onsite", ""])
    p.add_argument("--reasons",        nargs="*", default=[])
    p.add_argument("--missing-skills", nargs="*", default=[], dest="missing_skills")
    p.add_argument("--date-seen",      default=str(date.today()), dest="date_seen")
    p.add_argument("--date-applied",   default=None, dest="date_applied")
    p.add_argument("--next-interview", default=None, dest="next_interview")
    p.add_argument("--notes",          default="")
    opts = p.parse_args(args)

    jobs = load()

    # Deduplicate: check by indeed_id (if provided) or company+title
    if opts.indeed_id:
        dup = find_by_indeed_id(jobs, opts.indeed_id)
        if dup:
            print(f"SKIP: already exists by indeed_id={opts.indeed_id} "
                  f"(job_id: {dup['job_id']}, status: {dup.get('status')})")
            return
    dup = find_by_company_title(jobs, opts.company, opts.title)
    if dup:
        print(f"SKIP: already exists — same company+title "
              f"(job_id: {dup['job_id']}, status: {dup.get('status')})")
        return

    # Generate unique job_id
    base_id = make_job_id(opts.company, opts.title, opts.date_seen)
    job_id = base_id
    suffix = 2
    existing_ids = {j["job_id"] for j in jobs}
    while job_id in existing_ids:
        job_id = f"{base_id}-{suffix}"
        suffix += 1

    entry = {
        "job_id":          job_id,
        "source":          opts.source,
        "indeed_id":       opts.indeed_id,
        "title":           opts.title,
        "company":         opts.company,
        "url":             opts.url,
        "location":        opts.location,
        "salary":          opts.salary,
        "work_model":      opts.work_model,
        "score":           opts.score,
        "reasons":         opts.reasons,
        "missing_skills":  opts.missing_skills,
        "status":          opts.status,
        "date_seen":       opts.date_seen,
        "date_applied":    opts.date_applied,
        "next_interview":  opts.next_interview,
        "past_interviews": [],
        "notes":           opts.notes,
    }

    jobs.append(entry)
    save(jobs)
    print(f"Added: {job_id}")
    print(f"Total jobs: {len(jobs)}")


def cmd_update(args):
    if len(args) < 3:
        print("Usage: update <job_id> <field> <value>")
        sys.exit(1)
    job_id, field, value = args[0], args[1], " ".join(args[2:])

    if value.lower() == "null":
        value = None
    elif value.lstrip("-").isdigit():
        value = int(value)

    jobs = load()
    job = find_by_id(jobs, job_id)
    if not job:
        print(f"ERROR: job_id '{job_id}' not found.")
        sys.exit(1)
    job[field] = value
    save(jobs)
    print(f"Updated '{field}' = {repr(value)} for {job_id}")


def cmd_delete(args):
    if not args:
        print("Usage: delete <job_id>")
        sys.exit(1)
    job_id = args[0]
    jobs = load()
    new_jobs = [j for j in jobs if j["job_id"] != job_id]
    if len(new_jobs) == len(jobs):
        print(f"ERROR: job_id '{job_id}' not found.")
        sys.exit(1)
    save(new_jobs)
    print(f"Deleted: {job_id}")
    print(f"Total jobs: {len(new_jobs)}")



def cmd_exists_indeed(args):
    """Check if an Indeed job is already in the DB by its indeed_id.
    Usage: exists-indeed <indeed_id>
    Prints: true (job_id: ..., status: ...) or false"""
    if not args:
        print("Usage: exists-indeed <indeed_id>")
        sys.exit(1)
    indeed_id = args[0]
    jobs = load()
    job = find_by_indeed_id(jobs, indeed_id)
    if job:
        print(f"true (job_id: {job['job_id']}, status: {job.get('status')})")
    else:
        print("false")


def cmd_get(args):
    if not args:
        print("Usage: get <job_id>")
        sys.exit(1)
    jobs = load()
    job = find_by_id(jobs, args[0])
    if not job:
        print(f"Not found: {args[0]}")
        sys.exit(1)
    print(json.dumps(job, indent=2, ensure_ascii=False))


def cmd_find(args):
    """Look up a job by company+title. Prints job_id if found, 'false' if not.
    Usage: find <company> <title>"""
    if len(args) < 2:
        print("Usage: find <company> <title>")
        sys.exit(1)
    company = args[0]
    title = " ".join(args[1:])
    jobs = load()
    job = find_by_company_title(jobs, company, title)
    if job:
        print(job["job_id"])
    else:
        print("false")


def cmd_set_interview(args):
    """Set the next_interview field for a job.
    Usage: set-interview <job_id> <datetime string>"""
    if len(args) < 2:
        print("Usage: set-interview <job_id> <datetime>")
        sys.exit(1)
    job_id = args[0]
    dt = " ".join(args[1:])
    jobs = load()
    job = find_by_id(jobs, job_id)
    if not job:
        print(f"ERROR: job_id '{job_id}' not found.")
        sys.exit(1)
    job["next_interview"] = dt
    save(jobs)
    print(f"Set next_interview = '{dt}' for {job_id}")


def cmd_get_interview(args):
    """Print the next_interview field for a job.
    Usage: get-interview <job_id>"""
    if not args:
        print("Usage: get-interview <job_id>")
        sys.exit(1)
    job_id = args[0]
    jobs = load()
    job = find_by_id(jobs, job_id)
    if not job:
        print(f"ERROR: job_id '{job_id}' not found.")
        sys.exit(1)
    val = job.get("next_interview")
    if val:
        print(f"{job['company']} — {job['title']}: {val}")
    else:
        print(f"No next_interview set for {job_id}")


def cmd_list(args):
    if not args:
        print("Usage: list <status>")
        sys.exit(1)
    status = args[0]
    jobs = load()
    matches = [j for j in jobs if j.get("status") == status]
    if not matches:
        print(f"No jobs with status '{status}'.")
        return
    print(f"{len(matches)} job(s) with status '{status}':\n")
    for j in matches:
        salary = f" · {j['salary']}" if j.get("salary") else ""
        applied = f" · applied {j['date_applied']}" if j.get("date_applied") else ""
        interview = f" · next interview: {j['next_interview']}" if j.get("next_interview") else ""
        print(f"  [{j['score']}/10] {j['company']} — {j['title']}{salary}{applied}{interview}")
        print(f"         {j['url']}")


def cmd_status(args):
    jobs = load()
    total = len(jobs)
    by_status = {}
    by_score = {}
    for job in jobs:
        s = job.get("status", "unknown")
        by_status[s] = by_status.get(s, 0) + 1
        score = str(job.get("score", 0))
        by_score[score] = by_score.get(score, 0) + 1

    print(f"Total jobs in DB: {total}")
    print("\nBy status:")
    for s, count in sorted(by_status.items()):
        print(f"  {s}: {count}")
    print("\nBy score:")
    for score in sorted(by_score.keys(), key=lambda x: int(x) if x.isdigit() else 0, reverse=True):
        print(f"  {score}: {by_score[score]}")


# ── dispatch ──────────────────────────────────────────────────────────────────

COMMANDS = {
    "add":            cmd_add,
    "update":         cmd_update,
    "delete":         cmd_delete,
    "exists-indeed":  cmd_exists_indeed,
    "get":            cmd_get,
    "find":           cmd_find,
    "set-interview":  cmd_set_interview,
    "get-interview":  cmd_get_interview,
    "list":           cmd_list,
    "status":         cmd_status,
}

if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] not in COMMANDS:
        print(__doc__)
        sys.exit(1)
    COMMANDS[sys.argv[1]](sys.argv[2:])
