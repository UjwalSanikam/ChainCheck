import json
import zipfile
import pytest
from scripts.research_handoff import page, verify_archive
from scripts.package_research import package


def test_source_page_displays_escaped_code_without_active_resources():
    result = page("<script>test</script>", "&lt;script&gt;untrusted source&lt;/script&gt;")
    assert "<title>&lt;script&gt;" in result
    assert "default-src 'none'" in result
    assert "<script>" not in result


def test_archive_verifier_rejects_path_escape_before_extracting(tmp_path):
    archive = tmp_path / "bad.zip"
    with zipfile.ZipFile(archive, "w") as z:
        z.writestr("../outside.txt", "test")
        z.writestr("PACKAGE_MANIFEST.json", json.dumps({"files": {"../outside.txt": "bad"}}))
    with pytest.raises(ValueError, match="escapes"):
        verify_archive(archive, tmp_path / "extract", tmp_path / "report.json")
    assert not (tmp_path / "outside.txt").exists()


def test_packaging_refuses_credential_named_files(tmp_path):
    (tmp_path / "research").mkdir()
    (tmp_path / "research/.env").write_text("TEST_ONLY=fixture")
    with pytest.raises(ValueError, match="credential-like"):
        package(tmp_path / "output.zip", root=tmp_path)
    assert not (tmp_path / "output.zip").exists()


def test_package_contains_development_configuration_and_omits_unselected_pdf(tmp_path):
    for name in ("requirements-dev.txt", "pyproject.toml"):
        (tmp_path / name).write_text("# test fixture\n")
    (tmp_path / "output/pdf").mkdir(parents=True)
    (tmp_path / "output/pdf/main.pdf").write_bytes(b"old test-only PDF")
    package(tmp_path / "release.zip", root=tmp_path)
    with zipfile.ZipFile(tmp_path / "release.zip") as archive:
        assert {"requirements-dev.txt", "pyproject.toml"} <= set(archive.namelist())
        assert "output/pdf/main.pdf" not in archive.namelist()
        manifest = json.loads(archive.read("PACKAGE_MANIFEST.json"))
        assert manifest["audience"] == "OWNER_AND_SUPERVISOR_REVIEW_ONLY"


def test_selected_manuscript_cannot_escape_package_root(tmp_path):
    project = tmp_path / "project"
    project.mkdir()
    outside = tmp_path / "outside.pdf"
    outside.write_bytes(b"test fixture")
    with pytest.raises(ValueError, match="escapes"):
        package(project / "release.zip", root=project, manuscript_pdf=outside)
    assert not (project / "release.zip").exists()
