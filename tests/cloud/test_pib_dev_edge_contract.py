"""Offline structural safety checks for the optional pib-dev edge scaffold.

These tests do not replace a Caddy parser, a Docker build, browser HTTPS tests,
a live IAM review, or an approved deployed access-control assessment.
"""

import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
EDGE = ROOT / "infra" / "cloud" / "pib-dev"


class PibDevCloudEdgeContract(unittest.TestCase):
    def read(self, filename: str) -> str:
        return (EDGE / filename).read_text(encoding="utf-8")

    def test_name_and_explicit_opt_in(self) -> None:
        compose = self.read("compose.edge.yaml")
        self.assertIn("name: pib-dev", compose)
        self.assertEqual(compose.count('profiles: ["release-candidate"]'), 2)
        self.assertIn("ip_range: 172.30.156.8/29", compose)
        self.assertIn("PIB_DEV_IMAGE_TAG:?", compose)
        self.assertIn("PIB_DEV_DATA_ROOT:?", compose)

    def test_public_edge_does_not_expose_direct_auth_or_runtime(self) -> None:
        consumer = self.read("Caddyfile.consumer")
        self.assertIn("pib-dev.suyogjoshi.com", consumer)
        self.assertIn("@browser path /browser/*", consumer)
        self.assertIn("reverse_proxy pib-runtime:8000", consumer)
        self.assertIn("header_up X-Forwarded-Proto https", consumer)
        self.assertIn("(?i)^/(?:api|auth|me|v0[.]1|admin|healthz|metrics|debug)", consumer)
        self.assertIn('respond "Not found" 404', consumer)
        self.assertNotIn("reverse_proxy https://api-dev.suyogjoshi.com", consumer)
        self.assertIn('Cache-Control "private, no-store"', consumer)

    def test_private_admin_has_loopback_only_host_binding(self) -> None:
        compose = self.read("compose.edge.yaml")
        admin = self.read("Caddyfile.admin")
        self.assertIn('"127.0.0.1:18080:8080"', compose)
        self.assertIn(":8080 {", admin)
        self.assertIn("@api path /api/*", admin)
        self.assertIn("https://api-dev.suyogjoshi.com", admin)
        self.assertIn("(?i)^/(?:browser|v0[.]1|healthz|metrics|debug)", admin)

    def test_unified_source_and_distinct_ingress_builds(self) -> None:
        compose = self.read("compose.edge.yaml")
        dockerfile = self.read("Dockerfile.frontend")
        self.assertEqual(compose.count("dockerfile: infra/cloud/pib-dev/Dockerfile.frontend"), 2)
        self.assertIn("PIB_FRONTEND_PROFILE: browser", compose)
        self.assertIn("PIB_FRONTEND_PROFILE: production", compose)
        self.assertIn("COPY pib-app/ ./", dockerfile)
        self.assertIn("npm run build:browser", dockerfile)
        self.assertIn("npm run build -- --mode academic", dockerfile)
        self.assertNotIn("npm run dev", dockerfile)

    def test_academic_edge_rewrites_legacy_urls_before_same_origin_redirect(self) -> None:
        academic = self.read("Caddyfile.academic")
        self.assertIn("@legacyDemo path /demo /demo/*", academic)
        self.assertRegex(
            academic,
            r"handle @legacyDemo \{\s+route \{\s+uri strip_prefix /demo\s+"
            r"redir https://\{\$ACADEMIC_HOST\}\{uri\} 308",
        )

    def test_certificate_data_requires_preexisting_persistent_mount(self) -> None:
        compose = self.read("compose.edge.yaml")
        self.assertIn("target: /data", compose)
        self.assertIn("target: /config", compose)
        self.assertEqual(compose.count("create_host_path: false"), 2)
        self.assertNotIn('"80:80"', compose)
        self.assertIn('"443:443"', compose)


if __name__ == "__main__":
    unittest.main()
