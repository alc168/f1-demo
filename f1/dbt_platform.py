"""Lesson 3: dbt platform by its Admin API, with a managed repository edited in Studio.

- The learner's personal access token comes from the Keychain (`dbt_token`, entered in a native dialog).
- The host (the account's Access URL, e.g. https://ab123.us1.dbt.com) is saved as a fact; it isn't secret.
- The Snowflake private key (PKCS#8 .p8) is read from ~/.f1-tutorial and sent straight to dbt's API.
- We create: a project, a Snowflake connection, a managed repository, a development and a production environment
  (with key-pair credentials as the service user) and one job. The project's two files (`dbt_project.yml` and
  `packages.yml`) are typed in Studio; `packages.yml` pulls the tutorial's dbt models from the public repo.
- Removal deletes only the project and connection the tutorial recorded.
"""
from __future__ import annotations

import re
import time

import requests

from . import secrets
from . import snowflake as sf
from .config import Config
from .errors import F1Error
from .state import State

PACKAGE_REPO = "https://github.com/alc168/f1-demo.git"
PACKAGE_REVISION = "main"
DBT_VERSION = "latest"           # dbt Core "Latest" release track; tested with dbt-core 1.12
HOST_RE = re.compile(r"^https://[a-z0-9][a-z0-9.-]*\.dbt\.com$")
PROD_SCHEMA, DEV_SCHEMA = "F1", "F1_DEV"
BRANCH = "f1-tutorial"           # the branch a reused project's tutorial environment reads
UNUSED_DIR = "f1_tutorial_unused"  # dbt_project.yml points its own paths here, so only the package is built


def project_name(cfg: Config) -> str:
    return f"{cfg.names.prefix} F1 analyst"


def connection_name(cfg: Config) -> str:
    return f"{cfg.names.prefix} Snowflake"


def job_name(cfg: Config) -> str:
    return f"{cfg.names.prefix} build"


def normalise_host(text: str) -> str:
    """Accept the Access URL or any page URL from the dbt website and keep only https://<host>."""
    m = re.match(r"^\s*(?:https?://)?([A-Za-z0-9.-]+)", text or "")
    host = f"https://{m.group(1).lower()}" if m else ""
    if not HOST_RE.match(host) or host in ("https://www.getdbt.com", "https://docs.getdbt.com"):
        raise F1Error("that doesn't look like a dbt account address; it looks like https://ab123.us1.dbt.com "
                      "(dbt > Account settings > Access URL)")
    return host


class Api:
    def __init__(self, cfg: Config, st: State):
        token = secrets.read(cfg.names, "dbt_token")
        if not token:
            raise F1Error("the dbt token isn't saved yet; ask your AI tutor to run: bin/f1 secret dbt_token")
        host = st.fact("dbt_host")
        if not host:
            raise F1Error("the dbt address isn't saved yet; ask your AI tutor to run: bin/f1 dbt host <Access URL>")
        self.host = host
        self._headers = {"Authorization": f"Token {token}", "Accept": "application/json",
                         "Content-Type": "application/json", "User-Agent": "f1-tutorial"}

    def call(self, method: str, path: str, ok404: bool = False, **kw):
        try:
            r = requests.request(method, self.host + path, headers=self._headers, timeout=90, **kw)
        except requests.RequestException as e:
            raise F1Error(f"couldn't reach dbt: {type(e).__name__}") from None
        if r.status_code == 404 and ok404:
            return None
        if r.status_code in (401, 403):
            raise F1Error("dbt didn't accept the token; make a new personal access token and save it again with "
                          "bin/f1 secret dbt_token")
        if r.status_code >= 400:
            try:
                body = r.json()
                data = body.get("data") if isinstance(body.get("data"), dict) else {}
                st = body.get("status", {})
                msg = data.get("reason") or st.get("developer_message") or st.get("user_message") or ""
            except ValueError:
                msg = r.text[:200]
            raise F1Error(f"dbt said {r.status_code}: {str(msg)[:300]}")
        return r.json().get("data") if r.content else None

    def account_id(self, st: State) -> int:
        acct = st.fact("dbt_account_id")
        if not acct:
            data = self.call("GET", "/api/v3/accounts/") or []
            if not data:
                raise F1Error("dbt returned no account for this token")
            acct = data[0]["id"]
            st.set_fact("dbt_account_id", acct)
            st.save()
        return int(acct)


