"""`f1 <command>`. Claude runs these; the learner never has to. Every command is safe to re-run."""
from __future__ import annotations

import argparse
import json
import os
import sys

from . import config, doctor, openf1, remove, secrets, ui
from .errors import F1Error
from .state import State


def lesson_files(cfg: config.Config) -> list[str]:
    return sorted(p.stem for p in (cfg.kit_dir / "lessons").glob("[0-9][0-9]-*.md"))


def cmd_status(cfg, st, a) -> int:
    lessons = lesson_files(cfg)
    done = [n for n in lessons if st.is_done(int(n[:2]))]
    nxt = next((n for n in lessons if n not in done), None)
    print(f"Prefix {cfg.prefix} · track {st.data['track'] or 'not chosen'} · "
          f"{len(done)} of {len(lessons)} lessons done")
    for n in lessons:
        (ui.ok if n in done else ui.info)(f"lesson {n}")
    print(f"Next: lessons/{nxt}.md" if nxt else "All lessons done.")
    return 0


def cmd_doctor(cfg, st, a) -> int:
    return 0 if doctor.show(doctor.doctor_checks(cfg)) else 1


def cmd_check(cfg, st, a) -> int:
    fn = doctor.CHECKS.get(a.lesson)
    if fn is None:
        raise F1Error(f"there is no check for lesson {a.lesson} yet")
    if doctor.show(fn(cfg, st)):
        st.mark_done(a.lesson)
        st.save()
        print(f"Lesson {a.lesson} is complete.")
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
    return remove.run(cfg, st, scope, yes=a.yes, keep_cloud=a.keep_cloud)


# internal commands used by the shell scripts in bin/ --------------------------------------------------------------

def cmd_record_setup(cfg, st, a) -> int:
    kit = cfg.kit_dir.resolve()
    # The folder counts as ours only if the installer made it (marker present). In the builder's repo it never is.
    st.record("kit_dir", str(kit), existed=not (kit / remove.MARKER).exists())
    st.record("dir", str(kit / ".tools"), existed=a.tools_existed == "1", uv_version=a.uv_version)
    st.record("dir", str(kit / ".venv"), existed=a.venv_existed == "1")
    st.save()
    return 0


def cmd_secret_info(cfg, st, a) -> int:
    print(secrets.info_lines(cfg.names, a.name))
    return 0


def cmd_secret_saved(cfg, st, a) -> int:
    secrets.check_name(a.name)
    if a.name != "selftest":
        st.record("keychain", a.name, existed=False)
        st.save()
    ui.ok(f"saved {a.name} in the Keychain (value not shown)")
    return 0


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="f1", description="F1 tutorial helper. Claude runs these commands.")
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("status", help="where the learner is").set_defaults(fn=cmd_status)
    sub.add_parser("doctor", help="is this Mac ready?").set_defaults(fn=cmd_doctor)
    c = sub.add_parser("check", help="is lesson N done?")
    c.add_argument("lesson", type=int)
    c.set_defaults(fn=cmd_check)
    sub.add_parser("peek", help="Lesson 0: ask OpenF1 a live question").set_defaults(fn=cmd_peek)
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
    r.set_defaults(fn=cmd_remove)
    rs = sub.add_parser("_record-setup")
    rs.add_argument("--tools-existed", default="0")
    rs.add_argument("--venv-existed", default="0")
    rs.add_argument("--uv-version", default="")
    rs.set_defaults(fn=cmd_record_setup)
    for name, fn in (("_secret-info", cmd_secret_info), ("_secret-saved", cmd_secret_saved)):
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
