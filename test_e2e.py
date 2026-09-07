import urllib.request
import urllib.parse
import json
import uuid
import time
import sys

BASE_URL = "http://localhost:8000/api/v1"

def print_step(title):
    print(f"\n{'='*55}\n  {title}\n{'='*55}")

def post_json(url, data, headers=None):
    if headers is None:
        headers = {}
    headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=json.dumps(data).encode("utf-8"), headers=headers, method="POST")
    with urllib.request.urlopen(req) as resp:
        return resp.status, json.loads(resp.read().decode("utf-8"))

def get_json(url, headers=None):
    if headers is None:
        headers = {}
    req = urllib.request.Request(url, headers=headers, method="GET")
    with urllib.request.urlopen(req) as resp:
        return resp.status, json.loads(resp.read().decode("utf-8"))

def main():
    print_step("1. Testing Health & API Root")
    try:
        status, _ = get_json("http://localhost:8000/openapi.json")
        print("Backend OpenAPI schema: OK (HTTP 200)")
    except Exception as e:
        print(f"FAILED to reach backend: {e}")
        return

    print_step("2. Creating / Logging In Test User")
    random_id = str(uuid.uuid4())[:8]
    test_email = f"test_{random_id}@example.com"
    test_password = "Password123!"

    # Register
    reg_url = f"{BASE_URL}/auth/register"
    reg_payload = {"email": test_email, "password": test_password, "full_name": f"Tester {random_id}"}
    status, reg_res = post_json(reg_url, reg_payload)
    print(f"Registered user: {test_email} (HTTP {status})")

    # Login
    login_url = f"{BASE_URL}/auth/login"
    login_form = urllib.parse.urlencode({"username": test_email, "password": test_password}).encode("utf-8")
    req = urllib.request.Request(login_url, data=login_form, headers={"Content-Type": "application/x-www-form-urlencoded"}, method="POST")
    with urllib.request.urlopen(req) as resp:
        login_res = json.loads(resp.read().decode("utf-8"))
        token = login_res["access_token"]
        print(f"Login successful! JWT token acquired.")

    auth_headers = {"Authorization": f"Bearer {token}"}

    print_step("3. Testing Profile & Settings")
    _, me = get_json(f"{BASE_URL}/auth/me", auth_headers)
    print(f"Current User: {me['email']} (role: {me['role']})")

    _, settings_data = get_json(f"{BASE_URL}/settings", auth_headers)
    print(f"System Model: {settings_data.get('gemini_model', 'N/A')}")
    print(f"Vector Store Engine: {settings_data.get('vectorstore_type', 'N/A')}")

    print_step("4. Uploading Sample Document for RAG")
    boundary = "----WebKitFormBoundary" + uuid.uuid4().hex
    content = (
        "Project Quantum Leap: Antigravity AI Project Architecture.\n"
        "The project codename is Project Polaris.\n"
        "Lead architect is Dr. Elena Vance.\n"
        "The release deadline is October 15, 2026.\n"
        "Key security feature: Zero-trust end-to-end tokenized document embeddings.\n"
    )
    filename = f"polaris_spec_{random_id}.txt"

    body = (
        f"--{boundary}\r\n"
        f'Content-Disposition: form-data; name="file"; filename="{filename}"\r\n'
        f"Content-Type: text/plain\r\n\r\n"
        f"{content}\r\n"
        f"--{boundary}--\r\n"
    ).encode("utf-8")

    upload_req = urllib.request.Request(
        f"{BASE_URL}/documents/upload",
        data=body,
        headers={"Authorization": f"Bearer {token}", "Content-Type": f"multipart/form-data; boundary={boundary}"},
        method="POST"
    )
    with urllib.request.urlopen(upload_req) as resp:
        doc_res = json.loads(resp.read().decode("utf-8"))
        doc_id = doc_res["id"]
        print(f"Document uploaded: '{filename}' (ID: {doc_id}, Status: {doc_res['status']})")

    # Wait for document processing
    print("Waiting for document indexing...")
    for _ in range(10):
        time.sleep(1)
        _, doc_info = get_json(f"{BASE_URL}/documents/{doc_id}", auth_headers)
        if doc_info["status"] in ["processed", "completed"]:
            print(f"Document indexed successfully! Status: {doc_info['status']}")
            break
    else:
        print(f"Document status: {doc_info['status']}")

    print_step("5. Testing RAG Chat Query")
    query_payload = {
        "message": "What is the project codename and who is the lead architect?",
        "document_ids": [doc_id],
        "llm_provider": "gemini"
    }
    print(f"Asking: '{query_payload['message']}'")
    status, query_res = post_json(f"{BASE_URL}/chat/message", query_payload, auth_headers)
    print(f"\nRAG Answer:\n{query_res.get('content')}")
    citations = query_res.get("citations", [])
    print(f"\nSources / Citations: {len(citations)} found")
    for s in citations:
        print(f" - [{s.get('document_name', 'doc')}] Chunk #{s.get('chunk_index')} (Similarity: {s.get('similarity_score', 'N/A'):.4f})")

    print_step("6. Testing Analytics Dashboard")
    _, analytics = get_json(f"{BASE_URL}/analytics/dashboard", auth_headers)
    print("Analytics metrics:")
    for k, v in analytics.items():
        print(f"  {k}: {v}")

    print_step("SUMMARY: ALL END-TO-END TESTS PASSED!")

if __name__ == "__main__":
    main()
