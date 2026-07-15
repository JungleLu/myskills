#!/usr/bin/env python3
"""Fill MyBatis log SQL placeholders (?) with parameter values.

Usage:
  # Arg mode
  python fill_sql.py "SELECT ... ?" "1(Long), tom(String)"

  # Stdin / paste mode — feed the Preparing + Parameters lines, end with blank line / EOF
  python fill_sql.py

  # Read from files
  python fill_sql.py --sql-file sql.txt --param-file params.txt

  # Read one combined file: SQL, then a marker line (参数：/Parameters:),
  # then the parameters. Best for very long SQL — one Write, one run.
  python fill_sql.py --combined-file both.txt

Options:
  -o, --out FILE     Write the filled SQL to FILE instead of stdout.
  --out-threshold N  Auto-write to a file when the result is longer than N
                     characters (default: 2000). Set 0 to disable.
                     The auto file path is printed to stderr.
"""

import argparse
import os
import re
import sys

NUMERIC_TYPES = {
    "Integer", "Long", "Short", "Byte", "Float", "Double",
    "BigDecimal", "BigInteger", "int", "long", "double", "float",
}
BOOL_TYPES = {"Boolean", "boolean"}
NULL_LITERALS = {"null", "NULL"}


def split_params(raw):
    """Split the Parameters line into (value, type) tuples.

    MyBatis prints each param as `value(Type)`, and a null param as a bare
    `null` (no type). We scan token by token so commas inside a value
    (e.g. a date/timestamp string) are preserved.
    """
    raw = raw.strip()
    if not raw:
        return []

    token_re = re.compile(
        r"\s*(?:"
        r"null"                                          # bare null
        r"|(?P<val>.*?)\((?P<type>[A-Za-z0-9_$.]+)\)"    # value(Type)
        r")\s*(?:,|$)"
    )

    result = []
    pos = 0
    while pos < len(raw):
        m = token_re.match(raw, pos)
        if not m:
            result.append((raw[pos:].strip(), ""))
            break
        if m.group("type") is None:
            result.append(("null", ""))
        else:
            result.append((m.group("val"), m.group("type")))
        pos = m.end()
    return result


def quote_value(value, ptype):
    if value in NULL_LITERALS and ptype == "":
        return "NULL"
    if ptype in NUMERIC_TYPES:
        return value
    if ptype in BOOL_TYPES:
        return value
    if value == "" and ptype == "":
        return "NULL"
    escaped = value.replace("'", "''")
    return f"'{escaped}'"


def fill(sql, params):
    out = []
    idx = 0
    for ch in sql:
        if ch == "?":
            if idx < len(params):
                value, ptype = params[idx]
                out.append(quote_value(value, ptype))
                idx += 1
            else:
                out.append("?")
        else:
            out.append(ch)
    return "".join(out), sql.count("?"), len(params)


def strip_label(line):
    for label in ("Preparing:", "Parameters:"):
        i = line.find(label)
        if i != -1:
            return line[i + len(label):].strip()
    return line.strip()


def split_combined(text):
    """Split a combined file into (sql, params) at the first marker line.

    The marker line is one whose stripped content starts with a known label
    (参数, Parameters, 参数:, 参数：, Parameters:). Everything before it is SQL,
    everything after is the parameter text.
    """
    marker_re = re.compile(r"^\s*(参数|parameters)\s*[:：]?\s*$", re.IGNORECASE)
    lines = text.splitlines()
    for i, line in enumerate(lines):
        if marker_re.match(line):
            sql = "\n".join(lines[:i])
            param = "\n".join(lines[i + 1:])
            return sql, param
    # No marker: fall back to treating the last non-empty line as params.
    non_empty = [i for i, l in enumerate(lines) if l.strip()]
    if not non_empty:
        return text, ""
    last = non_empty[-1]
    return "\n".join(lines[:last]), lines[last]


def read_stdin_lines():
    lines = []
    for line in sys.stdin:
        if line.strip() == "" and lines:
            break
        lines.append(line.rstrip("\n"))
    return lines


def pick_lines(lines):
    """From a list of pasted lines, pick the SQL line and the Parameters line."""
    sql_line = next(
        (l for l in lines if "Preparing" in l or "?" in l), ""
    )
    param_line = next(
        (l for l in lines
         if l != sql_line and ("Parameters" in l or "(" in l or l.strip())),
        "",
    )
    return sql_line, param_line


def emit(result, out, threshold):
    """Write result to stdout, an explicit --out file, or an auto file."""
    if out:
        with open(out, "w", encoding="utf-8") as f:
            f.write(result + "\n")
        sys.stderr.write(f"[written] {os.path.abspath(out)} ({len(result)} chars)\n")
        return

    if threshold and len(result) > threshold:
        auto = "filled_sql.txt"
        with open(auto, "w", encoding="utf-8") as f:
            f.write(result + "\n")
        sys.stderr.write(
            f"[written] result is {len(result)} chars (> {threshold}); "
            f"saved to {os.path.abspath(auto)}\n"
        )
        return

    print(result)


def main():
    ap = argparse.ArgumentParser(add_help=True)
    ap.add_argument("sql", nargs="?")
    ap.add_argument("params", nargs="?")
    ap.add_argument("--sql-file")
    ap.add_argument("--param-file")
    ap.add_argument("--combined-file")
    ap.add_argument("-o", "--out")
    ap.add_argument("--out-threshold", type=int, default=2000)
    args = ap.parse_args()

    if args.combined_file:
        text = open(args.combined_file, encoding="utf-8").read()
        sql_line, param_line = split_combined(text)
    elif args.sql_file:
        sql_line = open(args.sql_file, encoding="utf-8").read()
        param_line = (
            open(args.param_file, encoding="utf-8").read() if args.param_file else ""
        )
    elif args.sql is not None and args.params is not None:
        sql_line, param_line = args.sql, args.params
    else:
        sys.stderr.write(
            "Paste the Preparing + Parameters lines, end with empty line / EOF:\n"
        )
        sql_line, param_line = pick_lines(read_stdin_lines())

    sql = strip_label(sql_line)
    params = split_params(strip_label(param_line))
    if not sql:
        sys.stderr.write("No SQL found.\n")
        sys.exit(1)

    result, pc, paramc = fill(sql, params)
    if pc != paramc:
        sys.stderr.write(
            f"[warn] placeholder count ({pc}) != parameter count ({paramc})\n"
        )
    emit(result, args.out, args.out_threshold)


if __name__ == "__main__":
    main()
