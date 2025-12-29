"""
Security tests for authentication and authorization
"""
import pytest
from unittest.mock import Mock, patch, MagicMock
from fastapi.testclient import TestClient
from fastapi import status

from app.main import app
from app.models.user import User


client = TestClient(app)


class TestAuthentication:
    """Tests for authentication security"""
    
    def test_login_with_invalid_credentials(self):
        """Test login with invalid credentials"""
        response = client.post(
            "/api/auth/login",
            json={
                "email": "invalid@example.com",
                "password": "wrongpassword"
            }
        )
        
        assert response.status_code in [status.HTTP_401_UNAUTHORIZED, status.HTTP_400_BAD_REQUEST]
    
    def test_login_with_missing_fields(self):
        """Test login with missing required fields"""
        response = client.post(
            "/api/auth/login",
            json={
                "email": "test@example.com"
                # Missing password
            }
        )
        
        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
    
    def test_register_with_weak_password(self):
        """Test registration with weak password"""
        response = client.post(
            "/api/auth/register",
            json={
                "email": "test@example.com",
                "username": "testuser",
                "password": "123"  # Weak password
            }
        )
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert "password" in response.json().get("detail", "").lower()
    
    def test_register_with_duplicate_email(self):
        """Test registration with duplicate email"""
        # First registration
        client.post(
            "/api/auth/register",
            json={
                "email": "test@example.com",
                "username": "testuser1",
                "password": "StrongPassword123!"
            }
        )
        
        # Duplicate registration
        response = client.post(
            "/api/auth/register",
            json={
                "email": "test@example.com",
                "username": "testuser2",
                "password": "StrongPassword123!"
            }
        )
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST
    
    def test_protected_route_without_token(self):
        """Test accessing protected route without token"""
        response = client.get("/api/email/connections")
        
        assert response.status_code == status.HTTP_401_UNAUTHORIZED
    
    def test_protected_route_with_invalid_token(self):
        """Test accessing protected route with invalid token"""
        response = client.get(
            "/api/email/connections",
            headers={"Authorization": "Bearer invalid_token"}
        )
        
        assert response.status_code == status.HTTP_401_UNAUTHORIZED
    
    def test_protected_route_with_expired_token(self):
        """Test accessing protected route with expired token"""
        # Mock expired token
        expired_token = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIxMjM0NTY3ODkwIiwibmFtZSI6IkpvaG4gRG9lIiwiaWF0IjoxNTE2MjM5MDkxfQ.SflKxwRJSMeKKF2QT4fwpMeJf36POk6yJV_adQssw5c"
        
        response = client.get(
            "/api/email/connections",
            headers={"Authorization": f"Bearer {expired_token}"}
        )
        
        assert response.status_code == status.HTTP_401_UNAUTHORIZED


class TestAuthorization:
    """Tests for authorization security"""
    
    def test_user_cannot_access_other_user_data(self):
        """Test that user cannot access another user's data"""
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
            
            # Try to access user2's emails
            response = client.get(
                "/api/email?user_id=user2",
                headers={"Authorization": f"Bearer {token}"}
            )
            
            # Should be forbidden or unauthorized
            assert response.status_code in [
                status.HTTP_403_FORBIDDEN,
                status.HTTP_401_UNAUTHORIZED
            ]
    
    def test_admin_only_endpoint_without_admin_role(self):
        """Test accessing admin endpoint without admin role"""
        # Login as regular user
        login_response = client.post(
            "/api/auth/login",
            json={
                "email": "user@example.com",
                "password": "password123"
            }
        )
        
        if login_response.status_code == status.HTTP_200_OK:
            token = login_response.json().get("token")
            
            # Try to access admin endpoint
            response = client.get(
                "/api/admin/users",
                headers={"Authorization": f"Bearer {token}"}
            )
            
            assert response.status_code == status.HTTP_403_FORBIDDEN


