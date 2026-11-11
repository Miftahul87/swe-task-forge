def format_row(fields):
    """Join fields into one CSV record (no trailing newline)."""
    out = []
    for f in fields:
        s = str(f)
        if any(c in s for c in ',"'):
            s = '"' + s.replace('"', '""') + '"'
        out.append(s)
    return ",".join(out)
