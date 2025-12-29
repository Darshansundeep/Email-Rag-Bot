# Test Plan - Email RAG Bot

## Overview

This document outlines the comprehensive testing strategy for the Email RAG Bot project, covering all aspects of quality assurance including unit tests, integration tests, end-to-end tests, performance testing, security testing, accessibility testing, and cross-browser testing.

## Testing Objectives

- Ensure code quality and reliability through comprehensive test coverage
- Validate functionality across all user workflows
- Verify performance under various load conditions
- Ensure security vulnerabilities are identified and addressed
- Confirm accessibility compliance with WCAG 2.1 AA standards
- Validate cross-browser compatibility

## Test Coverage Goals

- **Backend**: 80%+ code coverage
- **Frontend**: 80%+ code coverage
- **Critical Paths**: 100% coverage
- **Security**: All OWASP Top 10 vulnerabilities tested
- **Accessibility**: WCAG 2.1 AA compliance

## Testing Tools

### Backend Testing
- **Framework**: pytest
- **Async Support**: pytest-asyncio
- **Coverage**: pytest-cov
- **Mocking**: unittest.mock
- **Integration**: httpx.AsyncClient

### Frontend Testing
- **Framework**: Vitest
- **Component Testing**: React Testing Library
- **E2E Testing**: Playwright
- **Coverage**: c8 (Istanbul)

### Performance Testing
- **Load Testing**: Locust
- **Stress Testing**: Locust
- **Monitoring**: Custom metrics

### Security Testing
- **SAST**: Bandit (Python)
- **DAST**: OWASP ZAP
- **Dependency Scanning**: Safety
- **Manual Testing**: pytest security tests

### Accessibility Testing
- **Automated**: axe-core (Playwright)
- **Manual**: Screen reader testing
- **Standards**: WCAG 2.1 AA

### Cross-Browser Testing
- **Browsers**: Chrome, Firefox, Safari, Edge
- **Tool**: Playwright
- **Platforms**: Desktop, Mobile, Tablet

## Test Categories

### 1. Backend Unit Tests (P7-T1)

**Location**: `backend/tests/`

**Purpose**: Test individual backend components in isolation

**Coverage**:
- Email Services (Gmail, Outlook, Local Parser)
- Embedding Services (OpenAI, Anthropic, Ollama)
- LLM Services (OpenAI, Anthropic, Ollama)
- Query Services (Query Understanding, Response Generation, Conversation Manager)
- Report Services (Excel, PDF, PowerPoint generators)
- RAG Pipeline (Preprocessor, Chunker, Vector Search, Context Assembly)

**Test Files**:
- `test_email_services.py` - Email service unit tests
- `test_query_services.py` - Query service unit tests
- `test_rag_pipeline.py` - RAG pipeline unit tests
- `test_report_services.py` - Report service unit tests

**Key Test Cases**:
- Service initialization
- Email parsing and formatting
- Embedding generation
- LLM completion
- Query processing
- Report generation
- Error handling
- Edge cases

### 2. Backend Integration Tests (P7-T2)

**Location**: `backend/tests/integration/`

**Purpose**: Test backend components working together

**Coverage**:
- API endpoint testing
- Database operations
- Redis caching
- ChromaDB vector operations
- Email sync workflows
- RAG pipeline integration

**Test Files**:
- `test_api_endpoints.py` - API endpoint tests
- `test_database_operations.py` - Database operation tests
- `test_redis_caching.py` - Redis caching tests
- `test_chromadb_operations.py` - ChromaDB tests

**Key Test Cases**:
- CRUD operations
- Authentication flows
- Authorization checks
- Caching strategies
- Data persistence
- Error recovery

### 3. Frontend Unit Tests (P7-T3)

**Location**: `frontend/src/__tests__/`

**Purpose**: Test individual frontend components in isolation

**Coverage**:
- UI Components (Button, Card, Input, Modal, Loading, etc.)
- Page Components (Dashboard, Query, Reports, Settings, etc.)
- Stores (Zustand state management)
- Utilities (API client, helpers)

