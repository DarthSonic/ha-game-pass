# Security Policy

## Supported versions

This is a Home Assistant custom integration, installed through the Marketplace (HACS) or by hand.
Only the latest release gets security fixes. Please update to the newest release before you report
an issue.

| Version | Supported          |
| ------- | ------------------ |
| latest  | :white_check_mark: |
| older   | :x:                |

## Reporting a vulnerability

Please report security problems **privately**, not in a public issue. Use GitHub's private
vulnerability reporting:
[**Report a vulnerability**](https://github.com/DarthSonic/ha-game-pass/security/advisories/new).

You get an answer within a few days. Once the problem is confirmed and fixed, a new release is
published and the advisory disclosed.

## Scope

The integration reads Xbox Game Pass and shows the results as Home Assistant entities.
Security-relevant areas are the handling of what is stored, the parsing of the service's
responses, and any text from the service that reaches the dashboard, notifications or AI agents.
