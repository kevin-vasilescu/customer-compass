# Security policy

## Reporting a vulnerability

Please open a private security advisory on the repository's Security tab. Do not post details in a public issue.

## Data handling

customer-compass runs locally and makes no network requests. Reports (Markdown and JSON) and the terminal summary never include `customer_email`. Customer names appear only in the top-N lapse-risk tables when present in the input. Campaign lists written by `compass lists` include contact columns when the input has them, because that is their purpose; treat those files as personal data.
