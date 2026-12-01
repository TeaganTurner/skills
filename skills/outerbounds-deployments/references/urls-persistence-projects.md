# Stable URLs, Postgres, project/branch (brief)

## Stable URLs

By default each app gets a generated URL (`…-c-<id>.…`), and deleting and recreating the
app changes it. Redeploying the same app keeps it.

| Want | Config |
| --- | --- |
| The same URL whenever this name (plus project/branch) is redeployed, even after delete and recreate | `generate_static_url: true` |
| A readable subdomain you choose | `url_slug: my-scorer` |

```yaml
url_slug: my-scorer
```

- Pick one: setting both is an error.
- **`url_slug`:**
  - Lowercase letters, digits and `-`, at most 59 characters.
  - Must not start with `c-` (reserved for generated URLs).
  - A slug belongs to one app across the whole platform and **can't be changed once
    set**. Agree on it with the user first.
- The resulting host is `api-<slug>.<platform domain>`, or `ui-<slug>` for browser-only
  auth (from the CLI help text; **unverified**).

## Postgres database (unverified)

> **Unverified.** Only the config key below was checked against the package. Everything
> about the database itself comes from the Outerbounds docs and tutorials, and hasn't been
> tested against a live deployment.

```yaml
persistence: postgres
```

- **Spell it exactly** (`persistence`, lowercase `postgres`). A misspelled key is
  silently ignored, and you get no database.
- **Per the docs:**
  - The app connects to `localhost:5432`.
  - Database and user are both `userspace_default`.
  - The password is the Metaflow token (`METAFLOW_SERVICE_AUTH_KEY`).
  - Data survives restarts and redeploys.
- The tutorials (MLflow, Evidently) use it as a backend store and give each tool its own
  schema.
- Use `replicas: {fixed: 1}` unless the app is designed for several writers.

## Project and branch

`--project` and `--branch` (`project:`/`branch:` in the config) deploy separate copies of
the same app name, for example `main` and a feature branch. They are also added as tags.

```bash
outerbounds app deploy --config-file config.yaml --project my-project --branch main
```

**Rules:**
- Set both or neither. The CLI only checks this **after** building the image and
  uploading code, so a mistake costs a full build.
- `info`, `logs`, `delete` and `list` need `--project/--branch` to find or target these
  apps. `delete --name X` alone deletes X in **every** project and branch.
- The CLI doesn't read Metaflow's `@project`. Pass the values explicitly.

> **Hand-off:** projects, branches and production promotion across flows *and* apps
> belong to the Outerbounds projects workflow, which a future skill will cover. This skill
> only covers the flags above. If the user is setting up an Outerbounds project, keep app
> changes minimal and say that project-level setup is out of scope here.
