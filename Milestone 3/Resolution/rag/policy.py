import re
from typing import Optional

_ACCESS_CHANGE = re.compile(
    r"\b(grant|give\s+(me|us|him|her|them|my\s+\w+)\b.{0,30}\b(access|permission|rights)|add\s+(me|us|him|her|them)\s+to\b|"
    r"(access|permissions?|rights)\s+(to|for)\b|admin(istrator)?\s+(rights|access|privileges|role)|elevat\w+|"
    r"(new\s+(joiner|starter|hire)|onboard\w*|offboard\w*|leaver|leaving\s+the\s+company)|"
    r"(remove|revoke|disable|delete)\s+(his|her|their|my|the)?\s*(access|account|permissions?)|"
    r"(shared\s+(folder|mailbox)|distribution\s+list|security\s+group|sharepoint\s+site)\s+(access|permission))",
    re.I,
)

def access_change_request(text: str) -> bool:
    return bool(_ACCESS_CHANGE.search(text or ""))


def restricted_reason(category: Optional[str], severity: Optional[str], text: str) -> Optional[str]:
    if category == "Security":
        return "Security incident: no automated answer is generated; a security analyst handles it."
    if severity == "Critical":
        return "Critical severity: no automated answer is generated; an engineer handles it."
    if access_change_request(text) and category in {"Access", "General IT", None}:
        return "Access change: permissions are only changed by a person who approves them."
    return None