**Test Files**:
- `components/ui/Button.test.tsx` - Button component tests
- `components/ui/Card.test.tsx` - Card component tests
- `components/ui/Input.test.tsx` - Input component tests
- `components/ui/Modal.test.tsx` - Modal component tests
- `pages/Dashboard.test.tsx` - Dashboard page tests
- `pages/Query.test.tsx` - Query page tests
- `stores/authStore.test.ts` - Auth store tests
- `stores/queryStore.test.ts` - Query store tests
- `lib/api.test.ts` - API client tests

**Key Test Cases**:
- Component rendering
- User interactions
- State management
- Props handling
- Event handling
- Error states

### 4. Frontend Integration Tests (P7-T4)

**Location**: `frontend/src/__tests__/integration/`

**Purpose**: Test frontend components working together

**Coverage**:
- API client integration
- Routing
- Authentication flow
- Query flow
- Report generation flow

**Test Files**:
- `api.test.tsx` - API integration tests

**Key Test Cases**:
- API request/response
- Authentication flow
- Data fetching
- Error handling
- Loading states

### 5. End-to-End Tests (P7-T5)

**Location**: `frontend/e2e/`

**Purpose**: Test complete user workflows from start to finish

**Coverage**:
- Login/logout flow
- Email connection flow
- Query flow
- Report generation flow
- Navigation flow

**Test Files**:
- `login.spec.ts` - Authentication E2E tests
- `query.spec.ts` - Query flow E2E tests
- `reports.spec.ts` - Reports flow E2E tests

**Key Test Cases**:
- User registration
- User login
- Email connection setup
- Query submission and results
- Report generation and download
- Logout

### 6. Performance Testing (P7-T6)

**Location**: `tests/performance/`

**Purpose**: Test system performance under various load conditions

**Coverage**:
- API endpoint load testing
- RAG pipeline stress testing
- Vector search performance
- Response time monitoring

**Test Files**:
- `locustfile.py` - Locust performance tests

**Key Test Cases**:
- Concurrent user load
- Query processing under load
- Email sync performance
- Response time benchmarks
- Resource utilization

**Performance Targets**:
- API response time: < 500ms (p95)
- Query processing: < 2s (p95)
- Report generation: < 5s (p95)
- System uptime: > 99.9%

### 7. Security Testing (P7-T7)

**Location**: `tests/security/`

**Purpose**: Identify and validate security vulnerabilities

**Coverage**:
- Authentication and authorization
- Input validation
- SQL injection prevention
- XSS prevention
- CSRF protection
- Rate limiting
- Data exfiltration prevention

**Test Files**:
- `test_authentication.py` - Authentication security tests
- `test_input_validation.py` - Input validation tests

**Key Test Cases**:
- Invalid credentials handling
- SQL injection attempts
- XSS payload testing
- CSRF token validation
- Rate limiting enforcement
- Unauthorized access prevention
- Sensitive data protection

**Security Standards**:
- OWASP Top 10
- CWE/SANS Top 25
- OWASP ASVS Level 2

### 8. Accessibility Testing (P7-T8)

**Location**: `tests/accessibility/`

**Purpose**: Ensure application is accessible to all users

**Coverage**:
- Keyboard navigation
- Screen reader compatibility
- Color contrast
- ARIA labels
- Focus management
- Semantic HTML

**Test Files**:
- `test_keyboard_navigation.py` - Keyboard navigation tests
- `test_screen_reader.py` - Screen reader tests

**Key Test Cases**:
- Tab navigation
- Keyboard shortcuts
- Screen reader announcements
- ARIA attributes
- Focus indicators
- Skip links
- Alt text on images
- Heading hierarchy

**Accessibility Standards**:
- WCAG 2.1 AA
- Section 508
- EN 301 549

### 9. Cross-Browser Testing (P7-T9)

**Location**: `tests/cross-browser/`

**Purpose**: Validate application works across all major browsers

