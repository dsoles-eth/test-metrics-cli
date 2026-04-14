import pytest
from unittest.mock import patch, MagicMock
from optimization_engine import calculate_execution_order, fetch_test_metadata, validate_dependency_graph, estimate_feedback_time

@pytest.fixture
def sample_test_cases():
    return ["test_auth_01", "test_auth_02", "test_db_01", "test_ui_01"]

@pytest.fixture
def sample_dependencies():
    return {
        "test_auth_01": [],
        "test_auth_02": ["test_auth_01"],
        "test_db_01": [],
        "test_ui_01": ["test_auth_02", "test_db_01"]
    }

@pytest.fixture
def sample_durations():
    return {
        "test_auth_01": 10,
        "test_auth_02": 15,
        "test_db_01": 20,
        "test_ui_01": 5
    }

class TestCalculateExecutionOrder:
    @patch("optimization_engine.validate_dependency_graph")
    def test_order_dependencies_correctly(self, mock_validate, sample_test_cases, sample_dependencies):
        mock_validate.return_value = True
        order = calculate_execution_order(sample_test_cases, sample_dependencies)
        assert "test_auth_01" in order
        assert order.index("test_auth_01") < order.index("test_auth_02")
        assert order.index("test_db_01") < order.index("test_ui_01")

    @patch("optimization_engine.validate_dependency_graph")
    def test_handles_cycle_exception(self, mock_validate, sample_dependencies):
        mock_validate.side_effect = Exception("Cycle detected")
        with pytest.raises(Exception, match="Cycle detected"):
            calculate_execution_order([], sample_dependencies)

    def test_handles_empty_input(self, sample_test_cases):
        result = calculate_execution_order([], {})
        assert result == []
        
        result = calculate_execution_order(["test_1"], {})
        assert result == ["test_1"]

class TestFetchTestMetadata:
    @patch("optimization_engine.requests.get")
    def test_retrieves_durations_successfully(self, mock_get, sample_test_cases):
        mock_response = MagicMock()
        mock_response.json.return_value = {"test_auth_01": 10, "test_db_01": 20}
        mock_get.return_value = mock_response
        
        metadata = fetch_test_metadata(sample_test_cases[:2])
        assert metadata["test_auth_01"] == 10
        assert metadata["test_db_01"] == 20

    @patch("optimization_engine.requests.get")
    def test_handles_api_exception(self, mock_get, sample_test_cases):
        mock_get.side_effect = Exception("Connection Error")
        with pytest.raises(Exception, match="Connection Error"):
            fetch_test_metadata(sample_test_cases)

    @patch("optimization_engine.requests.get")
    def test_handles_empty_response(self, mock_get, sample_test_cases):
        mock