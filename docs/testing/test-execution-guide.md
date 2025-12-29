# Test Execution Guide - Email RAG Bot

## Overview

This guide provides step-by-step instructions for executing tests across all categories for the Email RAG Bot project.

## Prerequisites

### Backend Testing Prerequisites

```bash
# Navigate to backend directory
cd backend

# Create virtual environment (if not exists)
python -m venv venv

# Activate virtual environment
# On Windows:
venv\Scripts\activate
# On Linux/Mac:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Install test dependencies
pip install pytest pytest-asyncio pytest-cov pytest-mock httpx
```

### Frontend Testing Prerequisites

```bash
# Navigate to frontend directory
cd frontend

# Install dependencies
npm install

# Install test dependencies
npm install --save-dev vitest @testing-library/react @testing-library/jest-dom @testing-library/user-event @playwright/test
```

### E2E Testing Prerequisites

```bash
# Install Playwright browsers
cd frontend
npx playwright install --with-deps

# Or install specific browsers
npx playwright install chromium
npx playwright install firefox
npx playwright install webkit
```

### Performance Testing Prerequisites

```bash
# Install Locust
pip install locust

# Or install via pip
pip install locust[gevent]
```

### Security Testing Prerequisites

```bash
# Install security tools
pip install bandit safety

# Install OWASP ZAP (optional)
# Download from https://www.zaproxy.org/download/
```

### Accessibility Testing Prerequisites

```bash
# Install Playwright with accessibility
cd frontend
npm install --save-dev @axe-core/playwright
```

## Test Execution

### 1. Backend Unit Tests (P7-T1)

#### Running All Unit Tests

```bash
cd backend
pytest tests/ -v
```

#### Running with Coverage

```bash
cd backend
pytest tests/ --cov=app --cov-report=html --cov-report=term
```

#### Running Specific Test File

```bash
cd backend
pytest tests/test_email_services.py -v
pytest tests/test_query_services.py -v
pytest tests/test_rag_pipeline.py -v
pytest tests/test_report_services.py -v
```

#### Running Specific Test

```bash
cd backend
pytest tests/test_email_services.py::TestGmailService::test_get_authorization_url -v
```

#### Running in Parallel

```bash
cd backend
pytest tests/ -n auto -v
```

#### Viewing Coverage Report

```bash
# Open HTML coverage report
open htmlcov/index.html

# Or open in browser
start htmlcov/index.html
```

#### Expected Results

- All tests should pass
- Coverage should be 80%+
- No critical failures

### 2. Backend Integration Tests (P7-T2)

#### Running All Integration Tests

```bash
cd backend
pytest tests/integration/ -v -m integration
```

#### Running with Database

```bash
cd backend
# Set test database URL
export DATABASE_URL=sqlite:///test.db

pytest tests/integration/ -v
```

#### Running with Redis

```bash
# Start Redis (if not running)
redis-server --port 6379

# Run tests
pytest tests/integration/test_redis_caching.py -v
```

#### Running with ChromaDB

```bash
# Start ChromaDB (if not running)
chroma-server --host localhost --port 8000

# Run tests
pytest tests/integration/test_chromadb_operations.py -v
```

#### Expected Results

- API endpoints should respond correctly
- Database operations should persist data
- Redis caching should work as expected
- ChromaDB operations should store/retrieve vectors

### 3. Frontend Unit Tests (P7-T3)

#### Running All Unit Tests

```bash
cd frontend
npm test
```

#### Running with Coverage

```bash
cd frontend
npm test -- --coverage
```

#### Running Specific Test File

```bash
cd frontend
npm test Button.test.tsx
npm test Card.test.tsx
npm test Input.test.tsx
npm test Modal.test.tsx
```

#### Running Specific Test

```bash
cd frontend
npm test Button.test.tsx -t "renders button with text"
```

#### Running in Watch Mode

```bash
cd frontend
npm test -- --watch
```

#### Viewing Coverage Report

```bash
# Open coverage report
open coverage/index.html

# Or generate terminal report
npm test -- --coverage -- --coverageReporters=text-summary
```

#### Expected Results

- All components should render correctly
- User interactions should work as expected
- State management should function properly
- Coverage should be 80%+

### 4. Frontend Integration Tests (P7-T4)

#### Running All Integration Tests

```bash
cd frontend
npm test integration/
```

#### Running with Mock API

```bash
cd frontend
# Tests use mocked API by default
npm test integration/api.test.tsx
```

#### Expected Results

- API client should make correct requests
- Authentication flow should work
- Error handling should be proper
- Loading states should display correctly

### 5. End-to-End Tests (P7-T5)

#### Starting Application

```bash
# Start backend server
cd backend
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# Start frontend server (new terminal)
cd frontend
npm run dev
```

#### Running All E2E Tests

```bash
cd frontend
npx playwright test
```

#### Running Specific Test File

```bash
cd frontend
npx playwright test login.spec.ts
npx playwright test query.spec.ts
npx playwright test reports.spec.ts
```

