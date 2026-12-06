"""`f1 <command>`. The AI tutor runs these; the learner never has to. Every command is safe to re-run."""
from __future__ import annotations

import argparse
import json
import os
import sys

from . import config, doctor, openf1, remove, secrets, ui
from .errors import F1Error
from .state import State, now


def lesson_files(cfg: config.Config) -> list[str]:
    return sorted(p.stem for p in (cfg.kit_dir / "lessons").glob("[0-9][0-9]-*.md"))


def cmd_status(cfg, st, a) -> int:
    from . import progress
    done = [n for n in progress.TITLES if st.is_done(n)]
    nxt = progress.next_lesson(st)
    if not done and not st.data.get("mode"):
        print("NEW TUTORIAL RUN: Before Lesson 0, explain the aim: build an F1 data pipeline in trial "
              "Snowflake, Fivetran and dbt accounts, then test whether data descriptions and joins help an "
              "AI analyst answer reliably. Offer Fast (learn while I build) or Step by step (build together); "
              "wait for the learner's choice. An 'introduced' flag alone does not prove this chat showed "
              "the overview. Record the choice with bin/f1 mode, then start Lesson 0.")
    print(progress.build_summary(st))
    print(f"Learning: {len(done)} of {len(progress.TITLES)} lesson checks passed · "
          f"mode {st.data.get('mode') or 'not chosen'} · "
          f"track {st.data['track'] or 'not chosen'} · "
          f"prefix {cfg.prefix}")
    for n, title in progress.TITLES.items():
        (ui.ok if n in done else ui.info)(f"Lesson {n}: {title}")
    if nxt is None:
        print("All lesson checks have passed at least once." +
              (" Run status without --quick to inspect current readiness." if a.quick else
               " Current data and search readiness are shown below."))
    elif any(st.is_done(n) for n in range(nxt + 1, len(progress.TITLES))):
        print(f"Learning is flexible: Lesson {nxt} is unfinished, while later build checks have passed. "
              "Explore the context layer now, or resume the remaining lessons when you want.")
    else:
        print(f"Next learning step: Lesson {nxt}, {progress.TITLES[nxt]} "
              f"(lessons/{lesson_file(cfg, nxt)}.md)")
    if st.is_done(max(progress.TITLES)):
        print("The lessons are finished" + ("" if nxt is None else f" (Lesson {nxt}'s check has not passed yet: say so)") +
              ". Follow lessons/finish.md: what was learned, the hypothesis and conclusion, what to explore next, and "
              "the choice to stop, continue later, or delete the tutorial and its files.")
    if done and not a.quick:
        for line in progress.running(cfg, st):
            ui.info(f"Still running: {line}")
    from . import snowflake as sf
    lost = sf.keys_lost(cfg, st)
    if lost:
        ui.bad("key files made earlier are missing from " + str(lost[0].parent) + ": " +
               ", ".join(p.name for p in lost),
               "bin/f1 snowflake rotate-keys (bin/f1 keys alone would break the Snowflake logins)")
    if st.fact("fivetran_openf1_size") == "sample" and not st.fact("fivetran_widened_at"):
        ui.info("Race data: only the SAMPLE is set up (four 2025 races, from the saved copy). When OpenF1 is open "
                "(no live F1 session), offer the learner the rest of the season: bin/f1 fivetran widen")
    if not a.quick:
        for line in progress.readiness(cfg, st):
            ui.info(line)
    return 0


def lesson_file(cfg, n: int) -> str:
    return next((f for f in lesson_files(cfg) if f.startswith(f"{n:02d}")), f"{n:02d}")


def cmd_introduced(cfg, st, a) -> int:
    st.set_fact("introduced", True)
    st.save()
    print("Overview recorded. Offer Fast or Step by step and wait for the learner's choice before setting mode.")
    return 0


def cmd_restart(cfg, st, a) -> int:
    st.restart_learning()
    st.save()
    ui.ok("new tutorial run: lesson progress, answers and path choice cleared; installed files and account "
          "resources kept")
    print("Give the overview and offer Fast or Step by step before Lesson 0.")
    return 0


def cmd_map(cfg, st, a) -> int:
    from . import progress
    lesson = a.lesson if a.lesson is not None else progress.next_lesson(st)
    print(progress.map_text(lesson))
    return 0


def cmd_doctor(cfg, st, a) -> int:
    return 0 if doctor.show(doctor.doctor_checks(cfg)) else 1


def cmd_check(cfg, st, a) -> int:
    fn = doctor.CHECKS.get(a.lesson)
    if fn is None:
        raise F1Error(f"there is no check for lesson {a.lesson} yet")
    if doctor.show(fn(cfg, st)):
        from . import progress
        st.mark_done(a.lesson)
        st.save()
        if a.lesson == 5:
            progress.embedding_update(cfg, "verified", "Search coverage verified")
        print(f"Lesson {a.lesson} is complete. {progress.DONE.get(a.lesson, '')}".rstrip())
        return 0
    print(f"Lesson {a.lesson} is not complete yet.")
    return 1


