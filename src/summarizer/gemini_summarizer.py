"""
Gemini Summarizer - Uses Google's Gemini API to generate paper summaries.
"""

from google import genai
from typing import List, Dict, Any
import os
import time
from dataclasses import dataclass

from src.scrapers.arxiv_scraper import Paper


@dataclass
class PaperSummary:
    """A summarized paper with key insights."""
    paper: Paper
    one_liner: str
    why_it_matters: str
    key_innovation: str
    topic_tags: List[str]


class GeminiSummarizer:
    """Uses Gemini to generate concise paper summaries."""
    
    def __init__(self, api_key: str):
        """
        Initialize the Gemini summarizer.
        
        Args:
            api_key: Google Gemini API key
        """
        self.client = genai.Client(api_key=api_key)
        self.model_name = "gemini-3-flash-preview"
    
    def _call_with_retry(self, prompt: str, max_retries: int = 3) -> str:
        """
        Call Gemini API with exponential backoff retry logic.
        
        Args:
            prompt: The prompt to send
            max_retries: Maximum number of retry attempts
            
        Returns:
            Response text from the model
        """
        last_error = None
        
        for attempt in range(max_retries):
            try:
                response = self.client.models.generate_content(
                    model=self.model_name,
                    contents=prompt
                )
                return response.text
            except Exception as e:
                last_error = e
                error_str = str(e)
                
                # Check if it's a rate limit error
                if "429" in error_str or "RESOURCE_EXHAUSTED" in error_str:
                    # Extract retry delay if available, otherwise use exponential backoff
                    wait_time = (2 ** attempt) * 10  # 10s, 20s, 40s
                    print(f"[Gemini] Rate limited, waiting {wait_time}s before retry {attempt + 1}/{max_retries}...")
                    time.sleep(wait_time)
                else:
                    # For other errors, don't retry
                    raise e
        
        # If we've exhausted retries, raise the last error
        raise last_error
    
    def summarize_papers(self, papers: List[Paper], max_papers: int = 5) -> List[PaperSummary]:
        """
        Generate summaries for top papers.
        
        Args:
            papers: List of papers to summarize
            max_papers: Maximum number of papers to summarize in detail
            
        Returns:
            List of PaperSummary objects
        """
        summaries = []
        
        for i, paper in enumerate(papers[:max_papers]):
            print(f"[Gemini] Summarizing paper {i+1}/{min(len(papers), max_papers)}: {paper.title[:50]}...")
            try:
                summary = self._summarize_single_paper(paper)
                summaries.append(summary)
                # Small delay between requests to avoid rate limiting
                time.sleep(1)
            except Exception as e:
                print(f"[Gemini] Error summarizing '{paper.title[:50]}...': {e}")
                # Create a summary using the abstract as fallback
                abstract_snippet = paper.abstract[:200] + "..." if len(paper.abstract) > 200 else paper.abstract
                summaries.append(PaperSummary(
                    paper=paper,
                    one_liner=abstract_snippet if abstract_snippet else "A new research contribution in AI.",
                    why_it_matters="This paper introduces novel techniques in its domain. See abstract for full details.",
                    key_innovation="Review the paper for detailed methodology and results.",
                    topic_tags=self._guess_tags_from_title(paper.title)
                ))
        
        return summaries
    
    def _guess_tags_from_title(self, title: str) -> List[str]:
        """Guess topic tags from paper title as fallback."""
        title_lower = title.lower()
        tags = []
        
        if any(w in title_lower for w in ["llm", "language model", "gpt", "transformer"]):
            tags.append("LLMs")
        if any(w in title_lower for w in ["agent", "agentic", "autonomous"]):
            tags.append("Agents")
        if any(w in title_lower for w in ["diffusion", "image", "vision", "visual"]):
            tags.append("Vision")
        if any(w in title_lower for w in ["reinforcement", "rl", "reward"]):
            tags.append("RL")
        if any(w in title_lower for w in ["multimodal", "multi-modal"]):
            tags.append("Multimodal")
        
        return tags if tags else ["AI"]
    
    def _summarize_single_paper(self, paper: Paper) -> PaperSummary:
        """Generate a summary for a single paper."""
        
        prompt = f"""You are an AI research digest writer. Summarize this paper for a busy ML practitioner.

PAPER TITLE: {paper.title}

AUTHORS: {', '.join(paper.authors[:5])}{'...' if len(paper.authors) > 5 else ''}

ABSTRACT:
{paper.abstract[:2000]}

Provide your response in EXACTLY this format (keep each item to one sentence):

ONE_LINER: [A single catchy sentence explaining what this paper does]

WHY_IT_MATTERS: [One sentence on the practical implications or why someone should care]

KEY_INNOVATION: [One sentence on what's technically novel or different]

TOPIC_TAGS: [Comma-separated list of 2-3 relevant tags like: LLMs, Vision, Agents, Diffusion, RLHF, Multimodal, etc.]
"""
        
        text = self._call_with_retry(prompt)
        
        # Parse the response
        one_liner = self._extract_field(text, "ONE_LINER")
        why_it_matters = self._extract_field(text, "WHY_IT_MATTERS")
        key_innovation = self._extract_field(text, "KEY_INNOVATION")
        topic_tags_str = self._extract_field(text, "TOPIC_TAGS")
        topic_tags = [tag.strip() for tag in topic_tags_str.split(",")]
        
        return PaperSummary(
            paper=paper,
            one_liner=one_liner,
            why_it_matters=why_it_matters,
            key_innovation=key_innovation,
            topic_tags=topic_tags
        )
    
    def _extract_field(self, text: str, field_name: str) -> str:
        """Extract a field from the structured response."""
        lines = text.split('\n')
        for line in lines:
            if line.strip().startswith(f"{field_name}:"):
                return line.split(":", 1)[1].strip()
        return ""
    
    def generate_quick_hits(self, papers: List[Paper], num_papers: int = 15) -> List[Dict[str, str]]:
        """
        Generate brief one-liner summaries for additional papers.
        
        Args:
            papers: List of papers
            num_papers: Number of quick hits to generate
            
        Returns:
            List of dicts with title and one_liner
        """
        if not papers:
            return []
        
        # Prepare batch prompt
        papers_text = "\n".join([
            f"{i+1}. {p.title}"
            for i, p in enumerate(papers[:num_papers])
        ])
        
        prompt = f"""For each paper title below, write a brief one-liner (max 15 words) explaining what it's about.
Focus on the practical takeaway.

PAPERS:
{papers_text}

Format your response as:
1. [one-liner for paper 1]
2. [one-liner for paper 2]
...etc
"""
        
        try:
            print(f"[Gemini] Generating quick hits for {min(len(papers), num_papers)} papers...")
            text = self._call_with_retry(prompt)
            lines = [l.strip() for l in text.split('\n') if l.strip()]
            
            quick_hits = []
            for i, paper in enumerate(papers[:num_papers]):
                one_liner = ""
                for line in lines:
                    if line.startswith(f"{i+1}."):
                        one_liner = line.split(".", 1)[1].strip() if "." in line else line
                        break
                
                quick_hits.append({
                    "title": paper.title,
                    "url": paper.url,
                    "one_liner": one_liner or "New research contribution",
                    "source": paper.source
                })
            
            return quick_hits
            
        except Exception as e:
            print(f"[Gemini] Error generating quick hits: {e}")
            # Return papers with title-based descriptions as fallback
            return [{
                "title": p.title, 
                "url": p.url, 
                "one_liner": p.abstract[:100] + "..." if p.abstract else "New AI research paper",
                "source": p.source
            } for p in papers[:num_papers]]
