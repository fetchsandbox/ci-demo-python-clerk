import os
import sqlite3
from pathlib import Path

import httpx
from fastapi.testclient import TestClient

from app import create_app


def test_clerk_user_binding_and_tenant_sql():
    database = Path(os.environ.get("DATABASE_URL", "ci-state.db"))
    twin = os.environ["CLERK_API_URL"].rstrip("/")
    headers = {"Authorization": f"Bearer {os.environ['CLERK_SECRET_KEY']}"}
    with sqlite3.connect(database) as db:
        db.executescript("""
            CREATE TABLE projects(id TEXT PRIMARY KEY, tenant TEXT, archived INTEGER);
            INSERT INTO projects VALUES('alpha-project','alpha',0),('beta-project','beta',0);
        """)
    actors = {}
    with httpx.Client(headers=headers, timeout=10) as clerk:
        for tenant, role in [("alpha", "admin"), ("beta", "viewer")]:
            response = clerk.post(twin + "/users", json={
                "email_address": [f"{tenant}@example.test"], "skip_password_requirement": True,
                "public_metadata": {"tenant": tenant, "role": role},
            })
            response.raise_for_status()
            user_id = response.json()["id"]
            observed = clerk.get(twin + "/users/" + user_id)
            observed.raise_for_status()
            assert observed.json()["id"] == user_id
            actors[f"Fixture {tenant}"] = {"provider_user_id": user_id, "tenant": tenant, "role": role}
    app = create_app(database, actors.get, broken=os.getenv("FS_DEMO_BROKEN") == "1")
    with TestClient(app) as client:
        assert client.post("/projects/alpha-project/archive").status_code == 401
        viewer = client.post("/projects/beta-project/archive", headers={"Authorization": "Fixture beta"})
        assert viewer.status_code == 403
        correct = client.post("/projects/alpha-project/archive", headers={"Authorization": "Fixture alpha"})
        assert correct.status_code == 200
        crossed = client.post("/projects/beta-project/archive", headers={"Authorization": "Fixture alpha"})
        # The SQL phase runs even when the HTTP assertion fails.
        assert crossed.status_code == 403
