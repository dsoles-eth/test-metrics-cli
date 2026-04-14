import pytest
from unittest import mock
from health_check import check_docker, check_database, check_services, run_health_checks

@pytest.fixture
def mock_subprocess():
    with mock.patch('health_check.subprocess') as mock_sub:
        yield mock_sub

@pytest.fixture
def mock_db_connector():
    with mock.patch('health_check.db_connector') as mock_db:
        yield mock_db

@pytest.fixture
def mock_requests():
    with mock.patch('health_check.requests') as mock_req:
        yield mock_req

class TestCheckDocker:
    @mock.patch('health_check.subprocess')
    def test_check_docker_success(self, mock_subprocess):
        mock_subprocess.run.return_value.returncode = 0
        result = check_docker()
        assert result is True

    @mock.patch('health_check.subprocess')
    def test_check_docker_not_installed(self, mock_subprocess):
        mock_subprocess.run.side_effect = FileNotFoundError
        result = check_docker()
        assert result is False

    @mock.patch('health_check.subprocess')
    def test_check_docker_version_fail(self, mock_subprocess):
        mock_subprocess.run.return_value.returncode = 1
        result = check_docker()
        assert result is False

class TestCheckDatabase:
    @mock.patch('health_check.db_connector')
    def test_check_database_success(self, mock_db_connector):
        mock_db_connector.connect.return_value = mock.MagicMock()
        result = check_database('postgres://user:pass@localhost:5432/db')
        assert result is True

    @mock.patch('health_check.db_connector')
    def test_check_database_connection_refused(self, mock_db_connector):
        mock_db_connector.connect.side_effect = Exception('Connection refused')
        result = check_database('postgres://user:pass@localhost:5432/db')
        assert result is False

    @mock.patch('health_check.db_connector')
    def test_check_database_auth_failure(self, mock_db_connector):
        mock_db_connector.connect.side_effect = Exception('Authentication failed')
        result = check_database('postgres://user:pass@localhost:5432/db')
        assert result is False

class TestCheckServices:
    @mock.patch('health_check.requests')
    def test_check_services_all_up(self, mock_requests):
        mock_requests.get.return_value.status_code = 200
        result = check_services(['service-a', 'service-b'])
        assert result is True

    @mock.patch('health_check.requests')
    def test_check_services_one_down(self, mock_requests):
        mock_requests.get.return_value.status_code = 503
        result = check_services(['service-a', 'service-b'])
        assert result is False

    @mock.patch('health_check.requests')
    def test_check_services_timeout(self, mock_requests):
        import requests
        mock_requests.get.side_effect = requests.exceptions.Timeout
        result = check_services(['service-a'])
        assert result is False

class TestRunHealthChecks:
    @mock.patch('health_check.check_docker')
    @mock.patch('health_check.check_database')
    @mock.patch('health_check.check_services')
    def test_run_health_checks_all_pass(self, mock_services, mock_db, mock_docker):
        mock_docker.return_value = True
        mock_db.return_value = True
        mock_services.return_value = True
        result = run_health_checks()
        assert result['overall'] is True

    @mock.patch('health_check.check_docker')
    @mock.patch('health_check.check_database')
    @mock.patch('health_check.check_services')
    def test_run_health_checks_one_fail(self, mock_services, mock_db, mock_docker):
        mock_docker.return_value = True
        mock_db.return_value = False
        mock_services.return_value = True
        result = run_health_checks()
        assert result['overall'] is False

    @mock.patch('health_check.check_docker')
    @mock.patch('health_check.check_database')
    @mock.patch('health_check.check_services')
    def test_run_health_checks_all_fail(self, mock_services, mock_db, mock_docker):
        mock_docker.return_value = False
        mock_db.return_value = False
        mock_services.return_value = False
        result = run_health_checks()
        assert result['overall'] is False