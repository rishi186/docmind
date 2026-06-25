import sys
import os
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from src.security import (
    sanitize_collection_name,
    sanitize_filename,
    validate_file_extension,
    validate_file_size,
    validate_file_count,
    validate_file_path,
    escape_html,
    validate_test_questions_path,
)


class TestSanitizeCollectionName:
    def test_valid_name(self):
        assert sanitize_collection_name("my_collection") == "my_collection"

    def test_valid_with_hyphen(self):
        assert sanitize_collection_name("my-collection") == "my-collection"

    def test_valid_alphanumeric(self):
        assert sanitize_collection_name("collection123") == "collection123"

    def test_empty_raises(self):
        with pytest.raises(ValueError, match="empty"):
            sanitize_collection_name("")

    def test_whitespace_only_raises(self):
        with pytest.raises(ValueError):
            sanitize_collection_name("   ")

    def test_path_traversal_raises(self):
        with pytest.raises(ValueError):
            sanitize_collection_name("../etc/passwd")

    def test_slash_raises(self):
        with pytest.raises(ValueError):
            sanitize_collection_name("foo/bar")

    def test_backslash_raises(self):
        with pytest.raises(ValueError):
            sanitize_collection_name("foo\\bar")

    def test_dot_dot_raises(self):
        with pytest.raises(ValueError):
            sanitize_collection_name("foo..bar")

    def test_too_long_raises(self):
        with pytest.raises(ValueError, match="too long"):
            sanitize_collection_name("a" * 65)

    def test_special_chars_raise(self):
        with pytest.raises(ValueError):
            sanitize_collection_name("collection!@#")

    def test_starts_with_underscore_raises(self):
        with pytest.raises(ValueError):
            sanitize_collection_name("_collection")

    def test_starts_with_hyphen_raises(self):
        with pytest.raises(ValueError):
            sanitize_collection_name("-collection")


class TestSanitizeFilename:
    def test_simple_filename(self):
        assert sanitize_filename("doc.pdf") == "doc.pdf"

    def test_path_traversal_stripped(self):
        result = sanitize_filename("../../../etc/passwd")
        assert result == "passwd"

    def test_windows_path_traversal(self):
        result = sanitize_filename("..\\..\\windows\\system32")
        assert result == "system32"

    def test_empty_raises(self):
        with pytest.raises(ValueError):
            sanitize_filename("")

    def test_just_slashes_raises(self):
        with pytest.raises(ValueError):
            sanitize_filename("/")


class TestValidateFileExtension:
    def test_allowed_pdf(self):
        assert validate_file_extension("doc.pdf") == ".pdf"

    def test_allowed_docx(self):
        assert validate_file_extension("doc.docx") == ".docx"

    def test_allowed_txt(self):
        assert validate_file_extension("doc.txt") == ".txt"

    def test_allowed_md(self):
        assert validate_file_extension("doc.md") == ".md"

    def test_disallowed_exe(self):
        with pytest.raises(ValueError, match="not allowed"):
            validate_file_extension("malware.exe")

    def test_disallowed_py(self):
        with pytest.raises(ValueError):
            validate_file_extension("script.py")

    def test_case_insensitive(self):
        assert validate_file_extension("doc.PDF") == ".pdf"


class TestValidateFileSize:
    def test_small_file_ok(self):
        validate_file_size(b"hello")

    def test_empty_ok(self):
        validate_file_size(b"")

    def test_too_large_raises(self):
        large = b"\x00" * (51 * 1024 * 1024)
        with pytest.raises(ValueError, match="too large"):
            validate_file_size(large)


class TestValidateFileCount:
    def test_zero_ok(self):
        validate_file_count(0)

    def test_within_limit(self):
        validate_file_count(10)

    def test_exceeds_limit(self):
        with pytest.raises(ValueError, match="Too many"):
            validate_file_count(21)


class TestEscapeHtml:
    def test_plain_text(self):
        assert escape_html("hello") == "hello"

    def test_script_tag(self):
        assert escape_html("<script>alert(1)</script>") == "&lt;script&gt;alert(1)&lt;/script&gt;"

    def test_quotes(self):
        assert escape_html('"hello"') == "&quot;hello&quot;"

    def test_single_quotes(self):
        assert escape_html("'hello'") == "&#x27;hello&#x27;"

    def test_none(self):
        assert escape_html(None) == ""

    def test_ampersand(self):
        assert escape_html("a & b") == "a &amp; b"


class TestValidateTestQuestionsPath:
    def test_valid_relative(self):
        assert validate_test_questions_path("data/test.json") == "data/test.json"

    def test_absolute_raises(self):
        with pytest.raises(ValueError):
            validate_test_questions_path("/etc/passwd")

    def test_dotdot_raises(self):
        with pytest.raises(ValueError):
            validate_test_questions_path("../etc/passwd")

    def test_empty_raises(self):
        with pytest.raises(ValueError):
            validate_test_questions_path("")


class TestValidateFilePath:
    def test_within_base(self):
        result = validate_file_path("/app/data/file.txt", "/app")
        assert result == os.path.abspath("/app/data/file.txt")

    def test_outside_base_raises(self):
        with pytest.raises(ValueError, match="outside"):
            validate_file_path("/etc/passwd", "/app")


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
