"""
ECHO Smart Semantic Memory System (Self-Learning SQL Engine)

Caches verified SQL repairs using semantic embeddings and normalized AST matching.
Provides lightning-fast zero-shot retrieval for recurring complex enterprise SQL bugs.

Features:
- Phase 1: Integrated with ChromaDB for production-scale vector search (OPTIONAL)
- Phase 2: Lightweight sentence-transformers local embeddings fallback
- Phase 3: Exact normalized matching O(1) fallback
"""

import sqlite3
import logging
import json
import os
from pathlib import Path
from typing import Optional, Tuple, List, Dict, Any

# Force offline mode for Hugging Face to avoid hanging/retrying on network calls
os.environ["HF_HUB_OFFLINE"] = "1"
os.environ["TRANSFORMERS_OFFLINE"] = "1"

log = logging.getLogger("echo.memory")

# Global flags for optional dependencies
HAS_TRANSFORMERS = False
HAS_CHROMADB = False
HAS_NUMPY = False

# Try sentence_transformers & numpy
try:
    import numpy as np
    from sentence_transformers import SentenceTransformer
    HAS_TRANSFORMERS = True
    HAS_NUMPY = True
except ImportError:
    HAS_TRANSFORMERS = False
    HAS_NUMPY = False
    log.info("sentence_transformers / numpy not found. SmartMemory will use exact normalized text matching.")

# Try ChromaDB
try:
    import chromadb
    from chromadb.config import Settings
    HAS_CHROMADB = True
except ImportError:
    HAS_CHROMADB = False
    log.info("chromadb not found. Using SQLite fallback for vector search.")


class SmartMemoryConfig:
    """Configuration for the Smart Memory system."""
    def __init__(self,
                 use_chromadb: bool = True,
                 embedding_model: str = "all-MiniLM-L6-v2",
                 similarity_threshold: float = 0.95,
                 db_path: str = "memory/smart_memory.db"):
        self.use_chromadb = use_chromadb and HAS_CHROMADB
        self.embedding_model = embedding_model
        self.similarity_threshold = similarity_threshold
        self.db_path = db_path


