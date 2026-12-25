# Security policy

## Supported versions

Security fixes are intended for the current v0.1 development line. Earlier
development snapshots have no separate support commitment.

## Report privately

Use the repository's **Security → Report a vulnerability** option when private
reporting is enabled. If it is unavailable, contact the repository maintainer
privately using the contact information on their GitHub profile. Avoid public
issues containing exploit details or sensitive data.

Include the affected version, platform, a minimal reproduction and the
potential impact. Maintainers should acknowledge and triage reports, reproduce
them in an isolated environment, prepare a fix and coordinate disclosure with
the reporter.

## Security boundaries

Challenge code runs in a restricted local Docker container. The workspace and
trusted tests are mounted read-only, networking is disabled, and resource
limits apply. Docker and the host kernel remain part of the trust boundary.
Local progress is not tamper-proof. See the [runner guide](docs/runner-security.md)
and [security guidelines](SECURITY_GUIDELINES.md) for controls and limitations.