#### Running with UI Mode

```bash
cd frontend
npx playwright test --ui
```

#### Running Headless

```bash
cd frontend
npx playwright test --headed=false
```

#### Running on Specific Browser

```bash
cd frontend
npx playwright test --project=chromium
npx playwright test --project=firefox
npx playwright test --project=webkit
```

#### Viewing Test Report

```bash
# Open HTML report
open playwright-report/index.html

# Or view in browser
start playwright-report/index.html
```

#### Recording Video

```bash
# Run with video recording
npx playwright test --video=on

# Videos saved to test-results/
```

#### Taking Screenshots on Failure

```bash
# Run with screenshots
npx playwright test --screenshot=only-on-failure

# Screenshots saved to test-results/
```

#### Expected Results

- All user flows should complete successfully
- No critical failures
- Application should be stable

### 6. Performance Testing (P7-T6)

#### Running Locust Tests

```bash
cd tests/performance

# Run with default settings
locust -f locustfile.py

# Run with specific user count
locust -f locustfile.py -u 100 -r 10 -t 60s

# Run with spawn rate
locust -f locustfile.py -u 100 --spawn-rate 10

# Run with web UI
locust -f locustfile.py --host=http://localhost:8000 --web-host=0.0.0.0 --web-port=8089
```

#### Locust Web UI

1. Open browser to `http://localhost:8089`
2. Configure test parameters:
   - Number of users
   - Spawn rate
   - Test duration
   - Host URL
3. Click "Start swarming"
4. Monitor results in real-time

#### Performance Metrics to Monitor

- **Response Time**: Average, median, p95, p99
- **Requests per Second (RPS)**: Throughput
- **Failure Rate**: Percentage of failed requests
- **Response Size**: Average response size

#### Performance Targets

| Metric | Target |
|---------|--------|
| Average Response Time | < 500ms |
| p95 Response Time | < 1000ms |
| Failure Rate | < 1% |
| RPS | > 100 (for 100 users) |

#### Analyzing Results

```bash
# View Locust statistics
# Available in web UI or terminal output

# Key metrics to check:
# - Average response time
# - 95th percentile response time
# - Requests/second
# - Failure rate
```

#### Expected Results

- System should handle expected load
- Response times should be within targets
- No memory leaks or crashes

### 7. Security Testing (P7-T7)

#### Running Security Tests

```bash
cd backend
pytest ../tests/security/ -v
```

#### Running Specific Security Tests

```bash
cd backend
pytest ../tests/security/test_authentication.py -v
pytest ../tests/security/test_input_validation.py -v
```

#### Running Bandit (SAST)

```bash
cd backend
bandit -r app/ -f json -o bandit-report.json

# View HTML report
bandit -r app/ -f html -o bandit-report.html
open bandit-report.html
```

#### Running Safety (Dependency Scanning)

```bash
cd backend
safety check --json > safety-report.json

# View HTML report
safety check --html > safety-report.html
open safety-report.html
```

#### Security Checklist

- [ ] SQL injection prevention tested
- [ ] XSS prevention tested
- [ ] CSRF protection tested
- [ ] Authentication tested
- [ ] Authorization tested
- [ ] Rate limiting tested
- [ ] Input validation tested
- [ ] Password hashing tested
- [ ] Sensitive data protection tested
- [ ] Error messages don't leak info tested
- [ ] API key security tested

#### Expected Results

- No critical vulnerabilities found
- All security controls tested
- Dependencies are secure

### 8. Accessibility Testing (P7-T8)

#### Running Accessibility Tests

```bash
cd tests/accessibility
pytest test_keyboard_navigation.py test_screen_reader.py -v
```

#### Running with Playwright

```bash
cd frontend
npx playwright test --config=accessibility
```

#### Accessibility Checklist

- [ ] Keyboard navigation works
- [ ] Focus indicators visible
- [ ] ARIA labels present
- [ ] ARIA roles correct
- [ ] Alt text on images
- [ ] Color contrast sufficient (4.5:1)
- [ ] Text resizable
- [ ] Skip links present
- [ ] Heading hierarchy logical
- [ ] Landmarks present
- [ ] Forms properly labeled
- [ ] Errors announced to screen readers
- [ ] Loading states announced
- [ ] Modals trap focus

#### WCAG 2.1 AA Compliance

| Guideline | Status |
|-----------|--------|
| 1.1 Text Alternatives | ✅ |
| 1.2 Time-based Media | ✅ |
| 1.3 Adaptable | ✅ |
| 1.4 Distinguishable | ✅ |
| 2.1 Keyboard Accessible | ✅ |
| 2.2 Enough Time | ✅ |
| 2.3 Seizures | ✅ |
| 2.4 Navigable | ✅ |
| 3.1 Readable | ✅ |
| 3.2 Operable | ✅ |
| 3.3 Understandable | ✅ |

#### Expected Results

- All accessibility tests pass
- WCAG 2.1 AA compliant
- Screen reader compatible