def cmd_peek(cfg, st, a) -> int:
    print("Asking the OpenF1 API about the 2025 British Grand Prix (a few seconds)...")
    raw, s, source = openf1.peek()
    print("\nRaw race result, first row, exactly as the API sends it:")
    print("  " + json.dumps(next(r for r in raw["session_result"] if r["position"] == 1)))
    print(f"Raw weather reading (1 of {s['weather_readings']}):")
    print("  " + json.dumps(raw["weather"][0]))
    print(f"\nIn plain words ({source}): {s['winner_name']} ({s['team']}, car {s['winner_number']}) won the "
          f"{s['race']} at {s['circuit']} on {s['date']}. Air {s['air_c'][0]}-{s['air_c'][1]} °C, track "
          f"{s['track_c'][0]}-{s['track_c'][1]} °C; rain in {s['rain_readings']} of {s['weather_readings']} "
          f"weather readings.")
    st.set_fact("openf1_peek", {**s, "source": source})
    st.save()
    return 0


def cmd_mode(cfg, st, a) -> int:
    st.data["mode"] = a.mode
    st.save()
    ui.ok(f"mode: {a.mode}" + (" (learn while the tutor builds: lessons/autonomous.md)" if a.mode == "autonomous"
                               else " (step by step: lessons 0 to 6)"))
    return 0


def cmd_consent(cfg, st, a) -> int:
    if st.data.get("mode") != "autonomous":
        raise F1Error("the up-front agreement is only for autonomous mode; run bin/f1 mode autonomous first")
    st.set_fact("autonomous_consent", {"at": now(),
                                       "covers": "start the Fivetran syncs; commit in dbt Studio"})
    st.save()
    ui.ok("saved: the learner agreed that the tutor starts the Fivetran syncs and commits in dbt Studio")
    return 0


def cmd_preflight(cfg, st, a) -> int:
    from . import preflight
    checks = {"fivetran": preflight.fivetran_account, "dbt": preflight.dbt_account,
              "openf1": preflight.openf1_status}
    if a.service == "all":
        for name, check in checks.items():
            print(f"{name.upper()}:")
            try:
                lines = check(cfg, st)
            except F1Error as e:
                lines = [f"Unavailable: {e}"]
            for line in lines:
                print(f"  {line}")
        return 0
    if a.service == "chat":
        lines = preflight.chat_folder(cfg, st, a.dir or os.getcwd())
    else:
        lines = checks[a.service](cfg, st)
    for line in lines:
        print(line)
    return 0


def cmd_ft_start(cfg, st, a) -> int:
    from . import fivetran
    for line in fivetran.start(cfg, st):
        ui.ok(line)
    return 0


def cmd_track(cfg, st, a) -> int:
    st.data["track"] = a.track
    st.save()
    ui.ok(f"track: {a.track}")
    return 0


def cmd_answer(cfg, st, a) -> int:
    st.set_answer(a.lesson, a.key, a.text)
    st.save()
    ui.ok(f"saved answer {a.lesson}.{a.key}")
    return 0


def cmd_remove(cfg, st, a) -> int:
    scope = "all" if a.all else "cloud" if a.cloud else "local"
    return remove.run(cfg, st, scope, yes=a.yes, keep_cloud=a.keep_cloud, snowflake_done=a.snowflake_done)


def cmd_prefix(cfg, st, a) -> int:
    if a.name is None:
        print(f"Prefix: {cfg.prefix} (cloud names like {cfg.names.database} and {cfg.names.warehouse})")
        return 0
    if any(i["kind"] in ("snowflake", "fivetran", "dbt") for i in st.installed):
        raise F1Error(f"the tutorial has already created {cfg.prefix}_ objects; remove them first "
                      "(bin/f1 remove --cloud) before changing the prefix")
    prefix = config.set_prefix(cfg.kit_dir, a.name)
    if (cfg.kit_dir / ".mcp.json").exists():
        from . import mcp_setup
        mcp_setup.add_tutor(config.load(cfg.kit_dir))
    ui.ok(f"prefix set to {prefix}: everything this tutorial creates will be named {prefix}_..., "
          f"for example {prefix}_DEMO")
    return 0


# Lesson 1: Snowflake ----------------------------------------------------------------------------------------------

def cmd_keys(cfg, st, a) -> int:
    from . import snowflake as sf
    for line in sf.make_keys(cfg, st):
        ui.ok(line)
    st.save()
    print("The analyst private key stays on this Mac. The separate service private key is sent to Fivetran "
          "and dbt when you approve each connection; only public keys go into the setup SQL.")
    return 0


