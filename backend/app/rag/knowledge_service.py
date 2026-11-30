"""
ArogyaVaani AI - Agentic RAG Knowledge Service
Implements multi-step Agentic RAG:
1. QueryPlannerAgent: expands multilingual & rural code-mixed symptoms into clinical search queries.
2. HybridRetriever: queries Qdrant (if configured) + weighted local SQLite WHO/MoHFW/NHM corpus.
3. RAGCritiqueAgent: grades relevance and executes a self-correction retrieval hop when coverage is low.
"""
import logging
import re
from typing import List, Dict, Any, Optional
import httpx
from sqlalchemy.orm import Session
from app.core.config import settings
from app.models.database import KnowledgeDocument

logger = logging.getLogger("arogyavaani.knowledge")

COLLOQUIAL_CLINICAL_MAP = {
    "bukhar": "fever infection vector dengue malaria hydration",
    "jwaram": "fever infection vector dengue malaria hydration",
    "జ్వరం": "fever infection vector dengue malaria hydration",
    "बुखार": "fever infection vector dengue malaria hydration",
    "thalanopp": "headache dizziness hydration warning",
    "thala": "headache dizziness",
    "తలనొప్పి": "headache dizziness hydration warning",
    "सिरदर्द": "headache dizziness hydration warning",
    "kallu": "dizziness heat dehydration exhaustion",
    "tirugutunnayi": "dizziness heat exhaustion",
    "chakkar": "dizziness heat exhaustion dehydration",
    "కళ్ళు": "dizziness heat exhaustion",
    "చక్కర్": "dizziness",
    "चक्कर": "dizziness heat exhaustion",
    "kadupu": "stomach diarrhea vomiting dehydration ors",
    "pet": "stomach diarrhea vomiting dehydration ors",
    "కడుపు": "stomach diarrhea vomiting dehydration ors",
    "पेट": "stomach diarrhea vomiting dehydration ors",
    "vanti": "vomiting diarrhea dehydration ors",
    "ulti": "vomiting diarrhea dehydration ors",
    "dast": "diarrhea dehydration ors water",
    "daggu": "cough cold respiratory tb phc",
    "khansi": "cough cold respiratory tb phc",
    "sardi": "cough cold respiratory",
    "దగ్గు": "cough cold respiratory tb phc",
    "खांसी": "cough cold respiratory tb phc",
    "chest": "emergency warning chest breathing critical",
    "seene": "emergency warning chest breathing critical",
    "breath": "emergency warning breathing critical",
    "ఊపిరి": "emergency warning breathing critical",
    "ఛాతీ": "emergency warning chest breathing",
    "सांस": "emergency warning breathing critical",
    "snake": "emergency warning snakebite poisoning",
    "paamu": "emergency warning snakebite",
    "poison": "emergency warning poisoning",
    "farmer": "heat farmer agricultural dizziness",
    "sun": "heat farmer exhaustion dehydration",
    "asha": "navigation care_level rural asha phc chc",
    "hospital": "navigation care_level rural phc chc",
    "doctor": "navigation care_level rural phc chc",
}


