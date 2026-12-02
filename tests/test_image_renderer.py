"""The optional Grafana image renderer overlay (docker-compose.renderer.yaml)."""

import re
import unittest
from pathlib import Path

import yaml


PROJECT_DIR = Path(__file__).resolve().parents[1]
BASE = PROJECT_DIR / "docker-compose.yaml"
OVERLAY = PROJECT_DIR / "docker-compose.renderer.yaml"
ENABLE_LINE = "COMPOSE_FILE=docker-compose.yaml:docker-compose.renderer.yaml"
REQUIRED_TOKEN = re.compile(r"^\$\{GRAFANA_RENDERER_TOKEN:\?[^}]+\}$")


class ImageRendererOverlayTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base = yaml.safe_load(BASE.read_text(encoding="utf-8"))
        cls.overlay = yaml.safe_load(OVERLAY.read_text(encoding="utf-8"))

    def test_base_stack_does_not_include_the_renderer(self):
        self.assertNotIn("renderer", self.base["services"])
        self.assertFalse(any(key.startswith("GF_RENDERING_") for key in self.base["services"]["grafana"]["environment"]))

    def test_renderer_is_built_from_a_pinned_image_and_publishes_no_port(self):
        renderer = self.overlay["services"]["renderer"]
        self.assertEqual(renderer["build"], "./renderer")
        self.assertNotIn("image", renderer)
        self.assertNotIn("ports", renderer)
        self.assertEqual(renderer["restart"], "unless-stopped")

    def test_renderer_image_upgrades_chromium_and_drops_root(self):
        """The upstream image lags Debian's Chromium security fixes."""
        dockerfile = (PROJECT_DIR / "renderer" / "Dockerfile").read_text(encoding="utf-8")
        instructions = [line.strip() for line in dockerfile.splitlines() if line.strip() and not line.lstrip().startswith("#")]
        self.assertRegex(instructions[0], r"^FROM grafana/grafana-image-renderer:v\d+\.\d+\.\d+$")
        self.assertIn("apt-get upgrade -y --no-install-recommends", dockerfile)
        self.assertIn("rm -rf /var/lib/apt/lists/*", dockerfile)
        self.assertEqual(instructions[-1], "USER 65532")

    def test_token_is_required_on_both_sides(self):
        """The renderer's built-in default token is "-": a missing token must stop Compose."""
        renderer = self.overlay["services"]["renderer"]["environment"]
        grafana = self.overlay["services"]["grafana"]["environment"]
        self.assertRegex(renderer["AUTH_TOKEN"], REQUIRED_TOKEN)
        self.assertRegex(grafana["GF_RENDERING_RENDERER_TOKEN"], REQUIRED_TOKEN)

    def test_grafana_and_renderer_talk_over_the_compose_network(self):
        grafana = self.overlay["services"]["grafana"]["environment"]
        self.assertEqual(grafana["GF_RENDERING_SERVER_URL"], "http://renderer:8081/render")
        self.assertEqual(grafana["GF_RENDERING_CALLBACK_URL"], "http://grafana:3000/")
        self.assertEqual(set(self.overlay["services"]), {"renderer", "grafana"})

    def test_enable_instructions_match_the_files(self):
        for path in (OVERLAY, PROJECT_DIR / ".env.example", PROJECT_DIR / "README.md"):
            with self.subTest(file=path.name):
                self.assertIn(ENABLE_LINE, path.read_text(encoding="utf-8"))
        example = (PROJECT_DIR / ".env.example").read_text(encoding="utf-8")
        # Disabled by default: the example only carries commented-out lines.
        self.assertIn("#" + ENABLE_LINE, example)
        self.assertNotRegex(example, r"(?m)^COMPOSE_FILE=")

    def test_dependabot_bumps_the_renderer_base_image(self):
        config = yaml.safe_load((PROJECT_DIR / ".github" / "dependabot.yml").read_text(encoding="utf-8"))
        watched = {(item["package-ecosystem"], item["directory"]) for item in config["updates"]}
        self.assertIn(("docker", "/renderer"), watched)


if __name__ == "__main__":
    unittest.main()