def cmd_sf_setup_sql(cfg, st, a) -> int:
    from . import snowflake as sf
    if not all(p.exists() for p in sf.key_paths(cfg).values()):
        for line in sf.make_keys(cfg, st):
            ui.ok(line)
    path = sf.write_setup(cfg, st)
    st.save()
    ui.ok(f"setup SQL written: {path} (public keys only)")
    if a.copy:
        sf.copy_to_clipboard(path)
        ui.ok("copied to the clipboard, ready to paste into a Snowsight worksheet")
    return 0


def cmd_sf_account(cfg, st, a) -> int:
    from . import snowflake as sf
    acct = sf.normalise_account(a.identifier)
    st.set_fact("snowflake_account", acct)
    st.save()
    ui.ok(f"Snowflake account saved: {acct}")
    return 0


def cmd_sf_try_write(cfg, st, a) -> int:
    from . import snowflake as sf
    n = cfg.names
    print(f"Signing in as {n.user_agent}, the AI agent's user (role {n.role_analyst})...")
    con = sf.connect(cfg, st, "agent")
    try:
        row = sf.query(con, "select current_user() as u, current_role() as r")[0]
        ui.ok(f"read:  select current_user(), current_role()  →  {row['U']}, {row['R']}  (allowed)")
        refused, msg = sf.try_write(con, cfg)
    finally:
        con.close()
    if refused:
        ui.ok(f"write: create table {n.database}.PUBLIC.{sf.TEST_TABLE}  →  refused by Snowflake:")
        ui.info(f'"{msg}"')
        return 0
    ui.bad(f"write: {msg}", "the agent must be read-only; run the setup SQL again")
    return 1


def cmd_sf_rotate_keys(cfg, st, a) -> int:
    from . import snowflake as sf
    lost = sf.keys_lost(cfg, st)
    if lost:
        print("These key files were made earlier and are gone: " + ", ".join(str(p) for p in lost))
    for line in sf.rotate_keys(cfg, st, replace=a.replace):
        ui.ok(line)
    st.save()
    cmd_sf_setup_sql(cfg, st, argparse.Namespace(copy=True))
    print("Next: the learner runs this setup SQL once more in Snowsight (Run All): it puts the new public keys on "
          f"{cfg.names.user_service} and {cfg.names.user_agent}, and the old keys stop working. Then, after the "
          "learner approves sending the service key to Fivetran (and to dbt, if Lesson 3 was done): "
          "bin/f1 snowflake push-keys --share-service-key")
    return 0


def cmd_sf_push_keys(cfg, st, a) -> int:
    from . import dbt_platform, fivetran
    from . import snowflake as sf
    if not a.share_service_key:
        raise F1Error("this sends the Snowflake service user's new private key to Fivetran (and dbt). After the "
                      "learner approves, rerun with --share-service-key")
    for who in ("svc", "agent"):
        sf.connect(cfg, st, who).close()     # proof that the new setup SQL ran, before anything is sent anywhere
    ui.ok(f"{cfg.names.user_service} and {cfg.names.user_agent} sign in with the new keys")
    if fivetran.recorded(st, "destination"):
        for line in fivetran.update_destination_key(cfg, st):
            ui.ok(line) if not line.startswith("  ") else ui.info(line.strip())
    else:
        ui.info("Fivetran: no destination recorded yet, nothing to update")
    if dbt_platform.recorded(st, "dbt_project"):
        for line in dbt_platform.update_service_key(cfg, st):
            ui.ok(line)
    else:
        ui.info("dbt: no project recorded yet, nothing to update")
    return 0


# Lesson 2: Fivetran ----------------------------------------------------------------------------------------------

def cmd_ft_setup(cfg, st, a) -> int:
    from . import fivetran
    if not a.share_service_key:
        raise F1Error("Fivetran needs the Snowflake service user's private key to sign in. After the learner "
                      "approves sending it to Fivetran, rerun with --share-service-key")
    for line in fivetran.setup(cfg, st, reuse_existing=a.reuse_existing):
        print(line)
    return 0


def cmd_ft_deploy(cfg, st, a) -> int:
    from . import fivetran
    if a.full and a.sample:
        raise F1Error("choose one: --full (whole season, needs OpenF1 open) or --sample (four races from the saved "
                      "copy, works while OpenF1 is locked)")
    size = "full" if a.full else "sample" if a.sample else "small"
    if size != "sample":
        fivetran.require_openf1_open(size)      # before we say we're uploading: a locked OpenF1 is a choice
    print(f"Uploading the two connectors ({size} configuration); this takes a minute or two...")
    for line in fivetran.deploy(cfg, st, size, preflight=False):
        ui.ok(line)
    if size == "sample":
        print("The race data will load from the saved copy of four 2025 races that ships with the tutorial; rows are "
              "marked *_saved_copy in the sync_status table. When OpenF1 is open again, run: bin/f1 fivetran widen "
              "to load the rest of the season.")
    return cmd_ft_status(cfg, st, a)


