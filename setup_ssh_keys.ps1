# Setup SSH passwordless access to Raspberry Pi
# Run this in PowerShell on Windows

$sshDir = "$env:USERPROFILE\.ssh"
$keyFile = "$sshDir\id_rsa"
$piUser = "bob"
$piHost = "pocketbot"

Write-Host "=================================" -ForegroundColor Cyan
Write-Host "SSH Passwordless Setup for Pi"
Write-Host "=================================" -ForegroundColor Cyan

# Step 1: Create .ssh directory if it doesn't exist
if (-not (Test-Path $sshDir)) {
    Write-Host "`n1. Creating .ssh directory..."
    New-Item -ItemType Directory -Path $sshDir -Force | Out-Null
    Write-Host "   ✅ Created $sshDir"
} else {
    Write-Host "`n1. .ssh directory already exists"
}

# Step 2: Generate SSH key pair if it doesn't exist
if (-not (Test-Path $keyFile)) {
    Write-Host "`n2. Generating SSH key pair..."
    ssh-keygen -t rsa -b 4096 -f $keyFile -N "" -C "$env:USERNAME@$env:COMPUTERNAME"
    Write-Host "   ✅ Generated RSA key pair:"
    Write-Host "      Private: $keyFile"
    Write-Host "      Public:  $keyFile.pub"
} else {
    Write-Host "`n2. SSH key pair already exists at $keyFile"
}

# Step 3: Copy public key to Pi
Write-Host "`n3. Copying public key to Pi..."
Write-Host "   Enter password for $piUser@$piHost when prompted..."

$pubKeyContent = Get-Content "$keyFile.pub"
ssh $piUser@$piHost "mkdir -p ~/.ssh && echo '$pubKeyContent' >> ~/.ssh/authorized_keys && chmod 600 ~/.ssh/authorized_keys && chmod 700 ~/.ssh"

if ($LASTEXITCODE -eq 0) {
    Write-Host "   ✅ Public key installed on Pi"
} else {
    Write-Host "   ❌ Failed to install public key. Check the error above."
    Exit 1
}

# Step 4: Test passwordless access
Write-Host "`n4. Testing passwordless SSH connection..."
$testResult = ssh $piUser@$piHost "echo 'SSH passwordless access working!'"

if ($LASTEXITCODE -eq 0) {
    Write-Host "   ✅ Passwordless access confirmed!"
    Write-Host "   Output: $testResult"
} else {
    Write-Host "   ❌ Connection failed. Try connecting manually to troubleshoot."
    Exit 1
}

Write-Host "`n=================================" -ForegroundColor Green
Write-Host "✅ SSH Setup Complete!"
Write-Host "=================================" -ForegroundColor Green
Write-Host ""
Write-Host "You can now use SSH without entering a password:"
Write-Host "  ssh $piUser@$piHost"
Write-Host ""