# helpers ---------------------------------------------------------------------------------------------------------

def recorded(st: State, kind: str) -> dict | None:
    return next((i for i in st.installed if i["kind"] == "dbt" and i.get("type") == kind), None)


def rec_id(st: State, kind: str) -> int | None:
    i = recorded(st, kind)
    return int(i["id"].split(":", 1)[1]) if i else None


def files(cfg: Config) -> dict[str, str]:
    """The two files the learner's managed repository needs, typed in Studio."""
    p = cfg.names.prefix
    return {
        "dbt_project.yml": (
            "name: f1_tutorial\n"
            "version: \"1.0.0\"\n"
            "profile: default\n"
            "\n"
            "# All the F1 models come from the package in packages.yml. These paths point at a folder\n"
            "# that doesn't exist, so any models or macros already in this project are left out.\n"
            + "".join(f"{k}: [\"{UNUSED_DIR}\"]\n" for k in
                      ("model-paths", "macro-paths", "seed-paths", "snapshot-paths", "test-paths",
                       "analysis-paths")) +
            "\n"
            f"# This prefix tells the models which Snowflake objects to read and grant to ({p}_DEMO, {p}_ANALYST).\n"
            "vars:\n"
            f"  f1_prefix: {p}\n"
            "\n# Override the package's default grant for this installation.\n"
            "models:\n"
            "  f1_analyst:\n"
            "    +grants:\n"
            f"      select: [\"{p}_ANALYST\"]\n"),
        "packages.yml": (
            "packages:\n"
            f"  - git: \"{PACKAGE_REPO}\"\n"
            "    subdirectory: dbt\n"
            f"    revision: {PACKAGE_REVISION}\n"),
    }


def _credentials(cfg: Config, st: State, acct: int, project: int, schema: str) -> dict:
    key = sf.key_paths(cfg)["svc"]
    if not key.exists():
        raise F1Error("the service user's key is missing; ask your AI tutor to run: bin/f1 keys")
    return {"account_id": acct, "project_id": project, "type": "snowflake", "state": 1, "threads": 4,
            "auth_type": "keypair", "schema": schema, "user": cfg.names.user_service,
            "role": cfg.names.role_transformer, "database": cfg.names.database,
            "warehouse": cfg.names.warehouse, "target_name": "prod" if schema == PROD_SCHEMA else "dev",
            "private_key": key.read_text()}


def env_name(cfg: Config) -> str:
    return f"{cfg.names.prefix} production"


def _env(acct: int, project: int, name: str, kind: str, conn: int, creds: int | None,
         branch: str | None = None, production: bool = True) -> dict:
    body = {"account_id": acct, "project_id": project, "name": name, "type": kind, "dbt_version": DBT_VERSION,
            "connection_id": conn, "credentials_id": creds, "use_custom_branch": bool(branch),
            "custom_branch": branch, "supports_docs": False, "enable_dbt_state_model_lock": False, "state": 1}
    if kind == "deployment" and production:
        body["deployment_type"] = "production"
    return body


def _create_managed_repo(api: Api, base: str, project: int, base_name: str) -> int:
    """Create a dbt-managed repo, adding a numeric suffix if an old deleted project kept the name."""
    for suffix in ("", "-2", "-3", "-4", "-5"):
        try:
            return api.call("POST", f"{base}/projects/{project}/managed-repositories/",
                            json={"name": f"{base_name}{suffix}"})["id"]
        except F1Error as e:
            if "dbt said 400:" not in str(e) or suffix == "-5":
                raise
    raise AssertionError("unreachable")


