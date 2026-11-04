from rag_pipeline import SupportPilotRAGPipeline

# 1. Initialize pipeline
pipeline = SupportPilotRAGPipeline()

# 2. Resolve an incoming ticket
response = pipeline.resolve(
    subject="VPN Connection Failing on Corporate Network",
    description="Unable to connect to VPN since this morning. Error: Connection timed out.",
    category="VPN",
)

# 3. Access resolution, citations, and safety metrics
print(response.resolution)
print("Steps:", response.step_by_step_steps)
print("Sources Cited:", response.sources_cited)
print("Confidence:", response.grounding.confidence_score)
print("Needs Escalation:", response.grounding.needs_escalation)
