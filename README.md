# Resume Auto-Builder & Distribution System

A Python application that enhances resumes with provided tech stack bullet points, supports batch processing, and distributes the enhanced resumes via email.

## Features

- **Resume Enhancement**
  - Input: Resume DOCX files + Tech Stack sets (6 bullet points per set).
  - Split each Tech Stack set into 3 groups of 2 bullets each.
  - Map: Group 1 → Project 1, Group 2 → Project 2, Group 3 → Project 3.
  - If resume has < 3 projects → create new projects.
  - If resume has > 3 projects → enhance the first 3 projects.
  - Preserves format, structure, styling as much as possible (ATS-friendly DOCX).
- **Batch Processing**
  - Accept multiple resumes and multiple tech stack sets.
  - Map like: `Resume1.docx` → `set1`, via `input/mapping/map.csv`.
  - Process all pairs **in parallel**.
  - Output multiple Enhanced Resumes (DOCX + optional PDF if `docx2pdf` works on your OS).
- **Email Distribution**
  - Input: Email config in `config.yaml` (SMTP sender, auth, recipients).
  - For each enhanced resume: send email with attachment.
  - Logs delivery results to `logs/delivery_log.csv`.
- **Security**
  - Only processes `.docx` files from `input/resumes` and validated tech stacks.
  - No macros or external execution. Email uses TLS.

## Quick Start

1. **Create a virtual environment** and install requirements:

```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

2. **Prepare inputs**

- Put original `.docx` resumes in `input/resumes/`.
- Put tech stacks in `input/techstacks/techstacks.csv` with columns:
  - `set_name,p1a,p1b,p2a,p2b,p3a,p3b`
- Create mapping in `input/mapping/map.csv` with columns:
  - `resume_filename,set_name`

Sample files are provided under `sample/` and copied into `input/` on first run if those folders are empty.

3. **Configure email**

Edit `config.yaml`:

```yaml
email:
  enabled: true
  smtp_host: "smtp.gmail.com"
  smtp_port: 587
  use_tls: true
  username: "your-sender@example.com"
  password: "your-app-password"   # Prefer app passwords
  subject_template: "Enhanced Resume – {candidate}"
  body_template_path: "app/templates/email_body.txt"
  recipients:
    - "recruiter1@example.com"
    - "recruiter2@example.com"
delivery:
  attach_pdf: false   # true if you want both DOCX and PDF
processing:
  parallel_workers: 4
```

> If you cannot use username/password, swap to OAuth outside scope here.

4. **Run**

Enhance + Email (end-to-end):

```bash
python app/main.py run
```

Only enhance (no email):

```bash
python app/main.py enhance
```

Only email previously enhanced resumes from `output/`:

```bash
python app/main.py email
```

5. **Outputs**

- Enhanced DOCX (and optionally PDF) in `output/` named `Enhanced_<original>.docx`.
- Logs in `logs/`:
  - `process_log.csv`, `delivery_log.csv`

## How it Works (Heuristics)

- Attempts to locate a **Projects** section by heading text (e.g., "Projects", "Project Experience") or by heading style (`Heading 1/2/3`).
- Identifies top 3 projects under Projects as the first three subsections or blocks that look like project entries.
- If fewer than 3 projects, creates new project blocks with bullet points.
- Inserts **two bullet points** under each of the first three projects using the matched bullet paragraph style (fallback: `List Bullet`). Keeps ATS-friendly, simple paragraph structure.

## Folder Layout

```
app/
  enhancer.py         # enhancement logic
  emailer.py          # email sending logic
  utils.py            # helpers (loading CSV/YAML, logging, etc.)
  main.py             # CLI
  templates/
    email_body.txt
input/
  resumes/            # put .docx files here
  techstacks/         # techstacks.csv
  mapping/            # map.csv (resume -> set_name)
output/               # enhanced files
logs/                 # process and delivery logs
```

## Notes

- PDF export uses `docx2pdf` which works on Windows/macOS with Word available; on Linux it may fail (gracefully skipped).
- This tool does **not** attempt complex formatting changes; it aims to be conservative and ATS-safe.
- For best results, ensure project headings in your resume are cleanly structured.
