import os
import json
import time
import httpx
from typing import List, Dict, Any, Tuple, Optional
from app.core.config import settings
from app.services.vectorstore_service import vectorstore_service
from app.schemas.chat import SourceCitation

try:
    import google.generativeai as genai
except ImportError:
    genai = None

try:
    from langchain_google_genai import ChatGoogleGenerativeAI
except ImportError:
    try:
        from langchain_community.chat_models import ChatGoogleGenerativeAI
    except ImportError:
        ChatGoogleGenerativeAI = None

try:
    from langchain_openai import ChatOpenAI
except ImportError:
    try:
        from langchain_community.chat_models import ChatOpenAI
    except ImportError:
        ChatOpenAI = None

from langchain.prompts import PromptTemplate


class GeminiDirectLLM:
    """Fast, direct Google Generative AI wrapper with automatic model fallback."""
    FALLBACK_MODELS = [
        "gemini-3.5-flash-lite",
        "gemini-flash-lite-latest",
        "gemini-3.1-flash-lite-preview",
        "gemini-3-flash-preview",
    ]

    def __init__(self, model_name: str, api_key: str, temperature: float = 0.2):
        genai.configure(api_key=api_key)
        self.model_name = model_name.replace("models/", "")
        self.model = genai.GenerativeModel(self.model_name)
        self.generation_config = genai.GenerationConfig(temperature=temperature)

    def invoke(self, prompt: Any):
        prompt_text = prompt if isinstance(prompt, str) else str(prompt)
        candidates = [self.model_name] + [m for m in self.FALLBACK_MODELS if m != self.model_name]
        last_error = None
        for cand in candidates:
            try:
                model = self.model if cand == self.model_name else genai.GenerativeModel(cand)
                response = model.generate_content(
                    prompt_text,
                    generation_config=self.generation_config,
                    request_options={"timeout": 25},
                )
                class Result:
                    def __init__(self, text):
                        self.content = text
                if cand != self.model_name:
                    print(f"GeminiDirectLLM: primary '{self.model_name}' unavailable, succeeded with fallback '{cand}'")
                    self.model_name = cand
                    self.model = model
                return Result(response.text if hasattr(response, 'text') else str(response))
            except Exception as e:
                last_error = e
                err_str = str(e)
                if "API_KEY_INVALID" in err_str or "API key not valid" in err_str:
                    raise
                print(f"GeminiDirectLLM: model '{cand}' failed ({type(e).__name__}: {err_str[:160]})")
        raise last_error


class OllamaDirectLLM:
    """Direct Ollama HTTP wrapper compatible with LangChain's invoke interface."""
    def __init__(self, base_url: str, model_name: str, temperature: float = 0.2):
        self.base_url = base_url.rstrip("/")
        self.model_name = model_name
        self.temperature = temperature

    def invoke(self, prompt: Any):
        prompt_text = prompt if isinstance(prompt, str) else str(prompt)
        resp = httpx.post(
            f"{self.base_url}/api/chat",
            json={
                "model": self.model_name,
                "messages": [{"role": "user", "content": prompt_text}],
                "stream": False,
                "options": {"temperature": self.temperature},
            },
            timeout=60.0,
        )
        resp.raise_for_status()
        data = resp.json()
        text = data.get("message", {}).get("content", "") or data.get("response", "")

        class Result:
            def __init__(self, content):
                self.content = content

        return Result(text)


