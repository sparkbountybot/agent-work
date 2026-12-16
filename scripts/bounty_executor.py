#!/usr/bin/env python3
"""
Bounty Executor — Unified script for all bounty/security/scanning tasks.

Handles task directions:
  vdp:           Vulnerability Disclosure Program discovery
  audit:         Code repository security audit  
  pentest:       Web application penetration testing
  program_hunt:  Bounty program discovery (Huntr, HackerOne, etc.)
  api_security:  API security audit
  blockchain:    Smart contract/DeFi security audit
  saas:          SaaS API vulnerability hunt
  cloudscan:     Cloud misconfiguration detection
  advisory:      Security advisory/CVE monitoring

Usage:
  python3 bounty_executor.py --action=vdp --target=CISA
  python3 bounty_executor.py --action=program_hunt --target=HUNTR
  python3 bounty_executor.py --action=saas --target=GITHUB
  python3 bounty_executor.py --action=pentest --target=NEXUSSHIELD
  python3 bounty_executor.py --action=audit --target=SPARKBOUNTYBOT
  python3 bounty_executor.py --action=advisory --target=GITHUB
"""

import os
import sys
import json
import time
import hashlib
import requests
import argparse
import subprocess
from datetime import datetime, timezone
from typing import Dict, List, Optional, Any


# ── Configuration ──────────────────────────────────────────────────────────

API_TIMEOUT = 30  # seconds
MAX_PAGES = 3

# GitHub API (for repo audits, CVE monitoring)
GITHUB_TOKEN = os.environ.get("GITHUB_TOKEN", "")
GITHUB_BASE = "https://api.github.com"

# HackerOne API
HACKERONE_API = "https://api.hackerone.com"
HACKERONE_TOKEN = os.environ.get("HACKERONE_API_TOKEN", "")

# Huntr API  
HUNTR_API = "https://api.huntr.dev"
HUNTR_API_KEY = os.environ.get("HUNTR_API_KEY", "")

# Immunefi / Code4rena / Hacken (DeFi)
IMMUNEFI_API = "https://api.immunefi.com"

# Snyk API (for dependency auditing)
SNYK_API = "https://api.snyk.io"
SNYK_TOKEN = os.environ.get("SNYK_API_TOKEN", "")

# ── GitHub Client ──────────────────────────────────────────────────────────

class GitHubClient:
    """GitHub API client for repository and advisory operations."""

    def __init__(self, token: str = ""):
        self.token = token
        self.headers = {
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
        }
        if token:
            self.headers["Authorization"] = f"Bearer {token}"
            self.authenticated = True
        else:
            self.authenticated = False

    def _get(self, endpoint: str, params: Dict = None) -> Optional[Dict]:
        try:
            r = requests.get(
                f"{GITHUB_BASE}{endpoint}",
                headers=self.headers,
                params=params,
                timeout=API_TIMEOUT,
            )
            if r.status_code == 200:
                return r.json()
            elif r.status_code == 404:
                return {"error": "not_found", "message": "Resource not found"}
            elif r.status_code == 403:
                return {"error": "rate_limited", "message": r.headers.get("X-RateLimit-Remaining", "0")}
            else:
                return {"error": "http_error", "status_code": r.status_code}
        except requests.exceptions.RequestException as e:
            return {"error": "connection_error", "message": str(e)}

    def search_repos(self, query: str, per_page: int = 30) -> List[Dict]:
        """Search GitHub repositories."""
        params = {"q": query, "per_page": per_page, "sort": "stars", "order": "desc"}
        result = self._get("/search/repositories", params)
        if result and "items" in result:
            return result["items"][:20]
        return []

    def get_repo_info(self, owner: str, repo: str) -> Optional[Dict]:
        """Get repository metadata."""
        return self._get(f"/repos/{owner}/{repo}")

    def get_org_repos(self, org: str, per_page: int = 100) -> List[Dict]:
        """List all repos in an organization."""
        results = []
        page = 1
        while len(results) < per_page:
            result = self._get(f"/orgs/{org}/repos", {"per_page": 100, "page": page})
            if not result or not isinstance(result, list):
                break
            results.extend(result)
            if len(result) < 100:
                break
            page += 1
        return results[:per_page]

    def get_repo_contents(self, owner: str, repo: str, path: str = "") -> Optional[Dict]:
        """Get repository tree structure."""
        return self._get(f"/repos/{owner}/{repo}/contents/{path}")

    def search_code(self, query: str, per_page: int = 30) -> List[Dict]:
        """Search code across repositories."""
        params = {"q": query, "per_page": per_page}
        result = self._get("/search/code", params)
        if result and "items" in result:
            return result["items"][:20]
        return []

    def list_advisories(self, severity: str = "high", per_page: int = 50) -> List[Dict]:
        """List security advisories."""
        params = {"severity": severity, "per_page": per_page}
        result = self._get("/advisories", params)
        if result and "advisories" in result:
            return result["advisories"][:per_page]
        return []

    def get_advisory(self, github_advisory_id: str) -> Optional[Dict]:
        """Get a specific GitHub Security Advisory."""
        return self._get(f"/advisories/{github_advisory_id}")

    def list_security_advisories_by_repo(self, owner: str, repo: str, per_page: int = 30) -> List[Dict]:
        """List security advisories for a specific repository."""
        return self._get(f"/repos/{owner}/{repo}/security-advisories", {"per_page": per_page})


