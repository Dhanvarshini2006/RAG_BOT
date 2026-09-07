# Testing & Quality Assurance Guide

## Automated Backend Unit Tests

Run automated backend tests using `pytest`:

```bash
cd backend
python -m pytest tests/
```

### Verified Test Cases:
1. `test_root_endpoint`: Validates backend server health check status (`online`).
2. `test_auth_flow`: Verifies user registration, bcrypt password hashing, login token generation, and `/auth/me` protected endpoint access.

---

## Manual End-to-End Verification Checklist

### 1. User Registration & Authentication
- [ ] Open frontend at `http://localhost:3000`.
- [ ] Click **Get Started** and register a new account.
- [ ] Verify first registered user is automatically granted `admin` role privileges.
- [ ] Sign in with credentials and verify JWT token storage in `localStorage`.

### 2. Document Upload & Parsing
- [ ] Navigate to **Documents** page.
- [ ] Drag and drop `sample_documents/sample_research_paper.txt` or `sample_documents/sample_data.csv`.
- [ ] Observe chunking progress bar and indexed status.
- [ ] Click **View Auto Summary** eye icon to review executive summary and key entities.

### 3. RAG Conversational Chat & Citations
- [ ] Navigate to **AI Chat RAG** page.
- [ ] Ask a query related to the uploaded sample file (e.g. *"What are the main findings in the study?"*).
- [ ] Verify instant response generation with Markdown headers and bullet points.
- [ ] Click **View Sources** button on the assistant message card.
- [ ] Confirm exact document name, page number, similarity match percentage, and matching snippet text.
- [ ] Click **Text-to-Speech** audio button to listen to speech synthesis.
- [ ] Test **Export TXT** to download conversation transcript.

### 4. System Analytics & Theme Toggle
- [ ] Navigate to **Analytics** page.
- [ ] Review query count cards, latency stats, and document format breakdown charts.
- [ ] Click the **Theme Toggle** (Sun/Moon icon) in the header to verify seamless Dark/Light mode switching.
