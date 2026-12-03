"""Local demonstration: generate random, revocable tokens; not a production identity provider."""
from pathlib import Path
from contextlib import closing
import hashlib, json, secrets, sqlite3
from uuid import uuid4

def connect(path):
    db = sqlite3.connect(path, timeout=10, isolation_level=None)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys = ON")
    db.execute("PRAGMA busy_timeout = 10000")
    return db

SCHEMA = """
CREATE TABLE IF NOT EXISTS sites(id TEXT PRIMARY KEY,name TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS users(id TEXT PRIMARY KEY, token_hash TEXT UNIQUE NOT NULL);
CREATE TABLE IF NOT EXISTS memberships(site_id TEXT REFERENCES sites(id),user_id TEXT REFERENCES users(id),role TEXT NOT NULL CHECK(role IN ('admin','operator','viewer')),PRIMARY KEY(site_id,user_id));
CREATE TABLE IF NOT EXISTS cameras(id TEXT PRIMARY KEY,site_id TEXT NOT NULL REFERENCES sites(id),name TEXT NOT NULL,device_code TEXT NOT NULL,created_by TEXT NOT NULL REFERENCES users(id),created_at TEXT NOT NULL,UNIQUE(site_id,device_code));
CREATE TABLE IF NOT EXISTS events(id TEXT PRIMARY KEY,site_id TEXT NOT NULL REFERENCES sites(id),camera_id TEXT NOT NULL REFERENCES cameras(id),source_event_id TEXT NOT NULL,event_type TEXT NOT NULL,observed_at TEXT NOT NULL,score REAL,model_name TEXT,created_by TEXT NOT NULL REFERENCES users(id),created_at TEXT NOT NULL,status TEXT NOT NULL DEFAULT 'pendiente',version INTEGER NOT NULL DEFAULT 1,review_note TEXT,reviewed_by TEXT,reviewed_at TEXT,UNIQUE(camera_id,source_event_id));
CREATE INDEX IF NOT EXISTS idx_events_site_time ON events(site_id,observed_at DESC,id DESC);
CREATE TABLE IF NOT EXISTS evidence(id TEXT PRIMARY KEY,event_id TEXT NOT NULL REFERENCES events(id),site_id TEXT NOT NULL REFERENCES sites(id),sha256 TEXT NOT NULL,mime_type TEXT NOT NULL,size_bytes INTEGER NOT NULL,object_name TEXT NOT NULL UNIQUE,created_by TEXT NOT NULL REFERENCES users(id),created_at TEXT NOT NULL,UNIQUE(event_id,sha256));
CREATE TABLE IF NOT EXISTS audit(id TEXT PRIMARY KEY,site_id TEXT REFERENCES sites(id),actor_id TEXT,action TEXT,entity_id TEXT,created_at TEXT);
CREATE INDEX IF NOT EXISTS idx_audit_site_time ON audit(site_id,created_at DESC,id DESC);
"""

def init_demo(directory: Path):
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / "demo.sqlite3"
    token_file = directory / "tokens.json"
    with closing(connect(path)) as db:
        db.executescript(SCHEMA)
        if db.execute("SELECT count(*) FROM users").fetchone()[0]:
            if not token_file.is_file():
                raise RuntimeError("La demo existe pero falta tokens.json; usar una carpeta nueva.")
            return json.loads(token_file.read_text())
        db.execute("BEGIN IMMEDIATE")
        try:
            sites = [str(uuid4()), str(uuid4())]
            for i, site in enumerate(sites):
                db.execute("INSERT INTO sites VALUES(?,?)", (site, f"Sede demo {i+1}"))
            result = {"site_id": sites[0], "other_site_id": sites[1], "users": {}}
            for label, site, role in [("admin",sites[0],"admin"),("operator",sites[0],"operator"),("viewer",sites[0],"viewer"),("other",sites[1],"admin")]:
                user_id, token = str(uuid4()), secrets.token_urlsafe(32)
                db.execute("INSERT INTO users VALUES(?,?)", (user_id, hashlib.sha256(token.encode()).hexdigest()))
                db.execute("INSERT INTO memberships VALUES(?,?,?)", (site,user_id,role))
                result["users"][label] = {"user_id":user_id,"token":token}
            # Create the file before commit so users can recover the token set.
            with token_file.open("x",encoding="utf-8") as f:
                json.dump(result, f, indent=2)
            token_file.chmod(0o600)
            db.execute("COMMIT")
        except Exception:
            db.execute("ROLLBACK")
            raise
    return result

if __name__ == "__main__":
    import argparse
    p=argparse.ArgumentParser()
    p.add_argument("--directory",type=Path,default=Path(".datos"))
    args=p.parse_args()
    init_demo(args.directory)
    print("Demo preparada. Credenciales locales en",args.directory/"tokens.json")
    print("No publique ese archivo. La demo no usa cuentas reales ni Supabase.")
