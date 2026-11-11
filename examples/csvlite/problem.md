Fields containing commas or quotes are corrupted on read and on write

`parse_line('1,"Smith, John",paid')` returns four fields instead of three, and
`format_row(["a,b", "c"])` writes `a,b,c`, which reads back as three fields.

Both directions should follow the usual CSV convention: a field that contains a
comma or a double quote is wrapped in double quotes, and a double quote inside a
quoted field is written twice. Plain fields must keep working unchanged, and a row
written by format_row must read back identically through parse_line.
