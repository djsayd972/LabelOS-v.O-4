"""
LabelOS P0 - Join Flow Bug Fix Verification Tests
Critical Bug: Users were automatically assigned admin role without approval
Fix: Registration no longer creates workspace, users must join via request and admin approves with specific role

Test Flow:
1. Register new user -> verify NO workspace created (tenant_id=None or 'pending')
2. User submits join request to workspace
3. Admin sees PENDING request in /admin/approvals
4. Admin approves with role 'CREATIVE_USER' (NOT admin)
5. User now has ACTIVE membership with CREATIVE_USER role
6. Verify user is NOT automatically admin
"""

import pytest
import requests
import os
import time

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

# Test credentials
ADMIN_EMAIL = "label.admin@labelos.io"
ADMIN_PASSWORD = "TestLabelOS2025!"
WORKSPACE_ID = "82768f08-a031-417e-9857-18481bd99e69"
WORKSPACE_INVITE_CODE = "FMS-D1A632"

# Generate unique test user email
TIMESTAMP = int(time.time())
TEST_USER_EMAIL = f"jointest_{TIMESTAMP}@labelos.io"
TEST_USER_PASSWORD = "TestJoin2025!"
TEST_USER_NAME = f"Join Test User {TIMESTAMP}"


class TestJoinFlowBugFix:
    """Test the complete join flow to verify bug fix"""
    
    # Store tokens and IDs across tests
    test_user_token = None
    test_user_id = None
    admin_token = None
    membership_id = None
    
    def test_01_health_check(self):
        """Verify API is healthy"""
        response = requests.get(f"{BASE_URL}/api/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "ok"
        print(f"✓ API healthy: {data}")
    
    def test_02_register_new_user_no_workspace(self):
        """
        CRITICAL: Register new user and verify NO workspace is created
        Bug fix: tenant_id should be None or 'pending', NOT a real workspace ID
        """
        response = requests.post(f"{BASE_URL}/api/auth/register", json={
            "email": TEST_USER_EMAIL,
            "password": TEST_USER_PASSWORD,
            "name": TEST_USER_NAME
        })
        
        assert response.status_code == 200, f"Registration failed: {response.text}"
        data = response.json()
        
        # Store token for later tests
        TestJoinFlowBugFix.test_user_token = data["access_token"]
        TestJoinFlowBugFix.test_user_id = data["user"]["id"]
        
        # CRITICAL ASSERTIONS - Bug fix verification
        user = data["user"]
        print(f"✓ User registered: {user['email']}")
        print(f"  - tenant_id: {user.get('tenant_id')}")
        print(f"  - role: {user.get('role')}")
        print(f"  - subscription_status: {user.get('subscription_status')}")
        
        # Verify NO workspace created - tenant_id should be 'pending' or None
        assert user.get("tenant_id") in [None, "pending", ""], \
            f"BUG: User has workspace tenant_id={user.get('tenant_id')} - should be None/pending"
        
        # Verify user is NOT admin by default
        assert user.get("role") != "admin", \
            f"BUG: User has admin role by default - should be 'user'"
        
        # Verify subscription status is 'none' (not trialing or active)
        assert user.get("subscription_status") in ["none", "pending"], \
            f"BUG: User has subscription_status={user.get('subscription_status')} - should be 'none'"
        
        print(f"✓ BUG FIX VERIFIED: User created WITHOUT workspace (tenant_id={user.get('tenant_id')})")
    
    def test_03_verify_user_has_no_memberships(self):
        """Verify new user has no active memberships"""
        response = requests.get(
            f"{BASE_URL}/api/entry/memberships/my-requests",
            headers={"Authorization": f"Bearer {TestJoinFlowBugFix.test_user_token}"}
        )
        
        assert response.status_code == 200, f"Failed to get memberships: {response.text}"
        data = response.json()
        
        print(f"✓ User memberships: active={len(data.get('active', []))}, pending={len(data.get('pending', []))}")
        
        # New user should have NO active memberships
        assert len(data.get("active", [])) == 0, \
            f"BUG: New user has {len(data.get('active', []))} active memberships - should be 0"
        
        assert data.get("has_active") == False, \
            "BUG: has_active should be False for new user"
        
        print("✓ BUG FIX VERIFIED: New user has no active memberships")
    
    def test_04_lookup_workspace_by_code(self):
        """Lookup workspace by invite code"""
        response = requests.get(
            f"{BASE_URL}/api/entry/workspaces/lookup?code={WORKSPACE_INVITE_CODE}",
            headers={"Authorization": f"Bearer {TestJoinFlowBugFix.test_user_token}"}
        )
        
        assert response.status_code == 200, f"Workspace lookup failed: {response.text}"
        data = response.json()
        
        print(f"✓ Workspace found: {data.get('name')} (ID: {data.get('workspace_id')})")
        
        # Verify workspace ID matches expected
        assert data.get("workspace_id") == WORKSPACE_ID, \
            f"Workspace ID mismatch: expected {WORKSPACE_ID}, got {data.get('workspace_id')}"
    
    def test_05_submit_join_request(self):
        """Submit join request to workspace"""
        response = requests.post(
            f"{BASE_URL}/api/entry/workspaces/{WORKSPACE_ID}/join-request",
            headers={
                "Authorization": f"Bearer {TestJoinFlowBugFix.test_user_token}",
                "Content-Type": "application/json"
            },
            json={"message": "Test join request for bug fix verification"}
        )
        
        assert response.status_code == 200, f"Join request failed: {response.text}"
        data = response.json()
        
        TestJoinFlowBugFix.membership_id = data.get("id")
        
        print(f"✓ Join request submitted: {data.get('id')}")
        print(f"  - Status: {data.get('status')}")
        print(f"  - Workspace: {data.get('workspace_name')}")
        
        # Verify status is PENDING
        assert data.get("status") == "PENDING", \
            f"Join request status should be PENDING, got {data.get('status')}"
    
    def test_06_verify_pending_request_in_my_requests(self):
        """Verify user sees pending request in their requests"""
        response = requests.get(
            f"{BASE_URL}/api/entry/memberships/my-requests",
            headers={"Authorization": f"Bearer {TestJoinFlowBugFix.test_user_token}"}
        )
        
        assert response.status_code == 200
        data = response.json()
        
        print(f"✓ User requests: pending={len(data.get('pending', []))}, active={len(data.get('active', []))}")
        
        # Should have 1 pending request
        assert len(data.get("pending", [])) >= 1, \
            "User should have at least 1 pending request"
        
        assert data.get("has_pending") == True, \
            "has_pending should be True"
        
        # Still no active memberships
        assert data.get("has_active") == False, \
            "has_active should still be False (request not approved yet)"
    
    def test_07_admin_login(self):
        """Login as admin to approve request"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": ADMIN_EMAIL,
            "password": ADMIN_PASSWORD
        })
        
        assert response.status_code == 200, f"Admin login failed: {response.text}"
        data = response.json()
        
        TestJoinFlowBugFix.admin_token = data["access_token"]
        
        print(f"✓ Admin logged in: {data['user']['email']} (role: {data['user']['role']})")
    
    def test_08_admin_sees_pending_request(self):
        """Admin should see pending request in approvals center"""
        response = requests.get(
            f"{BASE_URL}/api/entry/admin/approvals?workspace_id={WORKSPACE_ID}",
            headers={"Authorization": f"Bearer {TestJoinFlowBugFix.admin_token}"}
        )
        
        assert response.status_code == 200, f"Failed to get approvals: {response.text}"
        data = response.json()
        
        print(f"✓ Admin approvals: pending={data.get('pending_count')}, invited={data.get('invited_count')}")
        
        # Should have at least 1 pending request
        assert data.get("pending_count", 0) >= 1, \
            "Admin should see at least 1 pending request"
        
        # Find our test user's request
        pending = data.get("pending_requests", [])
        test_request = next((r for r in pending if r.get("email") == TEST_USER_EMAIL), None)
        
        assert test_request is not None, \
            f"Test user's request not found in pending requests. Pending emails: {[r.get('email') for r in pending]}"
        
        print(f"✓ Found test user's pending request: {test_request.get('id')}")
        
        # Update membership_id if needed
        if not TestJoinFlowBugFix.membership_id:
            TestJoinFlowBugFix.membership_id = test_request.get("id")
    
    def test_09_admin_approves_with_creative_user_role(self):
        """
        CRITICAL: Admin approves request with CREATIVE_USER role (NOT admin)
        This is the key test - user should get exactly the role admin assigns
        """
        response = requests.post(
            f"{BASE_URL}/api/entry/admin/approvals/{TestJoinFlowBugFix.membership_id}/approve",
            headers={
                "Authorization": f"Bearer {TestJoinFlowBugFix.admin_token}",
                "Content-Type": "application/json"
            },
            json={
                "role": "CREATIVE_USER",
                "department": "CREATIVE"
            }
        )
        
        assert response.status_code == 200, f"Approval failed: {response.text}"
        data = response.json()
        
        print(f"✓ Request approved:")
        print(f"  - Status: {data.get('status')}")
        print(f"  - Role: {data.get('role')}")
        
        # Verify status is ACTIVE
        assert data.get("status") == "ACTIVE", \
            f"Status should be ACTIVE, got {data.get('status')}"
        
        # CRITICAL: Verify role is CREATIVE_USER (not admin)
        assert data.get("role") == "CREATIVE_USER", \
            f"BUG: Role should be CREATIVE_USER, got {data.get('role')}"
        
        print("✓ BUG FIX VERIFIED: User approved with CREATIVE_USER role (not auto-admin)")
    
    def test_10_verify_user_has_active_membership_with_correct_role(self):
        """Verify user now has ACTIVE membership with CREATIVE_USER role"""
        response = requests.get(
            f"{BASE_URL}/api/entry/memberships/my-requests",
            headers={"Authorization": f"Bearer {TestJoinFlowBugFix.test_user_token}"}
        )
        
        assert response.status_code == 200
        data = response.json()
        
        print(f"✓ User memberships after approval: active={len(data.get('active', []))}")
        
        # Should now have 1 active membership
        assert len(data.get("active", [])) >= 1, \
            "User should have at least 1 active membership after approval"
        
        assert data.get("has_active") == True, \
            "has_active should be True after approval"
        
        # Find the active membership
        active = data.get("active", [])
        membership = next((m for m in active if m.get("workspace_id") == WORKSPACE_ID), None)
        
        assert membership is not None, \
            f"Active membership for workspace {WORKSPACE_ID} not found"
        
        # CRITICAL: Verify role is CREATIVE_USER (not admin)
        assert membership.get("role") == "CREATIVE_USER", \
            f"BUG: Membership role should be CREATIVE_USER, got {membership.get('role')}"
        
        # Verify status is ACTIVE
        assert membership.get("status") == "ACTIVE", \
            f"Membership status should be ACTIVE, got {membership.get('status')}"
        
        print(f"✓ BUG FIX VERIFIED: User has ACTIVE membership with role={membership.get('role')}")
    
    def test_11_verify_user_is_not_admin_in_database(self):
        """Final verification: Check user's role via /auth/me endpoint"""
        response = requests.get(
            f"{BASE_URL}/api/auth/me",
            headers={"Authorization": f"Bearer {TestJoinFlowBugFix.test_user_token}"}
        )
        
        assert response.status_code == 200
        user = response.json()
        
        print(f"✓ User profile after approval:")
        print(f"  - email: {user.get('email')}")
        print(f"  - role: {user.get('role')}")
        print(f"  - system_role: {user.get('system_role')}")
        print(f"  - department: {user.get('department')}")
        print(f"  - tenant_id: {user.get('tenant_id')}")
        
        # CRITICAL: User should NOT be admin
        assert user.get("role") not in ["admin", "SYSTEM_ADMIN", "LABEL_ADMIN"], \
            f"BUG: User role is {user.get('role')} - should NOT be admin"
        
        # User should have the workspace tenant_id now
        assert user.get("tenant_id") == WORKSPACE_ID, \
            f"User tenant_id should be {WORKSPACE_ID}, got {user.get('tenant_id')}"
        
        # System role should be CREATIVE_USER
        assert user.get("system_role") == "CREATIVE_USER", \
            f"User system_role should be CREATIVE_USER, got {user.get('system_role')}"
        
        print("✓ BUG FIX FULLY VERIFIED: User is NOT admin, has correct CREATIVE_USER role")


class TestJoinFlowEdgeCases:
    """Test edge cases for join flow"""
    
    def test_duplicate_join_request_rejected(self):
        """Verify duplicate join request is rejected"""
        # Use the token from previous test class
        if not TestJoinFlowBugFix.test_user_token:
            pytest.skip("No test user token available")
        
        response = requests.post(
            f"{BASE_URL}/api/entry/workspaces/{WORKSPACE_ID}/join-request",
            headers={
                "Authorization": f"Bearer {TestJoinFlowBugFix.test_user_token}",
                "Content-Type": "application/json"
            },
            json={"message": "Duplicate request"}
        )
        
        # Should fail because user already has active membership
        assert response.status_code == 400, \
            f"Duplicate join request should be rejected, got {response.status_code}"
        
        data = response.json()
        print(f"✓ Duplicate request correctly rejected: {data.get('detail')}")
    
    def test_workspace_lookup_invalid_code(self):
        """Verify invalid workspace code returns 404"""
        response = requests.get(
            f"{BASE_URL}/api/entry/workspaces/lookup?code=INVALID-CODE-123"
        )
        
        assert response.status_code == 404, \
            f"Invalid code should return 404, got {response.status_code}"
        
        print("✓ Invalid workspace code correctly returns 404")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
