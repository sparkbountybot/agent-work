# IBM VDP Scanner v1.0
# Run in PowerShell: ./ibm_scanner.ps1
# Purpose: Check for common vulnerabilities in IBM VDP (Signal 0.0)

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
        $CSP = $Response.Headers["Content-Security-Policy"]
        if ($Server) {
            Write-Host "[INFO] Server header: $Server" -ForegroundColor Yellow
        }
        if ($CSP) {
            # Check if CSP is report-only (misconfiguration)
            if ($CSP -like "*report-only*" -or $CSP -like "*unsafe-inline*") {
                Write-Host "[INFO] CSP is report-only or has unsafe-inline (common misconfig)" -ForegroundColor Yellow
            }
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

    # 4. Check for Open Redirect - common patterns found in IBM infra
    # IBM Security Verify Access has known OAuth redirect_uri issues
    # Also check ExpressJS/Jetty redirect patterns
    $Params = @(
        "redirect_uri",      # OAuth redirect (IBM Security Verify Access CVE-2024-35133)
        "next", "url", "redirect", "return", "redirect_to", 
        "go", "dest", "goto", "continue",
        "callback", "post_login_redirect", "returnUrl"
    )
    foreach ($Param in $Params) {
        try {
            $TestUrl = "https://$Domain/${Param}=https://evil.com"
            $Response = Invoke-WebRequest -Uri $TestUrl -UseBasicParsing -TimeoutSec 5 -ErrorAction Stop -MaximumRedirection 0 -ErrorAction SilentlyContinue
            
            if ($Response.StatusCode -eq 301 -or $Response.StatusCode -eq 302) {
                $Location = $Response.Headers["Location"]
                if ($Location -and $Location -notlike "*ibm*" -and $Location -notlike "/*") {
                    Write-Host "[VULN] Open Redirect! $TestUrl -> $Location" -ForegroundColor Red
                }
            }
        } catch {
            if ($_.Exception.Response -and ($_.Exception.Response.StatusCode -eq 301 -or $_.Exception.Response.StatusCode -eq 302)) {
                $Location = $_.Exception.Response.Headers["Location"]
                if ($Location -and $Location -notlike "*ibm*" -and $Location -notlike "/*") {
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

    # 6. Check for security.txt
    try {
        $Response = Invoke-WebRequest -Uri "https://$Domain/.well-known/security.txt" -UseBasicParsing -TimeoutSec 5 -ErrorAction Stop
        if ($Response.StatusCode -eq 200) {
            Write-Host "[OK] security.txt found (good practice)" -ForegroundColor Green
        }
    } catch {}
}

# --- IBM Domains ---
# IBM has many subdomains. Focus on most common ones.
$Domains = @(
    @{Name = "ibm.com"; Domain = "ibm.com"; Label = "IBM Main"},
    @{Name = "www.ibm.com"; Domain = "www.ibm.com"; Label = "IBM www"},
    @{Name = "developer.ibm.com"; Domain = "developer.ibm.com"; Label = "IBM Developer"},
    @{Name = "cloud.ibm.com"; Domain = "cloud.ibm.com"; Label = "IBM Cloud"},
    @{Name = "watson.ibm.com"; Domain = "watson.ibm.com"; Label = "IBM Watson"},
    @{Name = "analytics.ibm.com"; Domain = "analytics.ibm.com"; Label = "IBM Analytics"},
    @{Name = "data.ibm.com"; Domain = "data.ibm.com"; Label = "IBM Data"},
    @{Name = "ibmcloud.com"; Domain = "ibmcloud.com"; Label = "IBM Cloud (main)"},
    @{Name = "login.ibm.com"; Domain = "login.ibm.com"; Label = "IBM Login"},
    @{Name = "security.ibm.com"; Domain = "security.ibm.com"; Label = "IBM Security"},
    @{Name = "watson.com"; Domain = "watson.com"; Label = "Watson.com"},
    @{Name = "redhat.com"; Domain = "redhat.com"; Label = "Red Hat (IBM owned)"},
    @{Name = "ibmcorp.com"; Domain = "ibmcorp.com"; Label = "IBM Corp"}
)

Write-Host "==========================================" -ForegroundColor Green
Write-Host "  IBM VDP Scanner (Signal 0.0)" -ForegroundColor Green
Write-Host "==========================================" -ForegroundColor Green
Write-Host "Scanning domains... (this may take a minute)"

foreach ($D in $Domains) {
    Test-VDP -Domain $D.Domain -Label $D.Label
    Start-Sleep -Milliseconds 500
}

Write-Host "`n=== Scan Complete ===" -ForegroundColor Green
Write-Host "Check for files like git_leak_*.txt or env_leak_*.txt in this folder."
