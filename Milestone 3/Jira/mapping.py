from typing import Any

PRIORITY_MAP = {"Critical": "Highest", "High": "High", "Medium": "Medium", "Low": "Low"}
TIMEOUT = 20
JIRA_STATUS = {"AI Resolved": "Done", "Resolved": "Done", "Closed": "Done", "Open": "To Do",
               "Escalated": "In Progress", "In Progress": "In Progress", "Awaiting Requester": "In Progress"}



def plain(node):
    if isinstance(node, str):
        return node
    if not isinstance(node, dict):
        return ""
    if node.get("type") == "hardBreak":
        return "\n"
    return node.get("text", "") + "".join(plain(n) for n in node.get("content", [])) + ("\n" if node.get("type") == "paragraph" else "")


def _doc(text: str) -> dict[str, Any]:
    """Atlassian Document Format: one paragraph per line."""
    paragraphs = [{"type": "paragraph", "content": [{"type": "text", "text": line}]} for line in text.split("\n") if line.strip()]
    return {"type": "doc", "version": 1, "content": paragraphs or [{"type": "paragraph", "content": []}]}