### 9. Cross-Browser Testing (P7-T9)

#### Running Cross-Browser Tests

```bash
cd tests/cross-browser
pytest test_browsers.py -v
```

#### Testing on Specific Browser

```bash
cd tests/cross-browser
pytest test_browsers.py::TestCrossBrowserCompatibility -k chromium
pytest test_browsers.py::TestCrossBrowserCompatibility -k firefox
pytest test_browsers.py::TestCrossBrowserCompatibility -k webkit
```

#### Browser Compatibility Matrix

| Feature | Chrome | Firefox | Safari | Edge |
|----------|--------|---------|--------|------|
| Login Page | ✅ | ✅ | ✅ | ✅ |
| Dashboard | ✅ | ✅ | ✅ | ✅ |
| Query Page | ✅ | ✅ | ✅ | ✅ |
| Reports Page | ✅ | ✅ | ✅ | ✅ |
| Forms | ✅ | ✅ | ✅ | ✅ |
| Modals | ✅ | ✅ | ✅ | ✅ |
| Navigation | ✅ | ✅ | ✅ | ✅ |
| Responsive | ✅ | ✅ | ✅ | ✅ |
| Keyboard Nav | ✅ | ✅ | ✅ | ✅ |

#### Expected Results

- All features work on all browsers
- Responsive design works everywhere
- No browser-specific bugs

### 10. Test Documentation (P7-T10)

#### Generating Test Coverage Reports

```bash
# Backend coverage
cd backend
pytest tests/ --cov=app --cov-report=html

# Frontend coverage
cd frontend
npm test -- --coverage
```

#### Documenting Test Results

Create test result documents in `docs/testing/`:

- `backend-test-results.md` - Backend test results
- `frontend-test-results.md` - Frontend test results
- `e2e-test-results.md` - E2E test results
- `performance-test-results.md` - Performance test results
- `security-test-results.md` - Security test results
- `accessibility-test-results.md` - Accessibility test results
- `cross-browser-test-results.md` - Cross-browser test results

## Troubleshooting

### Common Issues

#### Backend Tests Fail

**Issue**: Tests fail with import errors

**Solution**:
```bash
# Ensure virtual environment is activated
cd backend
source venv/bin/activate  # or venv\Scripts\activate on Windows

# Reinstall dependencies
pip install -r requirements.txt
```

#### Frontend Tests Fail

**Issue**: Tests fail with module not found

**Solution**:
```bash
# Reinstall dependencies
cd frontend
rm -rf node_modules
npm install

# Clear cache
npm cache clean --force
```

#### E2E Tests Fail

**Issue**: Tests fail with connection refused

**Solution**:
```bash
# Ensure backend is running
cd backend
uvicorn app.main:app --port 8000

# Ensure frontend is running
cd frontend
npm run dev
```

#### Performance Tests Fail

**Issue**: Locust can't connect

**Solution**:
```bash
# Ensure backend is running
# Check firewall settings
# Verify host and port are correct
```

#### Security Tests Fail

**Issue**: Bandit finds false positives

**Solution**:
```bash
# Review Bandit configuration
# Add comments to suppress false positives
# Use # nosec for intentionally insecure code
```

## Best Practices

### Test Writing

1. **Arrange, Act, Assert (AAA) Pattern**
   - Arrange: Set up test data
   - Act: Execute the code being tested
   - Assert: Verify the result

2. **Descriptive Test Names**
   - Use "should" or "must" in test names
   - Describe what is being tested

3. **One Assertion Per Test**
   - Keep tests focused
   - Use helper methods for multiple assertions

4. **Independent Tests**
   - Tests should not depend on each other
   - Each test should be able to run in isolation

5. **Fast Tests**
   - Unit tests should run in < 100ms
   - Integration tests should run in < 1s

### Test Organization

1. **Group Related Tests**
   - Use test classes or describe blocks
   - Organize by feature or component

2. **Use Fixtures**
   - Reuse test setup code
   - Keep fixtures in `conftest.py`

3. **Separate Concerns**
   - Unit tests for isolated components
   - Integration tests for component interaction
   - E2E tests for user workflows

### Continuous Testing

1. **Run Tests Locally**
   - Before pushing code
   - Ensure tests pass

2. **Run Tests in CI**
   - Automated testing on every PR
   - Prevent regressions

3. **Monitor Test Results**
   - Review coverage reports
   - Fix failing tests promptly

## Next Steps

After completing Phase 7 testing:

1. Review all test results
2. Address any critical issues
3. Improve test coverage where needed
4. Update test documentation
5. Prepare for Phase 8 (Deployment & Optimization)

## References

- [Pytest Documentation](https://docs.pytest.org/)
- [Vitest Documentation](https://vitest.dev/)
- [Playwright Documentation](https://playwright.dev/)
- [Locust Documentation](https://docs.locust.io/)
- [Bandit Documentation](https://bandit.readthedocs.io/)
- [WCAG 2.1 Guidelines](https://www.w3.org/WAI/WCAG21/quickref/)