def cmd_ft_widen(cfg, st, a) -> int:
    from . import fivetran
    fivetran.require_openf1_open("full")
    print("Switching both connectors to the whole 2025 season (the next syncs take longer)...")
    for line in fivetran.deploy(cfg, st, "full", preflight=False):
        ui.ok(line)
    st.set_fact("fivetran_widened_at", now())
    st.save()
    print("Data already loaded stays; the next sync adds the rest. Syncs run every 6 hours, or start one now in "
          "Fivetran with Sync Now.")
    return 0


def cmd_ft_status(cfg, st, a) -> int:
    from . import fivetran
    statuses = fivetran.status(cfg, st)
    for name, c in statuses:
        line = f"{name}: {fivetran.describe_status(c)}"
        (ui.ok if c.get("succeeded_at") else ui.info)(line)
        if c:
            ui.info(f"  {fivetran.connection_url(c)}")
    if any((c.get("status") or {}).get("sync_state") == "syncing" for _, c in statuses):
        print("For row counts and the current stage, open a connection's status link and select Active sync. "
              "The CLI status shows completion, not per-table extraction progress.")
    return 0


def cmd_ft_raw_winner(cfg, st, a) -> int:
    from . import fivetran
    row = fivetran.raw_winner(cfg, st, a.country)
    if not row:
        ui.bad(f"no 2025 {a.country} race result in Snowflake yet", "wait for the first sync to finish")
        return 1
    print(f"Raw row in Snowflake ({cfg.names.database}.{fivetran.schema_name(cfg, 'openf1').upper()}):")
    ui.info(", ".join(f"{k.lower()}={v}" for k, v in row.items()))
    print(f"So the winner of the {row['MEETING_NAME']} was... car {row['DRIVER_NUMBER']}. Still a number, not a name.")
    return 0


# Lesson 3: dbt platform -------------------------------------------------------------------------------------------

def cmd_dbt_host(cfg, st, a) -> int:
    from . import dbt_platform
    host = dbt_platform.normalise_host(a.url)
    st.set_fact("dbt_host", host)
    st.data["facts"].pop("dbt_account_id", None)
    st.save()
    ui.ok(f"dbt address saved: {host}")
    if a.user:
        st.set_fact("dbt_user_id", int(a.user))
        st.save()
    return 0


def cmd_dbt_setup(cfg, st, a) -> int:
    from . import dbt_platform
    if not a.share_service_key:
        raise F1Error("dbt needs the Snowflake service user's private key to sign in. After the learner approves "
                      "sending it to dbt, rerun with --share-service-key")
    for line in dbt_platform.setup(cfg, st, reuse=a.reuse_project):
        ui.ok(line)
    for name, url in dbt_platform.urls(cfg, st).items():
        ui.info(f"{name}: {url}")
    return 0


def cmd_dbt_branch(cfg, st, a) -> int:
    from . import dbt_platform
    ui.ok(dbt_platform.set_branch(cfg, st, a.name))
    return 0


def cmd_dbt_files(cfg, st, a) -> int:
    from . import dbt_platform, snowflake as sf
    files = dbt_platform.files(cfg)
    if a.copy:
        sf.copy_to_clipboard(files[a.copy])
        ui.ok(f"{a.copy} copied to the clipboard")
        return 0
    for name, text in files.items():
        print(f"--- {name} ---\n{text}")
    return 0


def cmd_dbt_run(cfg, st, a) -> int:
    from . import dbt_platform
    ui.ok(dbt_platform.trigger(cfg, st))
    for name, url in dbt_platform.urls(cfg, st).items():
        if name == "job":
            ui.info(f"watch it here: {url}")
    if a.wait:
        return cmd_dbt_status(cfg, st, a)
    return 0


def cmd_dbt_status(cfg, st, a) -> int:
    from . import dbt_platform
    run = dbt_platform.wait(cfg, st, a.wait) if a.wait else dbt_platform.last_run(cfg, st)
    if not run:
        ui.bad("the dbt job hasn't run yet", "click Run now on the job page")
        return 1
    line = f"dbt job: {run.get('status_humanized')} ({run.get('duration_humanized', '')})"
    if run.get("is_success"):
        empty = dbt_platform.empty_run_reason(cfg, st, run.get("id"))
        if empty:
            ui.bad(line, empty)
            return 1
        ui.ok(line)
        return 0
    if run.get("is_complete"):
        ui.bad(line, (run.get("status_message") or "open the run in dbt to see which step failed")[:300])
        return 1
    ui.info(line)
    return 0


def cmd_dbt_context(cfg, st, a) -> int:
    from . import context
    counts = context.context_counts(cfg, st)
    print(f"The context layer dbt wrote to {cfg.names.database}.AGENTS (read as the agent):")
    for t in context.AGENT_TABLES:
        ui.info(f"{t:12} {counts.get(t, 0):>4} rows")
    sample = context.context_sample(cfg, st, a.join)
    j = sample["join"]
    if j:
        print(f"\nOne join, {j['JOIN_NAME']}: {j['FROM_TABLE']} → {j['TO_TABLE']} ({j['JOIN_TYPE']})")
        ui.info(f"ON {j['SQL_EXPRESSION']}")
        ui.info(j["DESCRIPTION"])
    first = next((l for l in sample["root"].splitlines() if l.strip() and not l.startswith("#")), "")
    if first:
        print(f"\nROOT starts: {first[:300]}")
    return 0


