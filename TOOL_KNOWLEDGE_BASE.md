# Cybersecurity Tool Knowledge Base

## The Approach

Tools are waypoints, not destinations. Tags emerge from what we actually use. Categories are for browsing, not for forcing structure.

## Categories (for navigation)

- **pentesting** - exploitation, attack simulation, red team
- **vulnerability-scanning** - finding weaknesses automatically
- **forensics** - incident response, analysis, investigation
- **reconnaissance** - OSINT, mapping, discovery
- **cryptography** - encryption, analysis, key management
- **network-security** - traffic analysis, monitoring, IDS
- **ai-security** - LLM safety, adversarial ML, model security
- **cloud-security** - IaC, containers, Kubernetes
- **blockchain** - smart contract audit, web3 security
- **reverse-engineering** - binary analysis, debugging
- **hardening** - configuration, posture, compliance
- **devsecops** - CI/CD security, secret scanning
- **threat-intelligence** - IOC tracking, CTI, malware analysis
- **web-security** - OWASP, API security, web app testing
- **mobile-security** - app analysis, mobile exploitation
- **social-engineering** - phishing, attack simulation
- **iot-security** - embedded, hardware, protocol analysis
- **compliance** - audit frameworks, regulatory

## Top Tools (by category)

### Pentesting / Exploitation

**metasploit-framework** - 39.7k ⭐
Ruby penetration testing framework. The industry standard. Exploits, payloads, auxiliary modules.
Tags: pentesting, exploitation, metasploit, ruby
Stars: 39.7k

**PayloadsAllTheThings** - 83.3k ⭐
Curated payload collection for web security testing, pentesting, CTFs. Bypass techniques, injection vectors, encoding methods.
Tags: pentesting, payloads, web-security, ctf, reference
Stars: 83.3k

**hackingtool** - 82.5k ⭐
AI-guided console bundling 215 security tools across 21 categories. All-in-one launchpad.
Tags: pentesting, tool-suite, osint, phising, ctf
Stars: 82.5k

### AI-Powered Pentesting

**shannon** - 52.8k ⭐
AI pentester for web apps and APIs. Analyzes source code, identifies attack vectors, executes exploits.
Tags: ai-security, pentesting, web-security, api-security, automated
Stars: 52.8k

**Strix** - 43.4k ⭐
Autonomous AI penetration testing agents. Runs code dynamically, finds vulns, validates via proof-of-concept.
Tags: ai-security, pentesting, autonomous, automated
Stars: 43.4k

**pentagi** - 35.9k ⭐
Fully autonomous AI agents for complex pentesting tasks.
Tags: ai-security, pentesting, autonomous, go
Stars: 35.9k

**Claude-BugHunter** - 36.9k ⭐
Claude Code skill bundle for bug hunting. 85 skills, 16 slash commands, 681 disclosure patterns across 24 vulnerability classes.
Tags: ai-security, bug-hunting, claude, web-security
Stars: 36.9k

### Vulnerability Scanning

**trivy** - 40.1k ⭐
Find vulns, misconfigs, secrets, SBOM in containers, K8s, code repos, clouds. Fast, caching, ubiquitous.
Tags: vulnerability-scanning, containers, kubernetes, devsecops, go
Stars: 40.1k

**Grype** - 39.7k ⭐
SBOM-driven image vulnerability scanning.
Tags: vulnerability-scanning, containers, sbom
Stars: 39.7k

**Sarif** / **OSV-Scanner** - 11.7k ⭐
Google's vulnerability scanner using osv.dev data.
Tags: vulnerability-scanning, osv, go
Stars: 11.7k

### Secret Scanning / DevSecOps

**gitleaks** - 31.7k ⭐
Detect and prevent hardcoded secrets in git.
Tags: devsecops, secrets, git, go
Stars: 31.7k

**checkov** - 30.5k ⭐
Static code analysis for IaC, containers, and open source packages.
Tags: devsecops, iac, cloud-security, static-analysis, python
Stars: 30.5k

