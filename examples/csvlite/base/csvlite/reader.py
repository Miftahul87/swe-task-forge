def parse_line(line):
    """Split one CSV record into fields."""
    return line.rstrip("\n").split(",")
