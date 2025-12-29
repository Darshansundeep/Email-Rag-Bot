"""
Locust performance test for Email RAG Bot API
"""
from locust import HttpUser, task, between, events
from locust.runners import MasterRunner
import time


class EmailRAGBotUser(HttpUser):
    """
    Simulates a user interacting with the Email RAG Bot API
    """
    wait_time = between(1, 5)

    def on_start(self):
        """Called when a user starts"""
        self.client.verify = False  # Disable SSL verification for testing

    @task(3)
    def health_check(self):
        """Health check endpoint"""
        self.client.get("/health")

    @task(2)
    def login(self):
        """Login endpoint"""
        self.client.post(
            "/api/auth/login",
            json={
                "email": "test@example.com",
                "password": "testpassword"
            }
        )

    @task(5)
    def get_email_connections(self):
        """Get email connections"""
        self.client.get("/api/email/connections")

    @task(4)
    def get_emails(self):
        """Get emails with pagination"""
        self.client.get("/api/email", params={"limit": 10, "offset": 0})

    @task(3)
    def process_query(self):
        """Process a query"""
        start_time = time.time()
        response = self.client.post(
            "/api/query/process",
            json={
                "query": "Find emails about budget",
                "top_k": 5
            }
        )
        events.request.fire(
            request_type="Query Processing",
            name="Process Query",
            response_time=int((time.time() - start_time) * 1000),
            response_length=len(response.content),
            exception=None if response.status_code == 200 else Exception("Query failed")
        )

    @task(2)
    def get_query_history(self):
        """Get query history"""
        self.client.get("/api/query/history")

    @task(2)
    def get_reports(self):
        """Get reports"""
        self.client.get("/api/reports")

    @task(1)
    def generate_report(self):
        """Generate a report"""
        self.client.post(
            "/api/reports/generate",
            json={
                "report_type": "excel",
                "title": "Performance Test Report",
                "parameters": {
                    "date_range": {
                        "start": "2024-01-01",
                        "end": "2024-12-31"
                    },
                    "include_charts": False
                }
            }
        )


class EmailRAGBotUserWithAuth(EmailRAGBotUser):
    """
    Simulates an authenticated user
    """
    def on_start(self):
        """Login and store token"""
        response = self.client.post(
            "/api/auth/login",
            json={
                "email": "test@example.com",
                "password": "testpassword"
            }
        )
        if response.status_code == 200:
            self.token = response.json().get("token")
            self.client.headers.update({
                "Authorization": f"Bearer {self.token}"
            })


class StressTestUser(HttpUser):
    """
    Simulates stress testing with high load
    """
    wait_time = between(0.1, 0.5)

    @task(10)
    def rapid_queries(self):
        """Rapid query processing for stress testing"""
        self.client.post(
            "/api/query/process",
            json={
                "query": f"Test query {time.time()}",
                "top_k": 3
            }
        )

    @task(5)
    def rapid_email_fetches(self):
        """Rapid email fetching for stress testing"""
        self.client.get("/api/email", params={"limit": 20, "offset": 0})
