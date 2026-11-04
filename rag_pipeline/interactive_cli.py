"""
SupportPilot RAG Pipeline Interactive Demo & CLI
================================================
Interactive CLI allowing support engineers, evaluators, or users to test the
RAG pipeline against standard benchmark tickets or enter custom IT tickets.
"""

import sys
import json
from rag_pipeline.schemas import TicketInput, RAGResponse
from rag_pipeline.rag_pipeline import SupportPilotRAGPipeline

SAMPLE_BENCHMARK_TICKETS = [
    TicketInput(
        ticket_id="T-2026-4521",
        subject="VPN Connection Failing on Corporate Network",
        description="Unable to connect to VPN since this morning. Error message: 'Connection timed out. Please check your network settings and try again.' Tried restarting the client but issue persists.",
        category="VPN",
        priority="High",
        severity="P1 - Critical",
    ),
    TicketInput(
        ticket_id="T-2026-4522",
        subject="Active Directory Account Lockout - Password Reset Required",
        description="User locked out after typing incorrect password 3 times on laptop login screen.",
        category="Access/Account",
        priority="High",
        severity="P2 - Major",
    ),
    TicketInput(
        ticket_id="T-2026-4523",
        subject="Software Center Deployment Error 0x87D00607",
        description="Application installation fails immediately in Corporate Software Center with error code 0x87D00607.",
        category="Software",
        priority="Medium",
        severity="P3 - Moderate",
    ),
    TicketInput(
        ticket_id="T-2026-4524",
        subject="Corporate Wi-Fi Certificate Expired / Authentication Failure",
        description="Cannot authenticate to 'Corp-Secure' Wi-Fi. Windows prompt asks for credentials repeatedly.",
        category="Network",
        priority="High",
        severity="P2 - Major",
    ),
    TicketInput(
        ticket_id="T-2026-4525",
        subject="Office 3rd Floor Printer Offline & Print Jobs Stuck",
        description="Network printer HP-Finance-01 shows offline in Windows and documents are stuck in queue.",
        category="Hardware",
        priority="Low",
        severity="P4 - Minor",
    ),
    TicketInput(
        ticket_id="T-2026-9999",
        subject="Unsupported Query: Request for al Baking Instructions",
        description="Can you give me the best recipe for baking French macarons at home?",
        category="Unknown",
        priority="Low",
        severity="P4 - Minor",
    ),
]


def print_banner():
    print("=" * 80)
    print("        SUPPORTPILOT AI - RAG TROUBLESHOOTING RESOLUTION ENGINE")
    print(" Integrated RAG Pipeline")
    print("=" * 80)
    print("Features:")
    print(" - Semantic Document Retrieval (ChromaDB Vector Store)")
    print(" - LLM Context Augmentation via LangChain")
    print(" - Anti-Hallucination Prompts (Refusal & Escalation on Unsupported Tickets)")
    print(" - Step-by-Step Resolution Workflows with [Source: ...] Citations")
    print(" - Grounding Guardrail Validation & Confidence Scoring")
    print("=" * 80)


def display_rag_response(response: RAGResponse):
    print("\n" + "=" * 80)
    print(f" RESOLUTION REPORT FOR TICKET: {response.ticket_id}")
    print("=" * 80)
    print(f"Subject:         {response.ticket_subject}")
    print(f"Category:        {response.ticket_category}")
    print(f"Model Used:      {response.model_name}")
    print(f"Execution Time:  {response.processing_time_ms:.1f} ms")
    print(f"Docs Retrieved:  {response.retrieval_count}")

    print("\n[RETRIEVED CONTEXT DOCUMENTS ]:")
    if response.retrieved_documents:
        for idx, doc in enumerate(response.retrieved_documents, 1):
            print(
                f"  {idx}. [{doc.doc_id}] {doc.title} (Relevance: {doc.relevance_score:.2f})"
            )
            print(f"     Source: {doc.source}")
    else:
        print("  None. (Zero documents exceeded similarity threshold)")

    print("\n[AI-GENERATED CONTEXT-AWARE RESOLUTION]:")
    print("-" * 80)
    print(response.resolution.strip())
    print("-" * 80)

    print("\n[GROUNDING & ANTI-HALLUCINATION GUARDRAILS]:")
    g = response.grounding
    status_str = (
        "PASSED (Fully Grounded)"
        if g.is_grounded
        else "FAILED (Low Confidence / Unsupported)"
    )
    print(f"  Grounding Status:      {status_str}")
    print(f"  Confidence Score:      {g.confidence_score:.2f}")
    print(f"  Unsupported Flag:      {g.unsupported_detected}")
    print(f"  Needs Escalation:      {g.needs_escalation}")
    if g.escalation_reason:
        print(f"  Escalation Reason:     {g.escalation_reason}")

    print("\n[EXTRACTED METRICS]:")
    print(f"  Total Steps Extracted: {len(response.step_by_step_steps)}")
    print(
        f"  Sources Cited:         {', '.join(response.sources_cited) if response.sources_cited else 'None'}"
    )
    print("=" * 80 + "\n")


def run_benchmark():
    pipeline = SupportPilotRAGPipeline()
    print("\nRunning All Pre-Configured Benchmark Tickets...\n")
    for ticket in SAMPLE_BENCHMARK_TICKETS:
        print(f"\n>>> Processing Ticket: {ticket.ticket_id} - '{ticket.subject}'")
        res = pipeline.resolve_ticket(ticket)
        display_rag_response(res)


def interactive_mode():
    pipeline = SupportPilotRAGPipeline()
    while True:
        print("\nChoose an option:")
        print("  1 - 6: Run Sample Benchmark Ticket")
        print("  7:     Enter Custom Ticket")
        print("  8:     Run All Benchmark Tickets")
        print("  q:     Quit")

        for idx, t in enumerate(SAMPLE_BENCHMARK_TICKETS, 1):
            print(f"    [{idx}] {t.subject} ({t.category})")

        choice = input("\nEnter choice: ").strip()

        if choice.lower() in ["q", "quit", "exit"]:
            print("Exiting SupportPilot RAG CLI.")
            break
        elif choice == "8":
            run_benchmark()
        elif choice == "7":
            subject = input("Ticket Subject: ").strip()
            desc = input("Ticket Description: ").strip()
            category = (
                input(
                    "Category (VPN/Network/Software/Hardware/Access/Account): "
                ).strip()
                or "General IT"
            )
            if not subject:
                print("Subject cannot be empty.")
                continue
            ticket = TicketInput(
                ticket_id=f"T-CUSTOM-{int(sys.platform.__hash__() % 1000)}",
                subject=subject,
                description=desc,
                category=category,
            )
            res = pipeline.resolve_ticket(ticket)
            display_rag_response(res)
        elif choice.isdigit() and 1 <= int(choice) <= len(SAMPLE_BENCHMARK_TICKETS):
            ticket = SAMPLE_BENCHMARK_TICKETS[int(choice) - 1]
            res = pipeline.resolve_ticket(ticket)
            display_rag_response(res)
        else:
            print("Invalid choice, please try again.")


if __name__ == "__main__":
    print_banner()
    if len(sys.argv) > 1 and sys.argv[1] == "--benchmark":
        run_benchmark()
    else:
        interactive_mode()
