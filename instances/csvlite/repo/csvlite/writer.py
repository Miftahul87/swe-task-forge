def format_row(fields):
    """Join fields into one CSV record (no trailing newline)."""
    return ",".join(str(f) for f in fields)