**Coverage**:
- Chrome (latest)
- Firefox (latest)
- Safari (latest)
- Edge (latest)
- Mobile browsers
- Responsive design

**Test Files**:
- `test_browsers.py` - Cross-browser compatibility tests

**Key Test Cases**:
- Page rendering
- Form functionality
- Navigation
- Modals and dialogs
- Responsive layout
- Browser-specific features

**Browser Support Matrix**:
| Feature | Chrome | Firefox | Safari | Edge |
|----------|--------|---------|--------|------|
| Modern JS | ✅ | ✅ | ✅ | ✅ |
| CSS Grid | ✅ | ✅ | ✅ | ✅ |
| Flexbox | ✅ | ✅ | ✅ | ✅ |
| ES6+ | ✅ | ✅ | ✅ | ✅ |
| WebSockets | ✅ | ✅ | ⚠️ | ✅ |

### 10. Test Documentation (P7-T10)

**Location**: `docs/testing/`

**Purpose**: Document testing procedures, results, and coverage

**Deliverables**:
- This test plan document
- Test case documentation
- Test coverage reports
- Test results documentation
- Known issues and limitations

## Test Execution

### Running Tests

#### Backend Tests
```bash
# Run all backend tests
cd backend
pytest tests/ -v

# Run with coverage
pytest tests/ --cov=app --cov-report=html

# Run specific test file
pytest tests/test_email_services.py -v

# Run integration tests only
pytest tests/integration/ -v -m integration
```

#### Frontend Tests
```bash
# Run all frontend tests
cd frontend
npm test

# Run with coverage
npm test -- --coverage

# Run specific test file
npm test Button.test.tsx

# Run watch mode
npm test -- --watch
```

#### E2E Tests
```bash
# Run all E2E tests
cd frontend
npx playwright test

# Run specific test file
npx playwright test login.spec.ts

# Run with UI
npx playwright test --ui

# Run on specific browser
npx playwright test --project=chromium
```

#### Performance Tests
```bash
# Run Locust tests
cd tests/performance
locust -f locustfile.py --headless

# Run with specific user count
locust -f locustfile.py -u 100 -r 10 -t 60s

# Run with web UI
locust -f locustfile.py --host=http://localhost:8000 --web-host=0.0.0.0
```

#### Security Tests
```bash
# Run security tests
cd backend
pytest ../tests/security/ -v

# Run Bandit (SAST)
bandit -r app/

# Run Safety (dependency scanning)
safety check
```

#### Accessibility Tests
```bash
# Run accessibility tests
cd tests/accessibility
pytest test_keyboard_navigation.py -v
pytest test_screen_reader.py -v

# Run with Playwright axe
cd frontend
npx playwright test --config=accessibility
```

#### Cross-Browser Tests
```bash
# Run cross-browser tests
cd tests/cross-browser
pytest test_browsers.py -v

# Run with specific browser
pytest test_browsers.py::TestCrossBrowserCompatibility -k chromium
```

## Test Coverage Reporting

### Backend Coverage
```bash
# Generate coverage report
pytest tests/ --cov=app --cov-report=html --cov-report=term

# View coverage in browser
open htmlcov/index.html
```

### Frontend Coverage
```bash
# Generate coverage report
npm test -- --coverage

# View coverage in browser
open coverage/index.html
```

## CI/CD Integration

### GitHub Actions

