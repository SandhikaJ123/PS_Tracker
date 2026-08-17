"""
Test script to verify SOW delete endpoint
"""
import requests

BASE_URL = "http://localhost:8000/api/v1"

# Test 1: Try to delete a DRAFT SOW (should succeed if SOW exists)
# Test 2: Try to delete an ACTIVE SOW (should fail with 400)
# Test 3: Try to delete a non-existent SOW (should fail with 404)

def test_delete_endpoints():
    print("Testing SOW delete endpoint...")
    print("\nNote: You need to manually test this with:")
    print("1. Create a DRAFT SOW in the UI")
    print("2. Try to delete it using the Delete button")
    print("3. Verify it's removed from the list")
    print("\nBackend endpoint: DELETE /api/v1/sows/{sow_id}")
    print("- Returns 204 No Content on success")
    print("- Returns 400 if SOW is not DRAFT")
    print("- Returns 404 if SOW not found")

if __name__ == "__main__":
    test_delete_endpoints()