**TruffleHog** - 30+ ⭐
Deep secrets scanning in git repos, S3, filesystems, Docker images. Multi-branch analysis.
Tags: devsecops, secrets, git, go
Stars: 30k

### Container & Kubernetes Security

**Trivy** - see above
**Grype** - see above
**kube-hunter** - 20+ ⭐
K8s attack surface discovery.
**kube-bench** - CIS K8s benchmarks
**Kubescape** - K8s posture and compliance, CNCF sandbox
**Falco** - Runtime threat detection via eBPF. 20+ ⭐
**Popeye** - K8s cluster sanitizer
**Dockle** - Docker image linting

### Network Security / Traffic Analysis

**Shark** (Wireshark) - industry standard packet capture/analysis
**Arkime** - Large-scale network analysis and packet capture. PCAP indexing.
**Sniffnet** - Comfortably monitor network traffic. 43.8k ⭐
**SafeLine** - Web application firewall. 23.6k ⭐

### OSINT / Reconnaissance

**maigret** - 41.8k ⭐
Dossier on a person by username from 6K websites.
Tags: osint, reconnaissance, user-enumeration, python
Stars: 41.8k

**Sherlock** - 122.1k ⭐
Hunt down social media accounts by username.
Tags: osint, reconnaissance, user-enumeration, python
Stars: 122.1k

**web-check** - 35.7k ⭐
All-in-one OSINT tool for analyzing any website.
Tags: osint, reconnaissance, web-analysis, typescript
Stars: 35.7k

**Dismap** - 4.5k ⭐
Asset discovery and identification. Web, TCP, UDP protocols. 4500+ web fingerprint rules.
Tags: reconnaissance, asset-discovery, fingerprinting, python
Stars: 4.5k

**Mosint** - 
Automated email OSINT. Multi-service, async.
Tags: osint, email, reconnaissance, go

### Cryptography / Reverse Engineering

**Ghidra** - 102.5k ⭐
NSA's reverse engineering framework. Disassemble, decompile, graph, analyze compiled code.
Tags: reverse-engineering, forensics, decompiler, c
Stars: 102.5k

**x64dbg** - 50.5k ⭐
Open-source user-mode debugger for Windows. Malware analysis.
Tags: reverse-engineering, debugging, forensics, windows
Stars: 50.5k

### LLM / AI Security

**LLM Guard** - 
Production-safe LLM security toolkit. Input/output evaluation, harmful content detection, prompt injection/jailbreak prevention.
Tags: ai-security, llm, prompt-injection, jailbreak, python

**Vigil** - 
LLM security scanner. Detects prompt injection, jailbreaks. Detection signatures and datasets.
Tags: ai-security, llm, vigil, scanner

**Garak** - 
Open-source LLM vulnerability scanner. Probes models for safety failures.
Tags: ai-security, llm, vulnerability-scanning

**Buttercup** - 
AI-driven vulnerability detection and patching for OSS. Trail of Bits. DARPA AIxCC runner-up.
Tags: ai-security, vulnerability-scanning, patching, python

### Blockchain / Web3 Security

**openzeppelin-contracts** - 27.4k ⭐
Audited smart contract library.
Tags: blockchain, solidity, smart-contracts, web3
Stars: 27.4k

### Active Directory / Identity

**BloodHound CE** - 5.0
SpecterOps AD and Azure attack path mapping. Containerized, REST API, user management.
Tags: pentesting, active-directory, identity, specterops

**EntraGoat** - 
Vulnerable Entra ID environment for identity security practice.
Tags: pentesting, identity, azure, entra-id

### SIEM / Incident Response / DFIR

**Wazuh** - 
Open source SIEM, XDR, compliance monitoring.
**Security Onion** - 
Linux distro for threat hunting, enterprise security monitoring.
**TheHive** → **Cortex** - 
SOAR / automation platform.
**Shuffle** - 
Open-source SOAR.
**Velociraptor** - 
DFIR, endpoint visibility, forensic collection.
**GRR Rapid Response** - 
Google's remote incident response tool.
**CyberChef** - 
GCHQ's Swiss Army knife for encoding/decoding/encryption.

