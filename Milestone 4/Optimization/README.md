# Person 3 | Response optimization

Model objects are loaded once during FastAPI startup. The engine warms the query encoder and ChromaDB with one lookup before accepting requests. The precomputed normalized vectors cover 112 chunks across 90 guides. A content digest selects the matching persistent vector collection.

WarmSearch caches up to 256 ranked document lists using normalized query text and result count. It serializes encoder access and returns a copy so callers cannot mutate shared entries. Repeated tickets still get fresh classification, severity checks, agent decisions and unique IDs. No final answer, user feedback or requester record is reused. Query text remains in process memory until eviction or shutdown.

The retrieval agent requests up to three distinct guides. Resolution uses the eligible category and source match, a 0.50 similarity threshold, exact step validation and policy checks. Critical or restricted cases bypass automated resolution.

The default offline mode extracts documented steps. For optional Gemini generation, supply LLM_PROVIDER=gemini and GEMINI_API_KEY through the process environment. For Workers AI use LLM_PROVIDER=cloudflare, CLOUDFLARE_ACCOUNT_ID and CLOUDFLARE_API_TOKEN. Hosted requests send ticket text and selected source context to the provider. Only use approved test data. Set LLM_ALLOW_OFFLINE_FALLBACK=true to permit local extraction during service failures.

The local benchmark measures the mean on answered cases, with a strict threshold of 5,000 ms. Startup, concurrent access and cloud provider latency require separate tests. The cache lock can cause queuing under load. Provider timeouts can exceed the target. A single server process is recommended for this local demonstration.