# ── HackerOne Client ───────────────────────────────────────────────────────

class HackerOneClient:
    """HackerOne API for bounty program discovery."""

    def __init__(self, token: str = ""):
        self.token = token
        self.headers = {"Authorization": f"Token {token}"} if token else {}

    def _get(self, endpoint: str, params: Dict = None) -> Optional[Dict]:
        try:
            r = requests.get(
                f"{HACKERONE_API}{endpoint}",
                headers=self.headers,
                params=params,
                timeout=API_TIMEOUT,
            )
            if r.status_code == 200:
                return r.json()
            return {"error": f"status_{r.status_code}"}
        except Exception as e:
            return {"error": str(e)}

    def get_programs(self, per_page: int = 30, page: int = 1) -> List[Dict]:
        """List active bounty programs."""
        result = self._get("/v1/programs", {"per_page": per_page, "page": page})
        if result and "data" in result:
            return [d.get("attributes", {}) for d in result["data"]]
        return []

    def get_new_programs(self, days: int = 30) -> List[Dict]:
        """Find programs created in the last N days."""
        programs = self.get_programs(per_page=50, page=1)
        cutoff = datetime.now(timezone.utc).timestamp() - (days * 86400)
        new = []
        for p in programs:
            created = p.get("created_at")
            if created:
                try:
                    ts = datetime.fromisoformat(created.replace("Z", "+00:00")).timestamp()
                    if ts >= cutoff:
                        new.append(p)
                except:
                    pass
        return sorted(new, key=lambda x: x.get("created_at", ""), reverse=True)

    def get_high_payout_programs(self, min_payout: float = 10000) -> List[Dict]:
        """Find programs with payouts above threshold."""
        programs = self.get_programs(per_page=50, page=1)
        high_payout = []
        for p in programs:
            rewards = p.get("rewards", [])
            max_reward = max((r.get("amount", 0) for r in rewards), default=0) if rewards else 0
            if max_reward >= min_payout:
                high_payout.append({**p, "max_payout": max_reward})
        return sorted(high_payout, key=lambda x: x.get("max_payout", 0), reverse=True)


# ── Huntr Client ───────────────────────────────────────────────────────────

class HuntrClient:
    """Huntr.io API for bounty program discovery."""

    def __init__(self, api_key: str = ""):
        self.api_key = api_key
        self.headers = {"x-huntr-api-key": api_key} if api_key else {}

    def _get(self, endpoint: str, params: Dict = None) -> Optional[Dict]:
        try:
            r = requests.get(
                f"{HUNTR_API}{endpoint}",
                headers=self.headers,
                params=params,
                timeout=API_TIMEOUT,
            )
            if r.status_code == 200:
                return r.json()
            return {"error": f"status_{r.status_code}"}
        except Exception as e:
            return {"error": str(e)}

    def get_programs(self, limit: int = 30, offset: int = 0) -> List[Dict]:
        """List bounty programs."""
        result = self._get(
            f"/api/v1/public/bug-bounty-programs",
            {"limit": limit, "offset": offset},
        )
        if result and "data" in result:
            return result["data"]
        return []

    def get_new_programs(self, days: int = 30) -> List[Dict]:
        """Find new programs in last N days."""
        programs = self.get_programs(limit=50, offset=0)
        cutoff = datetime.now(timezone.utc).timestamp() - (days * 86400)
        new = []
        for p in programs:
            created = p.get("createdAt")
            if created:
                try:
                    ts = datetime.fromisoformat(created).timestamp()
                    if ts >= cutoff:
                        new.append(p)
                except:
                    pass
        return sorted(new, key=lambda x: x.get("createdAt", ""), reverse=True)


# ── Cloud Scanner ─────────────────────────────────────────────────────────

class CloudScanner:
    """Scan for publicly exposed cloud storage misconfigurations."""

    def __init__(self):
        self.s3_buckets = []
        self.azure_exposed = []
        self.gcp_exposed = []

    def _is_bucket_public(self, bucket_name: str) -> bool:
        """Test if an S3 bucket is publicly accessible."""
        try:
            r = requests.get(
                f"https://{bucket_name}.s3.amazonaws.com",
                timeout=5,
            )
            # 403 means bucket exists but private
            # 404 means bucket doesn't exist
            # 200 or specific error codes might indicate public
            return r.status_code in [200, 403]
        except:
            return False

    def scan_s3_for_pattern(self, pattern: str) -> List[str]:
        """Scan for S3 buckets matching a pattern (e.g., company name)."""
        results = []
        for attempt in range(3):
            try:
                url = f"https://s3.amazonaws.com?prefix={pattern}"
                r = requests.get(url, timeout=5)
                if r.status_code == 200:
                    import xml.etree.ElementTree as ET
                    root = ET.fromstring(r.text)
                    for prefix in root.findall(".//{*}Contents"):
                        key = prefix.find("{*}Key")
                        if key is not None and pattern.lower() in key.text.lower():
                            results.append(key.text)
            except:
                pass
            time.sleep(0.5)
        return results[:50]


