"""
Papers With Code Scraper - Fetches trending papers with implementations.
"""

import requests
from datetime import datetime, timedelta
from typing import List, Dict
from bs4 import BeautifulSoup
import re

from .arxiv_scraper import Paper


class PapersWithCodeScraper:
    """Scraper for Papers With Code trending papers."""
    
    BASE_URL = "https://paperswithcode.com"
    TRENDING_URL = f"{BASE_URL}/latest"  # Latest papers
    
    def __init__(self, keywords: Dict[str, List[str]]):
        """
        Initialize the Papers With Code scraper.
        
        Args:
            keywords: Dict mapping topic names to keyword lists
        """
        self.keywords = keywords
    
    def fetch_papers(self, days_back: int = 7, max_results: int = 50) -> List[Paper]:
        """
        Fetch trending papers from Papers With Code.
        
        Args:
            days_back: Number of days to look back
            max_results: Maximum number of results
            
        Returns:
            List of Paper objects
        """
        papers = []
        
        try:
            # Fetch the latest/trending page
            headers = {
                "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) Research-Reviewer-Bot/1.0"
            }
            response = requests.get(self.TRENDING_URL, headers=headers, timeout=30)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Find paper entries
            paper_elements = soup.find_all("div", class_="row infinite-item")
            
            for elem in paper_elements[:max_results]:
                try:
                    paper = self._parse_paper_element(elem)
                    if paper:
                        papers.append(paper)
                except Exception as e:
                    continue
            
            print(f"[PapersWithCode] Fetched {len(papers)} papers")
            
        except Exception as e:
            print(f"[PapersWithCode] Error fetching papers: {e}")
        
        return papers
    
    def _parse_paper_element(self, elem) -> Paper:
        """Parse a paper element from the page."""
        
        # Find the title and link
        title_elem = elem.find("h1") or elem.find("a", class_="badge-dark")
        if not title_elem:
            return None
        
        title = title_elem.get_text(strip=True)
        
        # Get the paper link
        link_elem = elem.find("a", href=re.compile(r"/paper/"))
        url = ""
        if link_elem and link_elem.get("href"):
            url = f"{self.BASE_URL}{link_elem['href']}"
        
        # Try to find arXiv link
        arxiv_elem = elem.find("a", href=re.compile(r"arxiv.org"))
        arxiv_url = arxiv_elem["href"] if arxiv_elem else ""
        pdf_url = arxiv_url.replace("abs", "pdf") + ".pdf" if "arxiv.org/abs" in arxiv_url else ""
        
        # Get abstract if available
        abstract_elem = elem.find("p", class_="item-strip-abstract")
        abstract = abstract_elem.get_text(strip=True) if abstract_elem else ""
        
        # Check for code availability (bonus points!)
        has_code = elem.find("a", href=re.compile(r"github.com")) is not None
        
        # Get star count if available
        stars_elem = elem.find("span", class_="badge")
        stars = 0
        if stars_elem:
            try:
                stars = int(re.sub(r'[^\d]', '', stars_elem.get_text()))
            except:
                pass
        
        paper = Paper(
            title=title,
            authors=[],  # Not easily available on the listing page
            abstract=abstract,
            url=arxiv_url or url,
            pdf_url=pdf_url,
            published=datetime.now(),  # Exact date not always available
            categories=[],
            source="paperswithcode"
        )
        
        # Calculate score: keywords + code availability bonus + stars
        paper.score = self._calculate_score(paper)
        if has_code:
            paper.score += 5.0  # Bonus for having code
        paper.score += min(stars / 100, 5.0)  # Bonus for stars (capped)
        
        return paper
    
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