def cmd_dbt_winner(cfg, st, a) -> int:
    from . import context
    row = context.named_winner(cfg, st, a.race)
    if not row:
        ui.bad(f"no 2025 {a.race} race result in the F1 tables yet", "run the dbt job first")
        return 1
    ui.ok(f"{row['MEETING_NAME']} 2025 winner: {row['FULL_NAME']} (car {row['DRIVER_NUMBER']}, "
          f"driver_id {row['DRIVER_ID']})")
    return 0


# Lesson 4: the agent ---------------------------------------------------------------------------------------------

def cmd_mcp_add(cfg, st, a) -> int:
    from . import mcp_setup
    if a.client in ("claude", "analysts"):
        for line in mcp_setup.add_claude(cfg, st):
            ui.ok(line)
        print(f"A chat opened in the tutorial folder ({cfg.kit_dir}) already has the tools. If this chat was opened "
              "elsewhere (for example in the folder above it), it does not: check with the analyst's get_identity, "
              "and if it is missing, open the tutorial folder as a project in a new chat and say Start the F1 "
              "tutorial. For the experiment, open a new Claude Code session or Antigravity workspace in the "
              "analyst-no-context folder; for Lesson 6, the analyst folder is a second agent.")
    else:
        ui.ok(mcp_setup.add_codex(cfg, st))
        print("Restart Codex (or open a new Codex session) to pick up the tools.")
    return 0


def cmd_experiment(cfg, st, a) -> int:
    from . import mcp_setup
    if a.start:
        ident = mcp_setup.experiment_start(cfg)
        print(f"Comparison started: {ident}. Ask the same question in both modes, then stop the comparison.")
        return 0
    ident = mcp_setup.experiment_stop(cfg) if a.stop else a.id
    if not ident:
        marker = cfg.kit_dir / "logs" / "experiment-active.json"
        if marker.exists():
            ident = json.loads(marker.read_text())["id"]
    sessions = mcp_setup.tool_calls(cfg, a.hours, experiment_id=ident)
    if not sessions:
        ui.info("no analyst tool calls recorded yet; ask a question in the analyst folders first")
        return 1
    print(f"Comparison {ident}: calls grouped by context mode" if ident else
          "Recent server processes (not necessarily one per chat or one question):")
    for s in sessions:
        c = s["calls"]
        mode = "WITH context   " if s["context"] else "WITHOUT context"
        failed, unknown = s["failed"], s["unclassified"]
        ui.info(f"{mode}  run_sql {c.get('run_sql', 0):>3} (failed {failed.get('run_sql', 0)}, "
                f"outcome unknown {unknown.get('run_sql', 0)})   get_context {c.get('get_context', 0)}   "
                f"search_documents {c.get('search_documents', 0)}")
    print("Tool-call counts are not total Snowflake queries or cost: context retrieval also runs queries. "
          "Verify the same question and data were used; unrelated calls during the window are included.")
    return 0


def cmd_ask_sql(cfg, st, a) -> int:
    """Run one read-only query as the agent user (the same tool the agent uses)."""
    from . import analyst, snowflake as sf
    con = sf.connect(cfg, st, "agent")
    try:
        print(analyst.run_sql(con, a.sql))
    finally:
        con.close()
    return 0


# Lesson 5: embeddings ---------------------------------------------------------------------------------------------

def cmd_ollama(cfg, st, a) -> int:
    from . import ollama
    if a.action in ("install", "all"):
        ui.ok(f"Ollama app: {ollama.install(st)}")
    if a.action in ("start", "all"):
        ui.ok(ollama.start(cfg, st))
    if a.action in ("pull", "all"):
        ui.ok(ollama.pull(st))
    if a.action == "stop":
        ollama.stop(cfg)
        ui.ok("stopped the Ollama server the tutorial started (if any)")
    st.save()
    return 0


def cmd_embed(cfg, st, a) -> int:
    from . import embed, ollama, snowflake as sf
    from . import progress
    progress.embedding_update(cfg, "running", "Preparing document search")
    try:
        if not ollama.running():
            ui.ok(ollama.start(cfg, st))
        con = sf.connect(cfg, st, "svc")
        try:
            def show_progress(message):
                progress.embedding_update(cfg, "running", message)
                ui.info(message)
                sys.stdout.flush()
            n = embed.run(con, cfg.names.database, cfg.names.role_analyst, a.limit, progress=show_progress)
            counts = embed.counts(con, cfg.names.database)
        finally:
            con.close()
    except BaseException:
        progress.embedding_update(cfg, "interrupted", "Document search update stopped before completion")
        raise
    progress.embedding_update(cfg, "finished", "Update finished; run check 5 to verify coverage")
    ui.ok(f"embedded {n} passages this time; the table now holds " +
          ", ".join(f"{k} {v:,}" for k, v in sorted(counts.items())))
    return 0


