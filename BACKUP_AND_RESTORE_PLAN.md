# Pocketbot Project Backup & Restore Plan

**Date Created:** December 17, 2026  
**Purpose:** Enable safe multi-project investigation with full rollback capability  
**Status:** Pre-Investigation Checkpoint

## Overview

This document describes the backup strategy for Pocketbot before investigating multi-project management capabilities in Buddy. This ensures we have a known-good working state to restore if needed.

## What Gets Backed Up

### 1. **Git Repository**
- **Purpose:** Version control of all source code
- **Method:** Git commit + tag
- **Contains:**
  - Python source code (phase6_gemini_live.py, pocketbot/, buddy/)
  - Android Buddy Companion (buddy-companion/)
  - Configuration files (config.py, .env setup)
  - Documentation (all .md files)
  - Tests (tests/ directory)

### 2. **Data Directory** (`data/`)
- **memory.db** ← SQLite persistent memory database
  - Buddy's facts, reminders, tasks, conversation history, notes
  - Critical: This is Buddy's "brain" - DO NOT LOSE
  - Status: Does not yet exist (will be created on first run)
  
- **voice_output.json** ← User preferences
  - Tracks whether audio outputs to Pi speaker or phone

### 3. **Environment & Configuration**
- **.env** ← API keys and secrets (if exists)
- **config.py** ← Python configuration
- **requirements.txt** ← Dependency manifest

### 4. **Raspberry Pi Live State** (Remote)
- **BLE GATT Server** running on Pi
- **systemd services** (if configured)
- **D-Bus configuration** for Bluetooth access
- **SSH keys** for passwordless access

---

## Backup Strategy

### Phase 1: Git Checkpoint (Local)
Create a Git tag marking the current state before investigation.

```bash
cd C:\RAS AI V4
git status                    # Review any uncommitted changes
git add .                     # Stage changes (if deliberate)
git commit -m "Pre-investigation checkpoint: Multi-project capability assessment"
git tag -a "pre-investigation-$(date +%Y%m%d-T%H%M%SZ)" -m "Safe state before multi-project investigation"
git push origin main --tags   # Push to GitHub
```

**Benefits:**
- Full source history preserved on GitHub
- Easy to revert any code changes with `git reset`
- Tags document milestone states
- Works on any machine with Git

### Phase 2: Data Backup (Local)
Copy the data directory to a timestamped backup location.

**Location:** `C:\RAS AI V4\backups\pre-investigation-backup-TIMESTAMP/`

**Contents:**
```
backups/pre-investigation-backup-20261217-T143000Z/
├── memory.db              (if exists)
├── voice_output.json      (if exists)
├── .env                   (if exists)
└── manifest.json          (backup metadata)
```

**Script:** See `backup_project.ps1` below

### Phase 3: Raspberry Pi State Snapshot (Remote)
Document the Pi's current state for reference:

```bash
# On Pi:
sudo systemctl status pocketbot-ble.service
sudo systemctl status gemini-live.service
ps aux | grep -E "gatt|gemini|python"
sqlite3 ~/data/memory.db ".schema"  # DB structure if exists
```

Capture in: `BACKUP_RPI_STATE.md`

---

## How to Restore

### Scenario 1: Code-Only Rollback (Git)
Revert source code without touching data:

```bash
cd C:\RAS AI V4
git reset --hard HEAD~N                           # Go back N commits
# OR
git checkout pre-investigation-20261217-T143000Z  # Go to tagged state
git push origin main --force                      # Update remote if needed
```

### Scenario 2: Full Project Reset (Git + Data)
Restore both source code AND data:

```bash
# 1. Revert code
cd C:\RAS AI V4
git reset --hard pre-investigation-20261217-T143000Z

# 2. Restore data
$backupDir = "C:\RAS AI V4\backups\pre-investigation-backup-20261217-T143000Z"
Remove-Item "C:\RAS AI V4\data" -Recurse -Force
Copy-Item "$backupDir\data" -Destination "C:\RAS AI V4\data" -Recurse
```

### Scenario 3: Selective Data Recovery
Restore only specific files:

```bash
$backupDir = "C:\RAS AI V4\backups\pre-investigation-backup-20261217-T143000Z"
Copy-Item "$backupDir\memory.db" -Destination "C:\RAS AI V4\data\memory.db" -Force
```

### Scenario 4: Raspberry Pi Deployment Restart
If you need to redeploy to the Pi:

```bash
# 1. Update Pi with rolled-back code
azd deploy
# or manual SSH copy

# 2. Restore data on Pi
scp -r backups/pre-investigation-backup-20261217-T143000Z/data/* pi@raspberrypi.local:~/data/

# 3. Restart services
ssh pi@raspberrypi.local 'sudo systemctl restart pocketbot-ble.service gemini-live.service'
```

---

## Backup Inventory

| Item | Location | Size | Frequency | Notes |
|------|----------|------|-----------|-------|
| Git repo | GitHub + Local .git | ~200MB | Continuous | Full history |
| Source code | C:\RAS AI V4 (tracked) | ~50MB | Per commit | In .gitignore: .pyc, __pycache__, logs |
| memory.db | C:\RAS AI V4\data\ | ~1-5MB | On restore | Buddy's persistent memory |
| voice_output.json | C:\RAS AI V4\data\ | ~100B | On restore | User preferences |
| .env (if used) | C:\RAS AI V4\ | ~1KB | On restore | DO NOT commit secrets |
| Pi live state | Raspberry Pi | N/A | Manual doc | See BACKUP_RPI_STATE.md |

---

## Implementation Checklist

- [ ] Review git status and decide what to stage
- [ ] Create Git commit with current state
- [ ] Create Git tag for checkpoint
- [ ] Run backup script to copy data directory
- [ ] Document Pi state in BACKUP_RPI_STATE.md
- [ ] Verify backup contents exist and are readable
- [ ] Record backup details in BACKUP_MANIFEST.json
- [ ] Push to GitHub (commit + tags)
- [ ] Update this plan with actual timestamps

---

## Important Notes

### What This Backup Does NOT Include

1. **Raspberry Pi filesystem** - Use Raspberry Pi Imager or `dd` for full disk clones
2. **Virtual environments** - `venv/` and similar are recreated from requirements.txt
3. **Downloaded models** - Gemini models are fetched on demand
4. **Logs** - Intentionally excluded; not critical
5. **IDE/IDE settings** - VS Code workspace files are version-controlled but not essential to restore

### Secret Management

- **Never commit .env or API keys to Git**
- .env should be in .gitignore
- If sensitive data exists, back up separately to a secure location
- Restore .env only to the Pi, not to GitHub

### Concurrent Access

- Backups are safe to create while Buddy is running
- SQL backups handle concurrent readers (WAL mode)
- Do NOT delete backups while Pi services are running

---

## Next Steps After Backup

1. ✅ Backup complete
2. → Begin multi-project capability investigation (read-only on code)
3. → Assess SQLite schema for project support
4. → Create investigation report
5. → Plan development stages
6. → If proceeding: use this checkpoint as a restore point

---

## Contact & Support

If restore is needed:
1. Stop all services on Pi: `sudo systemctl stop pocketbot-ble.service gemini-live.service`
2. Use restore scenario above
3. Verify data integrity: `sqlite3 data/memory.db ".schema"`
4. Restart services: `sudo systemctl start pocketbot-ble.service gemini-live.service`

---

**Backup created:** See `BACKUP_MANIFEST.json`  
**Last verified:** See verification log below
