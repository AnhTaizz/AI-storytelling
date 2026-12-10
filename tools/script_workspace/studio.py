"""Read-only product overview over the existing library; no parallel workflow state."""
import json

APP_VERSION = "0.10.0"


def selected_context(db, data):
    """Present the existing exact, cutoff-safe source package without saving a task."""
    from . import workbench
    return dict(stage="selected", provider_usage_verified=False, scope=workbench.scope(db,data),
                context=workbench.context(db,{**data,"history":True,"glossary":True}))


def overview(db):
    rows = db.execute("""SELECT e.*,
        (SELECT count(*) FROM versions v WHERE v.episode=e.id) AS versions,
        (SELECT count(*) FROM handoffs h WHERE h.episode=e.id) AS packages
        FROM episodes e JOIN stories s ON s.id=e.story WHERE s.archived=0""").fetchall()
    progress = dict(todo=0,doing=0,done=0)
    approved = 0
    for row in rows:
        production = json.loads(row["production"])
        progress[production.get("script","todo")] += 1
        pin = production.get("version")
        approved += bool(production.get("review")=="done" and pin is not None and db.execute(
            "SELECT 1 FROM versions WHERE id=? AND episode=?",(pin,row["id"])).fetchone())
    recent = [dict(r) for r in db.execute("""SELECT v.id AS version,v.episode,v.kind,v.created,
        e.story,e.season,e.number,e.title,s.title AS story_title,se.title AS season_title
        FROM versions v JOIN episodes e ON e.id=v.episode JOIN stories s ON s.id=e.story
        JOIN seasons se ON se.id=e.season WHERE s.archived=0
        AND v.id=(SELECT max(id) FROM versions WHERE episode=e.id)
        ORDER BY v.id DESC LIMIT 12""")]
    return dict(stories=db.execute("SELECT count(*) FROM stories WHERE archived=0").fetchone()[0],
        episodes=len(rows),preparation=progress,scripted=sum(r["versions"]>0 for r in rows),
        approved=approved,handed_off=sum(r["packages"]>0 for r in rows),
        packages=sum(r["packages"] for r in rows),recent=recent)
