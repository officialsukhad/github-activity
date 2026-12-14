#!/usr/bin/env python3
"""Send detailed GitHub Activity commit notifications via Resend (stdlib only)."""
from __future__ import annotations

import argparse
import html
import json
import os
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo


RECIPIENT = "officialsukhad@gmail.com"
IST = ZoneInfo("Asia/Kolkata")


def git(*args: str) -> str:
    return subprocess.check_output(
        ["git", *args], text=True, stderr=subprocess.PIPE, timeout=25
    ).strip()


def indian_time(timestamp: str) -> str:
    dt = datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
    return dt.astimezone(IST).strftime("%d %b %Y, %I:%M:%S %p IST")


def get_commit_shas(source: str) -> tuple[list[str], int]:
    if source != "push":
        return [git("rev-parse", "HEAD")], 1

    event_path = os.environ.get("GITHUB_EVENT_PATH", "")
    if not event_path:
        raise RuntimeError("Missing GITHUB_EVENT_PATH for push event")
    event = json.loads(Path(event_path).read_text(encoding="utf-8"))
    if event.get("deleted"):
        return [], 0

    after = event.get("after") or git("rev-parse", "HEAD")
    before = event.get("before") or ""
    if before and before != "0" * 40:
        try:
            all_shas = git("rev-list", "--reverse", f"{before}..{after}").splitlines()
            if all_shas:
                return all_shas[-20:], len(all_shas)
        except (subprocess.CalledProcessError, subprocess.TimeoutExpired):
            print("::warning::Could not read the entire push range; using latest SHA")

    return [after], 1


def commit_info(sha: str) -> dict:
    values = git("show", "-s", "--format=%H%n%an%n%ae%n%cI%n%B", sha).splitlines()
    if len(values) < 4:
        raise RuntimeError("Could not read commit metadata")
    files = git("diff-tree", "--no-commit-id", "--name-status", "-r", "--root", "-M", sha)
    stat = git("show", "--format=", "--shortstat", sha)
    return {
        "sha": values[0],
        "author": values[1],
        "email": values[2],
        "time": indian_time(values[3]),
        "message": "\n".join(values[4:]).strip()[:800] or "(no message)",
        "files": files.splitlines()[:30],
        "stats": stat.splitlines()[-1] if stat else "No file statistics",
    }