def _job(cfg: Config, acct: int, project: int, env: int) -> dict:
    return {"account_id": acct, "project_id": project, "environment_id": env, "name": job_name(cfg),
            "execute_steps": [f"dbt build --vars '{{\"f1_prefix\": \"{cfg.prefix}\"}}'"],
            "generate_docs": False, "state": 1,
            "execution": {"timeout_seconds": 0},
            "settings": {"threads": 4, "target_name": "prod"},
            "triggers": {"github_webhook": False, "schedule": False, "git_provider_webhook": False,
                         "on_merge": False},
            "lifecycle_webhooks": False, "run_compare_changes": False, "run_generate_sources": False,
            "run_lint": False, "errors_on_lint_failure": False, "job_type": "other"}


def _single_user(api: Api, acct: int) -> int | None:
    users = api.call("GET", f"/api/v3/accounts/{acct}/users/", params={"limit": 10}) or []
    return users[0]["id"] if len(users) == 1 else None


def options_text(name: str) -> str:
    return (f"this dbt account already has a project ({name}), and a trial allows only one. Three ways on:\n"
            f"  1. reuse it: bin/f1 dbt setup --reuse-project. The tutorial adds its own environment and job, "
            f"reading a branch called {BRANCH} that holds only the tutorial's two files; your main branch, "
            "environments and jobs don't change\n"
            "  2. delete it in dbt (Account settings > Projects), if you don't need it; then bin/f1 dbt setup\n"
            "  3. start a new dbt trial with another email; then save its address and token again")


# setup -----------------------------------------------------------------------------------------------------------

