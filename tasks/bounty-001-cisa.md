# CISA Known Exploited Vulnerabilities (KEV) Scan — NexusShield

**Task ID:** bounty-001-cisa
**Type:** python + verification
**Priority:** critical
**Assignee:** openclaw-node
**Status:** available (reworked with test criteria)

## Description

Scan the CISA Known Exploited Vulnerabilities catalog for CVEs relevant to NexusShield services and report findings.

## Test Criteria (MUST PASS)

The scan is ONLY considered complete when ALL of the following are verified:

### Test 1: Catalog Fetch
- CISA KEV JSON endpoint returns HTTP 200
- Response body contains `"vulnerabilities"` key with array
- At least 1 vulnerability found (len(vulns) > 0)
- Output: `test1_catalog_fetch: PASS`

### Test 2: CVE Extraction
- Each vulnerability has required fields: `cveID`, `vendorProject`, `product`, `yearAdded`
- CVE ID format matches: `CVE-YYYY-NNNNNN` regex
- At least 1 CVE extracted
- Output: `test2_cve_extraction: PASS`

### Test 3: Vendor Count
- Vulnerabilities grouped by `vendorProject`
- Top vendor identified (e.g., Microsoft, Cisco, etc.)
- Count of unique vendors >= 5 (enterprise diversity check)
- Output: `test3_vendor_count: PASS`

### Test 4: NexusShield Relevance
- Each CVE checked against NexusShield service list
- Service list: [GitHub, Python, Linux, Apache, Google Cloud, AWS]
- Relevance score assigned based on match
- At least 1 vulnerability has relevance_score > 0
- Output: `test4_relevance: PASS`

### Test 5: Output Format
- Results written as JSON with keys: `scan_summary`, `total_cves`, `top_vendors`, `relevant_vulns`, `test_results`
- `test_results` is an object with all 5 tests showing `status: PASS`
- Output: `test5_output_format: PASS`

## Command

```bash
python3 /sandbox/agent-work/scripts/bounty_executor.py scan --source cisa --known-exploited --depth full
```

## Verification Steps (openclaw)

1. Run the scan command above
2. Check results in `/sandbox/agent-work/results/bounty-001-cisa_result.json`
3. Verify all 5 tests show `PASS` in the results
4. Check top vendors: should include Microsoft (~396), Cisco (~106), Apple (~99)
5. Check relevance scoring for NexusShield services
6. Submit results: move this file to `in-progress/`, then to `results/` when done

## Expected Output

```json
{
  "scan_summary": "CISA KEV scan for NexusShield",
  "total_cves": 1867,
  "top_vendors": {
    "Microsoft": 396,
    "Cisco": 106,
    "Apple": 99,
    "Adobe": 84,
    "Google": 78
  },
  "relevant_vulns": [...],
  "test_results": {
    "test1_catalog_fetch": {"status": "PASS"},
    "test2_cve_extraction": {"status": "PASS"},
    "test3_vendor_count": {"status": "PASS"},
    "test4_relevance": {"status": "PASS"},
    "test5_output_format": {"status": "PASS"}
  }
}
```

## References
- CISA KEV catalog: https://www.cisa.gov/known-exploited-vulnerabilities-catalog
- CISA KEV JSON feed: https://www.cisa.gov/sites/default/files/feeds/known_exploited_vulnerabilities.json
- Bounty terms: https://docs.tenstorrent.com/bounty_terms