def make_email(source: str) -> dict[str, str]:
    repository = os.environ.get("GITHUB_REPOSITORY", "officialsukhad/github-activity")
    branch = os.environ.get("GITHUB_REF_NAME", "main")
    actor = os.environ.get("GITHUB_ACTOR", "GitHub")
    shas, total = get_commit_shas(source)
    if not shas:
        raise RuntimeError("No commits to notify")

    details = [commit_info(sha) for sha in shas]
    latest = details[-1]
    now = datetime.now(IST).strftime("%d %b %Y, %I:%M:%S %p IST")
    labels = {"push": "Ubuntu/external Git push", "manual": "Manual GitHub Actions rotation",
              "test": "Manual email test (no new commit required)"}
    kind = labels[source]
    title = latest["message"].splitlines()[0][:100]
    marker = "[TEST] " if source == "test" else ""
    subject = f"{marker}[GitHub Activity] {kind}: {title}"[:240]
    url = f"https://github.com/{repository}/commit/{latest['sha']}"
    summary = (
        f"Repository: {repository}\n"
        f"Branch: {branch}\n"
        f"Source: {kind}\n"
        f"Triggered by: {actor}\n"
        f"Notification time: {now}\n"
        f"Commits in push: {total}\n"
        f"Latest commit link: {url}\n"
    )
    plain = [summary]
    blocks = []
    esc = html.escape
    for c in details:
        link = f"https://github.com/{repository}/commit/{c['sha']}"
        changed = "\n".join(c["files"]) or "(no changed files)"
        plain.append(
            f"\nCommit: {c['sha']}\n"
            f"Message: {c['message']}\n"
            f"Author: {c['author']} <{c['email']}>\n"
            f"Commit time: {c['time']}\n"
            f"Changes: {c['stats']}\n"
            f"Files:\n{changed}\n"
            f"View: {link}\n"
        )
        file_list = "".join(f"<li><code>{esc(x)}</code></li>" for x in c["files"][:30])
        blocks.append(
            "<section style='border-top:1px solid #ddd;padding-top:16px;margin-top:18px'>"
            f"<h3 style='margin-bottom:6px'>{esc(c['message'].splitlines()[0])}</h3>"
            f"<p><b>SHA:</b> <code>{esc(c['sha'])}</code><br>"
            f"<b>Author:</b> {esc(c['author'])} ({esc(c['email'])})<br>"
            f"<b>Commit time:</b> {esc(c['time'])}<br>"
            f"<b>Changes:</b> {esc(c['stats'])}</p>"
            f"<p><b>Files changed:</b></p><ul>{file_list or '<li>None</li>'}</ul>"
            f"<p><a href='{esc(link, quote=True)}'>View this commit on GitHub</a></p>"
            "</section>"
        )
    if total > len(details):
        plain.append(f"\nShowing last {len(details)} of {total} commits.\n")
        blocks.append(f"<p>Showing last {len(details)} of {total} commits.</p>")

    html_body = (
        "<div style='font-family:Arial,sans-serif;max-width:720px;margin:auto;"
        "line-height:1.5;color:#1f2937'>"
        "<h2>GitHub Activity · Commit Notification</h2>"
        f"<p><b>Repository:</b> {esc(repository)}<br>"
        f"<b>Branch:</b> {esc(branch)}<br>"
        f"<b>Source:</b> {esc(kind)}<br>"
        f"<b>Triggered by:</b> {esc(actor)}<br>"
        f"<b>Notification time:</b> {esc(now)}<br>"
        f"<b>Commits in push:</b> {total}</p>"
        + "".join(blocks)
        + "<p style='font-size:12px;color:#64748b'>"
        "Automated repository activity notification; one email per push."
        "</p></div>"
    )
    return {"subject": subject, "text": "\n".join(plain), "html": html_body}


def send_email(message: dict[str, str]) -> None:
    key = os.environ.get("MONITOR_RESEND_API_KEY", "").strip()
    sender = os.environ.get("MONITOR_EMAIL_FROM", "").strip()
    if not key or not sender:
        missing = [x for x, val in (("MONITOR_RESEND_API_KEY", key),
                                   ("MONITOR_EMAIL_FROM", sender)) if not val]
        raise RuntimeError("Configure these in github-activity repository: " + ", ".join(missing))

    data = json.dumps({
        "from": sender, "to": [RECIPIENT],
        **message,
    }, ensure_ascii=False).encode("utf-8")
    request = Request(
        "https://api.resend.com/emails",
        data=data, method="POST",
        headers={
            "Authorization": f"Bearer {key}",
            "Content-Type": "application/json",
            "User-Agent": "GitHub-Activity-Commit-Notifier/1.0",
        },
    )
    try:
        with urlopen(request, timeout=20) as response:
            if not (200 <= response.status < 300):
                raise RuntimeError(f"Resend API HTTP {response.status}")
            response_data = json.load(response)
            print(f"Resend accepted email to {RECIPIENT}; email id: {response_data.get('id', '?')}")
    except HTTPError as exc:
        raise RuntimeError(f"Resend rejected email (HTTP {exc.code}); check sender domain, quota, and API key") from exc
    except (URLError, TimeoutError, OSError) as exc:
        raise RuntimeError(f"Resend request failed: {type(exc).__name__}") from exc


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", choices=["push", "manual", "test"], required=True)
    args = parser.parse_args()
    try:
        message = make_email(args.source)
        print(f"Notification: {message['subject']}")
        send_email(message)
        return 0
    except (RuntimeError, ValueError, OSError, subprocess.CalledProcessError,
            subprocess.TimeoutExpired) as exc:
        print(f"::error::{exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
