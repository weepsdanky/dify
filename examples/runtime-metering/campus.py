"""Synthetic identity provider, app-scoped end-user lookup and a local metering relay."""

import json
import secrets
import time
import uuid
from http.server import BaseHTTPRequestHandler

import jwt
import requests

PROXY = "http://127.0.0.1:55440"
ISSUER = "https://sso.example.invalid/realms/demo"
AUDIENCE = "demo-web"
SIGNING_KEY = secrets.token_bytes(32)
# Deployment-owned configuration. Never select a pool from the model body.
POOLS = {"personal": "common", "tutor": "common", "library": "department"}
APP_TOKENS = {app: secrets.token_urlsafe() for app in POOLS}
RELAY_TOKEN = secrets.token_urlsafe()
DIRECTORY = {}
RECORDS = {}
CREDENTIALS = {}
EVENTS = []


def issue(email):
    now = int(time.time())
    return jwt.encode(
        {
            "iss": ISSUER,
            "aud": AUDIENCE,
            "sub": email,
            "email": email,
            "email_verified": True,
            "iat": now,
            "exp": now + 300,
        },
        SIGNING_KEY,
        algorithm="HS256",
    )


def login(app, token):
    claims = jwt.decode(
        token,
        SIGNING_KEY,
        algorithms=["HS256"],
        audience=AUDIENCE,
        issuer=ISSUER,
        options={"require": ["exp", "sub", "email"]},
    )
    if claims.get("email_verified") is not True or app not in POOLS:
        raise PermissionError
    email = claims["email"]
    # Simulate the result of a verified browser login. Each app owns its EndUser IDs.
    for (owner, uid), row in RECORDS.items():
        if owner == app and row["session_id"] == email:
            return uid
    uid = str(uuid.uuid4())
    RECORDS[app, uid] = {
        "id": uid,
        "app_id": app,
        "tenant_id": "lab",
        "type": "browser",
        "is_anonymous": False,
        "session_id": email,
        "expires": claims["exp"],
    }
    return uid


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def reply(self, code, obj):
        body = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        # Mock application API. A token can only see its own application's records.
        uid = self.path.removeprefix("/v1/end-users/")
        for app, secret in APP_TOKENS.items():
            if self.headers.get("Authorization") == "Bearer " + secret:
                record = RECORDS.get((app, uid))
                if record and record["expires"] > time.time():
                    return self.reply(200, record)
        self.reply(404, {})

    def do_POST(self):
        try:
            code, body, member, pool = self.route()
        except (
            KeyError,
            TypeError,
            ValueError,
            PermissionError,
            requests.RequestException,
        ):
            code, body, member, pool = 403, {}, None, None
        EVENTS.append((code, member, pool))
        if code != 200:
            body = {
                "error": {
                    "message": "Budget exhausted" if code == 422 else "Access denied"
                }
            }
        self.reply(code, body)

    def route(self):
        if (
            self.path != "/v1/chat/completions"
            or self.headers.get("Authorization") != "Bearer " + RELAY_TOKEN
        ):
            raise PermissionError
        meta = json.loads(self.headers["x-litellm-spend-logs-metadata"])
        app = meta["dify_sys_app_id"]
        uid = str(uuid.UUID(meta["dify_sys_user_id"]))
        data = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        if data.get("user") != uid or data.get("model") != "demo" or data.get("stream"):
            raise PermissionError
        # The app-scoped lookup is a second check, not a replacement for a trusted plugin.
        record = requests.get(
            f"http://127.0.0.1:{self.server.server_port}/v1/end-users/{uid}",
            headers={"Authorization": "Bearer " + APP_TOKENS[app]},
            timeout=3,
        ).json()
        if (
            record["tenant_id"],
            record["app_id"],
            record["id"],
            record["type"],
            record["is_anonymous"],
        ) != ("lab", app, uid, "browser", False):
            raise PermissionError
        (cn,) = DIRECTORY[record["session_id"]]
        pool = POOLS[app]
        key = CREDENTIALS[cn, pool]
        response = requests.post(
            PROXY + "/v1/chat/completions",
            timeout=20,
            headers={"Authorization": "Bearer " + key},
            json={
                "model": "demo",
                "messages": data["messages"],
                "user": cn,
                "stream": False,
            },
        )
        return response.status_code, response.json(), cn, pool
