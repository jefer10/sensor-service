import tempfile
import unittest
from pathlib import Path

from prepare_site import MD, heading_id, markdown_link, validate_publication
from collections import Counter


class PortalPreparationTest(unittest.TestCase):
    def test_raw_html_is_escaped_and_unsafe_url_is_not_a_link(self):
        content = MD.render("<script>alert(1)</script>\n\n[x](javascript:alert(1))")
        self.assertIn("&lt;script&gt;", content)
        self.assertNotIn("<script", content)
        self.assertNotIn("href=", content)

    def test_relative_markdown_link_uses_public_representation_and_preserves_anchor(self):
        url = markdown_link(
            "../kubernetes.md#pruebas", "docs/adr/ADR-004.md", "adr/ADR-004.html",
            {"docs/kubernetes.md": "guias/kubernetes.html"}, set(),
        )
        self.assertEqual("../guias/kubernetes.html#pruebas", url)

    def test_document_heading_ids_support_accents_and_duplicate_headings(self):
        counts = Counter()
        self.assertEqual("operación-local", heading_id("Operación local", counts))
        self.assertEqual("operación-local-1", heading_id("Operación local", counts))

    def test_publication_rejects_unknown_files(self):
        with tempfile.TemporaryDirectory() as directory:
            site = Path(directory)
            (site / ".env").touch()
            with self.assertRaisesRegex(ValueError, "lista permitida"):
                validate_publication(site, set())

    def test_publication_rejects_personal_paths(self):
        with tempfile.TemporaryDirectory() as directory:
            site = Path(directory)
            (site / "guide.html").write_text("C:/Users/example/notes", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "ruta local de usuario"):
                validate_publication(site, {"guide.html"})

    def test_publication_rejects_missing_fragments_and_external_scripts(self):
        with tempfile.TemporaryDirectory() as directory:
            site = Path(directory)
            page = site / "index.html"
            for html, error in (
                ('<a href="#missing">Broken</a>', "Ancla rota"),
                ('<script src="https://example.org/app.js"></script>', "Recurso externo"),
            ):
                with self.subTest(error=error):
                    page.write_text(html, encoding="utf-8")
                    with self.assertRaisesRegex(ValueError, error):
                        validate_publication(site, {"index.html"})
