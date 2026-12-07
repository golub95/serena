import os
from pathlib import Path

import pytest

from solidlsp import SolidLanguageServer
from solidlsp.language_servers.al_language_server import ALLanguageServer
from solidlsp.ls_config import LanguageServerId
from test.conftest import language_server_tests_enabled, start_ls_context

pytestmark = [pytest.mark.al, pytest.mark.skipif(not language_server_tests_enabled(LanguageServerId.AL), reason="AL tests are disabled")]

MULTI_APP_REPO = Path(__file__).parents[2] / "resources" / "repos" / "al" / "multi_app_repo"
BASE_MGT_FILE = os.path.join("Base", "src", "BaseMgt.Codeunit.al")
BASE_SETUP_FILE = os.path.join("Base", "src", "BaseSetup.Codeunit.al")
OTHER_FILE = os.path.join("Other", "src", "Other.Codeunit.al")


def _find_position(language_server: SolidLanguageServer, relative_path: str, line_fragment: str, identifier: str) -> tuple[int, int]:
    """
    :return: the 0-based (line, column) of the identifier in the first line containing line_fragment
    """
    lines = language_server.retrieve_full_file_content(relative_path).splitlines()
    for line_no, line in enumerate(lines):
        if line_fragment in line:
            return line_no, line.index(identifier, line.index(line_fragment))
    raise AssertionError(f"{line_fragment!r} not found in {relative_path}")


def _relative_folder(path: str) -> str:
    return Path(path).resolve().relative_to(MULTI_APP_REPO.resolve()).as_posix()


class TestALMultiApp:
    """
    Tests for repositories containing several AL projects (apps), none of which is at the repository root.
    """

    def test_projects_are_found_in_subfolders_and_largest_is_activated(self) -> None:
        with start_ls_context(LanguageServerId.AL, repo_path=str(MULTI_APP_REPO)) as ls:
            assert isinstance(ls, ALLanguageServer)
            assert [_relative_folder(folder) for folder in ls._al_project_folders] == ["Base", "Consumer", "Other"]
            assert _relative_folder(ls._al_active_project_folder) == "Base"  # the project with the most AL files

            # symbols are resolved within the active project
            call_line, call_col = _find_position(ls, BASE_MGT_FILE, "exit(Helper", "Helper")
            decl_line, _ = _find_position(ls, BASE_MGT_FILE, "local procedure Helper", "Helper")
            definitions = ls.request_definition(BASE_MGT_FILE, call_line, call_col)
            assert [(d["relativePath"], d["range"]["start"]["line"]) for d in definitions] == [(BASE_MGT_FILE, decl_line)]

            foo_line, foo_col = _find_position(ls, BASE_MGT_FILE, "procedure Foo", "Foo")
            usage_line, _ = _find_position(ls, BASE_SETUP_FILE, "BaseMgt.Foo()", "Foo")
            references = ls.request_references(BASE_MGT_FILE, foo_line, foo_col)
            assert [(r["relativePath"], r["range"]["start"]["line"]) for r in references] == [(BASE_SETUP_FILE, usage_line)]

    def test_project_of_requested_file_is_activated(self) -> None:
        """The AL LS only answers requests for the active project, so the project of the requested file must be activated."""
        with start_ls_context(LanguageServerId.AL, repo_path=str(MULTI_APP_REPO)) as ls:
            assert isinstance(ls, ALLanguageServer)
            assert _relative_folder(ls._al_active_project_folder) == "Base"

            root_symbols = ls.request_document_symbols(OTHER_FILE).get_all_symbols_and_roots()[1]
            assert [symbol["name"] for symbol in root_symbols] == ["Other"]
            assert _relative_folder(ls._al_active_project_folder) == "Other"

            call_line, call_col = _find_position(ls, OTHER_FILE, "exit(Qux", "Qux")
            decl_line, _ = _find_position(ls, OTHER_FILE, "local procedure Qux", "Qux")
            definitions = ls.request_definition(OTHER_FILE, call_line, call_col)
            assert [(d["relativePath"], d["range"]["start"]["line"]) for d in definitions] == [(OTHER_FILE, decl_line)]

            # and back
            call_line, call_col = _find_position(ls, BASE_MGT_FILE, "exit(Helper", "Helper")
            decl_line, _ = _find_position(ls, BASE_MGT_FILE, "local procedure Helper", "Helper")
            definitions = ls.request_definition(BASE_MGT_FILE, call_line, call_col)
            assert [(d["relativePath"], d["range"]["start"]["line"]) for d in definitions] == [(BASE_MGT_FILE, decl_line)]
            assert _relative_folder(ls._al_active_project_folder) == "Base"

    def test_configured_active_project(self) -> None:
        with start_ls_context(
            LanguageServerId.AL, repo_path=str(MULTI_APP_REPO), ls_specific_settings={LanguageServerId.AL: {"active_project": "Other"}}
        ) as ls:
            assert isinstance(ls, ALLanguageServer)
            assert _relative_folder(ls._al_active_project_folder) == "Other"

            call_line, call_col = _find_position(ls, OTHER_FILE, "exit(Qux", "Qux")
            decl_line, _ = _find_position(ls, OTHER_FILE, "local procedure Qux", "Qux")
            definitions = ls.request_definition(OTHER_FILE, call_line, call_col)
            assert [(d["relativePath"], d["range"]["start"]["line"]) for d in definitions] == [(OTHER_FILE, decl_line)]

            diagnostics = ls.request_text_document_diagnostics(OTHER_FILE, min_severity=1)
            assert any("UndeclaredInOther" in d["message"] for d in diagnostics), diagnostics
