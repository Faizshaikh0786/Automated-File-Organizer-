#!/usr/bin/env python3
"""
File Organizer Bot
-------------------
Automatically sorts files in a target directory into category folders
based on file extension, logs every action, and optionally sends a
summary report via email or Slack.

Usage:
    python organizer.py                  # run with default config.json
    python organizer.py --dry-run        # show what would happen, no changes
    python organizer.py --path ~/Desktop # override target directory
    python organizer.py --config myconfig.json
"""

import argparse
import json
import logging
import os
import shutil
import smtplib
import sys
from datetime import datetime
from email.mime.text import MIMEText
from pathlib import Path

try:
    import urllib.request
    HAS_URLLIB = True
except ImportError:
    HAS_URLLIB = False


def load_config(config_path: str) -> dict:
    """Load and validate the JSON config file."""
    if not os.path.exists(config_path):
        print(f"Error: config file '{config_path}' not found.")
        sys.exit(1)

    with open(config_path, "r") as f:
        try:
            config = json.load(f)
        except json.JSONDecodeError as e:
            print(f"Error: config file is not valid JSON — {e}")
            sys.exit(1)

    return config


def setup_logging(log_file: str) -> logging.Logger:
    """Configure logging to both a file and the console."""
    logger = logging.getLogger("organizer")
    logger.setLevel(logging.INFO)
    logger.handlers.clear()

    formatter = logging.Formatter("%(asctime)s [%(levelname)s] %(message)s")

    file_handler = logging.FileHandler(log_file)
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)

    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)

    return logger


def get_category(extension: str, categories: dict, catch_all: str) -> str:
    """Return the category folder name for a given file extension."""
    extension = extension.lower()
    for category, extensions in categories.items():
        if extension in extensions:
            return category
    return catch_all


def unique_destination(destination: Path) -> Path:
    """
    If a file with the same name already exists at the destination,
    append a timestamp to avoid overwriting it.
    """
    if not destination.exists():
        return destination

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    new_name = f"{destination.stem}_{timestamp}{destination.suffix}"
    return destination.parent / new_name


def organize_directory(target_dir: Path, config: dict, dry_run: bool, logger: logging.Logger) -> dict:
    """
    Sort all files in target_dir into category subfolders.
    Returns a summary dict with counts and any errors encountered.
    """
    categories = config["categories"]
    catch_all = config.get("catch_all_folder", "Other")

    summary = {"moved": 0, "skipped": 0, "errors": 0, "details": []}

    if not target_dir.exists():
        logger.error(f"Target directory does not exist: {target_dir}")
        summary["errors"] += 1
        return summary

    for item in target_dir.iterdir():
        # Skip directories and hidden files
        if item.is_dir() or item.name.startswith("."):
            continue

        extension = item.suffix
        category = get_category(extension, categories, catch_all)
        dest_folder = target_dir / category
        destination = unique_destination(dest_folder / item.name)

        try:
            if dry_run:
                logger.info(f"[DRY RUN] Would move '{item.name}' -> {category}/")
            else:
                dest_folder.mkdir(exist_ok=True)
                shutil.move(str(item), str(destination))
                logger.info(f"Moved '{item.name}' -> {category}/")

            summary["moved"] += 1
            summary["details"].append(f"{item.name} -> {category}/")

        except (PermissionError, OSError) as e:
            logger.error(f"Failed to move '{item.name}': {e}")
            summary["errors"] += 1

    return summary


def build_report(summary: dict, dry_run: bool) -> str:
    """Build a plain-text summary report."""
    mode = "DRY RUN" if dry_run else "LIVE RUN"
    lines = [
        f"File Organizer Report ({mode})",
        f"Timestamp: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        "",
        f"Files moved:  {summary['moved']}",
        f"Errors:       {summary['errors']}",
        "",
    ]
    if summary["details"]:
        lines.append("Details:")
        lines.extend(f"  - {d}" for d in summary["details"])
    return "\n".join(lines)


def send_email_report(report: str, email_config: dict, logger: logging.Logger) -> None:
    """Send the report via SMTP email."""
    try:
        msg = MIMEText(report)
        msg["Subject"] = "File Organizer Bot — Run Summary"
        msg["From"] = email_config["sender_email"]
        msg["To"] = email_config["recipient_email"]

        with smtplib.SMTP(email_config["smtp_server"], email_config["smtp_port"]) as server:
            server.starttls()
            server.login(email_config["sender_email"], email_config["sender_app_password"])
            server.send_message(msg)

        logger.info("Report emailed successfully.")
    except Exception as e:
        logger.error(f"Failed to send email report: {e}")


def send_slack_report(report: str, slack_config: dict, logger: logging.Logger) -> None:
    """Send the report to a Slack channel via webhook."""
    if not HAS_URLLIB:
        logger.error("urllib not available; cannot send Slack report.")
        return

    try:
        payload = json.dumps({"text": f"```{report}```"}).encode("utf-8")
        req = urllib.request.Request(
            slack_config["webhook_url"],
            data=payload,
            headers={"Content-Type": "application/json"},
        )
        urllib.request.urlopen(req, timeout=10)
        logger.info("Report sent to Slack successfully.")
    except Exception as e:
        logger.error(f"Failed to send Slack report: {e}")


def main():
    parser = argparse.ArgumentParser(description="Automatically organize files in a directory by type.")
    parser.add_argument("--config", default="config.json", help="Path to config JSON file (default: config.json)")
    parser.add_argument("--path", help="Override the target directory from the config file")
    parser.add_argument("--dry-run", action="store_true", help="Show what would happen without moving files")
    args = parser.parse_args()

    config = load_config(args.config)

    target_dir = Path(args.path or config["target_directory"]).expanduser()
    logger = setup_logging(config.get("log_file", "organizer.log"))

    logger.info(f"Starting organizer run on: {target_dir} (dry_run={args.dry_run})")
    summary = organize_directory(target_dir, config, args.dry_run, logger)

    report = build_report(summary, args.dry_run)
    logger.info("Run complete.\n" + report)

    email_cfg = config.get("email", {})
    if email_cfg.get("enabled"):
        send_email_report(report, email_cfg, logger)

    slack_cfg = config.get("slack", {})
    if slack_cfg.get("enabled"):
        send_slack_report(report, slack_cfg, logger)


if __name__ == "__main__":
    main()
