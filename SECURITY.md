# Security policy

## Reporting a vulnerability

Please use GitHub's private vulnerability reporting for this repository. Do not include private source material, unpublished claims, credentials, or personal data in a public issue.

## Data handling

Claim Evidence Ledger runs locally and makes no network requests. Source text, claims, and quotes remain in the input files. The HTML report contains claim IDs and audit findings; the JSON report also contains claim text, source URLs, publisher-origin metadata, and content fingerprints. Treat both outputs according to the sensitivity of the inputs.

The tool does not sanitize input files in place, authenticate source documents, or establish that a remote URL is safe to visit. Review URLs before opening them.
