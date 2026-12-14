# Multi-VDP Scanner v1.0
# Run in PowerShell: ./multi_vdp_scanner.ps1
# Purpose: Scan Signal 0.0 VDP targets for common vulnerabilities

$ErrorActionPreference = "SilentlyContinue"

function Test-VDP {
    param(
        [string]$Domain,
        [string]$Label
    )
    
    Write-Host "`n=== Testing: $Label ($Domain) ===" -ForegroundColor Cyan

    # 1. Server headers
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

    # 4. Open Redirects
    $Params = @("next", "url", "redirect", "return", "redirect_to", "go", "dest", "goto", "callback", "continue")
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

    # 5. robots.txt check
    try {
        $Response = Invoke-WebRequest -Uri "https://$Domain/robots.txt" -UseBasicParsing -TimeoutSec 5 -ErrorAction Stop
        if ($Response.StatusCode -eq 200) {
            if ($Response.Headers["Content-Type"] -like "*html*" -or $Response.Headers["Content-Type"] -like "*word*") {
                Write-Host "[INFO] robots.txt returns HTML/Word (misconfiguration)" -ForegroundColor Yellow
            }
        }
    } catch {}
}

Write-Host "==========================================" -ForegroundColor Green
Write-Host "  Multi-VDP Scanner (Signal 0.0)" -ForegroundColor Green
Write-Host "==========================================" -ForegroundColor Green

# --- Target Groups ---
$TargetGroups = @(
    @{
        Name = "Zebra VDP"
        Domains = @(
            @{Domain = "zebra.com"; Label = "Zebra Main"},
            @{Domain = "www.zebra.com"; Label = "Zebra www"},
            @{Domain = "proflect.com"; Label = "Zebra (profitect)"},
            @{Domain = "mywebex.com"; Label = "Zebra Webex"},
            @{Domain = "spscommerce.com"; Label = "Zebra (SPS Commerce)"},
            @{Domain = "zebra.com"; Label = "Zebra Main"}
        )
    },
    @{
        Name = "Bose VDP"
        Domains = @(
            @{Domain = "bose.com"; Label = "Bose Main"},
            @{Domain = "www.bose.com"; Label = "Bose www"},
            @{Domain = "support.bose.com"; Label = "Bose Support"},
            @{Domain = "musiccenter.bose.com"; Label = "Bose Music Center"},
            @{Domain = "community.bose.com"; Label = "Bose Community"},
            @{Domain = "mybose.com"; Label = "Bose My Account"}
        )
    },
    @{
        Name = "DailyPay VDP"
        Domains = @(
            @{Domain = "dailypay.com"; Label = "DailyPay Main"},
            @{Domain = "www.dailypay.com"; Label = "DailyPay www"},
            @{Domain = "app.dailypay.com"; Label = "DailyPay App"},
            @{Domain = "api.dailypay.com"; Label = "DailyPay API"},
            @{Domain = "help.dailypay.com"; Label = "DailyPay Help"}
        )
    },
    @{
        Name = "Mueller Water VDP"
        Domains = @(
            @{Domain = "muellerwaterproducts.com"; Label = "Mueller Water Main"},
            @{Domain = "www.muellerwaterproducts.com"; Label = "Mueller Water www"},
            @{Domain = "mwp.muellerwaterproducts.com"; Label = "Mueller Water Portal"},
            @{Domain = "portal.muellerwaterproducts.com"; Label = "Mueller Water Portal"}
        )
    }
)

foreach ($Group in $TargetGroups) {
    Write-Host "`n--- $($Group.Name) ---" -ForegroundColor Magenta
    foreach ($D in $Group.Domains) {
        Test-VDP -Domain $D.Domain -Label $D.Label
        Start-Sleep -Milliseconds 500
    }
}

Write-Host "`n=== Scan Complete ===" -ForegroundColor Green
Write-Host "Check for git_leak_*.txt or env_leak_*.txt in this folder."
