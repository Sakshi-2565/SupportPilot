from contextlib import asynccontextmanager
import re
import sqlite3
import sys
from pathlib import Path
from uuid import UUID, uuid4

from fastapi import Depends, FastAPI, HTTPException, Query, Request, Response, status
from fastapi.middleware.cors import CORSMiddleware

from . import auth, database
from .config import (
    CATEGORY_MODEL_PATH,
    CORS_ORIGINS,
    DATABASE_PATH,
    PRIORITY_MODEL_PATH,
    SESSION_COOKIE_NAME,
    SESSION_COOKIE_SECURE,
    SESSION_TTL_SECONDS,
)
from .predictors import PredictorService

PROJECT_ROOT = Path(__file__).resolve().parents[3]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
from rag_pipeline import TicketInput, get_rag_pipeline
from .schemas import (
    AdminUserCreate,
    AuthUser,
    LoginRequest,
    RegisterRequest,
    TicketCreate,
    SupportAgentListResponse,
    TicketListResponse,
    TicketResponse,
    UserActiveUpdate,
    UserListResponse,
    UserRole,
)

predictors = PredictorService(CATEGORY_MODEL_PATH, PRIORITY_MODEL_PATH)
rag_pipeline = None


@asynccontextmanager
async def lifespan(_: FastAPI):
    global rag_pipeline
    database.initialize(DATABASE_PATH)
    rag_pipeline = get_rag_pipeline()
    yield


app = FastAPI(
    title="SupportPilot Ticket API",
    description="Ticket intake, model predictions, severity scoring, and SQLite storage.",
    version="1.0.0",
    lifespan=lifespan,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH"],
    allow_headers=["*"],
)


@app.get("/health")
def health() -> dict[str, object]:
    return {"status": "ok", "models": predictors.status}


def validate_origin(request: Request) -> None:
    origin = request.headers.get("origin")
    api_origin = f"{request.url.scheme}://{request.url.netloc}"
    if origin and origin not in CORS_ORIGINS and origin != api_origin:
        raise HTTPException(status_code=403, detail="Request origin is not allowed.")


def issue_session(response: Response, user: dict[str, object]) -> dict[str, object]:
    token, _ = auth.create_session(int(user["user_id"]))
    response.set_cookie(
        key=SESSION_COOKIE_NAME,
        value=token,
        httponly=True,
        secure=SESSION_COOKIE_SECURE,
        samesite="lax",
        max_age=SESSION_TTL_SECONDS,
        path="/",
    )
    return auth.public_user(user)


@app.post(
    "/api/auth/register", response_model=AuthUser, status_code=status.HTTP_201_CREATED
)
def register_requester(
    payload: RegisterRequest,
    request: Request,
    response: Response,
) -> dict[str, object]:
    validate_origin(request)
    try:
        user = database.create_user(
            DATABASE_PATH,
            str(payload.email).casefold(),
            payload.display_name,
            auth.hash_password(payload.password),
            "requester",
        )
    except sqlite3.IntegrityError as exc:
        raise HTTPException(
            status_code=409, detail="An account with this email already exists."
        ) from exc
    return issue_session(response, user)


@app.post("/api/auth/login", response_model=AuthUser)
def login(
    payload: LoginRequest,
    request: Request,
    response: Response,
) -> dict[str, object]:
    validate_origin(request)
    user = database.get_user_by_email(DATABASE_PATH, str(payload.email))
    password_hash = user["password_hash"] if user else auth.DUMMY_PASSWORD_HASH
    password_ok = auth.verify_password(payload.password, password_hash)
    if not user or not user["is_active"] or not password_ok:
        raise HTTPException(status_code=401, detail="Email or password is incorrect.")
    return issue_session(response, user)


@app.get("/api/auth/me", response_model=AuthUser)
def current_user(
    user: dict[str, object] = Depends(auth.get_current_user),
) -> dict[str, object]:
    return auth.public_user(user)


