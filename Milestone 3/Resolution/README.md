# Person 2 | Retrieval and resolution agents

The rag folder holds the Milestone 2 runtime subset. It includes 112 prepared chunks from 90 guides, normalized MiniLM vectors and the original search, provider, policy and generation modules. ChromaDB builds a local persistent collection on first eligible use. Reuse a Workflow instance across requests to keep the loaded encoder available.

The retrieval agent checks for restricted issues first. It searches for up to three distinct guides above 0.35 similarity. The resolution agent requires at least 0.50 similarity and a matching category when available. It rejects incomplete, invented or reordered steps. Installation requests require a relevant installation guide. An unrelated case or failed agent is escalated.

## Generation modes

- Offline is the default. The pipeline returns the highest eligible article's procedure. No language model call occurs.
- For Gemini set LLM_PROVIDER=gemini and GEMINI_API_KEY. Optionally set GEMINI_MODEL_NAME.
- For Workers AI set LLM_PROVIDER=cloudflare, CLOUDFLARE_ACCOUNT_ID and CLOUDFLARE_API_TOKEN.
- Set LLM_ALLOW_OFFLINE_FALLBACK=true to permit offline extraction on provider outages. Invalid answers still go to review.

The cloud prompt sends the ticket text and eligible source context to the configured provider. Use approved test data. LangChain builds the prompt. A provider must return a selected document ID and complete source steps. AI Resolved means validated guidance was supplied. It does not confirm the user's issue is fixed.

For a refreshed knowledge base, rebuild Milestone 2 and copy its updated chunks.jsonl and embeddings.npz together into rag. The collection digest selects an index for the current data. Restart the workflow after changing these files.
