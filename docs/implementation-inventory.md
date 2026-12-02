# Enterprise intelligence expansion inventory

Reviewed 22 November 2026. This inventory reflects the current working tree; it is not a claim that listed product areas are complete.

## ATS operations — implemented in this phase

- Configurable recruitment pipeline definitions and ordered stages.
- Application recruiter assignment.
- Application stage history with reason and actor.
- Candidate notes linked to existing candidate records.
- Recruiter tasks with assignee, due date and status.
- Screening questions and answers.
- Interview scheduling and structured interview feedback.
- Application operations API for a single organization-scoped application.
- Applications UI for assignment, stage movement, notes, tasks and interview scheduling.

The ATS operations extend the existing vacancy/application modules. They do not create separate candidate or application records.

## Existing functionality

- **Authentication and tenant boundary:** FastAPI access tokens, refresh rotation, CSRF checks, login throttling, database permission grants, and organization-scoped business queries. Role grants are seeded by the security migration.
- **Talent:** candidate list/create/read/update, duplicate contact checks, private local resume upload/versioning, deterministic PDF/DOCX extraction, evidence/confidence, human review, retries, and audit events.
- **Recruitment:** department list, vacancy create and approval transitions, application creation/list/status transitions, and CSV export.
- **Overview and Analytics:** organization-scoped candidate/open-vacancy/application counts, application pipeline, department and date filters, and an applications CSV export.
- **Frontend:** sign-in and authenticated workspace with Overview, Talent, Recruitment, Applications, and Analytics screens.
- **Operations:** readiness and database health endpoints, security headers, Docker Compose, runbook and architecture documentation.

## Gaps and constraints

- The Overview is a fixed dashboard. It has no saved widget layouts, shared management views, plant filter, drill-down links, department/plant comparison, vacancy ageing, bottleneck alerts, activity feed, or task center.
- There is no employee or workforce roster. Candidate skills are not employee skills and must not be used as workforce capacity. Workforce intelligence must remain unavailable until an approved employee source is connected.
- Plants exist, but vacancies are not assigned to plants. Plant-level hiring figures cannot be computed reliably until an explicit vacancy/position plant association is introduced.
- There is no talent graph API or relationship evidence model. Current skills are candidate-to-skill rows; no role requirements, equipment, process, or qualification relationships are implemented.
- There is no workflow automation engine, durable scheduler/queue, notification/task subsystem, report-definition store, global search, integration registry, AI governance console, predictive model evaluation, or security event UI.
- Existing AI services are not connected to an AI provider; resume parsing is deterministic and runs as in-process background work.
- The database was not available at the last recorded verification; live migrations and PostgreSQL tenant integration tests remain unverified.

## Proposed schema additions by priority

1. **Command Center:** organization-scoped dashboard definitions and widgets, with owner and shared visibility; retain existing candidate/vacancy/application entities as metric sources. Add plant association to vacancies only after confirming the business meaning and migration/backfill policy.
2. **Talent Graph:** evidence-bearing typed entity/relationship records backed by existing candidates, skills, vacancies, departments, and plants. Keep explicit facts distinct from inferred edges.
3. **Workforce Intelligence:** employee, employee-skill, position/role requirement, and approved source/sync metadata. Do not infer employees from candidates.
4. **Automate:** workflow definitions/versions, triggers/actions/conditions, executions, execution steps, retries/idempotency, and approval decisions.
5. **Predictive Analytics:** versioned forecast definitions and evaluated forecast runs with input windows, method, uncertainty, assumptions, and backtest results.
6. **AI Governance:** provider/model/prompt versions, request telemetry, evaluations/datasets, review cases, and audit events. Keep secrets in server-side secret storage.
7. **Integration Hub:** connector registry/configuration, secret references, sync schedule/run, field mappings, webhook receipts, and audit history.
8. **Data Quality:** issue snapshots, review decisions, correction history, and lineage references; never overwrite verified data silently.
9. **Notification/Tasks:** recipient-scoped notifications, preferences, tasks, assignment/deadline/status, and event history.
10. **Reporting Studio:** validated report definitions and schedules/shares. Enforce field-level authorization during query and export.

## Dependencies and security implications

- All new tables and queries must scope by token-derived organization ID and use organization-aware foreign keys where applicable.
- Dashboard/report sharing, workforce access, integration administration, and AI controls need explicit permission grants before UI exposure.
- Employee data, integration credentials, resumes, and AI request payloads are sensitive. Avoid exposing secrets or unnecessary personal information in analytics and logs.
- Durable automation/scheduling, email/calendar connectors, external AI, object storage, and employee integrations require approved infrastructure and credentials; none are assumed present.
- Preserve both existing migration revisions; all schema changes belong in additive migrations.

## Implementation status

### Current expansion work

- **Command Center, in progress:** added `/api/dashboard/views` personal/shared layout persistence, organization scoping, audit events, widget allowlisting, and `users.manage` checks for shared layout administration. Overview now lets users select, customize, reorder, and save layouts. Added `/api/dashboard/intelligence` for open vacancies by department, oldest open vacancies with age/application counts, and recent audit activity. These are actual tenant-scoped database reads.
- The additive `20261122_01` migration was applied to the configured development database; Alembic reports this revision as head. Backend suite passes (11 tests), targeted Ruff, frontend typecheck/lint, and optimized production build pass.
- The Command Center still lacks plant filters/data (vacancies have no plant association), shared dashboard role/permission administration UI, click-through record-level views, and several requested operational signals. The UI has no employee workforce measures because no approved employee data source exists.
- Next priority is to complete Command Center drill-down/filter/security workflows, then build the Talent Graph from explicit evidence-bearing relationships. Workforce Intelligence remains gated on approved employee data.

No enterprise expansion module is considered complete until its end-to-end workflow and authorization are verified against a configured database.
