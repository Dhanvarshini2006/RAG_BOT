import uuid
from pathlib import Path
from unittest.mock import patch, MagicMock
from app.core.config import settings
from app.services.doc_processor import doc_processor
from app.services.rag_service import rag_service


SAMPLE_DIR = Path(__file__).resolve().parent.parent.parent / "sample_documents"


def _register_and_login(client, full_name: str, email: str, password: str = "SecretPassword123"):
    reg_res = client.post(
        "/api/v1/auth/register",
        json={"full_name": full_name, "email": email, "password": password},
    )
    assert reg_res.status_code == 200, reg_res.text

    login_res = client.post(
        "/api/v1/auth/login",
        data={"username": email, "password": password},
    )
    assert login_res.status_code == 200, login_res.text
    token = login_res.json()["access_token"]
    return reg_res.json(), {"Authorization": f"Bearer {token}"}


def test_root_endpoint(client):
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "online"
    assert "Smart Document RAG Assistant" in data["app"]


def test_full_auth_documents_chat_search_admin_flow(client):
    # 1. First user becomes admin; second becomes regular user
    admin_user, admin_headers = _register_and_login(
        client, "Admin User", f"admin_{uuid.uuid4().hex[:8]}@example.com"
    )
    assert admin_user["role"] == "admin"

    regular_user, user_headers = _register_and_login(
        client, "Regular User", f"user_{uuid.uuid4().hex[:8]}@example.com"
    )
    assert regular_user["role"] == "user"

    # Verify /auth/me & profile update (including avatar_url)
    me_res = client.get("/api/v1/auth/me", headers=user_headers)
    assert me_res.status_code == 200
    assert me_res.json()["email"] == regular_user["email"]

    prof_res = client.put(
        "/api/v1/auth/profile",
        headers=user_headers,
        json={"full_name": "Updated User", "avatar_url": "https://example.com/u.png"},
    )
    assert prof_res.status_code == 200
    assert prof_res.json()["full_name"] == "Updated User"
    assert prof_res.json()["avatar_url"] == "https://example.com/u.png"

    # 2. Upload sample TXT, CSV, DOCX, PDF as admin
    uploaded_ids = []
    for fname, mime in [
        ("sample_company_policy.txt", "text/plain"),
        ("sample_data.csv", "text/csv"),
        ("sample_guide.docx", "application/vnd.openxmlformats-officedocument.wordprocessingml.document"),
        ("sample_architecture.pdf", "application/pdf"),
    ]:
        fpath = SAMPLE_DIR / fname
        assert fpath.exists(), f"Missing sample file: {fpath}"
        with open(fpath, "rb") as f:
            up_res = client.post(
                "/api/v1/documents/upload",
                headers=admin_headers,
                files={"file": (fname, f, mime)},
            )
        assert up_res.status_code == 200, up_res.text
        body = up_res.json()
        assert body["status"] == "processed"
        assert body["chunk_count"] >= 1
        uploaded_ids.append(body["id"])

    # Invalid extension rejected
    bad_up = client.post(
        "/api/v1/documents/upload",
        headers=admin_headers,
        files={"file": ("malware.exe", b"binary", "application/octet-stream")},
    )
    assert bad_up.status_code == 400

    # Summary endpoint works
    sum_res = client.get(f"/api/v1/documents/{uploaded_ids[0]}/summary", headers=admin_headers)
    assert sum_res.status_code == 200
    assert sum_res.json()["document_id"] == uploaded_ids[0]

    # 3. Chat session creation, patch (favorite/rename), RAG query & cross-user isolation
    sess_res = client.post("/api/v1/chat/sessions?title=Policy+QA", headers=admin_headers)
    assert sess_res.status_code == 200
    session_id = sess_res.json()["id"]

    patch_res = client.patch(
        f"/api/v1/chat/sessions/{session_id}",
        headers=admin_headers,
        json={"title": "Updated Policy QA", "is_favorite": "true"},
    )
    assert patch_res.status_code == 200
    assert patch_res.json()["title"] == "Updated Policy QA"
    assert patch_res.json()["is_favorite"] == "true"

    # Regular user CANNOT query admin's private document_id
    cross_res = client.post(
        "/api/v1/chat/message",
        headers=user_headers,
        json={"message": "What is the home office stipend?", "document_ids": [uploaded_ids[0]]},
    )
    assert cross_res.status_code == 404

    # Admin queries their uploaded policy doc
    msg_res = client.post(
        "/api/v1/chat/message",
        headers=admin_headers,
        json={
            "session_id": session_id,
            "message": "What is the remote work eligibility and home office stipend?",
            "document_ids": [uploaded_ids[0]],
        },
    )
    assert msg_res.status_code == 200, msg_res.text
    msg_data = msg_res.json()
    assert msg_data["role"] == "assistant"
    assert len(msg_data["citations"]) >= 1

    # Verify history messages endpoint
    hist_res = client.get(f"/api/v1/chat/sessions/{session_id}/messages", headers=admin_headers)
    assert hist_res.status_code == 200
    assert len(hist_res.json()) == 2

    # 4. Search & Analytics scoping
    search_res = client.get("/api/v1/search?q=remote", headers=admin_headers)
    assert search_res.status_code == 200
    assert len(search_res.json()["documents"]) >= 1

    admin_stats = client.get("/api/v1/analytics/dashboard", headers=admin_headers).json()
    user_stats = client.get("/api/v1/analytics/dashboard", headers=user_headers).json()
    assert admin_stats["total_documents"] >= 4
    assert user_stats["total_documents"] == 0

    # 5. Settings RBAC: non-admin can read, only admin can update
    get_set = client.get("/api/v1/settings", headers=user_headers)
    assert get_set.status_code == 200
    assert "vectorstore_type" in get_set.json()

    forbidden_set = client.post(
        "/api/v1/settings",
        headers=user_headers,
        json={"chunk_size": 500},
    )
    assert forbidden_set.status_code == 403

    ok_set = client.post(
        "/api/v1/settings",
        headers=admin_headers,
        json={"chunk_size": 600, "chunk_overlap": 100, "ollama_model": "mistral"},
    )
    assert ok_set.status_code == 200
    assert ok_set.json()["chunk_size"] == 600
    assert ok_set.json()["ollama_model"] == "mistral"
    assert settings.DEFAULT_CHUNK_SIZE == 600

    # Verify DocProcessor respects dynamic chunk_size from settings
    long_text_chunks = doc_processor._get_splitter().split_text("word " * 400)
    assert len(long_text_chunks) >= 3

    # 6. Admin endpoints: RBAC, vector store status & switch (FAISS <-> Chroma)
    assert client.get("/api/v1/admin/users", headers=user_headers).status_code == 403
    assert client.get("/api/v1/admin/users", headers=admin_headers).status_code == 200
    assert client.get("/api/v1/admin/vector-store", headers=admin_headers).status_code == 200

    switch_chroma = client.post(
        "/api/v1/admin/vector-store/switch",
        headers=admin_headers,
        json={"store_type": "chroma"},
    )
    assert switch_chroma.status_code == 200, switch_chroma.text
    assert switch_chroma.json()["active_store"] == "chroma"

    switch_faiss = client.post(
        "/api/v1/admin/vector-store/switch",
        headers=admin_headers,
        json={"store_type": "faiss"},
    )
    assert switch_faiss.status_code == 200, switch_faiss.text
    assert switch_faiss.json()["active_store"] == "faiss"

    # Cleanup a document and session
    del_doc = client.delete(f"/api/v1/documents/{uploaded_ids[-1]}", headers=admin_headers)
    assert del_doc.status_code == 204
    del_sess = client.delete(f"/api/v1/chat/sessions/{session_id}", headers=admin_headers)
    assert del_sess.status_code == 204


