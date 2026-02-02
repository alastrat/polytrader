"""
Memory Manager - Unlimited memory via JSONL + Markdown.

Based on Clawdbot architecture:
1. Session transcripts in JSONL - full conversation history
2. Memory files as markdown in memory/ folder
3. Hybrid search: vector + keyword for best recall
4. No forgetting curve - memory persists forever with equal weight

The agent writes its own memories using standard file tools.
There's no special memory-write API - just markdown files.
"""

import json
import logging
import os
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Any, Optional
from uuid import UUID

from src.config import settings

logger = logging.getLogger(__name__)

# Lazy import for embeddings
_embedding_provider = None

def _get_embedding_provider():
    """Get embedding provider lazily to avoid circular imports."""
    global _embedding_provider
    if _embedding_provider is None:
        try:
            from src.agent.providers.embeddings import get_embedding_provider
            _embedding_provider = get_embedding_provider()
        except Exception as e:
            logger.warning(f"Embedding provider unavailable: {e}")
            _embedding_provider = False  # Mark as unavailable
    return _embedding_provider if _embedding_provider else None


class MemoryManager:
    """
    Dual memory system:
    1. Session JSONL - full conversation history with tool calls
    2. Memory Markdown - agent-written persistent knowledge

    Uses hybrid search (vector + keyword) for retrieval.
    Memory persists forever with no forgetting curve.
    """

    def __init__(self, agent_id: UUID, session_id: Optional[str] = None):
        self.agent_id = agent_id
        self.session_id = session_id

        # Set up paths
        base_dir = os.getenv("AGENT_DATA_DIR", "data/agents")
        self.base_path = Path(base_dir) / str(agent_id)
        self.sessions_path = self.base_path / "sessions"
        self.memory_path = self.base_path / "memory"

        self._ensure_paths()
        self._init_search_db()

    def _ensure_paths(self):
        """Create necessary directories."""
        self.sessions_path.mkdir(parents=True, exist_ok=True)
        self.memory_path.mkdir(parents=True, exist_ok=True)

    def _init_search_db(self):
        """Initialize SQLite with FTS5 for hybrid search."""
        db_path = self.base_path / "memory.db"
        self.db = sqlite3.connect(str(db_path))

        # Create FTS5 table for full-text search
        self.db.execute("""
            CREATE VIRTUAL TABLE IF NOT EXISTS memory_fts USING fts5(
                file_path,
                content,
                updated_at,
                tokenize='porter unicode61'
            )
        """)

        # Create table for embeddings (vector search)
        self.db.execute("""
            CREATE TABLE IF NOT EXISTS memory_embeddings (
                file_path TEXT PRIMARY KEY,
                embedding BLOB,
                updated_at TEXT
            )
        """)

        self.db.commit()

    # ==================== Session Management ====================

    def _get_session_file(self, session_id: Optional[str] = None) -> Path:
        """Get path to session JSONL file."""
        sid = session_id or self.session_id or "default"
        return self.sessions_path / f"{sid}.jsonl"

    async def load_session(self, session_id: Optional[str] = None) -> list[dict]:
        """
        Load session history from JSONL.

        Each line is a JSON object with:
        - timestamp
        - user_message
        - tool_calls
        - tool_results
        - assistant_response
        """
        session_file = self._get_session_file(session_id)

        if not session_file.exists():
            return []

        messages = []
        with open(session_file, "r") as f:
            for line in f:
                line = line.strip()
                if line:
                    try:
                        messages.append(json.loads(line))
                    except json.JSONDecodeError as e:
                        logger.warning(f"Failed to parse session line: {e}")
                        continue

        return messages

    async def append_to_session(
        self,
        user_message: str,
        assistant_response: str,
        tool_calls: Optional[list[dict]] = None,
        tool_results: Optional[list[Any]] = None,
        session_id: Optional[str] = None,
    ):
        """
        Append a turn to the session JSONL.

        This creates a complete record of the conversation including
        all tool calls and their results.
        """
        session_file = self._get_session_file(session_id)

        turn = {
            "timestamp": datetime.utcnow().isoformat(),
            "user_message": user_message,
            "tool_calls": tool_calls or [],
            "tool_results": tool_results or [],
            "assistant_response": assistant_response,
        }

        with open(session_file, "a") as f:
            f.write(json.dumps(turn) + "\n")

        logger.debug(f"Appended turn to session {session_file.name}")

    async def get_session_summary(self, session_id: Optional[str] = None) -> dict:
        """Get summary statistics for a session."""
        messages = await self.load_session(session_id)

        if not messages:
            return {"turns": 0, "tool_calls": 0, "started_at": None}

        total_tool_calls = sum(len(m.get("tool_calls", [])) for m in messages)

        return {
            "turns": len(messages),
            "tool_calls": total_tool_calls,
            "started_at": messages[0].get("timestamp") if messages else None,
            "last_activity": messages[-1].get("timestamp") if messages else None,
        }

    def list_sessions(self) -> list[str]:
        """List all session IDs for this agent."""
        sessions = []
        for f in self.sessions_path.glob("*.jsonl"):
            sessions.append(f.stem)
        return sorted(sessions, reverse=True)

    # ==================== Memory Files (Markdown) ====================

    async def write_memory(self, filename: str, content: str):
        """
        Write content to a memory file.

        The agent writes its own memories using this method.
        No special memory API - just markdown files.
        """
        # Ensure .md extension
        if not filename.endswith(".md"):
            filename += ".md"

        file_path = self.memory_path / filename
        file_path.parent.mkdir(parents=True, exist_ok=True)

        with open(file_path, "w") as f:
            f.write(content)

        # Update search index
        await self._index_memory_file(file_path)

        logger.info(f"Memory written to {filename}")

    async def read_memory(self, filename: str) -> str:
        """Read a memory file."""
        if not filename.endswith(".md"):
            filename += ".md"

        file_path = self.memory_path / filename

        if file_path.exists():
            return file_path.read_text()
        return ""

    async def append_memory(self, filename: str, content: str):
        """Append content to a memory file."""
        existing = await self.read_memory(filename)
        new_content = existing + "\n\n" + content if existing else content
        await self.write_memory(filename, new_content)

    def list_memory_files(self) -> list[str]:
        """List all memory files."""
        files = []
        for f in self.memory_path.rglob("*.md"):
            rel_path = f.relative_to(self.memory_path)
            files.append(str(rel_path))
        return sorted(files)

    async def get_all_memories(self) -> dict[str, str]:
        """Get all memory files as a dictionary."""
        memories = {}
        for filename in self.list_memory_files():
            memories[filename] = await self.read_memory(filename)
        return memories

    # ==================== Search ====================

    async def _index_memory_file(self, file_path: Path):
        """Index a memory file for search (FTS5 + embeddings)."""
        content = file_path.read_text()
        rel_path = str(file_path.relative_to(self.memory_path))
        now = datetime.utcnow().isoformat()

        # Update FTS index
        self.db.execute(
            "DELETE FROM memory_fts WHERE file_path = ?",
            (rel_path,)
        )
        self.db.execute(
            "INSERT INTO memory_fts (file_path, content, updated_at) VALUES (?, ?, ?)",
            (rel_path, content, now)
        )
        self.db.commit()

        # Update embeddings for vector search
        await self._update_embedding(rel_path, content)

    async def _update_embedding(self, file_path: str, content: str):
        """Generate and store embedding for a memory file."""
        provider = _get_embedding_provider()
        if not provider:
            return

        try:
            from src.agent.providers.embeddings import embedding_to_bytes

            # Generate embedding (truncate content if too long)
            text = content[:8000]  # Most embedding models have ~8k token limit
            embedding = await provider.embed(text)
            embedding_bytes = embedding_to_bytes(embedding)

            # Store in database
            self.db.execute(
                """
                INSERT OR REPLACE INTO memory_embeddings
                (file_path, embedding, updated_at)
                VALUES (?, ?, ?)
                """,
                (file_path, embedding_bytes, datetime.utcnow().isoformat())
            )
            self.db.commit()
            logger.debug(f"Updated embedding for {file_path}")

        except Exception as e:
            logger.warning(f"Failed to generate embedding for {file_path}: {e}")

    async def search(self, query: str, k: int = 5) -> list[dict]:
        """
        Hybrid search: FTS5 keyword + vector similarity.

        Searching "authentication bug" finds both:
        - "auth issues" (semantic via embeddings)
        - exact phrase matches (keyword via FTS5)

        Results are merged and deduplicated, with scores normalized.
        """
        # Get results from both search methods
        keyword_results = await self._keyword_search(query, k)
        vector_results = await self._vector_search(query, k)

        # Merge results (simple combination with deduplication)
        results = self._merge_search_results(keyword_results, vector_results, k)

        return results

    async def _vector_search(self, query: str, k: int) -> list[dict]:
        """Vector similarity search using embeddings."""
        provider = _get_embedding_provider()
        if not provider:
            return []

        try:
            from src.agent.providers.embeddings import bytes_to_embedding

            # Generate query embedding
            query_embedding = await provider.embed(query)

            # Get all stored embeddings
            cursor = self.db.execute(
                "SELECT file_path, embedding FROM memory_embeddings WHERE embedding IS NOT NULL"
            )

            results = []
            for row in cursor.fetchall():
                file_path = row[0]
                embedding_bytes = row[1]

                if not embedding_bytes:
                    continue

                # Calculate similarity
                stored_embedding = bytes_to_embedding(embedding_bytes)
                similarity = provider.cosine_similarity(query_embedding, stored_embedding)

                # Get content
                content_row = self.db.execute(
                    "SELECT content FROM memory_fts WHERE file_path = ?",
                    (file_path,)
                ).fetchone()

                content = content_row[0] if content_row else ""

                results.append({
                    "file": file_path,
                    "content": content,
                    "score": similarity,
                    "match_type": "semantic",
                })

            # Sort by similarity (highest first)
            results.sort(key=lambda x: x["score"], reverse=True)
            return results[:k]

        except Exception as e:
            logger.warning(f"Vector search failed: {e}")
            return []

    def _merge_search_results(
        self,
        keyword_results: list[dict],
        vector_results: list[dict],
        k: int
    ) -> list[dict]:
        """
        Merge keyword and vector search results.

        Uses reciprocal rank fusion (RRF) for combining rankings:
        - Each result gets a score based on its rank in each list
        - Higher ranks = higher scores
        - Results appearing in both lists get boosted
        """
        # Build combined scores using RRF
        scores = {}  # file_path -> combined score

        rrf_k = 60  # Standard RRF constant

        # Score from keyword results
        for rank, result in enumerate(keyword_results, 1):
            fp = result["file"]
            if fp not in scores:
                scores[fp] = {"result": result, "rrf_score": 0}
            scores[fp]["rrf_score"] += 1 / (rrf_k + rank)

        # Score from vector results
        for rank, result in enumerate(vector_results, 1):
            fp = result["file"]
            if fp not in scores:
                scores[fp] = {"result": result, "rrf_score": 0}
            scores[fp]["rrf_score"] += 1 / (rrf_k + rank)
            # Note: if already in scores from keyword, this adds to it

        # Sort by combined RRF score
        sorted_items = sorted(
            scores.values(),
            key=lambda x: x["rrf_score"],
            reverse=True
        )

        # Build final results
        merged = []
        for item in sorted_items[:k]:
            result = item["result"].copy()
            result["combined_score"] = item["rrf_score"]
            merged.append(result)

        return merged

    async def _keyword_search(self, query: str, k: int) -> list[dict]:
        """FTS5 keyword search."""
        try:
            cursor = self.db.execute(
                """
                SELECT file_path, content, rank
                FROM memory_fts
                WHERE memory_fts MATCH ?
                ORDER BY rank
                LIMIT ?
                """,
                (query, k)
            )

            results = []
            for row in cursor.fetchall():
                results.append({
                    "file": row[0],
                    "content": row[1],
                    "score": abs(row[2]),  # rank is negative in FTS5
                    "match_type": "keyword",
                })

            return results

        except sqlite3.OperationalError as e:
            # Query might have syntax issues for FTS5
            logger.warning(f"FTS search failed: {e}")
            return []

    async def load_relevant(self, query: str, k: int = 5) -> str:
        """
        Load relevant memory context for a query.

        Returns formatted context string for inclusion in prompts.
        """
        results = await self.search(query, k)

        if not results:
            return ""

        context_parts = []
        for result in results:
            context_parts.append(
                f"## From {result['file']}\n{result['content'][:1000]}"
            )

        return "\n\n---\n\n".join(context_parts)

    # ==================== Session Compaction ====================

    async def compact_session(
        self,
        session_id: Optional[str] = None,
        keep_recent: int = 5,
        llm_provider: Optional[Any] = None,
    ):
        """
        Compact session by summarizing older history using LLM.

        When context is full, we summarize older turns using the LLM
        and keep recent ones in full detail. The summary is saved to memory.

        Args:
            session_id: Session to compact (uses current if not provided)
            keep_recent: Number of recent turns to keep in full
            llm_provider: LLM provider for generating summaries
        """
        messages = await self.load_session(session_id)

        if len(messages) <= keep_recent:
            return  # Nothing to compact

        to_summarize = messages[:-keep_recent]
        to_keep = messages[-keep_recent:]

        # Generate summary using LLM if available
        if llm_provider:
            summary_content = await self._generate_llm_summary(to_summarize, llm_provider)
        else:
            summary_content = self._generate_basic_summary(to_summarize)

        # Save summary to memory
        sid = session_id or self.session_id or "default"
        await self.write_memory(
            f"session_summaries/{sid}.md",
            summary_content
        )

        # Rewrite session with summary reference + recent turns
        session_file = self._get_session_file(session_id)
        with open(session_file, "w") as f:
            # First entry is summary reference
            summary_ref = {
                "type": "summary_reference",
                "summary_file": f"session_summaries/{sid}.md",
                "turns_summarized": len(to_summarize),
                "timestamp": datetime.utcnow().isoformat(),
            }
            f.write(json.dumps(summary_ref) + "\n")

            # Then recent turns
            for turn in to_keep:
                f.write(json.dumps(turn) + "\n")

        logger.info(
            f"Compacted session {sid}: {len(to_summarize)} turns summarized, "
            f"{len(to_keep)} turns kept"
        )

    async def _generate_llm_summary(self, messages: list[dict], provider: Any) -> str:
        """Generate session summary using LLM."""
        # Build conversation text for summarization
        conversation_text = []
        for msg in messages:
            user_msg = msg.get("user_message", "")
            assistant_msg = msg.get("assistant_response", "")
            tool_calls = msg.get("tool_calls", [])

            if user_msg:
                conversation_text.append(f"USER: {user_msg}")

            if tool_calls:
                tools_used = [tc.get("name", "unknown") for tc in tool_calls]
                conversation_text.append(f"TOOLS USED: {', '.join(tools_used)}")

            if assistant_msg:
                conversation_text.append(f"ASSISTANT: {assistant_msg[:500]}...")

        # Create summarization prompt
        prompt = f"""Summarize this conversation between a user and a trading AI agent.
Focus on:
1. Key decisions made and their rationale
2. Important market insights or analysis
3. Any trades executed or positions discussed
4. Learnings or strategies mentioned

Keep the summary concise but preserve critical information for future context.

CONVERSATION:
{chr(10).join(conversation_text)}

SUMMARY:"""

        try:
            response = await provider.generate([
                {"role": "user", "content": prompt}
            ])

            return f"""# Session Summary

Generated: {datetime.utcnow().isoformat()}
Turns Summarized: {len(messages)}

{response.content}
"""
        except Exception as e:
            logger.warning(f"LLM summarization failed: {e}, using basic summary")
            return self._generate_basic_summary(messages)

    def _generate_basic_summary(self, messages: list[dict]) -> str:
        """Generate basic text summary without LLM."""
        summary_parts = [
            f"# Session Summary\n",
            f"Generated: {datetime.utcnow().isoformat()}",
            f"Turns Summarized: {len(messages)}\n",
            "## Conversation Overview\n"
        ]

        for i, msg in enumerate(messages[:10], 1):
            user_msg = msg.get("user_message", "")[:150]
            assistant_msg = msg.get("assistant_response", "")[:150]
            tool_calls = msg.get("tool_calls", [])

            summary_parts.append(f"### Turn {i}")
            if user_msg:
                summary_parts.append(f"- User: {user_msg}...")
            if tool_calls:
                tools = [tc.get("name", "unknown") for tc in tool_calls]
                summary_parts.append(f"- Tools: {', '.join(tools)}")
            if assistant_msg:
                summary_parts.append(f"- Response: {assistant_msg}...")
            summary_parts.append("")

        if len(messages) > 10:
            summary_parts.append(f"... and {len(messages) - 10} more turns")

        return "\n".join(summary_parts)

    def estimate_tokens(self, text: str) -> int:
        """
        Estimate token count for text.

        Uses a rough approximation of 4 characters per token.
        For precise counting, use tiktoken.
        """
        return len(text) // 4

    async def check_context_limit(
        self,
        session_id: Optional[str] = None,
        max_tokens: int = 100000,
        threshold_pct: float = 0.8,
    ) -> bool:
        """
        Check if session is approaching context limit.

        Args:
            session_id: Session to check
            max_tokens: Maximum context tokens allowed
            threshold_pct: Percentage of max before triggering compaction

        Returns:
            True if compaction is recommended
        """
        messages = await self.load_session(session_id)

        if not messages:
            return False

        # Estimate total tokens in session
        total_text = ""
        for msg in messages:
            total_text += msg.get("user_message", "")
            total_text += msg.get("assistant_response", "")
            for tc in msg.get("tool_calls", []):
                total_text += json.dumps(tc)
            for tr in msg.get("tool_results", []):
                total_text += str(tr)

        estimated_tokens = self.estimate_tokens(total_text)
        threshold = int(max_tokens * threshold_pct)

        if estimated_tokens > threshold:
            logger.info(
                f"Session approaching context limit: {estimated_tokens}/{max_tokens} tokens "
                f"({estimated_tokens/max_tokens*100:.1f}%)"
            )
            return True

        return False

    def close(self):
        """Close database connection."""
        if hasattr(self, "db"):
            self.db.close()
