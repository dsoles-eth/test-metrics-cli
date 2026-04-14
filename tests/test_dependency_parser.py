import pytest
import sys
from unittest.mock import patch, MagicMock, mock_open
import dependency_parser

# Fixtures

@pytest.fixture
def mock_file_content():
    return """
import os
import sys
from test_utils.helpers import setup
from test_suite.a import test_a_func
"""

@pytest.fixture
def mock_import_data():
    return {
        "file_a.py": ["os", "test_suite.b"],
        "file_b.py": ["sys", "test_utils.helpers"],
        "file_c.py": ["file_a", "file_b"]
    }

@pytest.fixture
def mock_api_response():
    return {"status": "ok", "coverage": 85.5, "tests": 120}

@pytest.fixture
def mock_api_error():
    return {"status": "failed", "error": "NetworkTimeout"}

class TestParseImports:

    @patch('io.open', new_callable=mock_open, read_data="import os\nimport sys")
    def test_parse_imports_happy_path(self, mock_file, mock_file_content):
        result = dependency_parser.parse_imports("test_input.py", mock_file_content)
        assert isinstance(result, list)
        assert len(result) >= 2
        assert 'os' in result

    @patch('io.open', new_callable=mock_open, read_data="import os")
    def test_parse_imports_empty_content(self, mock_file, mock_file_content):
        result = dependency_parser.parse_imports("test_input.py", "")
        assert isinstance(result, list)
        assert len(result) == 0

    @patch('io.open', new_callable=mock_open, read_data="import invalid.module.name")
    def test_parse_imports_syntax_error(self, mock_file, mock_file_content):
        result = dependency_parser.parse_imports("test_input.py", mock_file_content)
        assert isinstance(result, list)
        assert any('invalid' in module for module in result)


class TestMapDependencies:

    @patch('os.path.exists')
    def test_map_dependencies_happy_path(self, mock_exists, mock_import_data):
        mock_exists.return_value = True
        result = dependency_parser.map_test_dependencies(mock_import_data)
        assert isinstance(result, dict)
        assert "file_a.py" in result

    @patch('os.path.exists')
    def test_map_dependencies_missing_source(self, mock_exists, mock_import_data):
        mock_exists.return_value = False
        with patch.object(dependency_parser, 'sys', return_value=MagicMock()):
            result = dependency_parser.map_test_dependencies(mock_import_data)
            assert isinstance(result, dict)

    @patch('os.path.exists')
    def test_map_dependencies_circular_dependency(self, mock_exists, mock_import_data):
        mock_exists.return_value = True
        circular_data = {
            "a.py": ["b.py"],
            "b.py": ["a.py"]
        }
        result = dependency_parser.map_test_dependencies(circular_data)
        # Should return without crashing, potentially detecting cycle
        assert isinstance(result, dict)


class TestDetermineOrder:

    @patch('os.path.exists')
    def test_determine_order_happy_path(self, mock_exists, mock_import_data):
        mock_exists.return_value = True
        graph = dependency_parser.map_test_dependencies(mock_import_data)
        result = dependency_parser.determine_execution_order(graph, ["file_c.py", "file_b.py"])
        assert isinstance(result, list)
        assert len(result) == len(mock_import_data)

    @patch('os.path.exists')
    def test_determine_order_independent_files(self, mock_exists, mock_import_data):
        mock_exists.return_value = True
        graph = dependency_parser.map_test_dependencies(mock_import_data)
        result = dependency_parser.determine_execution_order(graph, ["file_a.py"])
        assert isinstance(result, list)
        assert "file_a.py" in result

    @patch('os.path.exists')
    def test_determine_order_invalid_file(self, mock_exists, mock_import_data):
        mock_exists.return_value = True
        graph = dependency_parser.map_test_dependencies(mock_import_data)
        result = dependency_parser.determine_execution_order(graph, ["file_x.py"])
        assert isinstance(result, list)


class TestFetchMetrics:

    @patch('requests.post')
    def test_fetch_metrics_success(self, mock_post, mock_api_response):
        mock_post.return_value = MagicMock(status_code=200, json=lambda: mock_api_response)
        result = dependency_parser.fetch_test_metrics("repo_123")
        assert result["status"] == "ok"
        assert result["coverage"] == 85.5

    @patch('requests.post')
    def test_fetch_metrics_network_fail(self, mock_post, mock_api_error):
        mock_post.side_effect = Exception("NetworkError")
        with pytest.raises(Exception):
            dependency_parser.fetch_test_metrics("repo_123")

    @patch('requests.post')
    def test_fetch_metrics_api_error(self, mock_post, mock_api_error):
        mock_post.return_value = MagicMock(status_code=500, json=lambda: mock_api_error)
        with pytest.raises(dependency_parser.APIError):
            dependency_parser.fetch_test_metrics("repo_123")

# Run pytest if executed directly
if __name__ == "__main__":
    pytest.main([__file__, "-v"])