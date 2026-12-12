# XP Inc VDP Scanner v1.0
# Run in PowerShell: ./xp_inc_scanner.ps1
# Purpose: Check for common vulnerabilities in XP Inc VDP

$ErrorActionPreference = "SilentlyContinue"

function Test-VDP {
    param(
        [string]$Domain,
        [string]$Label
    )
    
    Write-Host "`n=== Testing: $Label ($Domain) ===" -ForegroundColor Cyan

    # 1. Check server headers (Information Disclosure)
    try {
        $Response = Invoke-WebRequest -Uri "https://$Domain" -UseBasicParsing -TimeoutSec 5 -ErrorAction Stop
        $Server = $Response.Headers["Server"]
        if ($Server) {
            Write-Host "[INFO] Server header found: $Server" -ForegroundColor Yellow
        }
    } catch {
        Write-Host "  [WARN] Cannot reach $Domain" -ForegroundColor Red
    }

    # 2. Check for exposed .git/config
    try {
        $Response = Invoke-WebRequest -Uri "https://$Domain/.git/config" -UseBasicParsing -TimeoutSec 5 -ErrorAction Stop
        if ($Response.StatusCode -eq 200) {
            Write-Host "[VULN] Exposed .git/config found!" -ForegroundColor Red
            $Response.Content | Out-File -FilePath "git_leak_$Domain.txt" -Encoding utf8
        }
    } catch {}

    # 3. Check for exposed .env
    try {
        $Response = Invoke-WebRequest -Uri "https://$Domain/.env" -UseBasicParsing -TimeoutSec 5 -ErrorAction Stop
        if ($Response.StatusCode -eq 200) {
            Write-Host "[VULN] Exposed .env file found!" -ForegroundColor Red
            $Response.Content | Out-File -FilePath "env_leak_$Domain.txt" -Encoding utf8
        }
    } catch {}

    # 4. Check for Open Redirect via common parameters
    $Params = @("next", "url", "redirect", "return", "redirect_to", "go", "dest", "goto")
    foreach ($Param in $Params) {
        try {
            $TestUrl = "https://$Domain/${Param}=https://evil.com"
            $Response = Invoke-WebRequest -Uri $TestUrl -UseBasicParsing -TimeoutSec 5 -ErrorAction Stop -MaximumRedirection 0 -ErrorAction SilentlyContinue
            
            if ($Response.StatusCode -eq 301 -or $Response.StatusCode -eq 302) {
                $Location = $Response.Headers["Location"]
                if ($Location -and $Location -notlike "*$Domain*" -and $Location -notlike "/*") {
                    Write-Host "[VULN] Open Redirect! $TestUrl -> $Location" -ForegroundColor Red
                }
            }
        } catch {
            if ($_.Exception.Response -and ($_.Exception.Response.StatusCode -eq 301 -or $_.Exception.Response.StatusCode -eq 302)) {
                $Location = $_.Exception.Response.Headers["Location"]
                if ($Location -and $Location -notlike "*$Domain*" -and $Location -notlike "/*") {
                    Write-Host "[VULN] Open Redirect! https://$Domain/${Param}=https://evil.com -> $Location" -ForegroundColor Red
                }
            }
        }
    }

    # 5. Check robots.txt
    try {
        $Response = Invoke-WebRequest -Uri "https://$Domain/robots.txt" -UseBasicParsing -TimeoutSec 5 -ErrorAction Stop
        if ($Response.StatusCode -eq 200) {
            if ($Response.Headers["Content-Type"] -like "*html*" -or $Response.Headers["Content-Type"] -like "*word*") {
                Write-Host "[INFO] robots.txt returns HTML/Word doc (misconfiguration)" -ForegroundColor Yellow
            }
        }
    } catch {}
}

# --- XP Inc Domains ---
$Domains = @(
    @{Name = "xp.com.br"; Domain = "xp.com.br"; Label = "XP Inc Main (BR)"},
    @{Name = "www.xp.com.br"; Domain = "www.xp.com.br"; Label = "XP Inc www"},
    @{Name = "app.xp.com.br"; Domain = "app.xp.com.br"; Label = "XP Inc App"},
    @{Name = "api.xp.com.br"; Domain = "api.xp.com.br"; Label = "XP Inc API"},
    @{Name = "open.xp.com.br"; Domain = "open.xp.com.br"; Label = "XP Inc Open"},
    @{Name = "developer.xp.com.br"; Domain = "developer.xp.com.br"; Label = "XP Inc Developer"},
    @{Name = "status.xp.com.br"; Domain = "status.xp.com.br"; Label = "XP Inc Status"},
    @{Name = "blog.xp.com.br"; Domain = "blog.xp.com.br"; Label = "XP Inc Blog"}
)

Write-Host "==========================================" -ForegroundColor Green
Write-Host "  XP Inc VDP Scanner" -ForegroundColor Green
Write-Host "==========================================" -ForegroundColor Green
Write-Host "Scanning domains... (this may take a minute)"

foreach ($D in $Domains) {
    Test-VDP -Domain $D.Domain -Label $D.Label
    Start-Sleep -Milliseconds 500
}

Write-Host "`n=== Scan Complete ===" -ForegroundColor Green
Write-Host "Check for files like git_leak_*.txt or env_leak_*.txt in this folder."