def setup(cfg: Config, st: State, reuse: bool = False, progress=print) -> list[str]:
    """Create everything dbt needs, re-runnably. Returns one line per object.

    reuse=False: a new project of our own (managed repo, Development and Production environments, job).
    reuse=True:  the account's existing project, left as it is. We only add a connection, one deployment
                 environment that reads the branch `f1-tutorial`, and a job. That branch holds only the tutorial's
                 own dbt_project.yml, which skips the project's own models and macros, so nothing can collide.
    """
    api = Api(cfg, st)
    acct = api.account_id(st)
    base = f"/api/v3/accounts/{acct}"
    lines = []

    # project (a trial allows only one per account)
    item = recorded(st, "dbt_project")
    project = rec_id(st, "dbt_project")
    if project and not api.call("GET", f"{base}/projects/{project}/", ok404=True):
        st.forget("dbt", f"project:{project}")
        project, item = None, None
    reuse = reuse or bool(item and item.get("reused"))
    if not project:
        found = api.call("GET", f"{base}/projects/", params={"limit": 100}) or []
        mine = [p for p in found if p.get("name") == project_name(cfg)]
        others = [p for p in found if p.get("name") != project_name(cfg)]
        if mine:
            if not reuse:
                raise F1Error(f"project {project_name(cfg)} already exists but isn't recorded by this tutorial; "
                              "choose a new prefix or explicitly choose --reuse-project")
            project = mine[0]["id"]
            st.record("dbt", f"project:{project}", existed=True, type="dbt_project", name=project_name(cfg),
                      reused=True)
        elif reuse:
            if len(others) != 1:
                raise F1Error("there is no single project to reuse here; run bin/f1 dbt setup without "
                              "--reuse-project")
            project = others[0]["id"]
            st.record("dbt", f"project:{project}", existed=True, type="dbt_project", name=others[0].get("name"),
                      reused=True)
        else:
            try:
                project = api.call("POST", f"{base}/projects/", json={
                    "name": project_name(cfg), "account_id": acct, "state": 1, "type": 0,
                    "description": "F1 tutorial: turns raw F1 data into trusted tables and the AI context layer"})["id"]
            except F1Error as e:
                if not others:
                    raise
                raise F1Error(f"{options_text(others[0].get('name'))}\n(dbt said: {e})") from None
            st.record("dbt", f"project:{project}", existed=False, type="dbt_project", name=project_name(cfg))
        st.save()
    proj = api.call("GET", f"{base}/projects/{project}/")
    lines.append(f"project: {proj.get('name')}" + (" (yours, reused; left as it is)" if reuse else ""))

    # Snowflake connection (account-wide; the environments point at it)
    conn = rec_id(st, "dbt_connection")
    if not conn:
        account = sf.account(cfg, st)
        if not account:
            raise F1Error("the Snowflake account isn't saved yet (Lesson 1)")
        existing = [c for c in api.call("GET", f"{base}/connections/", params={"limit": 100}) or []
                    if c.get("name") == connection_name(cfg)]
        if existing:
            conn = existing[0]["id"]
            st.record("dbt", f"connection:{conn}", existed=True, type="dbt_connection", name=connection_name(cfg))
        else:
            conn = api.call("POST", f"{base}/connections/", json={
                "account_id": acct, "name": connection_name(cfg), "adapter_version": "snowflake_v0",
                "config": {"account": account, "database": cfg.names.database,
                           "warehouse": cfg.names.warehouse, "role": cfg.names.role_transformer,
                           "client_session_keep_alive": False, "allow_sso": False}})["id"]
            st.record("dbt", f"connection:{conn}", existed=False, type="dbt_connection", name=connection_name(cfg))
        st.save()
    lines.append(f"connection: {connection_name(cfg)} (Snowflake {cfg.names.database}, role "
                 f"{cfg.names.role_transformer})")

    # repository: a managed one for our own project; a reused project keeps its own
    if reuse:
        if not proj.get("repository_id"):
            raise F1Error(f"the project {proj.get('name')} has no repository yet; set one up in dbt first, or use "
                          "option 2 or 3 (bin/f1 dbt setup explains them)")
        lines.append(f"repository: yours; the tutorial reads only the branch {BRANCH}")
    else:
        if not proj.get("repository_id"):
            repo = _create_managed_repo(api, base, project, f"{cfg.names.prefix.lower()}-f1-analyst")
            api.call("POST", f"{base}/projects/{project}/", json={
                "name": proj["name"], "account_id": acct, "state": 1, "type": proj.get("type", 0),
                "description": proj.get("description"), "repository_id": repo})
        lines.append("repository: managed by dbt (you edit it in Studio)")

    # environments
    envs = {e["name"]: e for e in api.call("GET", f"{base}/projects/{project}/environments/",
                                           params={"limit": 100}) or []}
    if reuse:
        name = env_name(cfg)
        if name in envs:
            env = envs[name]["id"]
        else:
            creds = api.call("POST", f"{base}/projects/{project}/credentials/",
                             json=_credentials(cfg, st, acct, project, PROD_SCHEMA))["id"]
            env = api.call("POST", f"{base}/projects/{project}/environments/",
                           json=_env(acct, project, name, "deployment", conn, creds, BRANCH, production=False))["id"]
            st.record("dbt", f"environment:{env}", existed=False, type="dbt_environment", name=name,
                      project=project, credentials=creds)
            st.save()
        lines.append(f"environment: {name} (branch {BRANCH}; key pair as {cfg.names.user_service}, schema "
                     f"{PROD_SCHEMA})")
    else:
        if "Development" not in envs:
            api.call("POST", f"{base}/projects/{project}/environments/",
                     json=_env(acct, project, "Development", "development", conn, None))
        if "Production" not in envs:
            creds = api.call("POST", f"{base}/projects/{project}/credentials/",
                             json=_credentials(cfg, st, acct, project, PROD_SCHEMA))["id"]
            env = api.call("POST", f"{base}/projects/{project}/environments/",
                           json=_env(acct, project, "Production", "deployment", conn, creds))["id"]
        else:
            env = envs["Production"]["id"]
        lines.append(f"environments: Development, Production (key pair as {cfg.names.user_service}, schema "
                     f"{PROD_SCHEMA})")

        # development credentials for the learner, so Studio can start (needs their own user id)
        if not st.fact("dbt_dev_credentials"):
            user = st.fact("dbt_user_id") or _single_user(api, acct)
            if user:
                creds = api.call("POST", f"{base}/projects/{project}/credentials/",
                                 json=_credentials(cfg, st, acct, project, DEV_SCHEMA))["id"]
                api.call("POST", f"/api/v3/users/{user}/credentials/", json={
                    "account_id": acct, "user_id": user, "project_id": project, "credentials_id": creds,
                    "state": 1})
                st.set_fact("dbt_dev_credentials", True)
                st.save()
                lines.append(f"Studio credentials: key pair as {cfg.names.user_service}, schema {DEV_SCHEMA}")
            else:
                lines.append("Studio credentials: not set (more than one user in this account); set them in Studio")

    # job
    job = rec_id(st, "dbt_job")
    if not job:
        jobs = [j for j in api.call("GET", f"/api/v2/accounts/{acct}/jobs/",
                                    params={"project_id": project, "limit": 100}) or []
                if j.get("name") == job_name(cfg)]
        job = jobs[0]["id"] if jobs else api.call("POST", f"/api/v2/accounts/{acct}/jobs/",
                                                  json=_job(cfg, acct, project, env))["id"]
        st.record("dbt", f"job:{job}", existed=bool(jobs), type="dbt_job", name=job_name(cfg), project=project)
        st.save()
    lines.append(f"job: {job_name(cfg)} (runs dbt build)")
    return lines