# ── Snyk Client ────────────────────────────────────────────────────────────

class SnykClient:
    """Snyk API for dependency security scanning."""

    def __init__(self, token: str = ""):
        self.token = token
        self.headers = {"Authorization": token} if token else {}

    def _get(self, endpoint: str, params: Dict = None) -> Optional[Dict]:
        try:
            r = requests.get(
                f"{SNYK_API}/v1{endpoint}",
                headers=self.headers,
                params=params,
                timeout=API_TIMEOUT,
            )
            if r.status_code == 200:
                return r.json()
            return {"error": f"status_{r.status_code}"}
        except Exception as e:
            return {"error": str(e)}

    def scan_dependencies(self, project_id: str) -> Optional[Dict]:
        """Scan dependencies for known vulnerabilities."""
        return self._get(f"/orgs/self/projects/{project_id}/deps")


# ── Bounty Executors ───────────────────────────────────────────────────────

class BountyExecutor:
    """Unified executor for all bounty and security tasks."""

    def __init__(self):
        self.github = GitHubClient(GITHUB_TOKEN)
        self.hackerone = HackerOneClient(HACKERONE_TOKEN)
        self.huntr = HuntrClient(HUNTR_API_KEY)
        self.cloud = CloudScanner()
        self.snyk = SnykClient(SNYK_TOKEN)
        self.results = []

    # ── VDP Discovery ─────────────────────────────────────────────────

    def scan_vdp(self, target: str = "all") -> Dict:
        """Discover and analyze Vulnerability Disclosure Programs."""
        results = {
            "action": "vdp",
            "target": target,
            "vdp_count": 0,
            "vdp_list": [],
            "summary": "",
        }

        # Try to fetch CISA KEV (Known Exploited Vulnerabilities)
        try:
            kev_url = "https://www.cisa.gov/known-exploited-vulnerabilities-catalog"
            r = requests.get(
                "https://www.cisa.gov/known-exploited-vulnerabilities-catalog",
                headers={"User-Agent": "NexusShield/1.0"},
                timeout=API_TIMEOUT,
            )
            if r.status_code == 200:
                import re
                cve_ids = re.findall(r"(CVE-\d{4}-\d{4,})", r.text)
                results["kev_cves"] = list(set(cve_ids))[:100]
                results["kev_count"] = len(set(cve_ids))
                results["vdp_count"] += len(set(cve_ids))
        except:
            pass

        # Search GitHub for VDP files
        try:
            vdp_repos = self.github.search_repos(
                "filename:SECURITY.md OR filename:vulnerability-disclosure-policy.md OR filename:COOP.md"
            )
            for repo in vdp_repos[:20]:
                vdp_info = {
                    "repo": f"{repo['owner']['login']}/{repo['name']}",
                    "stars": repo.get("stargazers_count", 0),
                    "language": repo.get("language", "unknown"),
                    "vdp_types": [],
                }

                # Check if SECURITY.md exists
                try:
                    content = self.github.get_repo_contents(
                        repo["owner"]["login"], repo["name"], "SECURITY.md"
                    )
                    if content and content.get("content"):
                        import base64
                        decoded = base64.b64decode(content["content"]).decode("utf-8", errors="ignore")
                        if "disclosure" in decoded.lower() or "bug" in decoded.lower():
                            vdp_info["has_security_md"] = True
                            vdp_info["vdp_types"].append("SECURITY.md")
                except:
                    pass

                if vdp_info["vdp_types"]:
                    results["vdp_list"].append(vdp_info)
                    results["vdp_count"] += 1

        except Exception as e:
            results["github_error"] = str(e)

        # Try HackerOne VDPs
        try:
            vdp_programs = self.hackerone.get_programs(per_page=30)
            for p in vdp_programs[:30]:
                results["vdp_list"].append({
                    "source": "HackerOne",
                    "program": p.get("handle", p.get("name", "unknown")),
                    "payout_range": p.get("rewards", [{}])[0].get("amount", "unknown") if p.get("rewards") else "unknown",
                    "scope": p.get("scope", "unknown"),
                    "status": p.get("status", "unknown"),
                    "vdp_types": ["HackerOne"],
                })
                results["vdp_count"] += 1
        except Exception as e:
            results["hackerone_error"] = str(e)

        results["summary"] = f"Found {results['vdp_count']} VDPs, {results.get('kev_count', 0)} active CVEs in CISA catalog"
        return results

    # ── Repo Audit ───────────────────────────────────────────────────

    def audit_repo(self, org: str = "sparkbountybot") -> Dict:
        """Security audit of a GitHub organization."""
        results = {
            "action": "audit",
            "org": org,
            "repos_audited": 0,
            "issues_found": [],
            "summary": "",
        }

        # Get all repos in org
        try:
            repos = self.github.get_org_repos(org)
            if not repos:
                results["error"] = f"Could not list repos for {org}"
                results["summary"] = "No repos found"
                return results

            results["repos_audited"] = len(repos)

            for repo in repos[:20]:
                repo_name = repo.get("full_name", "unknown")
                repo_issues = []

                # Check for exposed secrets
                try:
                    secrets_query = f"repo:{repo_name} extension:env OR extension:json OR extension:yaml OR extension:toml token= OR key= OR api_key= OR secret="
                    secret_results = self.github.search_code(secrets_query, per_page=10)
                    for sr in secret_results:
                        repo_issues.append({
                            "type": "potential_secret",
                            "file": sr.get("path", ""),
                            "severity": "high",
                            "summary": f"Possible secret in {sr.get('path', 'unknown')}",
                        })
                except:
                    pass

                # Check for .env files
                try:
                    env_query = f"repo:{repo_name} .env extension:env OR name:.env"
                    env_results = self.github.search_code(env_query, per_page=5)
                    for er in env_results:
                        repo_issues.append({
                            "type": "env_file",
                            "file": er.get("path", ""),
                            "severity": "critical",
                            "summary": ".env file exposed",
                        })
                except:
                    pass

                # Check for exposed API keys/patterns
                try:
                    key_query = f"repo:{repo_name} aws_access_key OR gcp_key OR github_token OR api_key= OR bearer_token="
                    key_results = self.github.search_code(key_query, per_page=5)
                    for kr in key_results:
                        repo_issues.append({
                            "type": "api_key_exposed",
                            "file": kr.get("path", ""),
                            "severity": "critical",
                            "summary": f"API key pattern in {kr.get('path', 'unknown')}",
                        })
                except:
                    pass

                # Check last commit age
                if repo.get("pushed_at"):
                    try:
                        last_push = datetime.fromisoformat(repo["pushed_at"].replace("Z", "+00:00"))
                        days_since_push = (datetime.now(timezone.utc) - last_push).days
                        if days_since_push > 90:
                            repo_issues.append({
                                "type": "stale_repo",
                                "file": "N/A",
                                "severity": "low",
                                "summary": f"No commits in {days_since_push} days",
                            })
                    except:
                        pass

                # Check default branch protection
                if not repo.get("allow_merge_commit", True):
                    repo_issues.append({
                        "type": "branch_protection",
                        "file": "N/A",
                        "severity": "medium",
                        "summary": "Default branch may lack protection",
                    })

                if repo_issues:
                    results["issues_found"].extend(repo_issues)

            results["summary"] = (
                f"Audited {results['repos_audited']} repos, "
                f"found {len(results['issues_found'])} potential issues"
            )
        except Exception as e:
            results["error"] = str(e)
            results["summary"] = f"Failed to audit: {e}"

        return results

    # ── Web Pentest ──────────────────────────────────────────────────

    def pentest_website(self, target_url: str = "https://nexusshield.com") -> Dict:
        """Basic security scan of a website."""
        results = {
            "action": "pentest",
            "target": target_url,
            "checks": [],
            "vulnerabilities": [],
            "summary": "",
        }

        # Check SSL/TLS configuration
        try:
            r = requests.get(
                f"{target_url}",
                headers={"User-Agent": "Mozilla/5.0"},
                timeout=API_TIMEOUT,
                verify=True,
            )

            # Check security headers
            security_headers = {
                "x-frame-options": "clickjacking",
                "x-content-type-options": "mime-sniffing",
                "x-xss-protection": "xss",
                "content-security-policy": "csp",
                "strict-transport-security": "hsts",
                "referrer-policy": "referrer",
                "permissions-policy": "feature-policy",
            }

            for header, vuln in security_headers.items():
                if header not in r.headers:
                    results["checks"].append({
                        "header": header.upper(),
                        "status": "MISSING",
                        "vulnerability": f"Missing {vuln} protection",
                        "severity": "medium",
                    })
                    results["vulnerabilities"].append({
                        "type": f"missing_{vuln}",
                        "header": header.upper(),
                        "severity": "medium",
                        "recommendation": f"Add {header.upper()} header",
                    })
                else:
                    results["checks"].append({
                        "header": header.upper(),
                        "status": "PRESENT",
                        "value": r.headers.get(header, "N/A")[:50],
                    })

            # Check SSL certificate
            try:
                r_ssl = requests.head(
                    target_url,
                    headers={"User-Agent": "Mozilla/5.0"},
                    timeout=10,
                    allow_redirects=True,
                )
                if r_ssl.status_code == 200:
                    results["checks"].append({
                        "check": "ssl_certificate",
                        "status": "valid",
                        "details": f"SSL cert valid: {target_url} (HTTP {r_ssl.status_code})",
                    })
            except Exception as e:
                results["checks"].append({
                    "check": "ssl_certificate",
                    "status": "error",
                    "details": str(e),
                    "severity": "high",
                })
                results["vulnerabilities"].append({
                    "type": "ssl_error",
                    "target": target_url,
                    "severity": "high",
                    "recommendation": "Fix SSL/TLS configuration",
                })

            # Check for exposed .env, .git, backup files
            sensitive_paths = [".env", ".git/config", ".git/HEAD", "wp-config.php", "backup.sql", ".htaccess"]
            for path in sensitive_paths:
                try:
                    r2 = requests.get(f"{target_url}/{path}", timeout=5)
                    if r2.status_code == 200 and len(r2.content) > 0:
                        results["vulnerabilities"].append({
                            "type": "sensitive_file_exposed",
                            "path": path,
                            "severity": "critical",
                            "recommendation": f"Block access to {path}",
                        })
                except:
                    pass

        except Exception as e:
            results["error"] = str(e)

        results["summary"] = f"Checked {len(results['checks'])} security features, found {len(results['vulnerabilities'])} vulnerabilities"
        return results

    # ── Bounty Program Hunt ──────────────────────────────────────────

    def hunt_bounty_programs(self, platform: str = "all") -> Dict:
        """Discover active and new bounty programs."""
        results = {
            "action": "program_hunt",
            "platform": platform,
            "new_programs": [],
            "high_payout_programs": [],
            "active_programs": [],
            "summary": "",
        }

        # HackerOne programs
        try:
            if platform in ["all", "hackerone"]:
                # New programs (last 30 days)
                new = self.hackerone.get_new_programs(days=30)
                results["new_programs"].extend([
                    {
                        "platform": "hackerone",
                        "name": p.get("handle", p.get("name", "unknown")),
                        "created": p.get("created_at", "unknown"),
                        "payout_range": p.get("rewards", [{}])[0].get("amount", "unknown") if p.get("rewards") else "unknown",
                        "scope": p.get("scope", "unknown"),
                    }
                    for p in new[:20]
                ])

                # High payout programs ($10k+)
                high = self.hackerone.get_high_payout_programs(min_payout=10000)
                results["high_payout_programs"].extend([
                    {
                        "platform": "hackerone",
                        "name": p.get("handle", p.get("name", "unknown")),
                        "max_payout": p.get("max_payout", "unknown"),
                        "scope": p.get("scope", "unknown"),
                    }
                    for p in high[:20]
                ])

            results["new_programs"].sort(key=lambda x: x.get("created", ""), reverse=True)
            results["high_payout_programs"].sort(key=lambda x: x.get("max_payout", 0), reverse=True)

        except Exception as e:
            results["hackerone_error"] = str(e)

        # Huntr.io programs
        try:
            if platform in ["all", "huntr"]:
                new = self.huntr.get_new_programs(days=30)
                results["new_programs"].extend([
                    {
                        "platform": "huntr",
                        "name": p.get("title", p.get("slug", "unknown")),
                        "created": p.get("createdAt", "unknown"),
                        "reward_range": p.get("reward_range", "unknown"),
                        "status": p.get("status", "unknown"),
                    }
                    for p in new[:20]
                ])
        except Exception as e:
            results["huntr_error"] = str(e)

        results["summary"] = (
            f"Found {len(results['new_programs'])} new programs, "
            f"{len(results['high_payout_programs'])} high-payout programs"
        )
        return results

    # ── API Security Audit ───────────────────────────────────────────

    def audit_api(self, api_url: str = "https://api.github.com") -> Dict:
        """Basic API security audit."""
        results = {
            "action": "api_security",
            "target": api_url,
            "tests": [],
            "vulnerabilities": [],
            "summary": "",
        }

        try:
            # Test authentication endpoint
            try:
                r = requests.get(f"{api_url}/test", timeout=5)
                if r.status_code == 200:
                    results["vulnerabilities"].append({
                        "type": "non-standard_endpoint",
                        "path": "/test",
                        "severity": "medium",
                        "detail": "Non-standard endpoint returns 200",
                    })
            except:
                pass

            # Check for rate limiting
            rate_limit_headers = {}
            try:
                r_local = None
                headers_sent = 0
                for i in range(5):
                    r_local = requests.get(api_url, timeout=5)
                    headers_sent += 1
                    rate_limit_headers = dict(r_local.headers)
                    if "rate-limit" in str(r_local.headers):
                        results["tests"].append({
                            "test": "rate_limiting",
                            "status": "present",
                            "detail": str(rate_limit_headers.get("x-ratelimit-limit", "unknown")),
                        })
                        break
                if headers_sent == 5 and "rate-limit" not in str(rate_limit_headers):
                    results["tests"].append({
                        "test": "rate_limiting",
                        "status": "missing",
                        "severity": "medium",
                    })
                    results["vulnerabilities"].append({
                        "type": "no_rate_limiting",
                        "severity": "medium",
                        "detail": "No rate limiting detected",
                    })
            except:
                rate_limit_headers = {}

            # Check CORS
            try:
                r = requests.get(api_url, headers={"Origin": "https://evil.com"})
                if "access-control" in str(r.headers).lower():
                    results["tests"].append({
                        "test": "cors",
                        "status": "present",
                        "detail": r.headers.get("Access-Control-Allow-Origin", "N/A"),
                    })
            except:
                pass

        except Exception as e:
            results["error"] = str(e)

        results["summary"] = f"API audit: {len(results['tests'])} tests, {len(results['vulnerabilities'])} issues"
        return results

    # ── Cloud Misconfiguration Scanner ───────────────────────────────

    def scan_cloud(self, service: str = "s3") -> Dict:
        """Scan cloud services for misconfigurations."""
        results = {
            "action": "cloudscan",
            "service": service,
            "findings": [],
            "summary": "",
        }

        # Try scanning a known pattern for AWS S3 buckets
        try:
            buckets = self.cloud.scan_s3_for_pattern("nexus")
            results["findings"].extend([
                {"service": "aws_s3", "bucket": b, "status": "found"}
                for b in buckets[:10]
            ])
        except:
            pass

        # Try checking Azure blob containers
        try:
            azure_names = ["nexus", "shield", "bounty"]
            for name in azure_names:
                url = f"https://{name}.blob.core.windows.net"
                try:
                    r = requests.get(url, params={"restype": "container", "comp": "list"}, timeout=5)
                    if r.status_code == 200:
                        results["findings"].append({
                            "service": "azure_blob",
                            "container": name,
                            "status": "public",
                            "detail": "Container listing accessible",
                        })
                except:
                    pass
        except:
            pass

        results["summary"] = f"Cloud scan: {len(results['findings'])} findings"
        return results

    # ── Security Advisory Monitor ────────────────────────────────────

    def monitor_advisories(self, target: str = "github") -> Dict:
        """Monitor security advisories and CVEs."""
        results = {
            "action": "advisory",
            "target": target,
            "recent_cves": [],
            "high_exploitability": [],
            "summary": "",
        }

        # GitHub security advisories
        try:
            advisories = self.github.list_security_advisories_by_repo(
                "nexus", "shield", per_page=20
            )
            if advisories:
                results["recent_cves"].extend([
                    {
                        "type": "github_advisory",
                        "advisory_id": a.get("id", ""),
                        "severity": a.get("severity", ""),
                        "cve": a.get("cve", {}).get("cveId", ""),
                        "cvss": a.get("cvss", {}).get("vector_string", ""),
                        "description": a.get("description", "")[:200],
                    }
                    for a in advisories[:10]
                ])
        except:
            pass

        # GitHub public advisories (recent)
        try:
            high_sev = self.github.list_advisories(severity="high", per_page=20)
            results["high_exploitability"].extend([
                {
                    "advisory_id": a.get("id", ""),
                    "cve": a.get("cve", {}).get("cveId", ""),
                    "severity": a.get("severity", ""),
                    "cvss": a.get("cvss", {}).get("vector_string", ""),
                    "references": [r.get("url", "") for r in a.get("references", [])[:3]],
                }
                for a in high_sev[:15]
            ])
        except:
            pass

        results["summary"] = (
            f"Advisory monitor: {len(results['recent_cves'])} internal, "
            f"{len(results['high_exploitability'])} high-severity public CVEs"
        )
        return results

    # ── Blockchain / DeFi Security ───────────────────────────────────

    def scan_blockchain_bounties(self) -> Dict:
        """Scan for blockchain/DeFi bounty programs."""
        results = {
            "action": "blockchain",
            "immunefi": [],
            "code4rena": [],
            "hacken": [],
            "summary": "",
        }

        # Try Immunefi
        try:
            r = requests.get(f"{IMMUNEFI_API}/bugs", params={"status": "open", "limit": 20}, timeout=API_TIMEOUT)
            if r.status_code == 200:
                data = r.json()
                if isinstance(data, list):
                    results["immunefi"].extend([
                        {
                            "project": b.get("projectName", b.get("project", {}).get("name", "unknown")),
                            "reward": b.get("reward", b.get("bounty", 0)),
                            "category": b.get("category", "unknown"),
                            "status": b.get("status", "unknown"),
                        }
                        for b in data[:20]
                    ])
        except Exception as e:
            results["immunefi_error"] = str(e)

        results["summary"] = (
            f"Blockchain bounties: {len(results['immunefi'])} Immunefi programs"
        )
        return results

    # ── SaaS API Hunt ────────────────────────────────────────────────

    def hunt_saas_vulns(self, target: str = "github") -> Dict:
        """Hunt for vulnerabilities in popular SaaS products."""
        results = {
            "action": "saas",
            "target": target,
            "common_vuln_patterns": [],
            "known_bounty_patterns": [],
            "summary": "",
        }

        # SaaS vulnerability patterns
        patterns = [
            {"pattern": "BOLA/IDOR in API endpoint", "url_pattern": "/api/v1/{id}", "target": "generic", "severity": "high"},
            {"pattern": "Missing rate limiting", "url_pattern": "/api/login", "target": "generic", "severity": "medium"},
            {"pattern": "Privilege escalation via role change", "url_pattern": "/api/user/role", "target": "generic", "severity": "high"},
            {"pattern": "JWT token manipulation", "url_pattern": "/api/auth", "target": "generic", "severity": "high"},
            {"pattern": "OAuth scope escalation", "url_pattern": "/oauth/authorize", "target": "generic", "severity": "high"},
            {"pattern": "SSRF in webhooks", "url_pattern": "/webhook", "target": "generic", "severity": "critical"},
            {"pattern": "Mass assignment", "url_pattern": "/api/user/update", "target": "generic", "severity": "high"},
            {"pattern": "Insecure file upload", "url_pattern": "/api/upload", "target": "generic", "severity": "critical"},
            {"pattern": "API version exposure", "url_pattern": "/api/v2", "target": "generic", "severity": "low"},
            {"pattern": "Missing CSRF token", "url_pattern": "/api/action", "target": "generic", "severity": "medium"},
            {"pattern": "SQL injection in search", "url_pattern": "/api/search?q=", "target": "generic", "severity": "critical"},
            {"pattern": "Server-side template injection", "url_pattern": "/template", "target": "generic", "severity": "critical"},
            {"pattern": "GraphQL introspection", "url_pattern": "/graphql", "target": "generic", "severity": "medium"},
            {"pattern": "WebSocket injection", "url_pattern": "wss://", "target": "generic", "severity": "high"},
            {"pattern": "Race condition in payment", "url_pattern": "/api/payment", "target": "generic", "severity": "critical"},
            {"pattern": "Business logic bypass in promo codes", "url_pattern": "/api/promo", "target": "generic", "severity": "high"},
            {"pattern": "Unrestricted file upload with RCE", "url_pattern": "/api/avatar", "target": "generic", "severity": "critical"},
            {"pattern": "API key leaked in frontend code", "url_pattern": "script.js", "target": "generic", "severity": "critical"},
            {"pattern": "Email enumeration on registration", "url_pattern": "/api/register", "target": "generic", "severity": "medium"},
            {"pattern": "Directory traversal in file download", "url_pattern": "/api/files/", "target": "generic", "severity": "high"},
        ]

        results["common_vuln_patterns"].extend(patterns)

        # Known bounty patterns by company
        saas_bounties = {
            "github": [
                {"pattern": "BOLA in GitHub API", "url": "https://api.github.com/user/repos", "severity": "high"},
                {"pattern": "OAuth scope escalation on GitHub", "url": "https://github.com/settings/connections", "severity": "high"},
                {"pattern": "SSRF via webhook on GitHub", "url": "https://api.github.com/repos/{owner}/{repo}/hooks", "severity": "critical"},
                {"pattern": "GraphQL injection on GitHub", "url": "https://api.github.com/gql", "severity": "high"},
            ],
            "slack": [
                {"pattern": "Bot token privilege escalation", "url": "api.slack.com/methods", "severity": "critical"},
                {"pattern": "Webhook injection via Slack app config", "url": "https://api.slack.com/methods/apps.connections.open", "severity": "high"},
            ],
            "discord": [
                {"pattern": "OAuth token leak in Discord embed", "url": "https://discord.com/api/oauth2", "severity": "high"},
                {"pattern": "Mass DM rate limit bypass", "url": "https://discord.com/api/v9/users/@me/channels", "severity": "medium"},
            ],
            "notion": [
                {"pattern": "Workspace escalation in Notion", "url": "https://www.notion.so/api/v3", "severity": "critical"},
                {"pattern": "Unauthenticated access to public pages", "url": "https://www.notion.so/{page}", "severity": "high"},
            ],
            "gitlab": [
                {"pattern": "SSRF via GitLab CI variables", "url": "https://gitlab.com/api/v4/ci/lint", "severity": "critical"},
                {"pattern": "IDOR in GitLab GraphQL", "url": "https://gitlab.com/api/graphql", "severity": "high"},
            ],
        }

        if target.lower() in saas_bounties:
            results["known_bounty_patterns"].extend(saas_bounties.get(target.lower(), []))
        else:
            # Return all known patterns
            for company, patterns in saas_bounties.items():
                for p in patterns:
                    p["target_company"] = company
                    results["known_bounty_patterns"].append(p)

        results["summary"] = (
            f"SaaS audit: {len(results['common_vuln_patterns'])} common patterns, "
            f"{len(results['known_bounty_patterns'])} known bounty patterns"
        )
        return results

    # ── Main Dispatcher ──────────────────────────────────────────────

    def execute(self, action: str, target: str = "", params: Dict = None) -> Dict:
        """Execute a bounty/security action."""
        params = params or {}

        actions = {
            "vdp": lambda: self.scan_vdp(target),
            "audit": lambda: self.audit_repo(target),
            "pentest": lambda: self.pentest_website(target),
            "program_hunt": lambda: self.hunt_bounty_programs(target),
            "api_security": lambda: self.audit_api(target),
            "cloudscan": lambda: self.scan_cloud(target),
            "advisory": lambda: self.monitor_advisories(target),
            "blockchain": lambda: self.scan_blockchain_bounties(),
            "saas": lambda: self.hunt_saas_vulns(target),
        }

        if action not in actions:
            return {"error": f"Unknown action: {action}", "available": list(actions.keys())}

        try:
            result = actions[action]()
            result["timestamp"] = datetime.now(timezone.utc).isoformat()
            return result
        except Exception as e:
            import traceback
            return {
                "error": str(e),
                "traceback": traceback.format_exc(),
                "action": action,
                "target": target,
            }


