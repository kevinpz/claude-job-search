# Claude Job Search

An AI-powered job search assistant that runs inside [Claude Code](https://claude.ai/code). It searches Indeed for matching jobs, scores them against your profile, tailors your CV for each application, and tracks everything in a local database.

This is not a web app — it's a set of instructions and tools that turn Claude Code into a personal job search agent you run from your terminal.

---

## What it does

- **Searches Indeed** across multiple job titles using the Indeed MCP connector
- **Scores each job** (1–10) against your skills, seniority, location, and salary floor
- **Deduplicates** automatically — never shows you a job you've already seen
- **Tailors your CV** for a specific job in seconds, cherry-picking bullets and rewriting the summary to match the role
- **Generates a PDF** and verifies the page count is correct every time
- **Tracks everything** in a local JSON database: status, scores, reasons, interviews, notes

---

## Demo

This is what a typical search session looks like in Claude Code:

```
You:     search

Claude:  Searching Indeed for Cloud Architect, Cloud Engineer, Azure Architect...
         Found 18 new jobs. Scoring...

         | # | Score | Title                        | Company       | Location       | WFH    | Salary               | Posted  |
         |---|-------|------------------------------|---------------|----------------|--------|----------------------|---------|
         | 1 |  9/10 | Senior Cloud Architect       | Acme Corp     | Vancouver, BC  | Hybrid | $140k–$170k          | 1d ago  |
         | 2 |  8/10 | Platform Engineer            | Startup Inc   | Vancouver, BC  | Remote | $120k–$150k          | 2d ago  |
         | 3 |  7/10 | DevOps Engineer              | Big Bank      | Vancouver, BC  | Onsite | $110k–$130k          | 3d ago  |
         ...

You:     tailor 1

Claude:  Tailored CV written → tmp/cv_yourname_acme-corp.md
         PDF generated → output/cv_yourname_acme-corp.pdf (2 pages) ✓
```

---

## Requirements

- [Claude Code](https://claude.ai/code) (the CLI)
- [Indeed MCP connector](https://github.com/anthropics/anthropic-quickstarts) configured in Claude Code
- Python 3.9+
- macOS or Linux (the PDF renderer uses system fonts on macOS; Linux paths may need adjusting in `tools/render_cv.py`)

---

## Setup

### 1. Clone the repo

```bash
git clone https://github.com/yourhandle/claude-job-search
cd claude-job-search
```

### 2. Configure the Indeed MCP connector

Add the Indeed MCP server to your Claude Code settings. See the [MCP documentation](https://docs.anthropic.com/en/docs/claude-code/mcp) for how to register an MCP server.

### 3. Run the setup wizard

Open the project folder in Claude Code and type:

```
setup
```

Claude will ask you questions about your background, job preferences, skills, and work history, then write two files for you:

- `input/profile.json` — your search config, scoring weights, and CV settings
- `input/cv_base.md` — your master CV in markdown (comprehensive, longer than the target page count by design)

These files are gitignored so your personal data stays local.

---

## Daily usage

Open the project in Claude Code and use these commands:

| Command | What it does |
|---|---|
| `search` | Search Indeed, score new jobs, present a table |
| `status` | Show DB stats: totals by status and score |
| `tailor 1` | Generate a tailored CV for job #1 from the last search |
| `tailor 1, 3` | Tailor for multiple jobs at once |
| `applied to 2` | Mark job #2 as applied in the DB |
| `skip all` | Mark all results as seen without applying |
| `tailor for Acme Corp` | Tailor for a specific company already in the DB |

For jobs found outside of Indeed (LinkedIn, company careers pages, etc.), paste the job description or URL directly into the chat and say **"score this"** or **"tailor this"** — Claude will extract the details, score it against your profile, add it to the DB, and optionally tailor your CV.

---

## Folder structure

```
input/
  profile.json            ← your config (gitignored)
  profile.template.json   ← template for profile.json
  cv_base.md              ← your master CV in markdown (gitignored)
  cv_base.template.md     ← template for cv_base.md

db/
  jobs.json               ← job database (gitignored)

tmp/
  cv_yourname_*.md        ← tailored CV markdown files (gitignored)

output/
  cv_yourname_*.pdf       ← generated PDF CVs (gitignored)

tools/
  jobs_db.py              ← CLI for managing the job database
  render_cv.py            ← markdown → PDF renderer (fpdf2)
  requirements.txt        ← Python dependencies

CLAUDE.md                 ← instructions for Claude (the "brain" of the project)
```

---

## How the CV renderer works

`tools/render_cv.py` converts a markdown CV to a styled PDF using [fpdf2](https://py-pdf.github.io/fpdf2/) — no Pandoc, LaTeX, or external tools needed.

The markdown format it expects:

```markdown
# Your Name — Your Headline

city, country | citizenship
email@example.com | phone | linkedin.com/in/handle

## Professional Summary

Your summary paragraph here.

## Experience

### Job Title | Company | Jan 2020 – Present
*City, Country*

- Bullet point describing an achievement or responsibility.
- Another bullet with metrics where possible.

## Certifications

- **Cert Name** — Issuer (Year – Expiry)
```

After every render, the script prints the page count (e.g. `PDF saved to output/cv.pdf (2 pages)`). Claude checks this against `cv.page_length` in your profile and trims the markdown if it's over.

---

## Customising the scoring

Edit `input/profile.json` to tune how jobs are scored:

- `scoring.core_skills` — must-have skills; strong weight in scoring
- `scoring.bonus_skills` — nice-to-have skills
- `scoring.min_score` — minimum score to show in results (default 7)
- `scoring.dealbreakers` — any match → score 0
- `search.min_salary_cad` — jobs below this are flagged or skipped
- `search.max_posting_age_days` — ignore older postings

---

## Adapting for your field

This project was built for cloud/infrastructure roles but works for any field. To adapt it:

1. Run `setup` — Claude will ask about your specific background and skills
2. Update `scoring.core_skills` and `scoring.bonus_skills` in `input/profile.json` to match your field
3. Update the job titles in `search.titles` to the roles you're targeting
4. The CV template and tailoring logic are generic — they work from whatever is in your `input/cv_base.md`

---

## License

MIT
