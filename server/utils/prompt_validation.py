"""
Shared prompt validation to prevent injection and resource exhaustion.
"""

_PROMPT_INJECTION_PATTERNS = (
    "ignore previous instructions",
    "ignore above",
    "</s>",
    "<|endoftext|>",
    "<|im_start|>",
)


def validate_prompt(v: str, field_name: str = "prompt", max_length: int = 2000) -> str:
    """Validate and sanitize prompt to prevent injection and resource exhaustion."""
    if not v or not isinstance(v, str):
        raise ValueError(f"{field_name} is required")
    v = "".join(c for c in v if ord(c) >= 32 or c in "\n\r\t")
    v = v.strip()
    if len(v) > max_length:
        raise ValueError(f"{field_name} must be at most {max_length} characters")
    v_lower = v.lower()
    for pattern in _PROMPT_INJECTION_PATTERNS:
        if pattern in v_lower:
            raise ValueError("Invalid prompt content")
    return v
