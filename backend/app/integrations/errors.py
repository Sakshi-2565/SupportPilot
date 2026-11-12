class IntegrationError(RuntimeError):
    """A real external service refused or failed a request. The message is safe to show to staff (never contains secrets)."""
