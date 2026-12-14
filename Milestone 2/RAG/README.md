# Person 3 | Retrieval and generation

The pipeline combines subject and description, retrieves guides and checks the ticket before calling a provider. It routes Security, Critical, qualifying access changes, General IT and insufficient matches to staff. A supplied category must match the selected guide. An installation request must have installation guidance. The answer threshold is 0.50 similarity, stricter than the search threshold.

Offline mode returns the highest eligible source procedure verbatim. It does not use an online language model. For model-assisted generation, LangChain formats separate system and user messages with the ticket and eligible guides. The model returns one document ID and its ordered steps as JSON. The validator requires an exact match to the complete procedure. Missing citations, invented steps and malformed output cause review. The controlled format limits unsupported text. It cannot guarantee that the selected article is appropriate.

## Optional hosted mode

Use one provider. Supply credentials through the local process environment. Never commit secrets. Hosted mode sends the ticket text and eligible guide context to the selected provider. Use authorized test data only.

- Gemini requires LLM_PROVIDER=gemini, GEMINI_API_KEY and optionally GEMINI_MODEL_NAME. The default model ID follows the project configuration.
- Workers AI requires LLM_PROVIDER=cloudflare, CLOUDFLARE_ACCOUNT_ID and CLOUDFLARE_API_TOKEN.

~~~powershell
$env:LLM_PROVIDER = 'gemini'
# Supply GEMINI_API_KEY in the environment before running.
.\.venv\Scripts\python.exe -m person_4_resolution.answer --query "My account is locked after too many password attempts." --fallback
~~~

The optional fallback flag allows local extraction on provider unavailability. Missing environment settings fail at startup. Unsupported model output still requires review. Inspect the mode in each answer. Both provider contracts are tested with simulated HTTP responses. Live credentials and provider availability were not tested.
