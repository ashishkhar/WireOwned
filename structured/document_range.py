from fit_utf8 import _fit

def _document_range(path: str, content: str, offset: int, length: int, total: int) -> bytes:
    """Do not repeat a record or root element just to fill a structured file.

    Short CSV and INI files use empty lines. JSON and XML allow trailing
    spaces. Preserve byte-range reads without allocating the advertised size.
    Oversized text still obeys EOF; syntax cannot be guaranteed by truncation.
    """
    name = path.lower()
    if name.endswith((".csv", ".ini", ".json", ".xml")):
        data = content.encode("utf-8")
        if len(data) <= total:
            end = min(total, offset + length)
            pad = b"\n" if name.endswith((".csv", ".ini")) else b" "
            return data[offset:end] + pad * max(0, end - max(offset, len(data)))
    return _fit(content, offset, length, total)