def test_ollama_llm_provider_integration():
    mock_resp = MagicMock()
    mock_resp.json.return_value = {"message": {"content": "Mocked Ollama answer."}}
    mock_resp.raise_for_status.return_value = None

    with patch("app.services.rag_service.httpx.post", return_value=mock_resp) as mocked_post:
        llm = rag_service.get_llm("ollama")
        assert llm is not None
        out = llm.invoke("Hello Ollama")
        assert out.content == "Mocked Ollama answer."
        mocked_post.assert_called_once()


def test_rate_limited_embeddings_retries_on_429():
    from app.services.embedding_service import RateLimitedEmbeddings

    calls = {"count": 0}

    class FlakyEmbeddings:
        def embed_documents(self, texts):
            calls["count"] += 1
            if calls["count"] == 1:
                raise RuntimeError("429 Quota exceeded. Please retry in 1.2s.")
            return [[0.1, 0.2] for _ in texts]

        def embed_query(self, text):
            return [0.1, 0.2]

    wrapper = RateLimitedEmbeddings(FlakyEmbeddings(), batch_size=2, max_retries=3)
    with patch("app.services.embedding_service.time.sleep") as mock_sleep:
        vecs = wrapper.embed_documents(["a", "b", "c"])
    assert len(vecs) == 3
    assert calls["count"] == 3  # batch1 fail + batch1 retry + batch2
    mock_sleep.assert_any_call(2.2)
