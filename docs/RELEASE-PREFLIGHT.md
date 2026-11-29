# Production preflight

Run `php artisan verdleaf:release-check` on the approved production server after provisioning the database, SMTP, MFA and application settings. This read-only command returns a nonzero status when configuration or minimum record prerequisites are not met. Use the result as a release gate, not a security certification. It does not inspect secrets in output or make external mail requests.

Before public release, additionally verify TLS/DNS, real transactional email, production route and redirect behavior, approved media and product specifications, data retention, backup and restore in a separate environment, full accessibility and performance measurements, independent security review, and client acceptance. The GitHub Pages admin demo remains a synthetic browser-local preview.
