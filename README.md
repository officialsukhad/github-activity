# GitHub Activity Rotation

Transparent, **automated** activity records committed to a separate repository. These commits are not evidence of human coding work.

## Scheduling

- **Ubuntu VPS cron**: the only automatic scheduler; run `bash scripts/commit_activity.sh` every three hours.
- **GitHub Actions**: manual only. Click **Actions → Rotating Activity Commit → Run workflow** to rotate once on demand.
- Both use the **same** `scripts/commit_activity.sh` helper and the `activity/counter.txt` tracked on remote `main`.

## Rotation and synchronization

The helper fetches the **latest remote `main`** before every rotation. A remote counter of `5` becomes `6` on the next manual run, regardless of whether step 5 was created by Ubuntu or GitHub Actions.

It creates `activity/file1.txt` through `activity/file10.txt`, then deletes those ten numbered files and restarts at `file1.txt`. Unrelated files in `activity/` are preserved. It performs a normal push (never force push), with up to five sync-and-retry attempts if the remote advances concurrently. It refuses to overwrite existing local changes or unpublished local commits.

## Ubuntu setup

1. Clone `git@github-activity:officialsukhad/github-activity.git` into `~/github-activity` using a write-enabled deploy key for this repository, as described in the chat.
2. Install `git`, `python3`, `cron` and `util-linux` (provides `flock`).
3. **Use this helper for the VPS**, rather than a separate rotation script. For an existing `~/run-github-activity.sh`, replace its contents with:

   ```bash
   #!/usr/bin/env bash
   set -euo pipefail
   cd "$HOME/github-activity"
   exec bash scripts/commit_activity.sh
   ```

4. Keep a **single** crontab entry (edit with `crontab -e`; schedule uses server-local time):

   ```cron
   41 */3 * * * /usr/bin/flock -n "$HOME/.github-activity.lock" /bin/bash "$HOME/run-github-activity.sh" >> "$HOME/github-activity-cron.log" 2>&1
   ```

5. Test: `~/run-github-activity.sh`. For logs: `tail -n 60 ~/github-activity-cron.log`.

If your server checkout already exists, run `cd ~/github-activity && git pull --ff-only origin main` **before** updating/replacing the local wrapper. If it has local edits, preserve those first.

Do **not** add a GitHub Actions `schedule` trigger in parallel with Ubuntu cron. To reduce timing collisions, avoid manual runs right at cron time; the retry mechanism handles ordinary races.

## GitHub contribution graph

Commits are authored as `Sukhad Sahay <officialsukhad@gmail.com>`. The email must be verified on GitHub to be attributed to that account, and will be visible publicly. Qualifying commits may appear on GitHub's contribution graph after processing; appearance is not guaranteed.

## Troubleshooting

- **Manual workflow successful, no step created?** Inspect the job logs and the remote `activity/counter.txt`.
- **Push permission denied?** Verify the GitHub Actions `contents: write` setting or the Ubuntu deploy key's write access.
- **Local checkout is dirty or has unpublished commits?** The helper intentionally stops rather than discarding local work.
- **Ubuntu cron missing runs?** Verify `systemctl status cron`, server time zone, SSH access, and `~/github-activity-cron.log`.
- **Stop all automatic commits:** remove the Ubuntu crontab entry. Manual GitHub Actions remains available.
