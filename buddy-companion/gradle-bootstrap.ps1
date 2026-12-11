# Gradle Bootstrap - Downloads and sets up Gradle wrapper

$gradle_version = "8.5"
$gradle_base = "$env:USERPROFILE\.gradle"
$dists_dir = "$gradle_base\wrapper\dists"
$gradle_dist = "gradle-$gradle_version-bin"

Write-Host "Gradle wrapper bootstrap"
Write-Host "Version: $gradle_version"
Write-Host "Cache directory: $dists_dir"
Write-Host ""

# Download distribution
$url = "https://services.gradle.org/distributions/$gradle_dist.zip"
$zip_path = "$dists_dir\$gradle_dist.zip"

Write-Host "Downloading Gradle $gradle_version..."
if (-not (Test-Path $dists_dir)) {
    New-Item -ItemType Directory -Path $dists_dir -Force | Out-Null
}

Invoke-WebRequest -Uri $url -OutFile $zip_path -TimeoutSec 300

Write-Host "Extracting..."
Expand-Archive -Path $zip_path -DestinationPath $dists_dir -Force

Write-Host "Done! Gradle is ready."
