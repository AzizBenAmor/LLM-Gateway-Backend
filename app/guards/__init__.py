"""Guards run before a request reaches an external LLM provider.

Each guard checks one rule (rate limit, token limit, budget, provider
availability, ...) and refuses the request when the rule is broken, so no
provider call is made and no money is spent.
"""
