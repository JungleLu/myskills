---
name: apifox-import
description: 'Generate API documentation from backend code (controllers/VOs) and import it into Apifox via the Apifox Open API. Trigger when asked to add/create/update API docs in Apifox, generate an interface doc, sync endpoints to Apifox, or "帮我加接口到apifox / 生成接口文档 / 导入apifox".'
argument-hint: 'Tell me which endpoint(s) or controller to document (e.g. a controller class, a path, or "the endpoints I just changed"). Optionally give the Apifox project id if different from default.'
user-invocable: true
---

# Apifox Import Skill

Turn backend endpoints (Spring controllers + request/response VOs) into an OpenAPI 3.0 spec, then import it into Apifox through the Apifox Open API. Used to keep Apifox interface docs in sync with the code.

## When To Use

- User asks to add / create / update an interface (接口) in Apifox
- User asks to generate an API doc / OpenAPI spec from code and push it to Apifox
- User asks to sync the endpoints just changed in this session into Apifox

## Defaults (user-provided, use unless overridden)

- **Base URL**: `https://api.apifox.com`
- **Import endpoint**: `POST /v1/projects/{projectId}/import-openapi?locale=zh-CN`
- **Project ID**: `<YOUR_PROJECT_ID>` (from `https://app.apifox.com/project/<YOUR_PROJECT_ID>`). Ask/confirm the project id before importing.
- **Required headers**:
  - `X-Apifox-Api-Version: 2024-03-28`
  - `Authorization: Bearer <token>`
  - `Content-Type: application/json`
- **Default import options** (overwrite behavior = create new, non-destructive):
  ```json
  {
    "targetEndpointFolderId": 0,
    "endpointOverwriteBehavior": "CREATE_NEW",
    "endpointCase": "keepPath"
  }
  ```
  - Use `endpointOverwriteBehavior: "OVERWRITE_EXISTING"` (match by path) only when the user explicitly wants to update existing endpoints rather than add new ones.
- **Doc language**: Chinese (summaries/descriptions in 中文), matching the codebase.

## Token Handling — IMPORTANT

- The Apifox access token is a **secret**. NEVER write it into any file, the SKILL, memory, or echo it in output.
- Read it from the `APIFOX_TOKEN` environment variable at call time. If it is not set, ask the user to provide it for this run (paste it), then pass it inline to the single curl command only — do not persist it.
- After using a token the user pasted in chat, remind them to rotate/revoke it in Apifox account settings.

## Procedure

1. **Gather the endpoints**: Read the relevant controller method(s) and their request/response VOs. Capture: HTTP method, full path (including any class-level prefix and the `/v2/...` segment), request body schema (fields + 中文 descriptions), and response shape (usually an `R`-wrapped result). Reuse what you already know from the session before re-reading.
2. **Write a temp OpenAPI 3.0 file** (e.g. `.tmp_apifox_openapi.json` in the repo root):
   - One `paths` entry per endpoint with `tags`, `summary`, `description` (中文), a `requestBody` with a `$ref` schema **and a realistic `example`**, and a `200` response.
   - Define reused types under `components.schemas` and `$ref` them.
3. **Build the import payload** — the Apifox body wraps the spec as a **string** in `input`:
   ```json
   { "input": "<the openapi json as a string>", "options": { ...defaults... } }
   ```
   Easiest: use a small python one-liner to read the spec file, `json.dumps({"input": spec_text, "options": {...}})`, and write it to `.tmp_apifox_payload.json`.
   - Note: `input` also accepts `{"url": "..."}` to import from a URL, but for code-derived docs use the inline string form.
4. **Call the import API**:
   ```bash
   APIFOX_TOKEN='<from env or user>' \
   curl -s -X POST "https://api.apifox.com/v1/projects/<YOUR_PROJECT_ID>/import-openapi?locale=zh-CN" \
     -H "X-Apifox-Api-Version: 2024-03-28" \
     -H "Authorization: Bearer ${APIFOX_TOKEN}" \
     -H "Content-Type: application/json" \
     --data @.tmp_apifox_payload.json
   ```
5. **Check the result**: success returns `data.counters` (e.g. `endpointCreated`, `schemaCreated`, `endpointFailed`). Report created/updated/failed counts. `endpointFailed`/`schemaFailed` > 0 means the spec was partially rejected — inspect and fix.
6. **Clean up** the temp files (`rm -f .tmp_apifox_openapi.json .tmp_apifox_payload.json`).

## Known Errors

- `{"success":false,"errorCode":"403012","errorMessage":"No project maintainer privilege"}`:
  - Almost always an **auth problem**: the `Authorization` header carried an empty/blank token (e.g. an unset `$APIFOX_TOKEN` variable). Verify the token is actually populated before assuming it's a permissions issue.
  - If the token is genuinely populated, then the token's account lacks editor/maintainer rights on that project, or the project id is wrong.

## Curl Reference (import from URL)

```bash
curl --location --globoff 'https://api.apifox.com/v1/projects/{{projectId}}/import-openapi?locale=zh-CN' \
--header 'X-Apifox-Api-Version: 2024-03-28' \
--header 'Authorization: Bearer {{access_token}}' \
--header 'Content-Type: application/json' \
--data '{ "input": { "url": "https://petstore.swagger.io/v2/swagger.json" }, "options": { "targetEndpointFolderId": 76, "endpointOverwriteBehavior": "deleteUnmatchedResources" } }'
```