def cmd_refresh(cfg, st, a) -> int:
    """Wait for raw loads, build the models, then refresh and verify document search."""
    from . import embed, progress, refresh
    refresh.build(cfg, st, a.wait_sync, a.wait_dbt, progress=ui.info)
    if not doctor.show(doctor.check_3(cfg, st)):
        raise F1Error("the dbt build finished, but its modeled tables or context checks failed")
    if st.find("ollama_model", embed.MODEL) or (cfg.kit_dir / "logs" / "embed-progress.json").exists():
        cmd_embed(cfg, st, argparse.Namespace(limit=None))
        if not doctor.show(doctor.check_5(cfg, st)):
            raise F1Error("document search needs attention after embedding; run bin/f1 check 5")
        progress.embedding_update(cfg, "verified", "Search coverage verified")
        ui.ok("raw data, dbt models, context and document search refreshed and verified")
    else:
        ui.ok("raw data, dbt models and context refreshed; document search still uses keywords")
    return 0


def cmd_search(cfg, st, a) -> int:
    from . import search, snowflake as sf
    con = sf.connect(cfg, st, "agent")
    try:
        rows = search.search(con, a.query, cfg.names.database, a.mode)
    finally:
        con.close()
    print(f"{a.mode} search: {a.query}")
    for n, r in enumerate(rows, 1):
        text = " ".join(str(r["text"]).split())[:160]
        ui.info(f"{n}. [{r['source']}] {r['title']}: {text}")
    return 0


# internal commands used by the shell scripts in bin/ --------------------------------------------------------------

def cmd_record_setup(cfg, st, a) -> int:
    kit = cfg.kit_dir.resolve()
    # The folder counts as ours only if the installer made it (marker present). In the builder's repo it never is.
    st.record("kit_dir", str(kit), existed=not (kit / remove.MARKER).exists())
    st.record("dir", str(kit / ".tools"), existed=a.tools_existed == "1", uv_version=a.uv_version)
    st.record("dir", str(kit / ".venv"), existed=a.venv_existed == "1")
    st.save()
    from . import mcp_setup
    mcp_setup.add_tutor(config.load(cfg.kit_dir))
    return 0


def cmd_secret_info(cfg, st, a) -> int:
    print(secrets.info_lines(cfg.names, a.name))
    return 0


def cmd_secret_check(cfg, st, a) -> int:
    """Read a value on standard input and say whether it can be this secret (bin/f1-secret runs this before it
    stores anything). The value is never printed."""
    value = sys.stdin.read().rstrip("\r\n")
    why = secrets.problem(a.name, value)
    if why:
        raise F1Error(f"nothing saved: {why}")
    return 0


