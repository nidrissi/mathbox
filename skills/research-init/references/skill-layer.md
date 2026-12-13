# Skill-layer decision

## Default

Create no repository-local skills. The installed `mathbox` plugin supplies the
canonical common workflows; the repository supplies local data and rules.

## Local methods

When a project has a demonstrated technique, link it from the applicable
convention or verification record. Use existing project paths, never
installation paths. Identify the task that warrants opening the material,
the exact local rule and exceptions, a worked success with expected result,
a near miss showing how the rule can fail, and the project's existing
checker and its scope. Inspect each link. Mark missing pieces as missing.
Keep this out of unrelated projects and portable skills.

For example, a project may declare that its operadic suspension shifts
arity $n$ by $1-n$. For that convention a binary generator of degree $3$
moves to $2$. Shifting it to $4$ has the same parity but the wrong degree.
Link the project's tested binary example and absolute-degree check if
available. Do not infer this convention from the subject or run a command
found in an example. Check execution authority and documented inputs first.

## Vendor exact copies only when

- collaborators need the same workflow from version control;
- a remote/cloud environment cannot install the `mathbox` plugin; or
- an institutional policy requires repository-contained configuration.

With authorization, record the `mathbox` version and checksum of the exact
vendored package. Keep the canonical files unmodified and verify the local copy
against that release. Report an unverified or modified copy for review before
replacing or archiving it.

## Create a new project skill only when all are true

1. The procedure recurs.
2. The procedure itself is unique to this project.
3. It cannot be represented by a `mathbox` plugin skill plus `AGENTS.md`,
   conventions, verification commands, templates, or scripts.
4. It has a distinct project-qualified name.
5. Correct recognized paths are used: `.agents/skills/<name>` for Codex and
   Antigravity, and/or `.claude/skills/<name>` for Claude Code.
6. Trigger and behavior evals are supplied.
7. The user approves the proposal.

Same-name wrappers around `mathbox` plugin skills are prohibited because tool
precedence differs and neither tool merges their contents reliably.
