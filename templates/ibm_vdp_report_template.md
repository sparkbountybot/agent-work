# IBM VDP - Open Redirect Report Template

**Use this when you find an Open Redirect on an IBM domain.**

---

## Title
Open Redirect on [DOMAIN] via [PARAMETER] parameter

## Description
An open redirect vulnerability was discovered on [DOMAIN] through the [PARAMETER] parameter. An attacker can redirect users to a malicious site while making it appear as if they are still on the IBM domain.

## Steps to Reproduce
1. Navigate to: `https://[DOMAIN]/[PATH]?[PARAMETER]=https://evil.com`
2. Observe that the application redirects to `https://evil.com` or passes the malicious URL to a redirect handler

## Expected Result
The application should validate the redirect URL and reject external domains.

## Actual Result
The application redirects to the external domain specified in the parameter.

## Impact
- **Phishing**: Attackers can craft a link that looks like it comes from IBM but redirects to a malicious site. Users may enter credentials on the phishing site.
- **OAuth Token Theft**: If used in OAuth flows, an attacker could redirect the user to capture authorization codes.
- **Reputation Damage**: Users trust the IBM domain, making them more likely to click.

## Severity
Low-Medium — Open redirects are typically Medium severity when they involve user interaction (clicking a link), but can be higher in authentication contexts.

## Technical Details
- **Vulnerable URL**: `https://[DOMAIN]/[PATH]?[PARAMETER]=https://evil.com`
- **Parameter**: [PARAMETER]
- **HTTP Response Code**: 301 or 302
- **Location Header**: [Location value from redirect]

## Attachments
[Screenshot of the redirect — capture the browser address bar showing the final URL]

---

## Alternative: Information Disclosure Report Template

**Use this when you find server headers or exposed files.**

---

## Title
Information Disclosure: [TYPE] on [DOMAIN]

## Description
An information disclosure vulnerability was discovered on [DOMAIN] that reveals [server version / internal configuration / sensitive data].

## Steps to Reproduce
1. Make a request to: `https://[DOMAIN]`
2. Check the HTTP response headers
3. Observe that the response includes: [Server: nginx/1.18.0] or [sensitive data]

## Expected Result
The server should not reveal internal information such as version numbers or configuration details.

## Actual Result
The server response includes: `[Server: nginx/1.18.0]`

## Impact
- Knowledge of server software version helps attackers find known exploits
- Internal infrastructure details can be used in further attacks
- Violates best practices for secure server configuration

## Severity
Low — Information disclosure alone is typically Low severity, but can chain with other issues.

## Technical Details
- **Vulnerable URL**: `https://[DOMAIN]`
- **Response Header**: `[Server: nginx/1.18.0]`
- **Status Code**: 200

## Attachments
[Screenshot of the HTTP response headers]
