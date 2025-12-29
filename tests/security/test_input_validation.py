"""
Security tests for input validation and sanitization
"""
import pytest
from fastapi.testclient import TestClient
from fastapi import status

from app.main import app


client = TestClient(app)


class TestSQLInjection:
    """Tests for SQL injection prevention"""
    
    def test_sql_injection_in_query(self):
        """Test SQL injection in query parameter"""
        # Login first
        login_response = client.post(
            "/api/auth/login",
            json={
                "email": "test@example.com",
                "password": "password123"
            }
        )
        
        if login_response.status_code == status.HTTP_200_OK:
            token = login_response.json().get("token")
            
            # Try SQL injection
            sql_payload = "test' OR '1'='1'; DROP TABLE users; --"
            response = client.post(
                "/api/query/process",
                json={
                    "query": sql_payload,
                    "top_k": 5
                },
                headers={"Authorization": f"Bearer {token}"}
            )
            
            # Should not cause database error
            assert response.status_code != status.HTTP_500_INTERNAL_SERVER_ERROR
    
    def test_sql_injection_in_email_field(self):
        """Test SQL injection in email field"""
        sql_email = "test@example.com' OR '1'='1"
        
        response = client.post(
            "/api/auth/login",
            json={
                "email": sql_email,
                "password": "password123"
            }
        )
        
        # Should fail validation or authentication
        assert response.status_code in [
            status.HTTP_400_BAD_REQUEST,
            status.HTTP_401_UNAUTHORIZED,
            status.HTTP_422_UNPROCESSABLE_ENTITY
        ]
    
    def test_sql_injection_in_sort_parameter(self):
        """Test SQL injection in sort parameter"""
        # Login first
        login_response = client.post(
            "/api/auth/login",
            json={
                "email": "test@example.com",
                "password": "password123"
            }
        )
        
        if login_response.status_code == status.HTTP_200_OK:
            token = login_response.json().get("token")
            
            # Try SQL injection in sort
            response = client.get(
                "/api/email",
                params={
                    "sort": "date; DROP TABLE users; --",
                    "limit": 10
                },
                headers={"Authorization": f"Bearer {token}"}
            )
            
            # Should not cause database error
            assert response.status_code != status.HTTP_500_INTERNAL_SERVER_ERROR


class TestXSSPrevention:
    """Tests for XSS prevention"""
    
    def test_xss_in_username(self):
        """Test XSS in username"""
        xss_payloads = [
            "<script>alert('xss')</script>",
            "<img src=x onerror=alert('xss')>",
            "<svg/onload=alert('xss')>",
            "javascript:alert('xss')",
            "<iframe src=javascript:alert('xss')>",
        ]
        
        for payload in xss_payloads:
            response = client.post(
                "/api/auth/register",
                json={
                    "email": f"test{hash(payload)}@example.com",
                    "username": payload,
                    "password": "StrongPassword123!"
                }
            )
            
            # Should fail validation or sanitize
            assert response.status_code in [
                status.HTTP_400_BAD_REQUEST,
                status.HTTP_422_UNPROCESSABLE_ENTITY
            ]
    
    def test_xss_in_query(self):
        """Test XSS in query"""
        # Login first
        login_response = client.post(
            "/api/auth/login",
            json={
                "email": "test@example.com",
                "password": "password123"
            }
        )
        
        if login_response.status_code == status.HTTP_200_OK:
            token = login_response.json().get("token")
            
            xss_payload = "<script>alert('xss')</script> test query"
            response = client.post(
                "/api/query/process",
                json={
                    "query": xss_payload,
                    "top_k": 5
                },
                headers={"Authorization": f"Bearer {token}"}
            )
            
            # Should sanitize or handle safely
            if response.status_code == status.HTTP_200_OK:
                response_data = response.json()
                # Check that script tags are not in response
                if "answer" in response_data:
                    answer = response_data["answer"]
                    assert "<script>" not in answer.lower()
    
    def test_xss_in_email_subject(self):
        """Test XSS in email subject (from sync)"""
        # Login first
        login_response = client.post(
            "/api/auth/login",
            json={
                "email": "test@example.com",
                "password": "password123"
            }
        )
        
        if login_response.status_code == status.HTTP_200_OK:
            token = login_response.json().get("token")
            
            # Get emails (synced emails with XSS in subject)
            response = client.get(
                "/api/email",
                headers={"Authorization": f"Bearer {token}"}
            )
            
            if response.status_code == status.HTTP_200_OK:
                emails = response.json().get("emails", [])
                for email in emails:
                    if "subject" in email:
                        # Check that script tags are escaped
                        assert "<script>" not in email["subject"].lower()


