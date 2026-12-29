"""Run against the throwaway loopback proxy started by the lab instructions."""

import json
import os
import secrets
import subprocess
import threading
import time
from contextlib import ExitStack
from http.server import ThreadingHTTPServer
from pathlib import Path

import campus as c
import jwt
import psycopg
import requests

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def post(route, **payload):
    response = requests.post(
        c.PROXY + route,
        headers={"Authorization": "Bearer " + os.environ["LAB_MASTER"]},
        json=payload,
        timeout=15,
    )
    response.raise_for_status()
    return response.json()


def seed():
    prefix = secrets.token_hex(5)
    teams = {
        p: post("/team/new", team_alias=prefix + p, models=["demo"])["team_id"]
        for p in set(c.POOLS.values())
    }
    for name in ["a", "b", "teacher"]:
        cn = prefix + name
        c.DIRECTORY[name + "@example.invalid"] = [cn]
        post("/user/new", user_id=cn, auto_create_key=False)
        for pool, team in teams.items():
            if pool == "department" and name != "a":
                continue
            amount = 0.015 if name == "a" and pool == "common" else 1
            post(
                "/team/member_add",
                team_id=team,
                member={"role": "user", "user_id": cn},
                max_budget_in_team=amount,
            )
            c.CREDENTIALS[cn, pool] = post(
                "/key/generate", user_id=cn, team_id=team, models=["demo"]
            )["key"]
    return teams


def check_balance(db, teams, expected):
    for _ in range(60):
        rows = db.execute(
            'SELECT team_id,user_id,spend FROM "LiteLLM_TeamMembership" WHERE team_id=ANY(%s)',
            (list(teams.values()),),
        ).fetchall()
        actual = {(team, user): round(cost, 6) for team, user, cost in rows}
        if all(
            actual.get((teams[pool], c.DIRECTORY[name + "@example.invalid"][0]))
            == amount
            for (name, pool), amount in expected.items()
        ):
            return
        time.sleep(0.5)
    raise AssertionError("Member ledger mismatch")


def worker(stack, cmd, cwd):
    env = {k: os.environ[k] for k in ("HOME", "PATH")}
    env.update(PYTHONPATH=str(cwd), NO_PROXY="127.0.0.1,localhost")
    process = stack.enter_context(
        subprocess.Popen(
            cmd,
            cwd=cwd,
            env=env,
            text=True,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
        )
    )
    stack.callback(process.terminate)

    def send(payload):
        process.stdin.write(json.dumps(payload) + "\n")
        process.stdin.flush()
        for line in process.stdout:
            if line.startswith("LAB:"):
                return json.loads(line[4:])
        raise RuntimeError("Worker terminated before response")

    return send


def main():
    with ExitStack() as stack:
        # Only the test controller has access to the database and provisioning secret.
        db = stack.enter_context(
            psycopg.connect(
                host="127.0.0.1",
                port=55439,
                dbname="postgres",
                user="lab",
                password=os.environ["LAB_PASSWORD"],
                autocommit=True,
            )
        )
        teams = seed()
        server = stack.enter_context(ThreadingHTTPServer(("127.0.0.1", 0), c.Handler))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        stack.callback(server.shutdown)
        api = worker(
            stack, [os.environ["API_PYTHON"], str(HERE / "dispatch.py")], ROOT / "api"
        )
        plugin = Path(os.environ["LITELLM_PLUGIN"]).resolve()
        invoke = worker(
            stack,
            [str(plugin / ".venv/bin/python"), str(HERE / "plugin_call.py")],
            plugin,
        )
        creds = {
            "endpoint_url": f"http://127.0.0.1:{server.server_port}/v1",
            "api_key": c.RELAY_TOKEN,
            "mode": "chat",
            "enable_spend_logs_metadata": "enabled",
        }

        def run(name, app, expected, *, other_app=None):
            uid = c.login(app, c.issue(name + "@example.invalid"))
            frame = api(
                {"end_user_id": uid, "app_id": other_app or app, "credentials": creds}
            )
            assert frame["user_id"] == uid and frame["app_id"] == (other_app or app)
            count = len(c.EVENTS)
            result = invoke(frame)
            assert len(c.EVENTS) == count + 1
            status, member, pool = c.EVENTS[-1]
            assert status == expected and (result == "ok") == (expected == 200), (
                status,
                result,
            )
            if status != 403:
                assert (
                    c.DIRECTORY[name + "@example.invalid"] == [member]
                    and pool == c.POOLS[app]
                )
            print(name, app, other_app or "-", status, pool or "-", flush=True)
            return uid

        try:
            c.login("personal", c.issue("a@example.invalid") + ".invalid")
        except jwt.InvalidTokenError:
            print("Invalid login rejected")
        else:
            raise AssertionError("Accepted invalid login")
        a = ("a", "common")
        b = ("b", "common")
        dep = ("a", "department")
        totals = {a: 0, b: 0, dep: 0, ("teacher", "common"): 0}
        first = run("a", "personal", 200)
        totals[a] = 0.01
        check_balance(db, teams, totals)
        second = run("a", "tutor", 200)
        assert first != second
        totals[a] = 0.02
        check_balance(db, teams, totals)
        run("a", "tutor", 422)
        run("b", "tutor", 200)
        totals[b] = 0.01
        run("a", "library", 200)
        totals[dep] = 0.01
        run("b", "library", 403)
        run("unknown", "tutor", 403)
        run("a", "personal", 403, other_app="library")
        check_balance(db, teams, totals)
        print("Verified USD", totals)


if __name__ == "__main__":
    main()
