"""
Hugging Face Daily Papers Scraper - Fetches trending papers from HF.
"""

import requests
from datetime import datetime, timedelta
from typing import List, Dict, Optional
from bs4 import BeautifulSoup
import re

from .arxiv_scraper import Paper


class HuggingFaceScraper:
    """Scraper for Hugging Face Daily Papers page."""
    
    BASE_URL = "https://huggingface.co/papers"
    API_URL = "https://huggingface.co/api/daily_papers"
    
    def __init__(self, keywords: Dict[str, List[str]]):
        """
        Initialize the Hugging Face scraper.
        
        Args:
            keywords: Dict mapping topic names to keyword lists
        """
        self.keywords = keywords
    
    def fetch_papers(self, days_back: int = 7) -> List[Paper]:
        """
        Fetch trending papers from Hugging Face.
        
        Args:
            days_back: Number of days to look back
            
        Returns:
            List of Paper objects
        """
        papers = []
        cutoff_date = datetime.now() - timedelta(days=days_back)
        
        try:
            # Try the API endpoint first
            response = requests.get(self.API_URL, timeout=30)
            
            if response.status_code == 200:
                papers = self._parse_api_response(response.json(), cutoff_date)
            else:
                # Fallback to scraping the page
                papers = self._scrape_papers_page(cutoff_date)
            
            print(f"[HuggingFace] Fetched {len(papers)} papers from the last {days_back} days")
            
        except Exception as e:
            print(f"[HuggingFace] Error fetching papers: {e}")
            # Try fallback
            try:
                papers = self._scrape_papers_page(cutoff_date)
            except Exception as e2:
                print(f"[HuggingFace] Fallback also failed: {e2}")
        
        return papers
    
    def _parse_api_response(self, data: List[Dict], cutoff_date: datetime) -> List[Paper]:
        """Parse the Hugging Face API response."""
        papers = []
        
        for item in data:
            try:
                # Parse date
                pub_date_str = item.get("publishedAt", "")
                if pub_date_str:
                    published = datetime.fromisoformat(pub_date_str.replace("Z", "+00:00")).replace(tzinfo=None)
                else:
                    published = datetime.now()
                
                if published < cutoff_date:
                    continue
                
                paper_data = item.get("paper", {})
                
                # Get arXiv ID and construct URLs
                arxiv_id = paper_data.get("id", "")
                url = f"https://arxiv.org/abs/{arxiv_id}" if arxiv_id else item.get("url", "")
                pdf_url = f"https://arxiv.org/pdf/{arxiv_id}.pdf" if arxiv_id else ""
                
                # Get authors
                authors = [a.get("name", "") for a in paper_data.get("authors", [])]
                
                paper = Paper(
                    title=paper_data.get("title", "Unknown Title"),
                    authors=authors,
                    abstract=paper_data.get("summary", ""),
                    url=url,
                    pdf_url=pdf_url,
                    published=published,
                    categories=[],
                    source="huggingface",
                    score=item.get("numUpvotes", 0)  # Use upvotes as initial score
                )
                
                # Adjust score with keyword matching
                paper.score += self._calculate_score(paper)
                
                papers.append(paper)
                
            except Exception as e:
                print(f"[HuggingFace] Error parsing paper: {e}")
                continue
        
        return papers
    
    def _scrape_papers_page(self, cutoff_date: datetime) -> List[Paper]:
        """Fallback: scrape the papers page directly."""
        papers = []
        
        response = requests.get(self.BASE_URL, timeout=30)
        response.raise_for_status()
        
        soup = BeautifulSoup(response.content, 'html.parser')
        
        # Find paper cards (structure may change)
        paper_elements = soup.find_all("article")
        
        for elem in paper_elements:
            try:
                # Extract title
                title_elem = elem.find("h3")
                if not title_elem:
                    continue
                    
                title = title_elem.get_text(strip=True)
                
                # Extract link
                link_elem = elem.find("a", href=True)
                url = link_elem["href"] if link_elem else ""
                if url and not url.startswith("http"):
                    url = f"https://huggingface.co{url}"
                
                paper = Paper(
                    title=title,
                    authors=[],
                    abstract="",
                    url=url,
                    pdf_url="",
                    published=datetime.now(),
                    categories=[],
                    source="huggingface"
                )
                
                paper.score = self._calculate_score(paper)
                papers.append(paper)
                
            except Exception as e:
                continue
        
        return papers
    
    def _calculate_score(self, paper: Paper) -> float:
        """Calculate relevance score based on keyword matches."""
        score = 0.0
        text = (paper.title + " " + paper.abstract).lower()
        
        for topic, keywords in self.keywords.items():
            for keyword in keywords:
                if keyword.lower() in text:
                    if keyword.lower() in paper.title.lower():
                        score += 2.0
                    else:
                        score += 1.0
        
        return score