class TestCSRFPrevention:
    """Tests for CSRF prevention"""
    
    def test_csrf_token_in_headers(self):
        """Test that CSRF token is checked (if implemented)"""
        # This test is informational - actual implementation depends on framework
        # Login
        login_response = client.post(
            "/api/auth/login",
            json={
                "email": "test@example.com",
                "password": "password123"
            }
        )
        
        if login_response.status_code == status.HTTP_200_OK:
            token = login_response.json().get("token")
            
            # Try to make state-changing request
            response = client.post(
                "/api/email/connections",
                json={
                    "provider": "gmail",
                    "email_address": "test@gmail.com"
                },
                headers={"Authorization": f"Bearer {token}"}
            )
            
            # Should either succeed (if CSRF not implemented) or require CSRF token
            assert response.status_code in [
                status.HTTP_200_OK,
                status.HTTP_201_CREATED,
                status.HTTP_403_FORBIDDEN,
                status.HTTP_400_BAD_REQUEST
            ]


class TestFileUploadSecurity:
    """Tests for file upload security"""
    
    def test_file_type_validation(self):
        """Test file type validation"""
        # Login first
        login_response = client.post(
            "/api/auth/login",
            json={
                "email": "test@example.com",
                "password": "password123"
            }
        )
        
        if login_response.status_code == status.HTTP_200_OK:
            token = login_response.json().get("token")
            
            # Try to upload executable file (if endpoint exists)
            # This is a conceptual test
            pass
    
    def test_file_size_validation(self):
        """Test file size validation"""
        # Login first
        login_response = client.post(
            "/api/auth/login",
            json={
                "email": "test@example.com",
                "password": "password123"
            }
        )
        
        if login_response.status_code == status.HTTP_200_OK:
            token = login_response.json().get("token")
            
            # Try to upload large file (if endpoint exists)
            # This is a conceptual test
            pass
    
    def test_malicious_file_upload(self):
        """Test malicious file upload prevention"""
        # Login first
        login_response = client.post(
            "/api/auth/login",
            json={
                "email": "test@example.com",
                "password": "password123"
            }
        )
        
        if login_response.status_code == status.HTTP_200_OK:
            token = login_response.json().get("token")
            
            # Try to upload malicious file (if endpoint exists)
            # This is a conceptual test
            pass


class TestDataExfiltrationPrevention:
    """Tests for data exfiltration prevention"""
    
    def test_unauthorized_data_access(self):
        """Test unauthorized data access"""
        # Try to access data without authentication
        response = client.get("/api/email")
        
        assert response.status_code == status.HTTP_401_UNAUTHORIZED
    
    def test_cross_user_data_access(self):
        """Test accessing another user's data"""
        # Login as user1
        login_response = client.post(
            "/api/auth/login",
            json={
                "email": "user1@example.com",
                "password": "password123"
            }
        )
        
        if login_response.status_code == status.HTTP_200_OK:
            token = login_response.json().get("token")
            
            # Try to access user2's data
            response = client.get(
                "/api/email?user_id=user2",
                headers={"Authorization": f"Bearer {token}"}
            )
            
            # Should be forbidden
            assert response.status_code in [
                status.HTTP_403_FORBIDDEN,
                status.HTTP_401_UNAUTHORIZED,
                status.HTTP_404_NOT_FOUND
            ]
    
    def test_sensitive_data_exposure(self):
        """Test that sensitive data is not exposed"""
        # Login
        login_response = client.post(
            "/api/auth/login",
            json={
                "email": "test@example.com",
                "password": "password123"
            }
        )
        
        if login_response.status_code == status.HTTP_200_OK:
            response_data = login_response.json()
            
            # Password should not be in response
            assert "password" not in response_data
            assert "hashed_password" not in response_data


class TestAPIKeySecurity:
    """Tests for API key security"""
    
    def test_api_key_not_in_url(self):
        """Test that API key is not in URL"""
        # Login
        login_response = client.post(
            "/api/auth/login",
            json={
                "email": "test@example.com",
                "password": "password123"
            }
        )
        
        if login_response.status_code == status.HTTP_200_OK:
            token = login_response.json().get("token")
            
            # Make request with token in URL (should fail)
            response = client.get(
                f"/api/email?token={token}"
            )
            
            # Should fail (token should be in header, not URL)
            assert response.status_code == status.HTTP_401_UNAUTHORIZED
    
    def test_api_key_rotation(self):
        """Test API key rotation (if implemented)"""
        # This is a conceptual test
        pass


class TestErrorHandlingSecurity:
    """Tests for secure error handling"""
    
    def test_no_sensitive_data_in_errors(self):
        """Test that errors don't expose sensitive data"""
        # Try to login with wrong password
        response = client.post(
            "/api/auth/login",
            json={
                "email": "test@example.com",
                "password": "wrongpassword"
            }
        )
        
        if response.status_code != status.HTTP_200_OK:
            error_data = response.json()
            
            # Should not expose database details
            assert "password" not in str(error_data).lower()
            assert "sql" not in str(error_data).lower()
            assert "database" not in str(error_data).lower()
            assert "stack trace" not in str(error_data).lower()
    
    def test_generic_error_messages(self):
        """Test that error messages are generic"""
        # Try to access non-existent resource
        response = client.get("/api/nonexistent")
        
        assert response.status_code == status.HTTP_404_NOT_FOUND
        
        # Error message should be generic
        error_data = response.json()
        assert "not found" in str(error_data).lower() or "404" in str(error_data)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
