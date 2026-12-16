def _fit(content: str, offset: int, length: int, total: int) -> bytes:
    """Read generated text at the size that the client saw when it opened the file.

    Long text is cut. Short text is continued with its own lines, or with blanks
    if only a few bytes are missing.
    """
    data = content.encode("utf-8")
    end = min(offset + length, total)
    if end <= offset:
        return b""
    if total <= len(data):
        block, cut = data, total
    elif end <= len(data):
        return data[offset:end]
    else:
        block = b"\r\n" + (data if total - len(data) > 64 else b" " * 64)
        cut = (total - len(data)) % len(block)

    # Only virtual EOF must be a UTF-8 boundary. If the first omitted byte
    # continues a character, blank its included bytes even on partial reads.
    text_end = total
    while cut < len(block) and block[cut] & 0xC0 == 0x80:
        cut -= 1
        text_end -= 1
    padding = b" " * max(0, end - max(offset, text_end))
    end = min(end, text_end)
    if end <= len(data):
        return data[offset:end] + padding
    out = bytearray(data[offset:])
    pos = max(offset, len(data)) - len(data)
    while len(out) < end - offset:
        start = pos % len(block)
        part = block[start:start + end - offset - len(out)]
        out += part
        pos += len(part)
    out += padding
    return bytes(out)
