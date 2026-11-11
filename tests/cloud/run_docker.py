"""Disposable AMD64 cloud packaging integration. No AWS/provider credentials.

Build the three pib-dev *:integration images and Dapr images first. This runner
renders the real Compose model, changes only TEST state/network/port/entrypoint
and TLS authority, and removes only its uniquely labelled resources on exit.
"""

import argparse
import http.client
import json
import os
import re
import socket
import ssl
import subprocess
import tempfile
import time
from pathlib import Path
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[2]
CLOUD = ROOT / "infra/cloud/pib-dev"


def run(*command, env=None):
    result = subprocess.run(command, env=env, text=True, capture_output=True)
    if result.returncode:
        raise RuntimeError(result.stdout[-5000:] + result.stderr[-3000:])
    return result.stdout


def free_port():
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return str(probe.getsockname()[1])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private-empty", action="store_true")
    parser.add_argument("--runtime-tag", default="integration")
    options = parser.parse_args()
    private = options.private_empty
    runtime_image = "pib-dev-runtime:" + options.runtime_tag
    project = "pib-cloud-test-" + uuid4().hex[:10]
    env = {
        **os.environ,
        "PIB_DEV_DATA_ROOT": "/never-use-real-state",
        "PIB_DEV_IMAGE_TAG": "integration",
        "PIB_DEV_INSTALLATION_ID": "cloud-test",
        "PIB_DEV_POSTGRES_PASSWORD": "test-migrator",
        "PIB_DEV_APP_PASSWORD": "test-app",
        "PIB_DEV_DAPR_PASSWORD": "test-dapr",
    }
    manifest = json.loads(
        run(
            "docker",
            "compose",
            "--profile",
            "release-candidate",
            "-f",
            str(CLOUD / "compose.runtime.yaml"),
            "-f",
            str(CLOUD / "compose.edge.yaml"),
            *(["-f", str(CLOUD / "compose.private.yaml")] if private else []),
            "config",
            "--format",
            "json",
            env=env,
        )
    )
    volume = project + "-state"
    backup_volume = project + "-backup"
    restore_volume = project + "-restored"
    with tempfile.TemporaryDirectory(prefix="pib-cloud-test-") as directory:
        temp = Path(directory)
        caddy = (
            CLOUD / ("Caddyfile.private-consumer" if private else "Caddyfile.consumer")
        ).read_text()
        caddy = caddy.replace(
            "tls {\n        issuer acme {\n            disable_http_challenge\n        }\n    }",
            "tls internal",
        )
        (temp / "Caddyfile").write_text(caddy)
        manifest["name"] = project
        manifest["volumes"] = {"state": {"name": volume}}
        for network in manifest["networks"].values():
            network["name"] = project + "-" + network["name"]
            network["internal"] = network["name"].endswith("pib-dev-internal")
            # Edge matches deployable routing; IAM denies and unavailable models
            # plus local TEST CA prevent external authentication/provider calls.
        for service in manifest["services"].values():
            service.pop("build", None)
            service["restart"] = "no"
            for mount in service.get("volumes", []):
                source = mount.get("source", "")
                if source.startswith("/never-use-real-state/"):
                    subpath = source.removeprefix("/never-use-real-state/")
                    mount.clear()
                    mount.update(
                        type="volume",
                        source="state",
                        target={
                            "postgres": "/var/lib/postgresql/data",
                            "dapr-scheduler": "/data",
                            "provider-credentials": "/provider-credentials",
                            "provider-key": "/provider-key",
                            "knowledge-authority": "/local-knowledge",
                            "acceptance": "/acceptance",
                            "research": "/research-configuration",
                            "caddy/data": "/data",
                            "caddy/config": "/config",
                        }[subpath],
                        volume={"subpath": subpath, "nocopy": True},
                    )
                    if subpath in {"provider-key", "knowledge-authority", "acceptance", "research"}:
                        mount["read_only"] = True
        services = manifest["services"]
        for name in ("pib-runtime", "migrate", "secret-check"):
            services[name]["image"] = runtime_image
        services["consumer-edge"]["ports"] = [
            {"target": 443, "published": free_port(), "host_ip": "127.0.0.1", "protocol": "tcp"}
        ]
        services["consumer-edge"]["volumes"].append(
            {
                "type": "bind",
                "source": str(temp / "Caddyfile"),
                "target": "/etc/caddy/Caddyfile",
                "read_only": True,
            }
        )
        if private:
            services["consumer-edge"]["volumes"] = [
                mount
                for mount in services["consumer-edge"]["volumes"]
                if mount["target"] != "/etc/caddy/Caddyfile"
                or mount["source"] == str(temp / "Caddyfile")
            ]
        services["operator-edge"]["ports"] = [
            {"target": 8080, "published": free_port(), "host_ip": "127.0.0.1", "protocol": "tcp"}
        ]
        if not private:
            services["pib-runtime"]["entrypoint"] = ["python", "/fixture/fixture_server.py"]
            services["pib-runtime"]["volumes"].append(
                {
                    "type": "bind",
                    "source": str(ROOT / "tests/cloud"),
                    "target": "/fixture",
                    "read_only": True,
                }
            )
        guarded_postgres_entrypoint = services["postgres"]["entrypoint"]
        guarded_postgres_command = services["postgres"]["command"]
        guarded_scheduler_command = list(services["dapr-scheduler"]["command"])
        services["postgres"]["entrypoint"] = ["docker-entrypoint.sh"]
        services["postgres"]["command"] = ["postgres"]
        services["dapr-scheduler"]["command"][0] = services["dapr-scheduler"]["command"][0].split(
            "; exec "
        )[-1]
        # Restore actual executable form after removing only initial continuity guard.
        if not services["dapr-scheduler"]["command"][0].startswith("exec "):
            services["dapr-scheduler"]["command"][0] = (
                "exec " + services["dapr-scheduler"]["command"][0]
            )
        config = temp / "compose.json"
        config.write_text(json.dumps(manifest))
        base = [
            "docker",
            "compose",
            "--project-name",
            project,
            "--profile",
            "release-candidate",
            "-f",
            str(config),
        ]

        def compose(*args):
            return run(*base, *args)

        def sql(query):
            return compose(
                "exec",
                "-T",
                "postgres",
                "psql",
                "-U",
                "pii_migrator",
                "-d",
                "pii_dev",
                "-Atc",
                query,
            ).strip()

        try:
            run("docker", "volume", "create", "--label", "pib.cloud-test=" + project, volume)
            run(
                "docker",
                "run",
                "--rm",
                "--network",
                "none",
                "--user",
                "0:0",
                "--mount",
                f"type=volume,src={volume},dst=/state",
                "--entrypoint",
                "python",
                runtime_image,
                "-m",
                "pib.bootstrap.cloud_state",
                "prepare",
                "--root",
                "/state",
                "--installation",
                "cloud-test",
            )
            compose("up", "-d", "--wait", "postgres", "dapr-placement", "dapr-scheduler")
            compose("run", "--rm", "migrate")
            compose(
                "run",
                "--rm",
                "--no-deps",
                "--user",
                "0:0",
                "--volume",
                volume + ":/state",
                "--entrypoint",
                "python",
                "migrate",
                "-c",
                "import asyncio; from pathlib import Path; "
                "from pib.bootstrap.local_knowledge_setup import initialize; "
                "from pib.adapters.postgres.database import Database; import os; "
                "asyncio.run(initialize(Database(os.environ['PIB_POSTGRES_DSN']), "
                "Path('/state/knowledge-authority/authority.json')))",
            )
            compose("stop", "--timeout", "60", "postgres", "dapr-scheduler")
            run(
                "docker",
                "run",
                "--rm",
                "--network",
                "none",
                "--user",
                "0:0",
                "--mount",
                f"type=volume,src={volume},dst=/state",
                "--entrypoint",
                "python",
                runtime_image,
                "-c",
                "from pathlib import Path; "
                "Path('/state/dapr-scheduler/.pib-scheduler-initialized').write_text('cloud-test')",
            )
            services["postgres"]["entrypoint"] = guarded_postgres_entrypoint
            services["postgres"]["command"] = guarded_postgres_command
            services["dapr-scheduler"]["command"] = guarded_scheduler_command
            config.write_text(json.dumps(manifest))
            compose("up", "-d", "--wait", "--wait-timeout", "120")
            assert sql("SELECT count(*) FROM pii.schema_migrations") == str(
                len(list((ROOT / "migrations").glob("*.sql")))
            )
            assert sql("SELECT rolsuper::int FROM pg_roles WHERE rolname='pii_app'") == "0"
            assert (
                sql(
                    "SELECT has_table_privilege('pii_app',"
                    "'pii.knowledge_restore_gate','UPDATE')::int"
                )
                == "0"
            )
            assert sql("SELECT has_schema_privilege('pii_dapr','pii','USAGE')::int") == "0"
            print(
                "PASS: fresh PostgreSQL migrations, least-privilege app/Dapr, worker health",
                flush=True,
            )
            port = int(compose("port", "consumer-edge", "443").strip().split(":")[-1])
            admin_port = int(compose("port", "operator-edge", "8080").strip().split(":")[-1])
            container = compose("ps", "-q", "consumer-edge").strip()
            # Caddy's TEST CA can take a moment to initialize.
            for _attempt in range(30):
                try:
                    run(
                        "docker",
                        "cp",
                        container + ":/data/caddy/pki/authorities/local/root.crt",
                        str(temp / "ca.crt"),
                    )
                    break
                except RuntimeError:
                    time.sleep(1)
            context = ssl.create_default_context(cafile=str(temp / "ca.crt"))

            def request(path, headers=None, *, method="GET", body=None):
                connection = http.client.HTTPSConnection(
                    "pib-dev.suyogjoshi.com", port=port, context=context
                )
                connection.sock = context.wrap_socket(
                    socket.create_connection(("127.0.0.1", port)),
                    server_hostname="pib-dev.suyogjoshi.com",
                )
                connection.request(
                    method,
                    path,
                    body=body,
                    headers={"Host": "pib-dev.suyogjoshi.com", **(headers or {})},
                )
                response = connection.getresponse()
                result = (
                    response.status,
                    response.read(),
                    {key.lower(): value for key, value in response.getheaders()},
                )
                connection.close()
                return result

            assert request("/")[0] == 200
            for path in (
                "/api/v1/tracking",
                "/api/v1/admin/providers",
                "/auth/otp/verify",
                "/me",
                "/healthz",
                "/v0.1/runs",
                "/admin",
                "/API/v1/tracking",
                "/%61pi/v1/tracking",
            ):
                assert request(path)[0] == (503 if private else 404), path
            status, body, _headers = request(
                "/browser/_test/scope",
                {
                    "X-Forwarded-Proto": "http",
                    "X-Forwarded-Host": "evil.example",
                    "Forwarded": "proto=http;host=evil.example",
                },
            )
            if private:
                assert status == 503
            else:
                assert status == 200 and json.loads(body) == {
                    "scheme": "https",
                    "host": "pib-dev.suyogjoshi.com",
                }
                for encoding in ("identity", "gzip", "zstd"):
                    status, _body, headers = request(
                        "/browser/_test/entity-tag", {"Accept-Encoding": encoding}
                    )
                    assert status == 200
                    tag = headers.get("etag", "")
                    assert re.fullmatch(r'"[a-f0-9]{32}"', tag), (encoding, tag)
                    status, _body, _headers = request(
                        "/browser/_test/entity-tag",
                        {
                            "Accept-Encoding": encoding,
                            "Content-Type": "application/json",
                            "If-Match": tag,
                        },
                        method="POST",
                        body=b"{}",
                    )
                    assert status == 202, (encoding, status)
                print("PASS: actual Caddy preserves strong edit validators end to end", flush=True)
            assert request("/browser/me")[0] == 503
            admin = http.client.HTTPConnection("127.0.0.1", admin_port)
            admin.request("GET", "/api/v1/admin/providers")
            assert admin.getresponse().status == (503 if private else 401)
            admin.close()
            print(
                "PASS: TEST HTTPS, public deny routes, proxy headers, Admin auth refusal",
                flush=True,
            )
            for name in ("postgres", "pii-runtime-dapr", "pib-runtime", "dapr-scheduler"):
                info = json.loads(run("docker", "inspect", compose("ps", "-q", name).strip()))[0]
                assert not info["HostConfig"]["PortBindings"], name
            assert sql("SELECT count(*) FROM pii.runs") == "0"
            if private:
                assert sql("SELECT count(*) FROM pii.research_programs") == "0"
                assert sql("SELECT count(*) FROM pii.research_budget_operations") == "0"
                print(
                    "PASS: private empty production entrypoint; no fixture IAM or funding",
                    flush=True,
                )
                return
            compose("restart", "pib-runtime", "pii-runtime-dapr")
            compose("up", "-d", "--wait", "--wait-timeout", "120")
            assert sql("SELECT count(*) FROM pii.runs") == "0"
            print(
                "PASS: isolation, restart health, no paid/user work admitted",
                flush=True,
            )
            print(compose("ps", "--format", "table"), flush=True)
            print(
                run(
                    "docker",
                    "stats",
                    "--no-stream",
                    "--format",
                    "{{.Name}} {{.MemUsage}}",
                    *compose("ps", "-q").split(),
                ),
                flush=True,
            )
            # Existing deterministic product/workflow tests use their own DB and
            # real sidecar. No Docker socket, IAM credential or provider key is passed.
            compose("stop", "--timeout", "60", "pib-runtime", "consumer-edge", "operator-edge")
            sql("CREATE DATABASE cloud_runtime_tests OWNER pii_migrator")
            sidecar = compose("ps", "-q", "pii-runtime-dapr").strip()
            run(
                "docker",
                "run",
                "--rm",
                "--network",
                "container:" + sidecar,
                "--mount",
                f"type=bind,src={ROOT},dst=/workspace,readonly",
                "-e",
                "PIB_POSTGRES_DSN=postgresql://pii_migrator:test-migrator@postgres:5432/cloud_runtime_tests",
                "--entrypoint",
                "python",
                "pib-cloud-verify:integration",
                "-m",
                "pib.bootstrap.local_dev",
                "migrate",
            )
            output = run(
                "docker",
                "run",
                "--rm",
                "--network",
                "container:" + sidecar,
                "--mount",
                f"type=bind,src={ROOT},dst=/workspace,readonly",
                "-e",
                "PIB_TEST_POSTGRES_DSN=postgresql://pii_migrator:test-migrator@postgres:5432/cloud_runtime_tests",
                "-e",
                "PIB_TEST_DAPR=1",
                "-e",
                "PIB_TEST_DAPR_HOST=127.0.0.1",
                "-e",
                "PIB_DAPR_HTTP_URL=http://127.0.0.1:3500",
                "pib-cloud-verify:integration",
                "tests/runtime/test_product_workflow.py",
                "tests/runtime/test_dapr_runtime.py",
                "tests/runtime/test_recurring_fulfilment_workflow.py",
                "tests/integration/test_local_restore_gate.py",
                "tests/integration/test_research_financial_status.py",
                "-q",
                "-p",
                "no:cacheprovider",
            )
            print(output, flush=True)
            system_id = sql("SELECT system_identifier FROM pg_control_system()")
            sql(
                "CREATE TABLE public.cloud_backup_witness(value text); "
                "INSERT INTO public.cloud_backup_witness VALUES ('retained-synthetic-state')"
            )
            compose("stop", "--timeout", "60")
            for name in (backup_volume, restore_volume):
                run("docker", "volume", "create", "--label", "pib.cloud-test=" + project, name)

            def state(*arguments):
                return run(
                    "docker",
                    "run",
                    "--rm",
                    "--network",
                    "none",
                    "--user",
                    "0:0",
                    "--mount",
                    f"type=volume,src={volume},dst=/source",
                    "--mount",
                    f"type=volume,src={backup_volume},dst=/backup",
                    "--mount",
                    f"type=volume,src={restore_volume},dst=/restored",
                    "--mount",
                    f"type=bind,src={ROOT / 'src'},dst=/candidate,readonly",
                    "-e",
                    "PYTHONPATH=/candidate",
                    "--entrypoint",
                    "python",
                    runtime_image,
                    *arguments,
                )

            state(
                "-c",
                "from pathlib import Path; import os; "
                "p=Path('/backup/key'); p.write_bytes(os.urandom(32)); p.chmod(0o600)",
            )
            state(
                "-m",
                "pib.bootstrap.cloud_state",
                "backup",
                "--root",
                "/source",
                "--archive",
                "/backup/cold.pib",
                "--key",
                "/backup/key",
            )
            state(
                "-m",
                "pib.bootstrap.cloud_state",
                "restore",
                "--root",
                "/restored",
                "--archive",
                "/backup/cold.pib",
                "--key",
                "/backup/key",
            )
            state(
                "-c",
                "from pathlib import Path; import json; "
                "assert Path('/restored/RESTORE-QUARANTINED').is_file(); "
                "assert json.loads("
                "Path('/restored/knowledge-authority/authority.json').read_text())"
                "['status']=='INVALIDATED'; "
                "assert Path('/source/provider-key/master.key').read_bytes()=="
                "Path('/restored/provider-key/master.key').read_bytes(); "
                "assert (Path('/source/dapr-scheduler') / "
                "'default-dapr-scheduler-server-0/dapr-0.1/member/snap/db').read_bytes()=="
                "Path('/restored/dapr-scheduler/default-dapr-scheduler-server-0/dapr-0.1/member/snap/db').read_bytes()",
            )
            # Only PostgreSQL is started on the restored TEST copy. Serving and
            # workflow workers remain quarantined; no populated restore is certified.
            manifest["volumes"]["state"]["name"] = restore_volume
            config.write_text(json.dumps(manifest))
            compose("up", "-d", "--wait", "--no-deps", "postgres")
            assert sql("SELECT system_identifier FROM pg_control_system()") == system_id
            assert (
                sql("SELECT value FROM public.cloud_backup_witness") == "retained-synthetic-state"
            )
            print(
                "PASS: encrypted coupled cold backup, isolated PostgreSQL restore, "
                "exact scheduler/key bytes, knowledge quarantine retained",
                flush=True,
            )
        finally:
            compose("down", "--volumes", "--remove-orphans")
            # Only uniquely task-labelled volumes; never other project state.
            for name in (volume, backup_volume, restore_volume):
                inspected = subprocess.run(
                    ["docker", "volume", "inspect", name], capture_output=True, text=True
                )
                if inspected.returncode == 0:
                    info = json.loads(inspected.stdout)[0]
                    assert info["Labels"].get("pib.cloud-test") == project
                    run("docker", "volume", "rm", name)


if __name__ == "__main__":
    main()