def update_service_key(cfg: Config, st: State) -> list[str]:
    """After the Snowflake keys were rotated: send the service user's current private key to every dbt credential
    of this project that signs in as that user (Production, and the learner's Studio credentials). Other
    credentials in a reused project are not touched."""
    api = Api(cfg, st)
    acct = api.account_id(st)
    project = rec_id(st, "dbt_project")
    if not project:
        return ["dbt: no project recorded by this tutorial, nothing to update"]
    base = f"/api/v3/accounts/{acct}/projects/{project}/credentials/"
    ours = [c for c in api.call("GET", base, params={"limit": 100}) or []
            if c.get("type") == "snowflake" and c.get("auth_type") == "keypair"
            and str(c.get("user", "")).upper() == cfg.names.user_service.upper()]
    for c in ours:
        body = _credentials(cfg, st, acct, project, c.get("schema") or PROD_SCHEMA)
        body["target_name"] = c.get("target_name") or body["target_name"]
        body["id"] = c["id"]        # dbt rejects an update whose body doesn't repeat the credential's id (400)
        api.call("POST", f"{base}{c['id']}/", json=body)
    return [f"dbt: {len(ours)} credential(s) of {cfg.names.user_service} now use the new service key"]


def set_branch(cfg: Config, st: State, branch: str) -> str:
    """Point the tutorial's own environment (reuse mode) at the branch Studio actually created."""
    branch = branch.strip()
    if not re.match(r"^[A-Za-z0-9._/-]{1,100}$", branch) or branch in ("main", "master"):
        raise F1Error("give the name of the tutorial's own branch (not main)")
    item = recorded(st, "dbt_environment")
    if not item:
        raise F1Error("only a reused project has a tutorial environment; run bin/f1 dbt setup --reuse-project")
    api = Api(cfg, st)
    acct, env_id, project = api.account_id(st), int(item["id"].split(":", 1)[1]), item["project"]
    path = f"/api/v3/accounts/{acct}/projects/{project}/environments/{env_id}/"
    env = api.call("GET", path)
    if env.get("name") != env_name(cfg):
        raise F1Error(f"environment {env_id} is now called {env.get('name')}; not changing it")
    body = _env(acct, project, env["name"], env["type"], env.get("connection_id"), env.get("credentials_id"),
                branch, production=False)
    body["deployment_type"] = env.get("deployment_type")
    api.call("POST", path, json=body)          # a full replace: every field is sent again
    st.set_fact("dbt_branch", branch)
    st.save()
    return f"{env_name(cfg)} now reads the branch {branch}"


# status ----------------------------------------------------------------------------------------------------------

def urls(cfg: Config, st: State) -> dict[str, str]:
    host, acct = st.fact("dbt_host"), st.fact("dbt_account_id")
    project, job = rec_id(st, "dbt_project"), rec_id(st, "dbt_job")
    out = {}
    if host and acct and project:
        out["studio"] = f"{host}/develop/{acct}/projects/{project}"
    if host and acct and job:
        out["job"] = f"{host}/deploy/{acct}/projects/{project}/jobs/{job}"
    return out


