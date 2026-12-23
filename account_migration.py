"""Guarded transfer from the previously documented Neon writer to the new account."""
from sqlalchemy import inspect, text

SOURCE_HOST = "ep-cold-credit-bie1gk7e.c-5.ap-southeast-1.aws.neon.tech"
TARGET_HOST = "ep-curly-water-bisgkekn.c-5.ap-southeast-1.aws.neon.tech"
MARKER = "DecisionOS migration v1 verified"


def normalized_host(engine):
    return (engine.url.host or "").replace("-pooler.", ".")


def validate_target(engine):
    if normalized_host(engine) != TARGET_HOST or engine.url.database != "decisionos":
        raise ValueError("Wrong new DecisionOS destination")


def copy_or_verify(source, target, phase):
    validate_target(target)
    if phase == "copy":
        if normalized_host(source) != SOURCE_HOST or source.url.database != "neondb":
            raise ValueError("Wrong previously documented source")
        from migration_rehearsal import transfer

        count = transfer(source, target)
        if count is not None:
            print(f"DecisionOS account migration verified {count} workspaces", flush=True)
    elif phase != "active":
        raise ValueError("Invalid migration phase")
    with target.connect() as conn:
        if not inspect(conn).has_table("spaces"):
            raise ValueError("Target missing workspace table")
        if inspect(conn).get_table_comment("spaces")["text"] != MARKER:
            raise ValueError("Target missing verified transfer marker")
        conn.execute(text("SELECT 1 FROM spaces LIMIT 1"))