```yaml
name: Tests

on: [push, pull_request]

jobs:
  backend-tests:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      - uses: actions/setup-python@v4
        with:
          python-version: '3.11'
      - name: Install dependencies
        run: |
          cd backend
          pip install -r requirements.txt
          pip install pytest pytest-cov pytest-asyncio
      - name: Run tests
        run: |
          cd backend
          pytest tests/ --cov=app --cov-report=xml
      - name: Upload coverage
        uses: codecov/codecov-action@v3
        with:
          files: ./backend/coverage.xml

  frontend-tests:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      - uses: actions/setup-node@v3
        with:
          node-version: '18'
      - name: Install dependencies
        run: |
          cd frontend
          npm ci
      - name: Run tests
        run: |
          cd frontend
          npm test -- --coverage -- --coverageReporters=json-summary
      - name: Upload coverage
        uses: codecov/codecov-action@v3
        with:
          files: ./frontend/coverage/coverage-final.json

  e2e-tests:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      - uses: actions/setup-node@v3
        with:
          node-version: '18'
      - name: Install dependencies
        run: |
          cd frontend
          npm ci
          npx playwright install --with-deps
      - name: Run E2E tests
        run: |
          cd frontend
          npx playwright test
      - name: Upload test results
        uses: actions/upload-artifact@v3
        if: always()
        with:
          name: playwright-report
          path: frontend/playwright-report/

  security-tests:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      - uses: actions/setup-python@v4
        with:
          python-version: '3.11'
      - name: Install dependencies
        run: |
          pip install bandit safety pytest
      - name: Run security tests
        run: |
          cd backend
          pytest ../tests/security/ -v
      - name: Run Bandit
        run: |
          bandit -r app/ -f json -o bandit-report.json
      - name: Run Safety
        run: |
          safety check --json > safety-report.json
      - name: Upload reports
        uses: actions/upload-artifact@v3
        with:
          name: security-reports
          path: |
            backend/bandit-report.json
            backend/safety-report.json

  accessibility-tests:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      - uses: actions/setup-node@v3
        with:
          node-version: '18'
      - name: Install dependencies
        run: |
          cd frontend
          npm ci
          npx playwright install --with-deps
      - name: Run accessibility tests
        run: |
          cd tests/accessibility
          pytest test_keyboard_navigation.py test_screen_reader.py -v
```

## Test Data Management

### Test Data

**Location**: `tests/fixtures/`

**Purpose**: Reusable test data for various scenarios

**Types**:
- Mock email data
- Mock user data
- Mock query results
- Mock report data

### Test Fixtures

**Location**: `backend/tests/conftest.py`, `frontend/src/__tests__/fixtures/`

**Purpose**: Reusable test fixtures and utilities

**Examples**:
- Database fixtures
- API client fixtures
- Component fixtures
- Page fixtures

## Known Issues and Limitations

### Current Limitations

1. **Test Dependencies**: Some tests require external services (Ollama, ChromaDB) to be running
2. **Browser Testing**: Safari testing requires macOS or iOS environment
3. **Performance Tests**: Results may vary based on hardware
4. **E2E Tests**: Require full application stack to be running

### Future Improvements

1. **Mock External Services**: Improve mocking for external dependencies
2. **Parallel Testing**: Implement parallel test execution
3. **Visual Regression**: Add visual regression testing
4. **API Contract Testing**: Add API contract tests
5. **Mutation Testing**: Implement mutation testing for better coverage

## Test Maintenance

### Regular Updates

- **Weekly**: Review and update test cases
- **Monthly**: Review test coverage and add missing tests
- **Quarterly**: Review and update testing tools and strategies
- **Per Release**: Update tests for new features

### Test Cleanup

- **Orphaned Tests**: Remove tests for deprecated features
- **Duplicate Tests**: Consolidate duplicate test cases
- **Slow Tests**: Optimize or remove slow tests
- **Flaky Tests**: Fix or remove flaky tests

## Contact and Support

### Test Issues

For questions or issues related to testing:
- Review this document
- Check test files for inline documentation
- Contact development team

### Test Failures

When tests fail:
1. Check test logs for error messages
2. Verify test environment is correct
3. Check for recent code changes
4. Review test isolation and mocking
5. Update test if requirements have changed

## References

- [Testing Best Practices](https://testingjavascript.com/)
- [Pytest Documentation](https://docs.pytest.org/)
- [Vitest Documentation](https://vitest.dev/)
- [Playwright Documentation](https://playwright.dev/)
- [WCAG 2.1 Guidelines](https://www.w3.org/WAI/WCAG21/quickref/)
- [OWASP Top 10](https://owasp.org/www-project-top-ten)