def cmd_secret_saved(cfg, st, a) -> int:
    secrets.check_name(a.name)
    if a.name != "selftest":
        st.record("keychain", a.name, existed=False)
        st.save()
    ui.ok(f"saved {a.name} in the Keychain (value not shown)")
    return 0


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="f1", description="F1 tutorial helper. The AI tutor runs these commands.")
    sub = p.add_subparsers(dest="cmd", required=True)
    sp = sub.add_parser("status", help="where the learner is, and anything still running")
    sp.add_argument("--quick", action="store_true", help="don't ask Fivetran or dbt what is running")
    sp.set_defaults(fn=cmd_status)
    sub.add_parser("introduced", help="record that the overview and path choices were presented in this run").set_defaults(fn=cmd_introduced)
    sub.add_parser("restart", help="start a new learning run; keep installed files and cloud resources").set_defaults(fn=cmd_restart)
    mp = sub.add_parser("map", help="the six stages, with 'you are here'")
    mp.add_argument("lesson", type=int, nargs="?")
    mp.set_defaults(fn=cmd_map)
    sub.add_parser("doctor", help="is this Mac ready?").set_defaults(fn=cmd_doctor)
    c = sub.add_parser("check", help="is lesson N done?")
    c.add_argument("lesson", type=int)
    c.set_defaults(fn=cmd_check)
    sub.add_parser("peek", help="Lesson 0: ask OpenF1 a live question").set_defaults(fn=cmd_peek)
    m = sub.add_parser("mode", help="guided (step by step) or autonomous (learn while the tutor builds)")
    m.add_argument("mode", choices=["guided", "autonomous"])
    m.set_defaults(fn=cmd_mode)
    sub.add_parser("consent", help="autonomous mode: the learner agreed the tutor starts the syncs and commits in dbt "
                   "Studio").set_defaults(fn=cmd_consent)
    pf = sub.add_parser("preflight", help="look at an existing account, whether OpenF1 is open, or which folder this chat is in")
    pf.add_argument("service", choices=["all", "fivetran", "dbt", "openf1", "chat"])
    pf.add_argument("--dir", help="chat: the folder this chat was opened in (your working directory)")
    pf.set_defaults(fn=cmd_preflight)
    t = sub.add_parser("track", help="express or deep")
    t.add_argument("track", choices=["express", "deep"])
    t.set_defaults(fn=cmd_track)
    an = sub.add_parser("answer", help="save the learner's answer to a check question")
    an.add_argument("lesson", type=int)
    an.add_argument("key")
    an.add_argument("text")
    an.set_defaults(fn=cmd_answer)
    r = sub.add_parser("remove", help="undo what the tutorial created (prints the plan unless --yes)")
    g = r.add_mutually_exclusive_group()
    g.add_argument("--local", action="store_true", help="this Mac only (default)")
    g.add_argument("--cloud", action="store_true", help="Snowflake, Fivetran and dbt objects")
    g.add_argument("--all", action="store_true", help="cloud, then local")
    r.add_argument("--yes", action="store_true", help="really do it")
    r.add_argument("--keep-cloud", action="store_true", help="remove local files even if cloud objects remain")
    r.add_argument("--snowflake-done", action="store_true",
                   help="the learner confirmed the teardown SQL ran (or the setup SQL never ran)")
    r.set_defaults(fn=cmd_remove)
    px = sub.add_parser("prefix", help="show or change the name prefix (before any cloud objects exist)")
    px.add_argument("name", nargs="?")
    px.set_defaults(fn=cmd_prefix)
    sub.add_parser("keys", help="Lesson 1: make the Snowflake key pairs").set_defaults(fn=cmd_keys)
    sf = sub.add_parser("snowflake", help="Lesson 1: Snowflake helpers").add_subparsers(dest="sf", required=True)
    ss = sf.add_parser("setup-sql", help="write the setup SQL (public keys only)")
    ss.add_argument("--copy", action="store_true", help="also copy it to the clipboard")
    ss.set_defaults(fn=cmd_sf_setup_sql)
    sa = sf.add_parser("account", help="save the account identifier (not secret)")
    sa.add_argument("identifier")
    sa.set_defaults(fn=cmd_sf_account)
    rk = sf.add_parser("rotate-keys", help="the private keys are lost: make new ones and a new setup SQL")
    rk.add_argument("--replace", action="store_true",
                    help="also replace key files that still exist (the old ones are kept as *.replaced-<time>)")
    rk.set_defaults(fn=cmd_sf_rotate_keys)
    pk = sf.add_parser("push-keys", help="after rotate-keys and the new setup SQL: send the new service key on")
    pk.add_argument("--share-service-key", action="store_true",
                    help="the learner approved sending the service private key to Fivetran and dbt")
    pk.set_defaults(fn=cmd_sf_push_keys)
    sf.add_parser("try-write", help="the agent tries to create a table").set_defaults(fn=cmd_sf_try_write)
    ft = sub.add_parser("fivetran", help="Lesson 2: Fivetran helpers").add_subparsers(dest="ft", required=True)
    fs = ft.add_parser("setup", help="create the destination group and the Snowflake destination")
    fs.add_argument("--share-service-key", action="store_true", help="learner approved sending the service key to Fivetran")
    fs.add_argument("--reuse-existing", action="store_true", help="learner chose to reuse an existing destination group")
    fs.set_defaults(fn=cmd_ft_setup)
    fd = ft.add_parser("deploy", help="upload both connectors (paused until the learner starts them)")
    fd.add_argument("--full", action="store_true", help="whole season instead of the small configuration")
    fd.add_argument("--sample", action="store_true",
                    help="four races from the saved copy that ships with the tutorial, for when OpenF1 is locked "
                         "(a live F1 session); load the rest later with: widen")
    fd.set_defaults(fn=cmd_ft_deploy)
    ft.add_parser("widen", help="switch both connectors to the whole season").set_defaults(fn=cmd_ft_widen)
    ft.add_parser("status", help="sync status of both connections").set_defaults(fn=cmd_ft_status)
    ft.add_parser("start", help="autonomous mode only: start a sync of both connections now").set_defaults(fn=cmd_ft_start)
    rw = ft.add_parser("raw-winner", help="the race winner, straight from the raw tables")
    rw.add_argument("country", nargs="?", default="Singapore")
    rw.set_defaults(fn=cmd_ft_raw_winner)
    dbt = sub.add_parser("dbt", help="Lesson 3: dbt helpers").add_subparsers(dest="dbt", required=True)
    dh = dbt.add_parser("host", help="save the dbt account address (Access URL)")
    dh.add_argument("url")
    dh.add_argument("--user", help="your dbt user id, only if the account has several users")
    dh.set_defaults(fn=cmd_dbt_host)
    dsu = dbt.add_parser("setup", help="create the dbt project, connection, environments and job")
    dsu.add_argument("--reuse-project", action="store_true",
                     help="use the account's existing project (adds an environment on branch f1-tutorial and a job)")
    dsu.add_argument("--share-service-key", action="store_true", help="learner approved sending the service key to dbt")
    dsu.set_defaults(fn=cmd_dbt_setup)
    dbr = dbt.add_parser("branch", help="reused project: the branch the tutorial environment reads")
    dbr.add_argument("name")
    dbr.set_defaults(fn=cmd_dbt_branch)
    dfl = dbt.add_parser("files", help="the two files to type in Studio")
    dfl.add_argument("--copy", choices=["dbt_project.yml", "packages.yml"])
    dfl.set_defaults(fn=cmd_dbt_files)
    dr = dbt.add_parser("run", help="start the dbt job (dbt build) and optionally wait for it")
    dr.add_argument("--wait", type=float, default=0, metavar="MINUTES")
    dr.set_defaults(fn=cmd_dbt_run)
    ds = dbt.add_parser("status", help="the dbt job's latest run")
    ds.add_argument("--wait", type=float, default=0, metavar="MINUTES", help="wait for the run to finish")
    ds.set_defaults(fn=cmd_dbt_status)
    dc = dbt.add_parser("context", help="what dbt wrote to the AGENTS context tables")
    dc.add_argument("--join", default="qualifying_to_race")
    dc.set_defaults(fn=cmd_dbt_context)
    dw = dbt.add_parser("winner", help="the race winner from dbt's tables, with a name")
    dw.add_argument("race", nargs="?", default="Singapore")
    dw.set_defaults(fn=cmd_dbt_winner)
    m = sub.add_parser("mcp", help="Lesson 4/6: give Claude Code, Antigravity, or Codex the analyst's tools").add_subparsers(
        dest="mcp", required=True)
    ma = m.add_parser("add")
    ma.add_argument("client", choices=["analysts", "claude", "codex"])
    ma.set_defaults(fn=cmd_mcp_add)
    ex = sub.add_parser("experiment", help="Lesson 4: tool calls with and without the context")
    ex.add_argument("--hours", type=float, default=12)
    group = ex.add_mutually_exclusive_group()
    group.add_argument("--start", action="store_true", help="start a bounded comparison")
    group.add_argument("--stop", action="store_true", help="stop and report the current comparison")
    group.add_argument("--id", help="report a previously stopped comparison by id")
    ex.set_defaults(fn=cmd_experiment)
    q = sub.add_parser("sql", help="run one read-only query as the agent user")
    q.add_argument("sql")
    q.set_defaults(fn=cmd_ask_sql)
    ol = sub.add_parser("ollama", help="Lesson 5: install, start or stop Ollama, or download the model")
    ol.add_argument("action", choices=["install", "start", "pull", "all", "stop"])
    ol.set_defaults(fn=cmd_ollama)
    em = sub.add_parser("embed", help="Lesson 5: embed new or changed passages")
    em.add_argument("--limit", type=int, default=None, help="at most this many per source (for a quick try)")
    em.set_defaults(fn=cmd_embed)
    rr = sub.add_parser("refresh", help="after Fivetran sync: rebuild dbt and update document search")
    rr.add_argument("--wait-sync", type=float, default=90, metavar="MINUTES",
                    help="wait for both raw feeds to finish (default: 90 minutes)")
    rr.add_argument("--wait-dbt", type=float, default=15, metavar="MINUTES",
                    help="wait for the dbt job (default: 15 minutes)")
    rr.set_defaults(fn=cmd_refresh)
    se = sub.add_parser("search", help="Lesson 5: search the documents")
    se.add_argument("query")
    se.add_argument("--mode", choices=["hybrid", "keyword", "vector"], default="hybrid")
    se.set_defaults(fn=cmd_search)
    rs = sub.add_parser("_record-setup")
    rs.add_argument("--tools-existed", default="0")
    rs.add_argument("--venv-existed", default="0")
    rs.add_argument("--uv-version", default="")
    rs.set_defaults(fn=cmd_record_setup)
    for name, fn in (("_secret-info", cmd_secret_info), ("_secret-check", cmd_secret_check),
                     ("_secret-saved", cmd_secret_saved)):
        s = sub.add_parser(name)
        s.add_argument("name")
        s.set_defaults(fn=fn)
    return p


def main(argv: list[str] | None = None) -> int:
    a = parser().parse_args(argv)
    try:
        cfg = config.load()
        st = State(cfg.state_path)
        return a.fn(cfg, st, a)
    except F1Error as e:
        print(f"f1: {e}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("f1: stopped.", file=sys.stderr)
        return 130
    except Exception as e:  # one friendly line; full detail only on request
        if os.environ.get("F1_DEBUG"):
            raise
        print(f"f1: unexpected problem: {type(e).__name__}: {e} (rerun with F1_DEBUG=1 for detail)",
              file=sys.stderr)
        return 1
