"""Jira Cloud REST v3 adapter. Use account IDs for unambiguous assignment."""
import os
import re
from urllib.parse import urlsplit

import requests
from .mapping import JIRA_STATUS, PRIORITY_MAP, _doc, TIMEOUT, plain


class JiraError(RuntimeError):
    pass


class Jira:
    def __init__(self, url, email, token, project, issue_type="Task"):
        url = url.rstrip("/")
        parsed = urlsplit(url)
        if not parsed.hostname or parsed.username or parsed.query or parsed.fragment or (
                parsed.scheme != "https" and not (parsed.scheme == "http" and parsed.hostname == "127.0.0.1")):
            raise ValueError("Expected HTTPS Jira origin")
        if not re.fullmatch(r"[A-Z][A-Z0-9_]*", project) or not email or not token:
            raise ValueError("Missing Jira configuration")
        self.url, self.auth, self.project, self.issue_type = url, (email, token), project, issue_type

    @classmethod
    def configured(cls):
        if os.getenv("M3_ENABLE_JIRA") == "1":
            return cls(os.environ["JIRA_BASE_URL"], os.environ["JIRA_EMAIL"], os.environ["JIRA_API_TOKEN"],
                       os.environ["JIRA_PROJECT_KEY"], os.getenv("JIRA_ISSUE_TYPE", "Task"))

    def call(self, method, path, **kwargs):
        try:
            response = requests.request(method, self.url + "/rest/api/3/" + path, auth=self.auth,
                                        timeout=TIMEOUT, allow_redirects=False, **kwargs)
            if not 200 <= response.status_code < 300:
                raise JiraError(f"Jira HTTP {response.status_code} on {method} {path}")
            return response.json() if response.content and response.status_code != 204 else {}
        except (requests.RequestException, ValueError):
            raise JiraError("Jira unavailable or returned invalid data. Check Jira before retrying.") from None

    def check_key(self, key):
        if not re.fullmatch(re.escape(self.project) + r"-\d+", key or ""):
            raise JiraError("Unexpected issue key")
        return key

    def ensure_issue(self, ticket):
        tid = ticket["ticket_id"]
        label = "supportpilot-" + tid.lower()
        params = {"jql": f'project = "{self.project}" AND labels in (supportpilot, "{label}")',
                  "fields": "labels,description", "maxResults": 100}
        matches, seen = set(), set()
        while True:
            page = self.call("GET", "search/jql", params=params)
            if not isinstance(page.get("issues"), list):
                raise JiraError("Could not verify Jira issue references.")
            for issue in page["issues"]:
                fields = issue["fields"]
                refs = re.findall(r"^SupportPilot ticket: ([\w-]+)\s*$", plain(fields.get("description")), re.M)
                if label in fields.get("labels", []) or (refs and refs[-1] == tid):
                    if refs and refs[-1] != tid:
                        raise JiraError("Conflicting Jira ticket references.")
                    matches.add(issue["key"])
            token = page.get("nextPageToken")
            if not token:
                break
            if token in seen:
                raise JiraError("Jira issue search stalled.")
            seen.add(token)
            params["nextPageToken"] = token
        if len(matches) > 1:
            raise JiraError("Multiple linked issues found. Resolve the duplicate first.")
        if matches:
            return self.check_key(matches.pop()), False
        fields = {"project": {"key": self.project}, "issuetype": {"name": self.issue_type},
                  "summary": f"[{ticket['category']}] {ticket['subject']}"[:250],
                  "description": _doc(ticket["description"] + "\nSupportPilot ticket: " + tid),
                  "priority": {"name": PRIORITY_MAP[ticket["priority"]]}, "labels": ["supportpilot", label]}
        return self.check_key(self.call("POST", "issue", json={"fields": fields}).get("key")), True

    def read(self, key):
        fields = self.call("GET", "issue/" + self.check_key(key),
                           params={"fields": "status,priority,assignee,updated"})["fields"]
        return dict(status=fields["status"]["name"], priority=fields["priority"]["name"],
                    assignee=fields["assignee"]["accountId"] if fields["assignee"] else None,
                    updated=fields.get("updated"))

    def push(self, ticket, fields):
        key = self.check_key(ticket["jira_key"])
        base = "issue/" + key
        current = self.read(key)
        desired = {"status": JIRA_STATUS[ticket["status"]], "priority": PRIORITY_MAP[ticket["priority"]],
                   "assignee": ticket.get("assignee")}
        for field in fields:
            value = desired[field]
            if current[field] == value:
                continue
            if field == "priority":
                self.call("PUT", base, json={"fields": {"priority": {"name": value}}})
            elif field == "assignee":
                self.call("PUT", base + "/assignee", json={"accountId": value})
            else:
                options = self.call("GET", base + "/transitions")["transitions"]
                move = next((x for x in options if x["to"]["name"] == value), None)
                if not move:
                    raise JiraError(f"No transition from {current['status']} to {value}")
                self.call("POST", base + "/transitions", json={"transition": {"id": move["id"]}})
        observed = self.read(key)
        if any(observed[f] != desired[f] for f in fields):
            raise JiraError("Jira did not confirm all requested updates. Refresh before retrying.")
        return observed


def import_fields(ticket, remote, fields):
    status = remote["status"]
    values = {"assignee": remote["assignee"],
              "priority": {v:k for k,v in PRIORITY_MAP.items()}.get(remote["priority"]),
              "status": ticket["status"] if JIRA_STATUS[ticket["status"]] == status else
              {"Done": "Resolved", "In Progress": "In Progress", "To Do": "Open"}.get(status)}
    if any(f != "assignee" and values[f] is None for f in fields):
        raise JiraError("Unmapped Jira value. Review the workflow or priority names.")
    return {field: values[field] for field in fields}