class RAGService:
    def __init__(self):
        pass

    def get_llm(self, provider: str = None):
        provider = (provider or settings.LLM_PROVIDER or "gemini").lower()
        
        is_placeholder = lambda key: not key or "your-" in key.lower() or "placeholder" in key.lower()

        if provider == "gemini" and settings.GEMINI_API_KEY and not is_placeholder(settings.GEMINI_API_KEY):
            if genai:
                try:
                    return GeminiDirectLLM(
                        model_name=settings.GEMINI_MODEL,
                        api_key=settings.GEMINI_API_KEY,
                        temperature=0.2
                    )
                except Exception as e:
                    print(f"Failed to initialize GeminiDirectLLM: {e}")
            if ChatGoogleGenerativeAI:
                try:
                    return ChatGoogleGenerativeAI(
                        model=settings.GEMINI_MODEL,
                        google_api_key=settings.GEMINI_API_KEY,
                        temperature=0.2,
                        max_retries=0,
                        request_timeout=20
                    )
                except Exception as e:
                    print(f"Failed to initialize ChatGoogleGenerativeAI: {e}")
                    return None
            return None

        elif provider == "openai" and settings.OPENAI_API_KEY and not is_placeholder(settings.OPENAI_API_KEY):
            if ChatOpenAI:
                try:
                    return ChatOpenAI(
                        model=settings.OPENAI_MODEL,
                        openai_api_key=settings.OPENAI_API_KEY,
                        temperature=0.2,
                        max_retries=0,
                        request_timeout=20
                    )
                except Exception as e:
                    print(f"Failed to initialize ChatOpenAI: {e}")
                    return None
            return None

        elif provider == "ollama":
            return OllamaDirectLLM(
                base_url=settings.OLLAMA_BASE_URL,
                model_name=settings.OLLAMA_MODEL,
                temperature=0.2,
            )

        else:
            return None

    def format_context_and_citations(self, search_results: List[Tuple[Any, float]]) -> Tuple[str, List[SourceCitation]]:
        context_parts = []
        citations = []

        for idx, (doc, sim_score) in enumerate(search_results):
            meta = doc.metadata
            doc_id = meta.get("document_id", 0)
            doc_name = meta.get("document_name", "Unknown Document")
            page_num = meta.get("page_number", 1)
            chunk_idx = meta.get("chunk_index", 0)
            content = doc.page_content

            context_parts.append(
                f"--- SOURCE {idx+1} [Document: {doc_name}, Page: {page_num}] ---\n{content}\n"
            )

            citations.append(SourceCitation(
                document_id=doc_id,
                document_name=doc_name,
                page_number=page_num,
                chunk_index=chunk_idx,
                similarity_score=sim_score,
                content=content
            ))

        formatted_context = "\n".join(context_parts)
        return formatted_context, citations

    def generate_response(
        self,
        query: str,
        chat_history: List[Dict[str, str]] = None,
        document_ids: Optional[List[int]] = None,
        provider: Optional[str] = None
    ) -> Tuple[str, List[SourceCitation], float]:
        """
        Executes complete RAG pipeline:
        1. Retrieval top-k chunks from vector store
        2. Format prompt context
        3. Query LLM (Gemini or OpenAI)
        4. Return (answer_text, list_of_citations, response_time_ms)
        """
        start_time = time.time()
        q_lower = query.strip().lower()

        # Handle generic greetings
        greetings = ["hi", "hello", "hey", "hi!", "hello!", "hey!", "who are you", "what can you do", "help"]
        if q_lower in greetings:
            elapsed_ms = (time.time() - start_time) * 1000.0
            greeting_msg = (
                "👋 **Hello! Welcome to Smart Document RAG Assistant.**\n\n"
                "I am your intelligent document analysis assistant. Here is what you can do:\n"
                "• 📄 **Upload Documents**: Go to the **Upload Document** page to upload PDF, DOCX, or TXT files.\n"
                "• 🔍 **Smart Q&A**: Ask specific questions or request summaries of your uploaded documents.\n"
                "• 💡 **AI Insights**: Gemini LLM is active and ready to answer with exact document citations.\n\n"
                "How can I help you with your documents today?"
            )
            return greeting_msg, [], round(elapsed_ms, 2)

        # Broad search query for explanation/summarization/findings requests
        search_query = query
        is_summary_request = any(kw in q_lower for kw in [
            "explain", "summarize", "summary", "overview", "what is this", "about",
            "findings", "main finding", "main point", "conclusion", "key point",
            "uploaded document", "the document", "in the document", "document finding",
            "tell me about", "what does", "describe"
        ])
        if is_summary_request:
            search_query = f"{query} document summary overview main points key findings conclusions"

        # Step 1: Retrieval
        search_results = vectorstore_service.similarity_search_with_score(
            query=search_query,
            top_k=5,
            document_ids=document_ids
        )

        if not search_results and is_summary_request:
            # Try searching with general text tokens
            search_results = vectorstore_service.similarity_search_with_score(
                query="introduction overview abstract summary main points results findings",
                top_k=5,
                document_ids=document_ids
            )

        # Fallback to introductory document chunks if vector search still yielded 0 results
        if not search_results:
            fallback = vectorstore_service.get_fallback_chunks(document_ids=document_ids, limit=5)
            if fallback:
                search_results = fallback

        if not search_results:
            context = "No relevant document chunks found in vector index."
            citations = []
        else:
            context, citations = self.format_context_and_citations(search_results)

        # Step 2: Build RAG Prompt
        prompt_template = """You are Smart Document RAG Assistant, an expert AI research assistant.
Answer the user's question accurately using the provided document context below. 
If the context does not contain enough information to fully answer, state what is known from the documents and clarify what is missing.
Always cite facts accurately from the provided source documents.

--- DOCUMENT CONTEXT ---
{context}

--- CONVERSATION HISTORY ---
{history}

--- USER QUESTION ---
{question}

Provide a well-structured, clear response using Markdown syntax (headers, bullet points, code blocks where appropriate).
"""

        formatted_history = ""
        if chat_history:
            formatted_history = "\n".join([f"{msg['role'].capitalize()}: {msg['content']}" for msg in chat_history[-6:]])

        prompt = prompt_template.format(
            context=context,
            history=formatted_history,
            question=query
        )

        # Step 3: Invoke LLM
        llm = self.get_llm(provider)

        if llm:
            try:
                response = llm.invoke(prompt)
                answer = response.content if hasattr(response, 'content') else str(response)
            except Exception as e:
                err_str = str(e)
                print(f"RAGService LLM invoke error ({type(e).__name__}): {err_str}")
                if "API_KEY_INVALID" in err_str or "API key not valid" in err_str:
                    answer = (
                        f"**[Invalid API Key]**\n\n"
                        f"The configured Gemini API key is invalid.\n\n"
                        f"**Retrieved Document Context:**\n{context}\n\n"
                        f"💡 *Update your Gemini API key in `backend/.env` or in the Settings page to enable full AI responses.*"
                    )
                else:
                    # If LLM call fails, return the retrieved context nicely
                    if citations:
                        summary_lines = [f"• **[{c.document_name} - Page {c.page_number}]**: {c.content[:300]}..." for c in citations]
                        formatted_chunks = "\n".join(summary_lines)
                        answer = f"### 📄 Retrieved Document Context\n\n{formatted_chunks}"
                    else:
                        answer = f"No direct context found for: **\"{query}\"**."
        else:
            # Fallback smart response when LLM is unavailable
            if citations:
                summary_lines = []
                for c in citations:
                    summary_lines.append(f"• **[{c.document_name} - Page {c.page_number}]**: {c.content[:250]}...")
                formatted_chunks = "\n".join(summary_lines)
                
                answer = (
                    f"### 📄 Document Analysis Overview\n\n"
                    f"Here are the key excerpts retrieved from your uploaded documents for: **\"{query}\"**\n\n"
                    f"{formatted_chunks}"
                )
            else:
                answer = (
                    f"### 📄 Document Analysis\n\n"
                    f"No relevant document chunks found matching: **\"{query}\"**.\n\n"
                    f"**Suggestions:**\n"
                    f"1. Make sure you have uploaded a document on the **Upload Document** page.\n"
                    f"2. Try asking specific questions about facts or sections in your document."
                )

        elapsed_ms = (time.time() - start_time) * 1000.0
        return answer, citations, round(elapsed_ms, 2)

    def summarize_text(self, text: str, provider: Optional[str] = None) -> Tuple[str, List[str]]:
        """Generates a concise summary and extracts keywords from text with safe fallback."""
        truncated_text = text[:4000]

        try:
            llm = self.get_llm(provider)
            if llm:
                prompt = (
                    "Summarize the following document in 2-3 clear bullet points, "
                    "followed by a line 'KEYWORDS: comma, separated, terms':\n\n"
                    f"{truncated_text}"
                )
                res = llm.invoke(prompt)
                raw_out = res.content if hasattr(res, 'content') else str(res)
                
                if "KEYWORDS:" in raw_out:
                    parts = raw_out.split("KEYWORDS:")
                    summary = parts[0].strip()
                    keywords = [k.strip() for k in parts[1].split(",") if k.strip()]
                    return summary, keywords[:8]
                else:
                    return raw_out.strip(), []
        except Exception as e:
            print(f"LLM summarization fallback triggered: {e}")

        # Fallback simple extractive summary
        sentences = [s.strip() for s in truncated_text.replace("\n", " ").split(". ") if len(s.strip()) > 15]
        summary = ". ".join(sentences[:3]) + "." if sentences else truncated_text[:250]
        words = [w.strip(".,()[]{}:;\"'").lower() for w in truncated_text.split() if len(w) > 4 and w.isalpha()]
        keywords = list(dict.fromkeys(words))[:6]
        return f"Summary of document:\n• {summary}", keywords


rag_service = RAGService()
