"""
arXiv Scraper - Fetches recent AI papers from arXiv using their API.
"""

import feedparser
import requests
from datetime import datetime, timedelta
from typing import List, Dict, Any
from dataclasses import dataclass
import time
import re


@dataclass
class Paper:
    """Represents a research paper."""
    title: str
    authors: List[str]
    abstract: str
    url: str
    pdf_url: str
    published: datetime
    categories: List[str]
    source: str
    score: float = 0.0  # Relevance score


class ArxivScraper:
    """Scraper for arXiv papers using their Atom feed API."""
    
    BASE_URL = "http://export.arxiv.org/api/query"
    
    def __init__(self, categories: List[str], keywords: Dict[str, List[str]]):
        """
        Initialize the arXiv scraper.
        
        Args:
            categories: List of arXiv categories (e.g., ['cs.AI', 'cs.LG'])
            keywords: Dict mapping topic names to keyword lists
        """
        self.categories = categories
        self.keywords = keywords
    
    def fetch_papers(self, days_back: int = 7, max_results: int = 200) -> List[Paper]:
        """
        Fetch recent papers from arXiv.
        
        Args:
            days_back: Number of days to look back
            max_results: Maximum number of results to fetch
            
        Returns:
            List of Paper objects
        """
        papers = []
        
        # Build category query
        cat_query = " OR ".join([f"cat:{cat}" for cat in self.categories])
        query = f"({cat_query})"
        
        # arXiv API parameters
        params = {
            "search_query": query,
            "start": 0,
            "max_results": max_results,
            "sortBy": "submittedDate",
            "sortOrder": "descending"
        }
        
        try:
            response = requests.get(self.BASE_URL, params=params, timeout=30)
            response.raise_for_status()
            
            feed = feedparser.parse(response.content)
            
            cutoff_date = datetime.now() - timedelta(days=days_back)
            
            for entry in feed.entries:
                # Parse published date
                published = datetime(*entry.published_parsed[:6])
                
                # Skip papers older than cutoff
                if published < cutoff_date:
                    continue
                
                # Extract categories
                categories = [tag.term for tag in entry.tags]
                
                # Extract authors
                authors = [author.name for author in entry.authors]
                
                # Get PDF URL
                pdf_url = entry.id.replace("abs", "pdf") + ".pdf"
                
                paper = Paper(
                    title=self._clean_text(entry.title),
                    authors=authors,
                    abstract=self._clean_text(entry.summary),
                    url=entry.id,
                    pdf_url=pdf_url,
                    published=published,
                    categories=categories,
                    source="arxiv"
                )
                
                # Calculate relevance score
                paper.score = self._calculate_score(paper)
                
                papers.append(paper)
            
            print(f"[arXiv] Fetched {len(papers)} papers from the last {days_back} days")
            
        except Exception as e:
            print(f"[arXiv] Error fetching papers: {e}")
        
        return papers
    
    def _clean_text(self, text: str) -> str:
        """Clean up text by removing extra whitespace and newlines."""
        text = re.sub(r'\s+', ' ', text)
        return text.strip()
    
    def _calculate_score(self, paper: Paper) -> float:
        """
        Calculate relevance score based on keyword matches.
        Higher score = more relevant.
        """
        score = 0.0
        text = (paper.title + " " + paper.abstract).lower()
        
        for topic, keywords in self.keywords.items():
            for keyword in keywords:
                if keyword.lower() in text:
                    # Title matches are worth more
                    if keyword.lower() in paper.title.lower():
                        score += 2.0
                    else:
                        score += 1.0
        
        return score
