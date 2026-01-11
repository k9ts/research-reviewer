"""
Research Reviewer - Weekly AI Research Digest Generator

This script orchestrates the entire digest generation process:
1. Scrapes papers from arXiv, Hugging Face, and Papers With Code
2. Ranks and deduplicates papers (with GenAI PM boost)
3. Uses Gemini to generate summaries
4. Creates a beautiful HTML email
5. Optionally sends via Gmail
"""

import os
import sys
from datetime import datetime, timedelta
from pathlib import Path
from typing import List, Dict, Any, Set
import yaml
from dotenv import load_dotenv
from jinja2 import Environment, FileSystemLoader

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.scrapers import ArxivScraper, HuggingFaceScraper, PapersWithCodeScraper
from src.scrapers.arxiv_scraper import Paper
from src.summarizer import GeminiSummarizer
from src.emailer import GmailSender
from src.ranker import PaperRanker, deduplicate_papers


def load_config() -> Dict[str, Any]:
    """Load configuration from topics.yaml."""
    config_path = project_root / "config" / "topics.yaml"
    with open(config_path, 'r') as f:
        return yaml.safe_load(f)


def extract_keywords(config: Dict[str, Any]) -> Dict[str, List[str]]:
    """Extract keywords dict from config."""
    keywords = {}
    for topic_id, topic_data in config.get("topics", {}).items():
        keywords[topic_id] = topic_data.get("keywords", [])
    return keywords


def generate_html_digest(
    featured_papers: List[Any],
    quick_hits: List[Dict[str, str]],
    total_papers: int
) -> str:
    """Generate the HTML digest using Jinja2 template."""
    
    template_dir = project_root / "templates"
    env = Environment(loader=FileSystemLoader(template_dir))
    template = env.get_template("email_template.html")
    
    week_date = datetime.now().strftime("%B %d, %Y")
    
    html = template.render(
        subject=f"AI Research Digest - Week of {week_date}",
        week_date=week_date,
        total_papers=total_papers,
        featured_count=len(featured_papers),
        featured_papers=featured_papers,
        quick_hits=quick_hits
    )
    
    return html


def get_featured_titles(featured_summaries: List[Any]) -> Set[str]:
    """Extract normalized titles from featured papers to exclude from quick hits."""
    import re
    titles = set()
    for summary in featured_summaries:
        title = summary.paper.title.lower().strip()
        title = re.sub(r'[^\w\s]', ' ', title)
        title = re.sub(r'\s+', ' ', title)
        titles.add(title)
    return titles


def filter_quick_hit_duplicates(
    quick_hit_candidates: List[Paper], 
    featured_titles: Set[str]
) -> List[Paper]:
    """Remove papers from quick hits that are already in featured."""
    import re
    filtered = []
    
    for paper in quick_hit_candidates:
        title = paper.title.lower().strip()
        title = re.sub(r'[^\w\s]', ' ', title)
        title = re.sub(r'\s+', ' ', title)
        
        # Check if this title matches any featured title
        is_dupe = False
        for featured in featured_titles:
            if title == featured:
                is_dupe = True
                break
            # Check word overlap
            words1 = set(title.split())
            words2 = set(featured.split())
            if len(words1) >= 4 and len(words2) >= 4:
                overlap = len(words1 & words2)
                if overlap / min(len(words1), len(words2)) > 0.7:
                    is_dupe = True
                    break
        
        if not is_dupe:
            filtered.append(paper)
    
    return filtered