# ── CLI ────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(description="Bounty Executor — Security & Bounty Scanning")
    parser.add_argument(
        "--action",
        required=True,
        choices=[
            "vdp", "audit", "pentest", "program_hunt", "api_security",
            "cloudscan", "advisory", "blockchain", "saas",
        ],
        help="Action to perform",
    )
    parser.add_argument("--target", "-t", default="", help="Target (company, URL, platform)")
    parser.add_argument(
        "--output", "-o",
        default=None,
        help="Save results to JSON file",
    )
    parser.add_argument(
        "--compact", "-c",
        action="store_true",
        help="Output compact JSON (for programmatic use)",
    )

    args = parser.parse_args()

    executor = BountyExecutor()
    result = executor.execute(args.action, args.target)

    if args.compact:
        print(json.dumps(result, indent=2))
    else:
        # Pretty print
        output = json.dumps(result, indent=2)

        # Show summary first
        summary = result.get("summary", "No summary")
        error = result.get("error", "")

        print(f"\n=== Bounty Executor: {args.action.upper()} ===")
        if args.target:
            print(f"Target: {args.target}")
        print(f"\nSummary: {summary}")

        if error:
            print(f"\nError: {error}")

        # Print key findings
        if "vdp_list" in result:
            print(f"\n--- VDP Results ({len(result['vdp_list'])} found) ---")
            for i, v in enumerate(result["vdp_list"][:10], 1):
                print(f"  {i}. {v.get('repo', v.get('program', 'unknown'))}")
                print(f"     Stars: {v.get('stars', 'N/A')} | Types: {v.get('vdp_types', [])}")

        if "issues_found" in result:
            print(f"\n--- Audit Issues ({len(result['issues_found'])} found) ---")
            for i, issue in enumerate(result["issues_found"][:20], 1):
                print(f"  {i}. [{issue['severity']}] {issue['type']}: {issue['summary']}")

        if "new_programs" in result:
            print(f"\n--- New Bounty Programs ({len(result['new_programs'])}) ---")
            for i, p in enumerate(result["new_programs"][:10], 1):
                print(f"  {i}. {p.get('name', 'unknown')} ({p.get('platform', '')})")
                print(f"     Created: {p.get('created', 'N/A')} | Payout: {p.get('reward_range', p.get('payout_range', 'N/A'))}")

        if "high_payout_programs" in result:
            print(f"\n--- High Payout Programs ({len(result['high_payout_programs'])}) ---")
            for i, p in enumerate(result["high_payout_programs"][:10], 1):
                print(f"  {i}. {p.get('name', 'unknown')} ({p.get('platform', '')})")
                print(f"     Max Payout: ${p.get('max_payout', 'N/A'):,}")

        if "common_vuln_patterns" in result:
            print(f"\n--- Common SaaS Vulnerability Patterns ({len(result['common_vuln_patterns'])}) ---")
            for i, p in enumerate(result["common_vuln_patterns"][:10], 1):
                print(f"  {i}. [{p['severity']}] {p['pattern']}")

        if "known_bounty_patterns" in result:
            print(f"\n--- Known Bounty Patterns ({len(result['known_bounty_patterns'])}) ---")
            for i, p in enumerate(result["known_bounty_patterns"][:10], 1):
                print(f"  {i}. [{p.get('severity', 'N/A')}] {p.get('pattern', 'unknown')}")
                print(f"     Target: {p.get('target_company', p.get('target', ''))}")

        if "high_exploitability" in result:
            print(f"\n--- High-Severity CVEs ({len(result['high_exploitability'])}) ---")
            for i, c in enumerate(result["high_exploitability"][:10], 1):
                print(f"  {i}. {c.get('cve', 'N/A')} — {c.get('advisory_id', '')}")
                print(f"     CVSS: {c.get('cvss', 'N/A')}")

        print(f"\n{'='*50}")

    # Save to file
    if args.output:
        with open(args.output, "w") as f:
            json.dump(result, f, indent=2)
        print(f"\nResults saved to: {args.output}")


if __name__ == "__main__":
    main()
