from typing import Literal
from pydantic import AliasChoices, BaseModel, ConfigDict, Field

class Ticket(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    subject: str = Field(min_length=5, max_length=200)
    description: str = Field(min_length=10, max_length=5000,
                             validation_alias=AliasChoices("description", "body"))
    business_impact: Literal["critical", "high", "medium", "low"] | None = None
    affected_users: int | None = Field(None, ge=1, le=1_000_000, strict=True)
    service_criticality: Literal["tier_1", "tier_2", "tier_3", "tier_4"] | None = None
