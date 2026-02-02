"""
Hybrid Search - Vector + Keyword for best recall.

Combines semantic understanding with exact matching:
- Vector Search: SQLite with embeddings for semantic similarity
- Keyword Search: FTS5 for exact phrase matching

Searching "authentication bug" finds both:
- "auth issues" (semantic)
- exact phrase matches (keyword)
"""

import logging
import sqlite3
from pathlib import Path
from typing import Optional

import numpy as np

logger = logging.getLogger(__name__)


class HybridSearch:
    """
    Hybrid search combining vector similarity and keyword matching.

    This provides the best recall by capturing both:
    - Semantic similarity (via embeddings)
    - Exact keyword matches (via FTS5)
    """

    def __init__(self, db_path: Path):
        self.db_path = db_path
        self.db = sqlite3.connect(str(db_path))
        self._embedding_provider = None

    def set_embedding_provider(self, provider):
        """Set the embedding provider for vector search."""
        self._embedding_provider = provider

    async def search(
        self,
        query: str,
        k: int = 5,
        keyword_weight: float = 0.5,
        vector_weight: float = 0.5,
    ) -> list[dict]:
        """
        Perform hybrid search.

        Args:
            query: Search query
            k: Number of results to return
            keyword_weight: Weight for keyword search results (0-1)
            vector_weight: Weight for vector search results (0-1)

        Returns:
            List of search results with scores
        """
        # Normalize weights
        total = keyword_weight + vector_weight
        keyword_weight /= total
        vector_weight /= total

        # Get results from both methods
        keyword_results = await self._keyword_search(query, k * 2)
        vector_results = await self._vector_search(query, k * 2)

        # Merge and score results
        merged = self._merge_results(
            keyword_results,
            vector_results,
            keyword_weight,
            vector_weight,
        )

        # Return top k
        return merged[:k]

    async def _keyword_search(self, query: str, k: int) -> list[dict]:
        """FTS5 keyword search."""
        try:
            # Escape special FTS5 characters
            safe_query = self._escape_fts_query(query)

            cursor = self.db.execute(
                """
                SELECT file_path, content, bm25(memory_fts) as score
                FROM memory_fts
                WHERE memory_fts MATCH ?
                ORDER BY score
                LIMIT ?
                """,
                (safe_query, k)
            )

            results = []
            for row in cursor.fetchall():
                results.append({
                    "file": row[0],
                    "content": row[1],
                    "score": abs(row[2]),  # bm25 returns negative scores
                    "match_type": "keyword",
                })

            return results

        except sqlite3.OperationalError as e:
            logger.warning(f"Keyword search failed: {e}")
            return []

    async def _vector_search(self, query: str, k: int) -> list[dict]:
        """Vector similarity search using embeddings."""
        if not self._embedding_provider:
            return []

        try:
            # Get query embedding
            query_embedding = await self._embedding_provider.embed(query)

            # Get all stored embeddings
            cursor = self.db.execute(
                "SELECT file_path, embedding FROM memory_embeddings"
            )

            results = []
            for row in cursor.fetchall():
                file_path = row[0]
                stored_embedding = np.frombuffer(row[1], dtype=np.float32)

                # Calculate cosine similarity
                similarity = self._cosine_similarity(
                    query_embedding,
                    stored_embedding
                )

                # Get content from FTS table
                content_cursor = self.db.execute(
                    "SELECT content FROM memory_fts WHERE file_path = ?",
                    (file_path,)
                )
                content_row = content_cursor.fetchone()
                content = content_row[0] if content_row else ""

                results.append({
                    "file": file_path,
                    "content": content,
                    "score": similarity,
                    "match_type": "vector",
                })

            # Sort by similarity (descending)
            results.sort(key=lambda x: x["score"], reverse=True)
            return results[:k]

        except Exception as e:
            logger.warning(f"Vector search failed: {e}")
            return []

    def _merge_results(
        self,
        keyword_results: list[dict],
        vector_results: list[dict],
        keyword_weight: float,
        vector_weight: float,
    ) -> list[dict]:
        """
        Merge results from keyword and vector search.

        Uses Reciprocal Rank Fusion (RRF) for score combination.
        """
        # Create a mapping of file -> combined score
        scores: dict[str, dict] = {}
        rrf_k = 60  # RRF constant

        # Process keyword results
        for rank, result in enumerate(keyword_results):
            file_path = result["file"]
            rrf_score = keyword_weight / (rrf_k + rank + 1)

            if file_path not in scores:
                scores[file_path] = {
                    "file": file_path,
                    "content": result["content"],
                    "score": 0,
                    "keyword_rank": None,
                    "vector_rank": None,
                }

            scores[file_path]["score"] += rrf_score
            scores[file_path]["keyword_rank"] = rank + 1

        # Process vector results
        for rank, result in enumerate(vector_results):
            file_path = result["file"]
            rrf_score = vector_weight / (rrf_k + rank + 1)

            if file_path not in scores:
                scores[file_path] = {
                    "file": file_path,
                    "content": result["content"],
                    "score": 0,
                    "keyword_rank": None,
                    "vector_rank": None,
                }

            scores[file_path]["score"] += rrf_score
            scores[file_path]["vector_rank"] = rank + 1

        # Sort by combined score
        merged = list(scores.values())
        merged.sort(key=lambda x: x["score"], reverse=True)

        return merged

    def _cosine_similarity(self, a: np.ndarray, b: np.ndarray) -> float:
        """Calculate cosine similarity between two vectors."""
        dot_product = np.dot(a, b)
        norm_a = np.linalg.norm(a)
        norm_b = np.linalg.norm(b)

        if norm_a == 0 or norm_b == 0:
            return 0.0

        return float(dot_product / (norm_a * norm_b))

    def _escape_fts_query(self, query: str) -> str:
        """Escape special characters for FTS5 query."""
        # FTS5 special characters that need escaping
        special_chars = ['"', "'", "(", ")", "*", ":", "^", "-", "+"]

        result = query
        for char in special_chars:
            result = result.replace(char, " ")

        # Remove extra whitespace
        result = " ".join(result.split())

        # Wrap in quotes for phrase matching if multiple words
        if " " in result:
            result = f'"{result}"'

        return result

    async def index_document(
        self,
        file_path: str,
        content: str,
    ):
        """Index a document for both keyword and vector search."""
        from datetime import datetime

        now = datetime.utcnow().isoformat()

        # Update FTS index
        self.db.execute("DELETE FROM memory_fts WHERE file_path = ?", (file_path,))
        self.db.execute(
            "INSERT INTO memory_fts (file_path, content, updated_at) VALUES (?, ?, ?)",
            (file_path, content, now)
        )

        # Update vector index if provider available
        if self._embedding_provider:
            try:
                embedding = await self._embedding_provider.embed(content)
                embedding_bytes = np.array(embedding, dtype=np.float32).tobytes()

                self.db.execute(
                    """
                    INSERT OR REPLACE INTO memory_embeddings
                    (file_path, embedding, updated_at)
                    VALUES (?, ?, ?)
                    """,
                    (file_path, embedding_bytes, now)
                )
            except Exception as e:
                logger.warning(f"Failed to create embedding for {file_path}: {e}")

        self.db.commit()

    def close(self):
        """Close database connection."""
        self.db.close()
