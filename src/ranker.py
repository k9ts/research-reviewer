"""
Paper Ranking System - Scores papers based on relevance, social signals, and author reputation.
"""

from typing import List, Dict, Set
from src.scrapers.arxiv_scraper import Paper


# Top AI research labs and institutions for author reputation scoring
TOP_LABS = {
    # Industry labs
    "google": 3.0,
    "deepmind": 3.0,
    "openai": 3.0,
    "anthropic": 3.0,
    "meta": 2.5,
    "microsoft": 2.5,
    "nvidia": 2.5,
    "apple": 2.0,
    "amazon": 2.0,
    "hugging face": 2.5,
    "huggingface": 2.5,
    "stability ai": 2.0,
    "midjourney": 2.0,
    "cohere": 2.0,
    "ai21": 2.0,
    "mistral": 2.5,
    
    # Top universities
    "stanford": 2.0,
    "berkeley": 2.0,
    "mit": 2.0,
    "cmu": 2.0,
    "carnegie mellon": 2.0,
    "princeton": 1.5,
    "harvard": 1.5,
    "oxford": 1.5,
    "cambridge": 1.5,
    "eth zurich": 1.5,
    "tsinghua": 1.5,
    "peking": 1.5,
}

# Generative AI boosted keywords (for PM in GenAI products)
GENAI_BOOST_KEYWORDS = [
    # Core GenAI
    "generative", "generation", "text-to-image", "image generation", 
    "video generation", "text-to-video", "diffusion", "stable diffusion",
    "dall-e", "midjourney", "flux", "imagen",
    
    # LLM/Chat products
    "chatbot", "conversational", "dialogue", "assistant", "copilot",
    "instruction", "chat", "prompt", "prompting",
    
    # Product-relevant
    "user", "human feedback", "rlhf", "preference", "alignment",
    "safety", "guardrails", "moderation", "content filter",
    "latency", "inference", "deployment", "production",
    "fine-tuning", "fine tuning", "adaptation", "personalization",
    
    # Multimodal products
    "multimodal", "vision-language", "text-to-speech", "speech-to-text",
    "audio generation", "music generation",
    
    # Evaluation & metrics (PM cares about these)
    "benchmark", "evaluation", "metric", "quality", "human evaluation",
]


class PaperRanker:
    """Ranks papers based on multiple signals."""
    
    def __init__(self, keywords: Dict[str, List[str]]):
        """
        Initialize the ranker.
        
        Args:
            keywords: Dict mapping topic names to keyword lists from config
        """
        self.keywords = keywords
    
    def rank_papers(self, papers: List[Paper]) -> List[Paper]:
        """
        Rank papers by computing a comprehensive score.
        
        Args:
            papers: List of papers to rank
            
        Returns:
            Papers sorted by score (descending)
        """
        for paper in papers:
            paper.score = self._compute_score(paper)
        
        return sorted(papers, key=lambda p: p.score, reverse=True)
    
    def _compute_score(self, paper: Paper) -> float:
        """Compute comprehensive relevance score for a paper."""
        score = 0.0
        
        # 1. Keyword matching (base relevance)
        score += self._keyword_score(paper)
        
        # 2. GenAI boost for PM relevance
        score += self._genai_boost(paper)
        
        # 3. Author reputation
        score += self._author_reputation_score(paper)
        
        # 4. Social signals (HuggingFace upvotes already in paper.score for HF papers)
        if paper.source == "huggingface":
            # HF papers already have upvotes in score, normalize it
            score += min(paper.score / 10, 5.0)  # Cap at 5 bonus points
        
        # 5. Code availability bonus (from Papers With Code)
        if paper.source == "paperswithcode":
            score += 3.0  # Having code is valuable
        
        return score
    
    def _keyword_score(self, paper: Paper) -> float:
        """Score based on keyword matches."""
        score = 0.0
        title_lower = paper.title.lower()
        abstract_lower = paper.abstract.lower()
        
        for topic, topic_keywords in self.keywords.items():
            for keyword in topic_keywords:
                kw_lower = keyword.lower()
                # Title matches worth more
                if kw_lower in title_lower:
                    score += 2.0
                elif kw_lower in abstract_lower:
                    score += 0.5
        
        return score
    
    def _genai_boost(self, paper: Paper) -> float:
        """Extra boost for Generative AI product-relevant papers."""
        score = 0.0
        text = (paper.title + " " + paper.abstract).lower()
        
        for keyword in GENAI_BOOST_KEYWORDS:
            if keyword.lower() in text:
                # Title match = bigger boost
                if keyword.lower() in paper.title.lower():
                    score += 1.5
                else:
                    score += 0.5
        
        # Cap the GenAI boost to avoid overwhelming other signals
        return min(score, 10.0)
    
    def _author_reputation_score(self, paper: Paper) -> float:
        """Score based on author affiliations."""
        score = 0.0
        
        # Check author names and affiliations
        author_text = " ".join(paper.authors).lower()
        
        for lab, lab_score in TOP_LABS.items():
            if lab in author_text:
                score = max(score, lab_score)  # Take highest, don't stack
        
        return score


def deduplicate_papers(papers: List[Paper]) -> List[Paper]:
    """
    Remove duplicate papers based on title similarity.
    Improved version with better fuzzy matching.
    """
    unique_papers = []
    seen_normalized: Set[str] = set()
    
    for paper in papers:
        # Normalize title for comparison
        normalized = _normalize_title(paper.title)
        
        # Check for duplicates
        if not _is_duplicate(normalized, seen_normalized):
            seen_normalized.add(normalized)
            unique_papers.append(paper)
    
    return unique_papers


def _normalize_title(title: str) -> str:
    """Normalize title for deduplication."""
    # Lowercase
    title = title.lower().strip()
    
    # Remove special characters and extra whitespace
    import re
    title = re.sub(r'[^\w\s]', ' ', title)
    title = re.sub(r'\s+', ' ', title)
    
    # Remove common prefixes/suffixes
    title = title.strip()
    
    return title


def _is_duplicate(normalized: str, seen: Set[str]) -> bool:
    """Check if a normalized title is a duplicate of any seen title."""
    if normalized in seen:
        return True
    
    # Check for substring matches (one title contained in another)
    for seen_title in seen:
        # Skip very short titles for substring matching
        if len(normalized) < 20 or len(seen_title) < 20:
            continue
            
        # Check if one is substantially contained in the other
        if normalized in seen_title or seen_title in normalized:
            return True
        
        # Check for high word overlap
        words1 = set(normalized.split())
        words2 = set(seen_title.split())
        
        if len(words1) >= 4 and len(words2) >= 4:
            overlap = len(words1 & words2)
            min_len = min(len(words1), len(words2))
            if overlap / min_len > 0.8:  # 80% word overlap
                return True
    
    return False
