# myskills

A collection of Claude Code skills.

## Skills

### apifox-import
Generate API documentation from backend code (Spring controllers + request/response VOs) as an OpenAPI 3.0 spec and import it into Apifox via the Apifox Open API.

Configure before use:
- Set your Apifox project id where the skill references `<YOUR_PROJECT_ID>`.
- Provide the Apifox access token via the `APIFOX_TOKEN` environment variable (never commit it).

### mybatis-sql-fill
Fill MyBatis/Spring Boot log SQL placeholders (`?`) with their logged parameter values to produce runnable SQL. Includes `fill_sql.py`.

## Install

Copy a skill folder into your Claude Code skills directory (e.g. `~/.claude/skills/`).
