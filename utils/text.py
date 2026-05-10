import tiktoken



def get_tokenizer(model: str | None = None):
    if model:
        try:
            encoding = tiktoken.encoding_for_model(model)
            return encoding.encode
        except Exception:
            pass

    encoding = tiktoken.get_encoding("cl100k_base")
    return encoding.encode
    

def count_tokens(text: str, model: str | None = None) -> int:
    tokenizer = get_tokenizer(model)

    if tokenizer:
        return len(tokenizer(text))
    
    return estimate_token_count(text)

def estimate_token_count(text: str) -> int:
    # 1 token is approximately 4 characters in English
    return max(1, len(text) // 4)


def _truncate_by_lines(
        text: str,
        target_tokens: int,  # renamed: already suffix-adjusted
        model: str | None,
        step: int = 10       # pop lines in chunks for O(n) instead of O(n²)
    ) -> str:
    """
    Coarse pre-pass: drop lines from the end in chunks until we're at or
    under target_tokens. May undershoot — caller must do fine-grained trim.
    """
    lines = text.splitlines(keepends=True)
    if not lines:
        return text

    while lines and count_tokens("".join(lines), model) > target_tokens:
        # Pop in chunks; clamp so we don't overshoot into an empty list
        drop = min(step, len(lines))
        del lines[-drop:]

    return "".join(lines)


def truncate_text(
        text: str,
        max_tokens: int,
        model: str | None = None,
        suffix: str = "\n...[truncated]",
        preserve_lines: bool = True   # if True, prefer breaking at a line boundary
    ) -> str:
    current_tokens = count_tokens(text, model)
    if current_tokens <= max_tokens:
        return text

    suffix_tokens = count_tokens(suffix, model)
    target_tokens = max_tokens - suffix_tokens

    if target_tokens <= 0:
        return suffix

    # Phase 1: coarse line-level reduction when meaningfully over budget
    if current_tokens > target_tokens:
        text = _truncate_by_lines(text, target_tokens, model)

    # Phase 2: binary search over characters for exact token-level fit
    lo, hi = 0, len(text)
    while lo < hi:
        mid = (lo + hi + 1) // 2
        if count_tokens(text[:mid], model) <= target_tokens:
            lo = mid
        else:
            hi = mid - 1

    truncated = text[:lo]

    # Phase 3: if preserve_lines, walk back to the last newline so we don't
    # cut mid-line — cleaner output for code and structured text
    if preserve_lines and "\n" in truncated:
        last_newline = truncated.rfind("\n")
        if last_newline > 0:  # guard: don't reduce to empty string
            truncated = truncated[:last_newline + 1]

    return truncated + suffix


def truncate_text_(
        text: str,
        max_tokens: int,
        model: str | None = None,
        suffix: str = "\n...[truncated]",
        preserve_lines: bool = True
    ) -> str:
    # Backward-compatible alias.
    return truncate_text(
        text=text,
        max_tokens=max_tokens,
        model=model,
        suffix=suffix,
        preserve_lines=preserve_lines,
    )
