"""Decide whether the Petstore regression should run in GitHub Actions."""

import base64
import json
import os
import re
import sys
from urllib.error import HTTPError, URLError
from urllib.request import HTTPRedirectHandler, Request, build_opener

JIRA_URL = "https://ievgenomelchenko.atlassian.net"
JQL = 'project = PET AND labels = "api-testing" AND status = "Ready for QA" ORDER BY key ASC'


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def request_json(opener, path, credentials, payload=None):
    request = Request(
        JIRA_URL + path,
        headers={
            "Accept": "application/json",
            "Authorization": f"Basic {credentials}",
            "Content-Type": "application/json",
        },
        data=json.dumps(payload).encode() if payload is not None else None,
    )
    try:
        with opener.open(request, timeout=30) as response:
            result = json.load(response)
    except HTTPError as error:
        raise ValueError(f"Jira {path} returned HTTP {error.code}.") from None
    except (URLError, TimeoutError):
        raise ValueError(f"Could not reach Jira {path}.") from None
    except (ValueError, UnicodeError):
        raise ValueError(f"Jira {path} did not return valid JSON.") from None
    if not isinstance(result, dict):
        raise ValueError(f"Jira {path} did not return a JSON object.")
    return result


def find_issues(opener, credentials):
    payload = {"jql": JQL, "fields": ["key"], "maxResults": 100}
    keys = set()
    tokens = set()
    while True:
        page = request_json(opener, "/rest/api/3/search/jql", credentials, payload)
        issues = page.get("issues")
        if not isinstance(issues, list) or page.get("errorMessages") or page.get("errors"):
            raise ValueError("Jira search returned an invalid issue list.")
        for issue in issues:
            key = issue.get("key") if isinstance(issue, dict) else None
            if not isinstance(key, str) or not re.fullmatch(r"PET-[0-9]+", key):
                raise ValueError("Jira search returned an invalid Petstore issue key.")
            keys.add(key)
        if page.get("isLast") is True:
            return sorted(keys, key=lambda key: int(key.split("-")[1]))
        token = page.get("nextPageToken")
        if not isinstance(token, str) or not token or token in tokens:
            raise ValueError("Jira search returned an invalid pagination token.")
        tokens.add(token)
        payload["nextPageToken"] = token


def main():
    email = os.environ.get("JIRA_EMAIL", "").strip()
    token = os.environ.get("JIRA_API_TOKEN", "").strip()
    if not email or not token:
        raise ValueError("Missing required GitHub Actions secrets JIRA_EMAIL and/or JIRA_API_TOKEN.")

    credentials = base64.b64encode(f"{email}:{token}".encode()).decode()
    opener = build_opener(NoRedirect())
    try:
        account = request_json(opener, "/rest/api/3/myself", credentials)
        account_id = account.get("accountId")
        if (
            not isinstance(account_id, str)
            or not account_id.strip()
            or account.get("active") is not True
            or account.get("accountType") != "atlassian"
        ):
            raise ValueError("Jira /myself did not identify an active Atlassian account.")
    except ValueError as error:
        raise ValueError(f"Jira authentication failed. {error}") from None

    keys = find_issues(opener, credentials)
    with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as summary:
        summary.write(f"## Jira gate\n\nJQL: `{JQL}`\n\n")
        if keys:
            summary.write(f"Found {len(keys)} matching issue(s). Newman will run.\n\n")
            for key in keys:
                summary.write(f"- [{key}]({JIRA_URL}/browse/{key})\n")
        else:
            summary.write("No matching issues. Newman and report publishing are skipped.\n")
    with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as outputs:
        outputs.write(f"run-newman={str(bool(keys)).lower()}\n")


if __name__ == "__main__":
    try:
        main()
    except ValueError as error:
        print(f"::error::{error}", file=sys.stderr)
        sys.exit(1)