def main():
    """Main execution function."""
    print("\n" + "="*60)
    print("🔬 RESEARCH REVIEWER - AI Research Digest Generator")
    print("="*60 + "\n")
    
    # Load environment variables
    load_dotenv(project_root / ".env")
    
    # Check for required env vars
    gemini_key = os.getenv("GEMINI_API_KEY")
    if not gemini_key or gemini_key == "your_gemini_api_key_here":
        print("❌ Error: GEMINI_API_KEY not set in .env file")
        print("   Please copy .env.example to .env and add your Gemini API key")
        sys.exit(1)
    
    # Load config
    config = load_config()
    keywords = extract_keywords(config)
    categories = config.get("arxiv_categories", ["cs.AI", "cs.LG", "cs.CL", "cs.CV"])
    digest_settings = config.get("digest_settings", {})
    
    days_back = digest_settings.get("days_lookback", 7)
    top_papers_count = digest_settings.get("top_papers", 5)
    quick_hits_count = digest_settings.get("quick_hits", 15)
    
    print(f"📅 Looking back {days_back} days")
    print(f"📊 Will feature {top_papers_count} papers + {quick_hits_count} quick hits\n")
    
    # Initialize scrapers
    print("📡 Fetching papers from sources...\n")
    
    arxiv_scraper = ArxivScraper(categories, keywords)
    hf_scraper = HuggingFaceScraper(keywords)
    pwc_scraper = PapersWithCodeScraper(keywords)
    
    # Fetch papers from all sources
    all_papers = []
    
    arxiv_papers = arxiv_scraper.fetch_papers(days_back=days_back)
    all_papers.extend(arxiv_papers)
    
    hf_papers = hf_scraper.fetch_papers(days_back=days_back)
    all_papers.extend(hf_papers)
    
    pwc_papers = pwc_scraper.fetch_papers(days_back=days_back)
    all_papers.extend(pwc_papers)
    
    print(f"\n📚 Total papers fetched: {len(all_papers)}")
    
    # Deduplicate
    unique_papers = deduplicate_papers(all_papers)
    print(f"📋 After deduplication: {len(unique_papers)}")
    
    # Rank with improved algorithm
    print("📊 Ranking papers (GenAI boost + author reputation + social signals)...")
    ranker = PaperRanker(keywords)
    ranked_papers = ranker.rank_papers(unique_papers)
    
    # Show top scores for debugging
    print("\n🏆 Top 5 paper scores:")
    for i, paper in enumerate(ranked_papers[:5]):
        print(f"   {i+1}. [{paper.score:.1f}] {paper.title[:60]}...")
    
    # Split into featured and quick hits
    featured_candidates = ranked_papers[:top_papers_count]
    
    # Initialize summarizer
    print("\n🤖 Generating summaries with Gemini...\n")
    summarizer = GeminiSummarizer(gemini_key)
    
    # Generate detailed summaries for featured papers
    featured_summaries = summarizer.summarize_papers(featured_candidates, max_papers=top_papers_count)
    
    # Get titles of featured papers to exclude from quick hits
    featured_titles = get_featured_titles(featured_summaries)
    
    # Get candidates for quick hits, excluding featured papers
    remaining_papers = ranked_papers[top_papers_count:]
    quick_hit_candidates = filter_quick_hit_duplicates(remaining_papers, featured_titles)
    quick_hit_candidates = quick_hit_candidates[:quick_hits_count]
    
    print(f"📋 Quick hit candidates (after duplicate removal): {len(quick_hit_candidates)}")
    
    # Generate quick one-liners for remaining papers
    quick_hits = summarizer.generate_quick_hits(quick_hit_candidates, num_papers=quick_hits_count)
    
    # Generate HTML
    print("\n📧 Generating email digest...\n")
    html_content = generate_html_digest(
        featured_papers=featured_summaries,
        quick_hits=quick_hits,
        total_papers=len(unique_papers)
    )
    
    # Save to file
    output_dir = project_root / "output"
    output_dir.mkdir(exist_ok=True)
    
    timestamp = datetime.now().strftime("%Y-%m-%d")
    output_file = output_dir / f"digest_{timestamp}.html"
    
    with open(output_file, 'w') as f:
        f.write(html_content)
    
    print(f"✅ Digest saved to: {output_file}")
    
    # Send email if configured
    gmail_address = os.getenv("GMAIL_ADDRESS")
    gmail_password = os.getenv("GMAIL_APP_PASSWORD")
    recipient = os.getenv("DIGEST_RECIPIENT")
    
    if gmail_address and gmail_password and recipient:
        if gmail_password != "your_16_char_app_password":
            print("\n📤 Sending email...")
            sender = GmailSender(gmail_address, gmail_password)
            
            subject = f"🔬 AI Research Digest - Week of {datetime.now().strftime('%B %d, %Y')}"
            success = sender.send_email(recipient, subject, html_content)
            
            if success:
                print("✅ Email sent successfully!")
            else:
                print("❌ Failed to send email. Check your Gmail settings.")
        else:
            print("\n⚠️  Email not configured. Set up Gmail in .env to enable sending.")
    else:
        print("\n⚠️  Email not configured. Set up Gmail in .env to enable sending.")
    
    print("\n" + "="*60)
    print("✨ Done! Open the HTML file in your browser to preview.")
    print("="*60 + "\n")


if __name__ == "__main__":
    main()