### Red Team / Analysis

**RedEye** - 
CISA/PNNL red team analysis and reporting. Cobalt Strike log parser.
**Nemesis** - 
SpecterOps attack data analysis platform. Ingests, enriches, analyzes pentest/red team data.
**GOAD** - 
Orange Cyberdefense Active Directory lab environment.
**Nidhogg** - 
Red team rootkit. C2 integration. Windows kernel driver.
Tags: red-team, rootkit, c2, windows

### Web Security / API Security

**Autoswagger** - 
Scans OpenAPI docs for authorization flaws. Even large enterprises have these.
Tags: web-security, api-security, oauth, authorization
**Artemis** - 
Modular vulnerability scanner for websites.
**Falco** - 
See above. Runtime security.

### Hardware / IoT

**syzkaller** - 6.4k ⭐
Google's unsupervised coverage-guided kernel fuzzer.
Tags: kernel-fuzzing, security, linux, go

## Integration with Our Tools

### How tools map to NexusShield workflows:

**Bounty Hunting:**
- Recon: maigret, Sherlock, Dismap, Mosint → gather targets
- Scanning: trivy, Grype, Autoswagger, Garak → find vulns  
- Exploitation: metasploit, PayloadsAllTheThings, Shannon → validate
- Verification: checkov, Falco, SyzKaller → prove

**AI Security:**
- LLM Guard → protect our models (production)
- Garak → scan models for safety failures
- Buttercup → auto-fix OSS vulnerabilities
- Vigil → detect prompt injection in our systems

**Infrastructure:**
- trivy → scan containers/images
- gitleaks → secret scanning in CI/CD
- checkov → IaC security
- Falco → runtime monitoring
- Wazuh → SIEM/SOC

**DevSecOps:**
- gitleaks → pre-commit secret detection
- checkov → CI pipeline IaC checks
- Dependency-Track → software composition analysis
- DefectDojo → vulnerability management platform

## Learning Priority

### Tier 1: Learn first (high impact, relatively easy)
1. **PayloadsAllTheThings** - reference library, no install needed
2. **maigret** - pip install, instant OSINT capability
3. **trivy** - essential, lightweight, runs everywhere
4. **gitleaks** - essential for devSecOps

### Tier 2: Install on a lab machine
5. **Ghidra** - reverse engineering, heavy but essential
6. **BloodHound CE** - AD attack paths, enterprise security
7. **Falco** - runtime monitoring, eBPF

### Tier 3: Deep dive
8. **metasploit** - exploitation framework, massive module library
9. **shannon** - AI pentesting, cutting edge
10. **syzkaller** - kernel fuzzing, advanced

## Tags We've Used

- **pentesting** - exploitation, attack simulation
- **ai-security** - LLM, adversarial ML, model safety
- **vulnerability-scanning** - automated detection
- **forensics** - incident response, analysis
- **reconnaissance** - OSINT, mapping, discovery
- **devsecops** - CI/CD, secret scanning, IaC
- **blockchain** - smart contract, web3
- **cloud-security** - containers, Kubernetes, IaC
- **web-security** - OWASP, API, web app testing
- **threat-intelligence** - IOC, CTI, malware
- **reverse-engineering** - binary analysis, debugging

## What We're Missing

- A **structured bounty hunting pipeline** with these tools integrated
- **Lab environment** to practice (GOAD for AD, vulnerable containers, etc.)
- **Results tracking** — which tools worked, what we found, what we learned
- **Tool proficiency scores** — how comfortable are we with each tool?

## Philosophy

Tools are waypoints, not destinations. Learn a tool by using it on a real problem. Tags cluster naturally — if three tools show up in "web security bounty hunting," that's our category, not a forced box.

Review quarterly. Add new tools that actually get used. Prune ones that don't.
