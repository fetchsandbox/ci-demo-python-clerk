import sqlite3
from pathlib import Path
from typing import Callable

from fastapi import FastAPI, Header, HTTPException


def create_app(database: Path, resolve_actor: Callable, *, broken: bool = False) -> FastAPI:
    app = FastAPI()

    @app.post("/projects/{project_id}/archive")
    def archive(project_id: str, authorization: str | None = Header(default=None)):
        actor = resolve_actor(authorization)
        if actor is None:
            raise HTTPException(401)
        with sqlite3.connect(database) as db:
            project = db.execute("SELECT tenant FROM projects WHERE id=?", (project_id,)).fetchone()
            if not project:
                raise HTTPException(404)
            own_tenant = project[0] == actor["tenant"]
            if actor["role"] != "admin" or (not own_tenant and not broken):
                raise HTTPException(403)
            db.execute("UPDATE projects SET archived=1 WHERE id=?", (project_id,))
        return {"archived": True}

    return app
