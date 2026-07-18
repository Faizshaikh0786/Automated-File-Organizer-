# File Organizer Bot

A Python automation script that sorts files in a directory (e.g. your Downloads
folder) into category subfolders based on file type, logs every action, and
sends a summary report via email or Slack.

Built to solve a genuinely annoying problem — a messy Downloads folder — using
practical automation, logging, and configuration patterns used in real
sysadmin/IT tooling.

## Features

- Automatically sorts files into folders (Images, Documents, Archives,
  Installers, Audio, Video, Code, Other)
- Fully configurable via `config.json` — no hardcoded rules
- `--dry-run` mode to preview changes before anything actually moves
- Logs every action to a log file and the console
- Handles duplicate filenames safely (never overwrites — appends a timestamp)
- Optional email report after each run
- Optional Slack report via webhook
- Easy to schedule with cron / Task Scheduler for full automation

## Requirements

- Python 3.8+
- No external dependencies (standard library only)

## Setup

1. Clone this repository:
   ```bash
   git clone https://github.com/YOUR_USERNAME/file-organizer-bot.git
   cd file-organizer-bot
   ```

2. Edit `config.json`:
   - Set `target_directory` to the folder you want organized
   - Add/edit file categories and extensions as needed
   - (Optional) Fill in email or Slack settings and set `"enabled": true`

## Usage

**Preview changes without moving anything:**
```bash
python organizer.py --dry-run
```

**Run for real:**
```bash
python organizer.py
```

**Organize a specific folder (overrides config):**
```bash
python organizer.py --path ~/Desktop
```

**Use a different config file:**
```bash
python organizer.py --config myconfig.json
```

## Example output

```
2026-07-18 21:54:24 [INFO] Starting organizer run on: /Users/you/Downloads (dry_run=False)
2026-07-18 21:54:24 [INFO] Moved 'invoice.pdf' -> Documents/
2026-07-18 21:54:24 [INFO] Moved 'screenshot.png' -> Images/
2026-07-18 21:54:24 [INFO] Moved 'setup.exe' -> Installers/
2026-07-18 21:54:24 [INFO] Run complete.
File Organizer Report (LIVE RUN)
Files moved:  3
Errors:       0
```

## Automating it (run daily on its own)

**macOS/Linux (cron):** run `crontab -e` and add:
```
0 9 * * * /usr/bin/python3 /path/to/organizer.py --config /path/to/config.json
```
This runs the script every day at 9 AM.

**Windows (Task Scheduler):** create a new Basic Task that runs
`python.exe organizer.py --config config.json` on a daily trigger.

## Email report setup

If using Gmail, generate an
[App Password](https://support.google.com/accounts/answer/185833) (not your
normal password) and put it in `config.json` under `email.sender_app_password`.
Then set `"enabled": true`.

## Slack report setup

Create an [Incoming Webhook](https://api.slack.com/messaging/webhooks) for
your Slack workspace, paste the URL into `config.json` under
`slack.webhook_url`, and set `"enabled": true`.

## Project structure

```
file-organizer-bot/
|-- organizer.py       # Main script
|-- config.json         # Sorting rules and settings
|-- requirements.txt
|-- .gitignore
|__ README.md
```

## Why I built this

As an entry-level IT job seeker, I wanted a project that reflected real
day-to-day automation work: config-driven logic, safe file handling, logging,
and integration with common reporting tools (email/Slack) rather than just
a script that "technically works."

## Possible future improvements

- Add a `--watch` mode using `watchdog` to trigger on new files instead of running on a schedule
- Package as a pip-installable CLI tool
- Add unit tests with `pytest`