class KnowledgeService:
    """Agentic RAG pipeline: query planning, hybrid retrieval, and self-correcting critique."""

    def plan_queries(
        self,
        query: str,
        symptoms: Optional[List[Dict[str, Any]]] = None,
        language: str = "en",
    ) -> List[str]:
        """QueryPlannerAgent: expand rural/mixed-language inputs into targeted retrieval queries."""
        raw = (query or "").strip()
        expansions: List[str] = []
        tokens = re.findall(r"[^\s,;.!?]+", raw.lower())
        for tok in tokens:
            for cue, target in COLLOQUIAL_CLINICAL_MAP.items():
                if cue in tok:
                    expansions.append(target)

        symptom_terms = []
        for s in symptoms or []:
            name = str(s.get("name", "")).strip()
            if name:
                symptom_terms.append(name.replace("_", " "))
                for cue, target in COLLOQUIAL_CLINICAL_MAP.items():
                    if cue in name.lower():
                        expansions.append(target)

        primary = " ".join(part for part in [raw, " ".join(symptom_terms), " ".join(expansions)] if part).strip()
        queries = [primary] if primary else []

        # Secondary broad triage query for Agentic RAG self-correction hop
        secondary = f"{' '.join(symptom_terms)} navigation care_level rural prevention warning".strip()
        if secondary and secondary not in queries:
            queries.append(secondary)

        return queries or ["navigation care_level rural prevention"]

    def search(self, query: str, language: str, db: Session, limit: int = 5) -> List[Dict]:
        """Search knowledge documents cleanly (compatible wrapper around Agentic RAG)."""
        res = self.agentic_retrieve(query, symptoms=[], language=language, db=db, limit=limit)
        return res["documents"]

    def agentic_retrieve(
        self,
        user_query: str,
        symptoms: Optional[List[Dict[str, Any]]],
        language: str,
        db: Session,
        limit: int = 3,
    ) -> Dict[str, Any]:
        """
        Execute multi-hop Agentic RAG:
        1. Plan expanded queries
        2. Retrieve from Qdrant + curated WHO/MoHFW/NHM SQLite corpus
        3. Grade relevance; if coverage is weak, run self-correcting secondary retrieval hop
        """
        planned_queries = self.plan_queries(user_query, symptoms, language)
        primary_query = planned_queries[0]

        initial_hits = self._hybrid_retrieve(primary_query, language, db, limit=max(limit, 5))
        graded = [doc for doc in initial_hits if doc.get("relevance", 0.0) >= 0.2]

        refined_hop = False
        if len(graded) < min(2, limit) and len(planned_queries) > 1:
            refined_hop = True
            secondary_hits = self._hybrid_retrieve(planned_queries[1], language, db, limit=max(limit, 5))
            seen_titles = {d["title"] for d in graded}
            for doc in secondary_hits:
                if doc["title"] not in seen_titles:
                    graded.append(doc)
                    seen_titles.add(doc["title"])

        final_docs = (graded or initial_hits)[:limit]
        return {
            "documents": final_docs,
            "rag_trace": {
                "planned_queries": planned_queries,
                "initial_hits": len(initial_hits),
                "refined_hop": refined_hop,
                "final_hits": len(final_docs),
                "sources": [
                    {
                        "title": d["title"],
                        "source": d.get("source", ""),
                        "relevance": d.get("relevance", 0.0),
                    }
                    for d in final_docs
                ],
            },
        }

    def _hybrid_retrieve(self, query: str, language: str, db: Session, limit: int = 5) -> List[Dict]:
        hits: List[Dict] = []
        if settings.has_qdrant:
            hits.extend(self._search_qdrant(query, limit))
        local_hits = self._search_local(query, language, db, limit)
        seen = {h["title"] for h in hits}
        for lh in local_hits:
            if lh["title"] not in seen:
                hits.append(lh)
                seen.add(lh["title"])
        hits.sort(key=lambda x: x["relevance"], reverse=True)
        return hits[:limit]

    def _search_qdrant(self, query: str, limit: int) -> List[Dict]:
        """Query Qdrant scroll/filter endpoint safely; returns empty list on error to trigger fallback."""
        try:
            headers = {"Content-Type": "application/json"}
            if settings.QDRANT_API_KEY:
                headers["api-key"] = settings.QDRANT_API_KEY
            resp = httpx.post(
                f"{settings.QDRANT_URL.rstrip('/')}/collections/arogyavaani_knowledge/points/scroll",
                headers=headers,
                json={"limit": max(limit * 2, 10), "with_payload": True},
                timeout=3.0,
            )
            if resp.status_code == 200:
                points = resp.json().get("result", {}).get("points", [])
                results = []
                q_words = set(re.findall(r"\w{2,}", query.lower()))
                for pt in points:
                    payload = pt.get("payload", {})
                    text = str(payload.get("content", ""))
                    if any(w in text.lower() for w in q_words):
                        results.append({
                            "title": payload.get("title", "Clinical Guidance"),
                            "content": text[:500],
                            "source": payload.get("source_url", "Qdrant Knowledge Base"),
                            "language": payload.get("language", "en"),
                            "relevance": 0.9,
                            "review_status": payload.get("review_status", "curated"),
                        })
                return results[:limit]
        except Exception as exc:
            logger.warning("Qdrant unavailable (%s); falling back to local retrieval", exc)
        return []

    def _search_local(self, query: str, language: str, db: Session, limit: int = 5) -> List[Dict]:
        """Search curated SQLite knowledge base using multi-field weighted scoring."""
        query_lower = query.lower()
        keywords = set(re.findall(r"\w{2,}", query_lower))
        if not keywords:
            return []

        documents = db.query(KnowledgeDocument).all()
        scored_results = []
        for doc in documents:
            score = 0.0
            content_lower = doc.content.lower()
            tags_lower = (doc.tags or "").lower()
            title_lower = doc.title.lower()

            for keyword in keywords:
                if keyword in title_lower:
                    score += 3.5
                if keyword in tags_lower:
                    score += 2.5
                if keyword in content_lower:
                    occurrences = content_lower.count(keyword)
                    score += min(occurrences * 0.6, 3.0)

            if doc.language == language:
                score *= 1.5
            elif doc.language == "en":
                score *= 1.05
            else:
                score *= 0.6

            if score > 0:
                scored_results.append({
                    "title": doc.title,
                    "content": doc.content[:550],
                    "source": doc.source_url,
                    "language": doc.language,
                    "relevance": round(min(score / 10.0, 1.0), 2),
                    "review_status": doc.review_status,
                })

        scored_results.sort(key=lambda x: x["relevance"], reverse=True)
        return scored_results[:limit]

    def count_documents(self, db: Session) -> int:
        return db.query(KnowledgeDocument).count()


knowledge_service = KnowledgeService()
