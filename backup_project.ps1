# PowerShell backup script for Pocketbot project
# Creates timestamped backup of data directory and manifests

param(
    [string]$ProjectRoot = "C:\RAS AI V4",
    [string]$BackupLabel = "pre-investigation"
)

# Generate timestamp
$timestamp = Get-Date -Format "yyyyMMdd-THHmmssZ"
$backupName = "backup-$BackupLabel-$timestamp"
$backupDir = Join-Path $ProjectRoot "backups" $backupName

# Create backup directories
Write-Host "Creating backup directory: $backupDir"
New-Item -ItemType Directory -Path $backupDir -Force | Out-Null
New-Item -ItemType Directory -Path "$backupDir\data" -Force | Out-Null

# Track backup contents
$manifest = @{
    timestamp = $timestamp
    backupName = $backupName
    projectRoot = $ProjectRoot
    files = @()
    directories = @()
    errors = @()
}

# Function to safely copy a file or directory
function Copy-IfExists {
    param([string]$Source, [string]$RelPath, [string]$DestBase)
    
    if (Test-Path $Source) {
        try {
            if ((Get-Item $Source).PSIsContainer) {
                Copy-Item $Source -Destination "$DestBase\$RelPath" -Recurse -Force
                $manifest.directories += @{path = $RelPath; exists = $true}
                Write-Host "✓ Copied directory: $RelPath"
            } else {
                Copy-Item $Source -Destination "$DestBase\$RelPath" -Force
                $manifest.files += @{path = $RelPath; exists = $true; size = (Get-Item $Source).Length}
                Write-Host "✓ Copied file: $RelPath"
            }
        } catch {
            $manifest.errors += @{item = $RelPath; error = $_.Exception.Message}
            Write-Host "✗ Failed to copy: $RelPath - $_" -ForegroundColor Red
        }
    } else {
        $manifest.directories += @{path = $RelPath; exists = $false}
        Write-Host "~ Skipped (doesn't exist): $RelPath"
    }
}

# Backup data directory
Write-Host "`n=== Backing up data directory ===" -ForegroundColor Cyan
Copy-IfExists -Source "$ProjectRoot\data" -RelPath "data" -DestBase $backupDir

# Backup config files
Write-Host "`n=== Backing up config files ===" -ForegroundColor Cyan
Copy-IfExists -Source "$ProjectRoot\config.py" -RelPath "config.py" -DestBase $backupDir
Copy-IfExists -Source "$ProjectRoot\requirements.txt" -RelPath "requirements.txt" -DestBase $backupDir
Copy-IfExists -Source "$ProjectRoot\.env" -RelPath ".env" -DestBase $backupDir

# Backup environment example
Copy-IfExists -Source "$ProjectRoot\.env.example" -RelPath ".env.example" -DestBase $backupDir

# Create manifest file
Write-Host "`n=== Creating backup manifest ===" -ForegroundColor Cyan
$manifestJson = ConvertTo-Json -InputObject $manifest -Depth 3
$manifestPath = Join-Path $backupDir "manifest.json"
$manifestJson | Out-File -FilePath $manifestPath -Encoding UTF8
Write-Host "✓ Manifest saved: manifest.json"

# Create README in backup
$readmeContent = @"
# Pocketbot Backup: $backupName

**Created:** $timestamp
**Purpose:** $BackupLabel

## Contents

This backup contains:
- **data/** - Persistent storage (memory.db, voice_output.json, etc.)
- **config.py** - Python configuration
- **requirements.txt** - Dependency manifest
- **.env** - Environment variables (if present)
- **manifest.json** - This backup's metadata

## To Restore

### Option 1: Restore entire data directory
``````powershell
Copy-Item "$backupDir\data" -Destination "C:\RAS AI V4\data" -Recurse -Force
``````

### Option 2: Restore specific file (e.g., memory.db)
``````powershell
Copy-Item "$backupDir\data\memory.db" -Destination "C:\RAS AI V4\data\memory.db" -Force
``````

### Option 3: Code + data rollback (via Git)
``````bash
cd C:\RAS AI V4
git reset --hard <commit-sha-or-tag>
# Then restore data files from this backup
``````

## Git Checkpoint

Before creating this backup, a Git commit and tag were created:
- Run \`git tag\` to list available checkpoints
- Run \`git show <tag-name>\` to view checkpoint details
- Run \`git checkout <tag-name>\` to restore to that point

## Notes

- This backup is created for investigation purposes only
- Do NOT make permanent changes without committing to Git
- Restore data from this backup only if explicitly needed
- Never overwrite this backup directory; create new backups for each milestone
"@

$readmeContent | Out-File -FilePath "$backupDir\README.md" -Encoding UTF8
Write-Host "✓ Created backup README"

# Display backup summary
Write-Host "`n=== Backup Summary ===" -ForegroundColor Green
Write-Host "Location: $backupDir"
Write-Host "Files backed up: $($manifest.files.Count)"
Write-Host "Directories backed up: $($manifest.directories.Where({$_.exists}).Count)"
Write-Host "Errors: $($manifest.errors.Count)"

if ($manifest.errors.Count -gt 0) {
    Write-Host "`nWarnings:" -ForegroundColor Yellow
    $manifest.errors | ForEach-Object { Write-Host "  - $($_.item): $($_.error)" }
}

Write-Host "`n✓ Backup complete: $backupName" -ForegroundColor Green
Write-Host "Backup directory: $backupDir`n"

# Return backup directory for caller
return $backupDir
