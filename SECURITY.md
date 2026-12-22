# Security policy

## Supported versions

Only the latest published prerelease gets security fixes. Older prereleases are not patched: update instead.

## Report a vulnerability

Do not open a public issue, pull request or discussion for a vulnerability.

Report it privately on GitHub: open the **Security** tab of this repository and choose **Report a vulnerability**, or go straight to the [private report form](https://github.com/DKHoa2509/uxui-engineering-public/security/advisories/new). Only the maintainers can read the report.

Please include the version (`uxui --version`), the operating system, the steps or a minimal repository that shows the problem, and what an attacker gains. Leave out secrets and customer data.

If the form is not available, open an issue that says only that you need a private channel, without any detail of the problem.

## In scope

- `uxui` reading or writing outside the project, or running code of the checked repository.
- A changed Runtime, wheel or release file accepted as trusted.
- `verify` reporting `PASS` for content it did not check.
- The read-only MCP server writing files or leaving its path boundary.
- The release and CI workflows of this repository, and the CI template in `templates/ci/`.

Findings in an application that uses the Framework belong to that application's own maintainers.