class SmartMemory:
    """
    Advanced Self-Learning SQL Memory System.
    Stores and retrieves verified SQL repairs without sending any data to external APIs.
    """

    def __init__(self, db_path: str = "memory/smart_memory.db", use_chromadb: bool = True):
        base_dir = Path(__file__).resolve().parents[2]
        self.db_path = base_dir / db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)

        self.conn = sqlite3.connect(str(self.db_path), check_same_thread=False)
        self._init_db()

        self.model = None
        if HAS_TRANSFORMERS:
            try:
                self.model = SentenceTransformer('all-MiniLM-L6-v2')
            except Exception as e:
                log.warning(f"Could not load SentenceTransformer: {e}")
                self.model = None

        self.chroma_client = None
        self.chroma_collection = None
        if use_chromadb and HAS_CHROMADB and HAS_TRANSFORMERS:
            try:
                chroma_path = self.db_path.parent / "chromadb"
                chroma_path.mkdir(parents=True, exist_ok=True)
                self.chroma_client = chromadb.PersistentClient(
                    path=str(chroma_path),
                    settings=Settings(anonymized_telemetry=False)
                )
                self.chroma_collection = self.chroma_client.get_or_create_collection(
                    name="sql_repairs",
                    metadata={"hnsw:space": "cosine"}
                )
            except Exception as e:
                log.warning(f"Could not initialize ChromaDB: {e}")

    def _init_db(self):
        with self.conn:
            self.conn.execute("""
                CREATE TABLE IF NOT EXISTS smart_memory (
                    norm_sql TEXT PRIMARY KEY,
                    original_sql TEXT,
                    fixed_sql TEXT,
                    embedding BLOB,
                    hit_count INTEGER DEFAULT 1,
                    last_used TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    success_count INTEGER DEFAULT 0,
                    confidence_score REAL DEFAULT 0.0,
                    dialect TEXT DEFAULT 'duckdb',
                    category TEXT DEFAULT 'unknown'
                )
            """)
            self.conn.execute("CREATE INDEX IF NOT EXISTS idx_norm_sql ON smart_memory(norm_sql)")
            # Backward-compatible migration: add missing columns to databases
            # created before dialect/category were introduced (fixes
            # "sqlite3.OperationalError: no such column: dialect").
            existing = {row[1] for row in self.conn.execute("PRAGMA table_info(smart_memory)")}
            if "dialect" not in existing:
                self.conn.execute("ALTER TABLE smart_memory ADD COLUMN dialect TEXT DEFAULT 'duckdb'")
            if "category" not in existing:
                self.conn.execute("ALTER TABLE smart_memory ADD COLUMN category TEXT DEFAULT 'unknown'")

    @staticmethod
    def normalize(sql: str) -> str:
        """Normalize SQL for robust matching."""
        if not isinstance(sql, str):
            return ""
        return " ".join(sql.split()).lower().strip().rstrip(";")

    def _get_embedding(self, text: str) -> Optional[bytes]:
        if not HAS_TRANSFORMERS or not self.model or not HAS_NUMPY:
            return None
        try:
            vec = self.model.encode(text)
            return vec.astype(np.float32).tobytes()
        except Exception as e:
            log.warning(f"Failed to encode embedding: {e}")
            return None

    def _get_embedding_list(self, text: str) -> Optional[List[float]]:
        if not HAS_TRANSFORMERS or not self.model or not HAS_NUMPY:
            return None
        try:
            vec = self.model.encode(text)
            return vec.astype(np.float32).tolist()
        except Exception as e:
            log.warning(f"Failed to encode embedding list: {e}")
            return None

    def save_fix(self, original_sql: str, fixed_sql: str, confidence: float = 1.0, dialect: str = "duckdb", category: str = "unknown"):
        """Save a verified SQL fix to memory with confidence scoring."""
        if not original_sql or not fixed_sql or original_sql.strip() == fixed_sql.strip():
            return

        norm_orig = self.normalize(original_sql)
        embedding_blob = self._get_embedding(norm_orig)

        try:
            with self.conn:
                self.conn.execute("""
                    INSERT INTO smart_memory (norm_sql, original_sql, fixed_sql, embedding, hit_count, confidence_score, dialect, category)
                    VALUES (?, ?, ?, ?, 1, ?, ?, ?)
                    ON CONFLICT(norm_sql) DO UPDATE SET
                        hit_count = hit_count + 1,
                        last_used = CURRENT_TIMESTAMP,
                        fixed_sql = excluded.fixed_sql,
                        confidence_score = MAX(confidence_score, excluded.confidence_score)
                """, (norm_orig, original_sql, fixed_sql, embedding_blob, confidence, dialect, category))
            log.info(f"SmartMemory: Saved fix to memory (confidence: {confidence:.2f})")
        except Exception as e:
            log.error(f"Failed to save fix to SmartMemory: {e}")

        if self.chroma_collection and embedding_blob is not None:
            try:
                emb_list = self._get_embedding_list(norm_orig)
                if emb_list:
                    self.chroma_collection.upsert(
                        ids=[norm_orig],
                        embeddings=[emb_list],
                        documents=[fixed_sql],
                        metadatas=[{
                            "original_sql": original_sql,
                            "fixed_sql": fixed_sql,
                            "confidence": confidence,
                            "dialect": dialect,
                            "category": category
                        }]
                    )
            except Exception as e:
                log.warning(f"Failed to save to ChromaDB: {e}")

    def search_fix(self, original_sql: str, threshold: float = 0.95) -> Optional[str]:
        """Search for a cached fix using exact match or semantic vector search.

        Returns string of fixed_sql if found, else None.
        """
        if not original_sql or not original_sql.strip():
            return None

        # Never auto-repair queries that are already syntactically valid
        try:
            from Engine.syntax_check import is_syntax_valid, detect_dialect
            dialect = detect_dialect(original_sql)
            if is_syntax_valid(original_sql, dialect):
                return None
        except Exception:
            pass

        norm_orig = self.normalize(original_sql)

        # 1. Exact normalized match
        cursor = self.conn.execute(
            "SELECT fixed_sql, confidence_score, hit_count FROM smart_memory WHERE norm_sql = ?", (norm_orig,)
        )
        row = cursor.fetchone()
        if row:
            with self.conn:
                self.conn.execute(
                    "UPDATE smart_memory SET hit_count = hit_count + 1, last_used = CURRENT_TIMESTAMP WHERE norm_sql = ?",
                    (norm_orig,)
                )
            if row[0] != original_sql:
                return row[0]
            return None

        # 2. ChromaDB search
        if self.chroma_collection:
            try:
                emb_list = self._get_embedding_list(norm_orig)
                if emb_list:
                    results = self.chroma_collection.query(
                        query_embeddings=[emb_list],
                        n_results=1,
                        include=["documents", "distances"]
                    )
                    if results and results.get("documents") and results["documents"][0]:
                        dist = results["distances"][0][0]
                        sim = 1.0 - dist
                        if sim >= threshold:
                            doc = results["documents"][0][0]
                            if doc != original_sql:
                                return doc
            except Exception as e:
                log.warning(f"ChromaDB search failed: {e}")

        # 3. SQLite Vector Fallback
        if HAS_TRANSFORMERS and self.model and HAS_NUMPY:
            try:
                query_vec = self.model.encode(norm_orig)
                cursor = self.conn.execute("SELECT fixed_sql, embedding, confidence_score, hit_count FROM smart_memory WHERE embedding IS NOT NULL")
                best_fix = None
                highest_sim = 0.0

                for fixed_sql, emb_bytes, confidence, hit_count in cursor:
                    if not emb_bytes:
                        continue
                    emb = np.frombuffer(emb_bytes, dtype=np.float32)
                    sim = float(np.dot(query_vec, emb) / (np.linalg.norm(query_vec) * np.linalg.norm(emb) + 1e-8))
                    if sim > highest_sim:
                        highest_sim = sim
                        best_fix = fixed_sql

                if highest_sim >= threshold and best_fix and best_fix != original_sql:
                    return best_fix
            except Exception as e:
                log.warning(f"SQLite semantic search failed: {e}")

        return None

    def record_success(self, original_sql: str, fixed_sql: str = None):
        """Record a successful fix to boost confidence score."""
        norm_orig = self.normalize(original_sql)
        try:
            with self.conn:
                self.conn.execute("""
                    UPDATE smart_memory
                    SET success_count = success_count + 1,
                        confidence_score = MIN(1.0, confidence_score + 0.05)
                    WHERE norm_sql = ?
                """, (norm_orig,))
        except Exception as e:
            log.warning(f"Failed to record success: {e}")

    def get_stats(self) -> Dict[str, Any]:
        """Get memory statistics for dashboard visualization."""
        cursor = self.conn.execute("""
            SELECT
                COUNT(*) as total_patterns,
                COALESCE(SUM(hit_count), 0) as total_hits,
                COALESCE(SUM(success_count), 0) as total_successes,
                COALESCE(AVG(confidence_score), 0.0) as avg_confidence,
                COALESCE(MAX(confidence_score), 0.0) as max_confidence,
                COALESCE(MIN(confidence_score), 0.0) as min_confidence
            FROM smart_memory
        """)
        row = cursor.fetchone()

        # Dialect breakdown
        dialect_stats = {}
        c_dial = self.conn.execute("""
            SELECT dialect, COUNT(*), COALESCE(AVG(confidence_score), 0.0), COALESCE(SUM(success_count), 0)
            FROM smart_memory GROUP BY dialect
        """)
        for d_row in c_dial.fetchall():
            dialect_stats[d_row[0] or 'duckdb'] = {
                "patterns": d_row[1],
                "avg_confidence": round(d_row[2], 3),
                "successes": d_row[3]
            }

        # Category breakdown
        category_stats = {}
        c_cat = self.conn.execute("""
            SELECT category, COUNT(*), COALESCE(AVG(confidence_score), 0.0), COALESCE(SUM(success_count), 0)
            FROM smart_memory GROUP BY category
        """)
        for c_row in c_cat.fetchall():
            category_stats[c_row[0] or 'unknown'] = {
                "patterns": c_row[1],
                "avg_confidence": round(c_row[2], 3),
                "successes": c_row[3]
            }

        # Recent activity
        c_rec = self.conn.execute("""
            SELECT norm_sql, fixed_sql, hit_count, success_count, confidence_score, last_used, dialect, category
            FROM smart_memory ORDER BY last_used DESC LIMIT 20
        """)
        recent_activity = []
        for r_row in c_rec.fetchall():
            recent_activity.append({
                "norm_sql": r_row[0],
                "fixed_sql": r_row[1] or r_row[0],
                "hits": r_row[2],
                "successes": r_row[3],
                "confidence": round(r_row[4] or 0.0, 3),
                "last_used": str(r_row[5])[:16] if r_row[5] else "Recently",
                "dialect": r_row[6] or 'duckdb',
                "category": r_row[7] or 'unknown'
            })

        return {
            "total_patterns": row[0] or 0,
            "total_hits": row[1] or 0,
            "total_successes": row[2] or 0,
            "avg_confidence": round(row[3] or 0.0, 3),
            "max_confidence": round(row[4] or 0.0, 3),
            "min_confidence": round(row[5] or 0.0, 3),
            "dialect_breakdown": dialect_stats,
            "category_breakdown": category_stats,
            "recent_activity": recent_activity,
            "has_chromadb": HAS_CHROMADB,
            "has_transformers": HAS_TRANSFORMERS
        }


    def show_dashboard(self, run_exec: bool = True):
        """Show the Smart Memory Dashboard window or open HTML version."""
        log.info("Opening Smart Memory Dashboard...")
        try:
            import webbrowser
            html_path = Path(__file__).parent / "memory_dashboard.html"
            if html_path.exists():
                webbrowser.open(str(html_path.resolve()))
                return True
        except Exception as e:
            log.warning(f"Could not open HTML dashboard: {e}")
        return False


# Singleton instance
memory = SmartMemory()
EnhancedSmartMemory = SmartMemory

save_fix = memory.save_fix
search_fix = memory.search_fix
record_success = memory.record_success
get_stats = memory.get_stats
show_dashboard = memory.show_dashboard
