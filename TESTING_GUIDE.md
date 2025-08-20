# Potensi Market API Testing Guide

## Overview

This guide provides comprehensive instructions for testing the Potensi Market API, including unit tests, integration tests, and coverage reporting.

## Quick Start

### 1. Setup Test Environment

```bash
# On Windows
setup_tests.bat

# On Unix/Linux/Mac
chmod +x run_tests.py
pip install -r requirements_updated.txt
```

### 2. Run Tests

#### Run All Tests

```bash
python run_tests.py
```

#### Run with Coverage

```bash
python run_tests.py --coverage
```

#### Run with HTML Report

```bash
python run_tests.py --html
```

#### Run Specific Test

```bash
python run_tests.py --test tests.test_api_endpoints.TestAPIEndpoints.test_health_check
```

#### Run with Pytest

```bash
pytest
pytest -v
pytest --cov=app tests/
```

## Test Structure

```
tests/
├── test_api_endpoints.py      # API endpoint tests
├── test_prediction_models.py  # ML model tests
├── test_feature_engineering.py # Feature engineering tests
├── test_model_evaluation.py   # Model evaluation tests
├── fixtures/                  # Test data fixtures
└── helpers/                   # Test utilities
```

## Test Categories

### 1. Unit Tests

- Test individual functions and methods
- Fast execution
- No external dependencies
- Located in individual test files

### 2. Integration Tests

- Test API endpoints with database
- Test model predictions
- Test file upload/download
- Located in `test_api_endpoints.py`

### 3. Smoke Tests

- Basic health checks
- Critical path testing
- Quick validation after deployment

## Writing Tests

### Basic Test Structure

```python
import unittest
from app.api_endpoints import app

class TestAPIEndpoints(unittest.TestCase):
    def setUp(self):
        self.app = app.test_client()
        self.app.testing = True

    def test_health_check(self):
        response = self.app.get('/api/health')
        self.assertEqual(response.status_code, 200)
        self.assertIn('healthy', response.json['status'])
```

### Using Fixtures

```python
import json
from tests.helpers.fixtures import load_test_data

class TestPredictionEndpoint(unittest.TestCase):
    def test_prediction_with_valid_data(self):
        test_data = load_test_data('valid_student_data.json')
        response = self.app.post('/api/predict', json=test_data)
        self.assertEqual(response.status_code, 200)
```

## Coverage Reports

### HTML Coverage Report

- Location: `htmlcov/index.html`
- Shows line-by-line coverage
- Highlights uncovered code

### XML Coverage Report

- Location: `coverage.xml`
- Used for CI/CD integration
- Compatible with most CI tools

### Console Coverage Report

- Shows percentage coverage
- Lists missing lines
- Quick overview in terminal

## Test Data

### Fixtures Location

- `tests/fixtures/`
- JSON files with sample data
- Configurable test scenarios

### Environment Variables

```bash
# Test database
TEST_DATABASE_URL=sqlite:///test_potensi_market.db

# Test configuration
FLASK_ENV=testing
FLASK_DEBUG=False
```

## CI/CD Integration

### GitHub Actions Example

```yaml
name: Run Tests
on: [push, pull_request]
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v2
      - name: Set up Python
        uses: actions/setup-python@v2
        with:
          python-version: 3.8
      - name: Install dependencies
        run: pip install -r requirements_updated.txt
      - name: Run tests
        run: python run_tests.py --coverage
      - name: Upload coverage
        uses: codecov/codecov-action@v1
```

## Troubleshooting

### Common Issues

1. **Import Errors**

   - Ensure virtual environment is activated
   - Check PYTHONPATH includes project root

2. **Database Connection Errors**

   - Use test database configuration
   - Ensure database is initialized

3. **Permission Errors**
   - Run as administrator (Windows)
   - Check file permissions (Unix/Linux)

### Debug Mode

```bash
# Run with debug output
python -m pytest -v -s

# Run specific test with debug
python -m pytest tests/test_api_endpoints.py::TestAPIEndpoints::test_health_check -v -s
```

## Performance Testing

### Load Testing

```bash
# Install locust
pip install locust

# Run load tests
locust -f tests/load_tests.py --host=http://localhost:5000
```

### Memory Profiling

```bash
# Install memory profiler
pip install memory-profiler

# Profile memory usage
python -m memory_profiler app.py
```

## Best Practices

1. **Test Independence**

   - Each test should be independent
   - Use setup/teardown methods
   - Clean up test data

2. **Test Naming**

   - Use descriptive test names
   - Follow pattern: test*<what>*<when>\_<expected>

3. **Test Data**

   - Use fixtures for complex data
   - Keep test data minimal
   - Avoid hard-coded values

4. **Assertions**
   - Use specific assertions
   - Check both success and failure cases
   - Verify error messages

## Additional Resources

- [Pytest Documentation](https://docs.pytest.org/)
- [Coverage.py Documentation](https://coverage.readthedocs.io/)
- [Flask Testing Guide](https://flask.palletsprojects.com/en/2.0.x/testing/)
- [Python unittest Documentation](https://docs.python.org/3/library/unittest.html)