def last_run(cfg: Config, st: State) -> dict | None:
    api = Api(cfg, st)
    acct, job = api.account_id(st), rec_id(st, "dbt_job")
    if not job:
        raise F1Error("the dbt job isn't set up yet; ask your AI tutor to run: bin/f1 dbt setup")
    runs = api.call("GET", f"/api/v2/accounts/{acct}/runs/",
                    params={"job_definition_id": job, "order_by": "-id", "limit": 1}) or []
    return runs[0] if runs else None


def trigger(cfg: Config, st: State) -> str:
    """Start the job. Re-runnable: if a run is already queued or running, that one is used."""
    current = last_run(cfg, st)
    if current and not current.get("is_complete"):
        return f"the dbt job is already running ({current.get('status_humanized')})"
    api = Api(cfg, st)
    acct, job = api.account_id(st), rec_id(st, "dbt_job")
    run = api.call("POST", f"/api/v2/accounts/{acct}/jobs/{job}/run/", json={"cause": "F1 tutorial"})
    return f"started the dbt job (run {run.get('id')})"


def empty_run_reason(cfg: Config, st: State, run_id: int | None) -> str | None:
    """Return a clear message if a 'successful' dbt run actually built 0 models (unmerged Studio branch)."""
    if not run_id:
        return None
    try:
        api = Api(cfg, st)
        acct = api.account_id(st)
        detail = api.call("GET", f"/api/v2/accounts/{acct}/runs/{run_id}/",
                          params={"include_related": '["run_steps"]'}) or {}
    except F1Error:
        return None
    logs = "\n".join((s.get("logs") or "") for s in detail.get("run_steps") or [])
    if "No packages were found in packages.yml" in logs or "Nothing to do." in logs:
        return ("dbt ran 0 models (packages.yml wasn't on the branch the job reads). "
                "In Studio, commit on branch f1 and click Merge this branch to main, then run again.")
    return None


def wait(cfg: Config, st: State, minutes: float = 15, progress=print) -> dict | None:
    """Wait for the latest run of the job to finish (the learner starts it)."""
    end, last = time.time() + minutes * 60, None
    while time.time() < end:
        run = last_run(cfg, st)
        if run and run.get("is_complete"):
            return run
        status = run.get("status_humanized") if run else "not started"
        if status != last:
            progress(f"dbt job: {status}")
            last = status
        time.sleep(10)
    return last_run(cfg, st)


# removal ---------------------------------------------------------------------------------------------------------

def delete(cfg: Config, st: State, item: dict) -> None:
    """Delete one recorded dbt object. Only names the tutorial made, and never one that already existed."""
    kind, ident = item.get("type"), int(item["id"].split(":", 1)[1])
    expected = {"dbt_project": project_name(cfg), "dbt_connection": connection_name(cfg),
                "dbt_job": job_name(cfg), "dbt_environment": env_name(cfg)}.get(kind)
    if not expected or item.get("name") != expected or not expected.startswith(cfg.names.prefix):
        raise F1Error(f"refusing to delete dbt {kind} {item.get('name')}: not a tutorial name")
    api = Api(cfg, st)
    acct = api.account_id(st)
    project = item.get("project")
    path = {"dbt_project": f"/api/v3/accounts/{acct}/projects/{ident}/",
            "dbt_connection": f"/api/v3/accounts/{acct}/connections/{ident}/",
            "dbt_job": f"/api/v2/accounts/{acct}/jobs/{ident}/",
            "dbt_environment": f"/api/v3/accounts/{acct}/projects/{project}/environments/{ident}/"}[kind]
    current = api.call("GET", path, ok404=True)
    if current is None or (isinstance(current, dict) and current.get("state") == 2):
        return                                           # already gone (with its project, or deleted by hand)
    if current.get("name") != expected:
        raise F1Error(f"dbt {kind} {ident} is now called {current.get('name')}; not deleting it")
    api.call("DELETE", path, ok404=True)
    if kind == "dbt_environment" and item.get("credentials"):
        api.call("DELETE", f"/api/v3/accounts/{acct}/projects/{project}/credentials/{item['credentials']}/",
                 ok404=True)
