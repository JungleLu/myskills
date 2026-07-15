---
name: mybatis-sql-fill
description: Fill MyBatis/Spring Boot log SQL placeholders (?) with their parameter values to produce runnable SQL. Long results are written to a text file. Trigger when the user pastes MyBatis "Preparing:" + "Parameters:" log lines, or asks to fill/restore SQL placeholders from a parameter list.
---

# MyBatis SQL Placeholder Filler

Restore a runnable SQL statement from MyBatis log output by substituting each
`?` placeholder with its logged parameter value.

## Input

The user provides MyBatis log output, typically two lines:

```
Preparing: SELECT * FROM user WHERE id = ? AND name = ?
Parameters: 1(Long), tom(String)
```

Either line may carry the `Preparing:` / `Parameters:` label or not. The user
may paste raw lines, give the two strings directly, or point at files.

## How to run

Use the bundled script `fill_sql.py` (in this skill's directory) via Bash.

**Arg mode** (short SQL, no special chars):
```bash
python fill_sql.py "SELECT * FROM user WHERE id = ? AND name = ?" "1(Long), tom(String)"
```

**Stdin / paste mode** (preferred when the user pastes both log lines):
```bash
printf '%s\n' "<preparing line>" "<parameters line>" "" | python fill_sql.py
```

**File mode** (very long SQL — avoids shell-quoting issues):
```bash
python fill_sql.py --sql-file sql.txt --param-file params.txt
```
Write the user's SQL and parameters to temp files first with the Write tool,
then run this.

**Combined-file mode** (PREFERRED for very long SQL): write ONE file with the
SQL, then a marker line (`参数：` or `Parameters:`), then the parameter list.
The script splits it at the marker. One Write, one run.
```bash
python fill_sql.py --combined-file both.txt
```
This is the least error-prone path for huge multi-CTE SQL: paste the SQL and
parameters verbatim into a single file (no manual escaping of `!=`, quotes,
etc.) and let the script do the split and substitution.

## Long-SQL output (required behavior)

The script auto-writes the result to a text file when it exceeds
`--out-threshold` chars (default 2000), printing the absolute path to stderr.
For long SQL:

- Always pass `-o <file>` (e.g. `-o filled_sql.txt`) so the user gets a file.
- Tell the user the file path and do NOT dump the whole SQL into chat.
- For short SQL, just show the result inline.

## Substitution rules (handled by the script)

- Numeric types (`Long`, `Integer`, `BigDecimal`, `Double`, ...) → no quotes.
- `Boolean` → no quotes.
- Bare `null` (no type) → `NULL`.
- Everything else (`String`, `Timestamp`, `Date`, `Time`, ...) → single-quoted,
  with embedded `'` escaped as `''`.
- Commas inside a value (e.g. `2026-06-30 10:00:00(Timestamp)`) are preserved.
- If placeholder count ≠ parameter count, a warning is printed to stderr;
  surface this to the user since it usually means the log was truncated.

## Notes

- The output is for debugging/inspection. Remind the user it is not parameterized
  and should not be reintroduced into application code as a string-built query.
