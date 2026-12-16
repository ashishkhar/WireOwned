def _fit(content: str, offset: int, length: int, total: int) -> bytes:
    """Read generated text at the size that the client saw when it opened the file.

    Long text is cut. Short text is continued with its own lines, or with blanks
    if only a few bytes are missing.
    """
    data = content.encode("utf-8")
    end = min(offset + length, total)
    if len(data) >= total or end <= len(data):
        return data[offset:end]
    tail = b"\r\n" + (data if total - len(data) > 64 else b" " * 64)
    out = bytearray(data[offset:])
    pos = max(offset, len(data)) - len(data)
    while len(out) < end - offset:
        start = pos % len(tail)
        part = tail[start:start + end - offset - len(out)]
        out += part
        pos += len(part)
    return bytes(out)
