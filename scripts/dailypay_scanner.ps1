# DailyPay VDP Scanner v1.0
# Run in PowerShell: ./dailypay_scanner.ps1
# Purpose: Scan DailyPay's extensive subdomain infrastructure for common vulnerabilities
# DailyPay has 383+ subdomains, Signal 0.0, 100% resolution efficiency

$ErrorActionPreference = "SilentlyContinue"

function Test-VDP {
    param(
        [string]$Domain,
        [string]$Label
    )
    
    Write-Host "`n=== Testing: $Label ($Domain) ===" -ForegroundColor Cyan

    # 1. Server headers (Information Disclosure)
    try {
        $Response = Invoke-WebRequest -Uri "https://$Domain" -UseBasicParsing -TimeoutSec 5 -ErrorAction Stop
        $Server = $Response.Headers["Server"]
        if ($Server) {
            Write-Host "[INFO] Server: $Server" -ForegroundColor Yellow
        }
    } catch {
        Write-Host "  [WARN] Cannot reach $Domain" -ForegroundColor Red
    }

    # 2. Exposed .git/config
    try {
        $Response = Invoke-WebRequest -Uri "https://$Domain/.git/config" -UseBasicParsing -TimeoutSec 5 -ErrorAction Stop
        if ($Response.StatusCode -eq 200) {
            Write-Host "[VULN] Exposed .git/config found!" -ForegroundColor Red
            $Response.Content | Out-File -FilePath "git_leak_$Domain.txt" -Encoding utf8
        }
    } catch {}

    # 3. Exposed .env
    try {
        $Response = Invoke-WebRequest -Uri "https://$Domain/.env" -UseBasicParsing -TimeoutSec 5 -ErrorAction Stop
        if ($Response.StatusCode -eq 200) {
            Write-Host "[VULN] Exposed .env found!" -ForegroundColor Red
            $Response.Content | Out-File -FilePath "env_leak_$Domain.txt" -Encoding utf8
        }
    } catch {}

    # 4. Open Redirects - DailyPay VDP excludes them unless significant impact
    # But we still check — a significant redirect could be high severity
    $Params = @(
        "redirect", "next", "url", "return", "redirect_to",
        "go", "dest", "goto", "callback", "continue",
        "redirect_uri", "post_login_redirect", "returnUrl",
        "nextUrl", "return_path", "redir"
    )
    foreach ($Param in $Params) {
        try {
            $TestUrl = "https://$Domain/${Param}=https://evil.com"
            $Response = Invoke-WebRequest -Uri $TestUrl -UseBasicParsing -TimeoutSec 5 -ErrorAction Stop -MaximumRedirection 0 -ErrorAction SilentlyContinue
            
            if ($Response.StatusCode -eq 301 -or $Response.StatusCode -eq 302) {
                $Location = $Response.Headers["Location"]
                if ($Location -and $Location -notlike "*dailypay*" -and $Location -notlike "*dpfriday*" -and $Location -notlike "/*") {
                    Write-Host "[VULN] Open Redirect! $TestUrl -> $Location" -ForegroundColor Red
                }
            }
        } catch {
            if ($_.Exception.Response -and ($_.Exception.Response.StatusCode -eq 301 -or $_.Exception.Response.StatusCode -eq 302)) {
                $Location = $_.Exception.Response.Headers["Location"]
                if ($Location -and $Location -notlike "*dailypay*" -and $Location -notlike "*dpfriday*" -and $Location -notlike "/*") {
                    Write-Host "[VULN] Open Redirect! https://$Domain/${Param}=https://evil.com -> $Location" -ForegroundColor Red
                }
            }
        }
    }

    # 5. robots.txt check
    try {
        $Response = Invoke-WebRequest -Uri "https://$Domain/robots.txt" -UseBasicParsing -TimeoutSec 5 -ErrorAction Stop
        if ($Response.StatusCode -eq 200) {
            if ($Response.Headers["Content-Type"] -like "*html*" -or $Response.Headers["Content-Type"] -like "*word*") {
                Write-Host "[INFO] robots.txt returns HTML/Word (misconfiguration)" -ForegroundColor Yellow
            }
        }
    } catch {}

    # 6. Check for exposed API endpoints (DailyPay has many)
    try {
        $Response = Invoke-WebRequest -Uri "https://$Domain/api/v1/users" -UseBasicParsing -TimeoutSec 5 -ErrorAction Stop
        if ($Response.StatusCode -eq 200 -or $Response.StatusCode -eq 401) {
            Write-Host "[INFO] API endpoint active on $Domain" -ForegroundColor Green
        }
    } catch {}

    # 7. Check for staging environments (common misconfiguration)
    if ($Domain -notmatch "staging") {
        try {
            $Staging = $Domain -replace "\.", ".staging."
            if ($Staging -ne $Domain) {
                $StagingResp = Invoke-WebRequest -Uri "https://$Staging" -UseBasicParsing -TimeoutSec 5 -ErrorAction Stop -ErrorAction SilentlyContinue
                if ($StagingResp.StatusCode -eq 200) {
                    Write-Host "[INFO] Staging environment found: $Staging" -ForegroundColor Green
                }
            }
        } catch {}
    }
}

Write-Host "==========================================" -ForegroundColor Green
Write-Host "  DailyPay VDP Scanner (Signal 0.0, 383+ subdomains)" -ForegroundColor Green
Write-Host "==========================================" -ForegroundColor Green

# --- DailyPay Domains (from VDP scope and known infrastructure) ---
$Domains = @(
    @{Name = "api.dailypay.com"; Label = "DailyPay API (in scope)"},
    @{Name = "app.dailypay.com"; Label = "DailyPay App (in scope)"},
    @{Name = "api.dpfriday.com"; Label = "DailyPay Friday API (in scope)"},
    @{Name = "extend-api.dailypay.com"; Label = "DailyPay Extend API (in scope)"},
    @{Name = "www.dailypay.com"; Label = "DailyPay www"},
    @{Name = "dailypay.com"; Label = "DailyPay Main"},
    @{Name = "assets.dailypay.com"; Label = "DailyPay Assets"},
    @{Name = "lp.dailypay.com"; Label = "DailyPay Landing Pages"},
    @{Name = "help.dailypay.com"; Label = "DailyPay Help"},
    @{Name = "blog.dailypay.com"; Label = "DailyPay Blog"},
    @{Name = "cdn.dailypay.com"; Label = "DailyPay CDN"},
    @{Name = "staging.dailypay.com"; Label = "DailyPay Staging"},
    @{Name = "dev.dailypay.com"; Label = "DailyPay Dev"},
    @{Name = "test.dailypay.com"; Label = "DailyPay Test"},
    @{Name = "portal.dailypay.com"; Label = "DailyPay Portal"},
    @{Name = "admin.dailypay.com"; Label = "DailyPay Admin"},
    @{Name = "api.dailypay.com"; Label = "DailyPay API"},
    @{Name = "staging.dailypay.com"; Label = "DailyPay Staging"},
    @{Name = "dev.dailypay.com"; Label = "DailyPay Dev"}
)

foreach ($D in $Domains) {
    Test-VDP -Domain $D.Name -Label $D.Label
    Start-Sleep -Milliseconds 500
}

Write-Host "`n=== Scan Complete ===" -ForegroundColor Green
Write-Host "Check for git_leak_*.txt or env_leak_*.txt in this folder."
