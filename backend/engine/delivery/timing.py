"""Deterministic delivery rhythm rules."""

TYPING_DELAY_MS = 400
CHUNK_BASE_DELAY_MS = 800
CHUNK_CHAR_DELAY_MS = 40
CHUNK_MIN_DELAY_MS = 500
CHUNK_MAX_DELAY_MS = 3000
INTER_CHUNK_GAP_MS = 300
SILENCE_READ_AFTER_MS = 500
SILENCE_AFTER_MS = 1200
SILENCE_POSSIBLE_FOLLOWUP_AFTER_MS = 15 * 60 * 1000


def build_delivery_timing(chunks: list[str], initial_delay_ms: int = 0) -> dict:
    elapsed_ms = initial_delay_ms + TYPING_DELAY_MS
    planned_chunks = []

    for index, chunk in enumerate(chunks):
        if index > 0:
            elapsed_ms += INTER_CHUNK_GAP_MS

        delay_ms = chunk_delay_ms(chunk)
        elapsed_ms += delay_ms
        planned_chunks.append(
            {
                "chunk_index": index,
                "typing_delay_ms": TYPING_DELAY_MS,
                "chunk_delay_ms": delay_ms,
                "deliver_after_ms": elapsed_ms,
            }
        )

    return {
        "typing": {"delay_ms": TYPING_DELAY_MS},
        "chunks": planned_chunks,
    }


def build_silence_timing(initial_delay_ms: int = 0) -> dict:
    return {
        "read_after_ms": SILENCE_READ_AFTER_MS,
        "silence_after_ms": SILENCE_AFTER_MS,
        "deliver_after_ms": initial_delay_ms + SILENCE_READ_AFTER_MS + SILENCE_AFTER_MS,
        "possible_followup_after_ms": SILENCE_POSSIBLE_FOLLOWUP_AFTER_MS,
    }


def chunk_delay_ms(text: str) -> int:
    raw_delay = CHUNK_BASE_DELAY_MS + (len(text) * CHUNK_CHAR_DELAY_MS)
    return max(CHUNK_MIN_DELAY_MS, min(raw_delay, CHUNK_MAX_DELAY_MS))