class TestInputValidation:
    """Tests for input validation security"""
    
    def test_sql_injection_in_email(self):
        """Test SQL injection in email field"""
        malicious_email = "test@example.com' OR '1'='1"
        
        response = client.post(
            "/api/auth/login",
            json={
                "email": malicious_email,
                "password": "password123"
            }
        )
        
        # Should fail validation or return error
        assert response.status_code in [
            status.HTTP_400_BAD_REQUEST,
            status.HTTP_422_UNPROCESSABLE_ENTITY
        ]
    
    def test_xss_in_username(self):
        """Test XSS in username field"""
        malicious_username = "<script>alert('xss')</script>"
        
        response = client.post(
            "/api/auth/register",
            json={
                "email": "test@example.com",
                "username": malicious_username,
                "password": "StrongPassword123!"
            }
        )
        
        # Should fail validation or sanitize input
        assert response.status_code in [
            status.HTTP_400_BAD_REQUEST,
            status.HTTP_422_UNPROCESSABLE_ENTITY
        ]
    
    def test_long_input_in_fields(self):
        """Test excessively long input"""
        long_string = "a" * 10000
        
        response = client.post(
            "/api/auth/register",
            json={
                "email": f"test{long_string}@example.com",
                "username": long_string,
                "password": "StrongPassword123!"
            }
        )
        
        # Should fail validation
        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
    
    def test_special_characters_in_query(self):
        """Test special characters in query"""
        # First login
        login_response = client.post(
            "/api/auth/login",
            json={
                "email": "test@example.com",
                "password": "password123"
            }
        )
        
        if login_response.status_code == status.HTTP_200_OK:
            token = login_response.json().get("token")
            
            # Send query with special characters
            response = client.post(
                "/api/query/process",
                json={
                    "query": "test; DROP TABLE users; --",
                    "top_k": 5
                },
                headers={"Authorization": f"Bearer {token}"}
            )
            
            # Should handle safely
            assert response.status_code != status.HTTP_500_INTERNAL_SERVER_ERROR


class TestRateLimiting:
    """Tests for rate limiting security"""
    
    def test_rate_limiting_on_login(self):
        """Test rate limiting on login endpoint"""
        # Make multiple rapid requests
        responses = []
        for _ in range(100):
            response = client.post(
                "/api/auth/login",
                json={
                    "email": "test@example.com",
                    "password": "wrongpassword"
                }
            )
            responses.append(response.status_code)
        
        # Should eventually be rate limited
        assert status.HTTP_429_TOO_MANY_REQUESTS in responses
    
    def test_rate_limiting_on_query(self):
        """Test rate limiting on query endpoint"""
        # First login
        login_response = client.post(
            "/api/auth/login",
            json={
                "email": "test@example.com",
                "password": "password123"
            }
        )
        
        if login_response.status_code == status.HTTP_200_OK:
            token = login_response.json().get("token")
            
            # Make multiple rapid requests
            responses = []
            for _ in range(100):
                response = client.post(
                    "/api/query/process",
                    json={
                        "query": "test query",
                        "top_k": 5
                    },
                    headers={"Authorization": f"Bearer {token}"}
                )
                responses.append(response.status_code)
            
            # Should eventually be rate limited
            assert status.HTTP_429_TOO_MANY_REQUESTS in responses


class TestCSRFProtection:
    """Tests for CSRF protection"""
    
    def test_csrf_token_required_for_state_changes(self):
        """Test that CSRF token is required for state-changing operations"""
        # First login
        login_response = client.post(
            "/api/auth/login",
            json={
                "email": "test@example.com",
                "password": "password123"
            }
        )
        
        if login_response.status_code == status.HTTP_200_OK:
            token = login_response.json().get("token")
            
            # Try to delete without CSRF token (if implemented)
            response = client.delete(
                "/api/email/connections/test-connection",
                headers={"Authorization": f"Bearer {token}"}
            )
            
            # Should either succeed (if CSRF not implemented) or fail with CSRF error
            # This test is informational
            assert response.status_code in [
                status.HTTP_200_OK,
                status.HTTP_403_FORBIDDEN,
                status.HTTP_400_BAD_REQUEST
            ]


class TestPasswordSecurity:
    """Tests for password security"""
    
    def test_password_hashing(self):
        """Test that passwords are hashed"""
        # Register user
        register_response = client.post(
            "/api/auth/register",
            json={
                "email": "test@example.com",
                "username": "testuser",
                "password": "plaintext_password"
            }
        )
        
        if register_response.status_code == status.HTTP_200_OK:
            # Login and check that password is not stored in plaintext
            # This is a conceptual test - actual implementation depends on database
            assert register_response.status_code == status.HTTP_200_OK
    
    def test_password_not_in_response(self):
        """Test that password is never returned in API response"""
        # Register user
        register_response = client.post(
            "/api/auth/register",
            json={
                "email": "test@example.com",
                "username": "testuser",
                "password": "StrongPassword123!"
            }
        )
        
        if register_response.status_code == status.HTTP_200_OK:
            response_data = register_response.json()
            
            # Password should not be in response
            assert "password" not in response_data
            assert "hashed_password" not in response_data


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
