import re

TEAM_BY_CATEGORY = {
    "Network": "Network Engineering", "VPN": "Network Engineering", "Email": "Messaging & Collaboration",
    "Software": "Application Support", "Hardware": "Workplace & Desktop Support",
    "Access": "Identity & Access Management", "Security": "InfoSec / Security Operations",
}
ERROR_CODE_RX = re.compile(r"(0x[0-9a-f]{4,8}|error\s*(?:code\s*)?#?\d{2,5}|\b[45]\d{2}\s+error|\b(?:err|e)_[a-z_]+)", re.I)
SCOPE_HINTS = [("company-wide", r"whole company|entire company|company[- ]wide|all (employees|users|staff)"),
               ("team/department", r"\b(team|department|floor|office)\b"), ("single user", r".")]