@app.post("/api/auth/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(request: Request, response: Response) -> Response:
    validate_origin(request)
    auth.revoke_session(request.cookies.get(SESSION_COOKIE_NAME))
    response.delete_cookie(
        key=SESSION_COOKIE_NAME,
        path="/",
        httponly=True,
        secure=SESSION_COOKIE_SECURE,
        samesite="lax",
    )
    response.status_code = status.HTTP_204_NO_CONTENT
    return response


@app.get("/api/admin/users", response_model=UserListResponse)
def list_accounts(
    _: dict[str, object] = Depends(auth.require_role("admin")),
) -> dict[str, object]:
    return {"items": database.list_users(DATABASE_PATH)}


@app.get("/api/support/agents", response_model=SupportAgentListResponse)
def list_support_agents(
    current_user: dict[str, object] = Depends(auth.get_current_user),
) -> dict[str, object]:
    if current_user["role"] not in {"admin", "support_agent"}:
        raise HTTPException(
            status_code=403, detail="Only support staff can view agent assignments."
        )
    scope = current_user.get("workspace_scope")
    agents = [
        user
        for user in database.list_users(DATABASE_PATH)
        if user["role"] == "support_agent"
        and user["is_active"]
        and (
            current_user["role"] == "admin"
            or scope in (None, "all")
            or user["workspace_scope"] in (None, "all", scope)
        )
    ]
    return {
        "items": [
            {
                "user_id": agent["user_id"],
                "display_name": agent["display_name"],
                "workspace_scope": agent["workspace_scope"],
            }
            for agent in agents
        ]
    }


@app.post(
    "/api/admin/users", response_model=AuthUser, status_code=status.HTTP_201_CREATED
)
def create_account(
    payload: AdminUserCreate,
    request: Request,
    _: dict[str, object] = Depends(auth.require_role("admin")),
) -> dict[str, object]:
    validate_origin(request)
    role = payload.role.value
    scope = payload.workspace_scope
    if role == "support_agent" and scope not in {
        "all",
        "IT Service Desk",
        "Facilities Helpdesk",
    }:
        raise HTTPException(
            status_code=422,
            detail="Choose a valid workspace scope for this support account.",
        )
    if role != "support_agent" and scope is not None:
        raise HTTPException(
            status_code=422, detail="Workspace scope applies only to support accounts."
        )
    try:
        user = database.create_user(
            DATABASE_PATH,
            str(payload.email).casefold(),
            payload.display_name,
            auth.hash_password(payload.password),
            role,
            scope,
        )
    except sqlite3.IntegrityError as exc:
        raise HTTPException(
            status_code=409, detail="An account with this email already exists."
        ) from exc
    return auth.public_user(user)


@app.patch("/api/admin/users/{user_id}/active", status_code=status.HTTP_204_NO_CONTENT)
def set_account_active(
    user_id: int,
    payload: UserActiveUpdate,
    request: Request,
    admin: dict[str, object] = Depends(auth.require_role("admin")),
) -> Response:
    validate_origin(request)
    if int(admin["user_id"]) == user_id and not payload.is_active:
        raise HTTPException(
            status_code=400, detail="You cannot deactivate your own account."
        )
    if not database.set_user_active(DATABASE_PATH, user_id, payload.is_active):
        raise HTTPException(status_code=404, detail="Account not found.")
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@app.post(
    "/api/tickets", response_model=TicketResponse, status_code=status.HTTP_201_CREATED
)
def create_ticket(
    ticket: TicketCreate,
    request: Request,
    current_user: dict[str, object] = Depends(auth.get_current_user),
) -> dict[str, object]:
    validate_origin(request)
    if current_user["role"] != "requester":
        auth.ensure_workspace_access(current_user, ticket.workspace.value)
    valid_categories = (
        {
            "HVAC",
            "Plumbing",
            "Electrical",
            "Cleaning",
            "Furniture",
            "Building Access",
            "Safety",
            "Other",
        }
        if ticket.workspace.value == "Facilities Helpdesk"
        else {"Network", "Account & Password", "VPN", "Software", "Hardware", "System"}
    )
    if ticket.category not in valid_categories:
        raise HTTPException(
            status_code=422,
            detail=f"Category '{ticket.category}' does not belong to {ticket.workspace.value}.",
        )
    if current_user["role"] == "requester":
        ticket = ticket.model_copy(update={"requester_email": current_user["email"]})
    ticket_text = f"{ticket.subject}\n{ticket.body}"
    try:
        ticket_type, type_confidence, type_probabilities = predictors.classify_type(
            ticket_text
        )
    except Exception as exc:
        raise HTTPException(
            status_code=503, detail="Ticket type model is not ready."
        ) from exc
    analysis = predictors.evaluate_priority_severity(
        ticket_text,
        ticket.business_impact.value if ticket.business_impact else None,
        ticket.affected_users,
        ticket.service_criticality.value if ticket.service_criticality else None,
    )
    safety_hazard = (
        ticket.workspace.value == "Facilities Helpdesk"
        and re.search(
            r"\b(fire|smoke|gas leak|exposed wiring|exposed wire|electric(?:al)? shock|injur(?:y|ies|ed)|(?:ceiling|structural) collapse[sd]?)\b",
            ticket_text,
            re.IGNORECASE,
        )
        is not None
    )
    if safety_hazard:
        analysis["priority"]["predicted_priority"] = "Critical"
        analysis["alignment_notes"] = (
            "Priority elevated to Critical by the Facilities immediate-safety rule."
        )
        severity = analysis["severity"]
        severity["level"] = "Critical"
        severity["score"] = max(80, int(severity["score"]))
        severity["confidence"] = max(0.99, float(severity["confidence"]))
        severity[
            "reasoning"
        ] += " Immediate Facilities safety hazard detected; escalated to Critical."
        analysis["sla"] = {
            "response_time": "15 mins",
            "resolution_time": "2 hours",
            "escalation": "Immediate PagerDuty On-Call + Incident Commander + VP Alert",
        }
    try:
        route_category = "Safety" if safety_hazard else ticket.category
        team = route_team(ticket.workspace.value, route_category, ticket_type)
        return database.insert_ticket(
            DATABASE_PATH,
            uuid4(),
            ticket,
            ticket_type,
            type_confidence,
            type_probabilities,
            team,
            analysis,
            int(current_user["user_id"]),
        )
    except Exception as exc:
        raise HTTPException(
            status_code=500, detail="Could not save the ticket."
        ) from exc


@app.get("/api/tickets", response_model=TicketListResponse)
def read_tickets(
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    workspace: str | None = Query(default=None, max_length=80),
    current_user: dict[str, object] = Depends(auth.get_current_user),
) -> dict[str, object]:
    requester_id: int | None = None
    if current_user["role"] == "requester":
        requester_id = int(current_user["user_id"])
    else:
        scoped_workspace = current_user.get("workspace_scope")
        if workspace:
            auth.ensure_workspace_access(current_user, workspace)
        elif current_user["role"] == "support_agent" and scoped_workspace not in (
            None,
            "all",
        ):
            workspace = str(scoped_workspace)
    return {
        "items": database.list_tickets(
            DATABASE_PATH, limit, offset, workspace, requester_id
        ),
        "limit": limit,
        "offset": offset,
    }


@app.get("/api/tickets/{ticket_id}", response_model=TicketResponse)
def read_ticket(
    ticket_id: UUID,
    current_user: dict[str, object] = Depends(auth.get_current_user),
) -> dict[str, object]:
    ticket = database.get_ticket(DATABASE_PATH, ticket_id)
    if ticket is None:
        raise HTTPException(status_code=404, detail="Ticket not found.")
    if current_user["role"] == "requester":
        if ticket.get("requester_user_id") != int(current_user["user_id"]):
            raise HTTPException(status_code=404, detail="Ticket not found.")
    else:
        auth.ensure_workspace_access(current_user, str(ticket["workspace"]))
    return ticket


@app.post("/api/tickets/{ticket_id}/resolution")
def generate_ticket_resolution(
    ticket_id: UUID,
    current_user: dict[str, object] = Depends(auth.get_current_user),
) -> dict[str, object]:
    if current_user["role"] not in {"admin", "support_agent"}:
        raise HTTPException(
            status_code=403, detail="Only support staff can generate resolutions."
        )
    ticket = database.get_ticket(DATABASE_PATH, ticket_id)
    if ticket is None:
        raise HTTPException(status_code=404, detail="Ticket not found.")
    auth.ensure_workspace_access(current_user, str(ticket["workspace"]))
    if rag_pipeline is None:
        raise HTTPException(status_code=503, detail="Resolution service is not ready.")
    try:
        result = rag_pipeline.resolve_ticket(
            TicketInput(
                ticket_id=str(ticket_id),
                subject=ticket["subject"],
                description=ticket["body"],
                category=ticket["category"],
                priority=ticket["priority"],
                severity=ticket["severity"],
            )
        )
    except Exception as exc:
        raise HTTPException(
            status_code=503, detail="Resolution generation failed."
        ) from exc
    payload = result.model_dump(mode="json")
    database.save_resolution(DATABASE_PATH, ticket_id, payload)
    return payload


@app.get("/api/tickets/{ticket_id}/resolution")
def read_ticket_resolution(
    ticket_id: UUID,
    current_user: dict[str, object] = Depends(auth.get_current_user),
) -> dict[str, object]:
    ticket = database.get_ticket(DATABASE_PATH, ticket_id)
    if ticket is None:
        raise HTTPException(status_code=404, detail="Ticket not found.")
    if current_user["role"] == "requester":
        if ticket.get("requester_user_id") != int(current_user["user_id"]):
            raise HTTPException(status_code=404, detail="Ticket not found.")
    else:
        auth.ensure_workspace_access(current_user, str(ticket["workspace"]))
    result = database.get_resolution(DATABASE_PATH, ticket_id)
    if result is None:
        raise HTTPException(status_code=404, detail="No resolution has been generated.")
    return result


def route_team(workspace: str, category: str, ticket_type: str) -> str:
    if workspace == "Facilities Helpdesk":
        return {
            "HVAC": "Facilities · HVAC & Climate",
            "Plumbing": "Facilities · Plumbing",
            "Electrical": "Facilities · Electrical",
            "Cleaning": "Facilities · Cleaning",
            "Furniture": "Facilities · Workplace Services",
            "Building Access": "Facilities · Building Access",
            "Safety": "Facilities · Safety",
            "Other": "Facilities · General Queue",
        }.get(category, "Facilities · General Queue")
    if category in {"Network", "VPN"}:
        return "Infrastructure"
    if category == "Hardware":
        return "Endpoint & Hardware"
    if category == "Account & Password":
        return "Identity & Access"
    if ticket_type == "Change":
        return "Change Management"
    return "Service Desk L1"
