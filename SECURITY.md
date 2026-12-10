# Security policy

## Reporting a vulnerability

Please report problems privately through GitHub security advisories: open the repository's **Security** tab and choose **Report a vulnerability**. Do not open a public issue for a vulnerability. We aim to acknowledge a report within a week.

## Scope

In scope: code in this repository that could be made to run unintended code, read or write files outside the paths a user names, or corrupt results silently (for example a parsing flaw in `ingest`, or a way to strip a provenance tag or banner from a report).

Out of scope: the accuracy of a frequency estimate or change probability on real buildings (the tool has not been validated on measured building data), and vulnerabilities in third-party dependencies, which should be reported to those projects.

## Data

civic-monitor collects no data. It runs on your own hardware, reads only the files you give it, makes no network calls, and sends nothing anywhere.

## Not a safety verdict

The tools prioritise inspection by an engineer. Their output is never a safety verdict about a building, and a missed or false alarm is not a security vulnerability.
