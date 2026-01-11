# 🔬 Research Reviewer

**Automated AI Research Digest** - Get a weekly summary of the most important AI papers delivered to your inbox.

## Features

- 📡 **Multi-source Scraping**: Fetches papers from arXiv, Hugging Face Daily Papers, and Papers With Code
- 🤖 **AI-Powered Summaries**: Uses Google Gemini to generate concise, readable summaries
- 📊 **Smart Ranking**: Prioritizes papers based on relevance to your interests
- 📧 **Beautiful Email Digests**: Professional HTML emails readable in 10-15 minutes
- ⚙️ **Customizable Topics**: Configure which AI topics you care about

## Quick Start

### 1. Install Dependencies

```bash
cd research-reviewer
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### 2. Configure Environment

```bash
cp .env.example .env
```

Edit `.env` and add:
- Your **Gemini API key** (get from https://makersuite.google.com/app/apikey)
- Your **Gmail address** and **app password** (see below)

### 3. Run the Digest Generator

```bash
python -m src.main
```

The digest will be saved to `output/digest_YYYY-MM-DD.html`

## Gmail Setup (Optional - for email delivery)

To receive digests via email, you need to create a Gmail App Password:

1. Go to [Google Account Security](https://myaccount.google.com/security)
2. Enable **2-Factor Authentication** if not already enabled
3. Go to [App Passwords](https://myaccount.google.com/apppasswords)
4. Create a new app password for "Mail" → "Other (Research Reviewer)"
5. Copy the 16-character password to your `.env` file

## Configuration

### Topics (`config/topics.yaml`)

Customize which AI topics to track:

```yaml
topics:
  generative_ai:
    name: "Generative AI"
    keywords:
      - "diffusion"
      - "image generation"
      # ... add more
```

### Digest Settings

```yaml
digest_settings:
  top_papers: 5        # Featured papers with full summaries
  quick_hits: 15       # Brief one-liner mentions  
  days_lookback: 7     # How many days to look back
```

## Scheduling Weekly Runs

### macOS (launchd)

Create `~/Library/LaunchAgents/com.research-reviewer.weekly.plist`:

```xml
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key>
    <string>com.research-reviewer.weekly</string>
    <key>ProgramArguments</key>
    <array>
        <string>/Users/YOUR_USERNAME/projects/research-reviewer/venv/bin/python</string>
        <string>-m</string>
        <string>src.main</string>
    </array>
    <key>WorkingDirectory</key>
    <string>/Users/YOUR_USERNAME/projects/research-reviewer</string>
    <key>StartCalendarInterval</key>
    <dict>
        <key>Weekday</key>
        <integer>0</integer>  <!-- Sunday -->
        <key>Hour</key>
        <integer>9</integer>  <!-- 9 AM -->
    </dict>
    <key>StandardOutPath</key>
    <string>/tmp/research-reviewer.log</string>
    <key>StandardErrorPath</key>
    <string>/tmp/research-reviewer.err</string>
</dict>
</plist>
```

Load it:
```bash
launchctl load ~/Library/LaunchAgents/com.research-reviewer.weekly.plist
```

### Linux (cron)

```bash
crontab -e
# Add this line (runs every Sunday at 9 AM):
0 9 * * 0 cd /path/to/research-reviewer && ./venv/bin/python -m src.main
```

## Project Structure

```
research-reviewer/
├── src/
│   ├── scrapers/           # arXiv, HuggingFace, PapersWithCode
│   ├── summarizer/         # Gemini-based summarization
│   ├── emailer/            # Gmail SMTP sender
│   └── main.py             # Main orchestrator
├── config/
│   └── topics.yaml         # Topic configuration
├── templates/
│   └── email_template.html # Email design template
├── output/                  # Generated digests
├── requirements.txt
└── README.md
```

## Sample Output

The digest includes:

🔥 **Top 5 Papers** - Full summaries with:
- One-liner description
- Why it matters
- Key innovation

📚 **Quick Hits** - 15 additional papers as brief bullets

## Troubleshooting

**"GEMINI_API_KEY not set"**
- Make sure you copied `.env.example` to `.env`
- Add your Gemini API key to the file

**"Email failed to send"**
- Verify you're using an App Password, not your Gmail password
- Check that 2FA is enabled on your Google account

**No papers found**
- arXiv API may be rate-limited; try again in a few minutes
- Check your internet connection

## License

MIT License - feel free to modify and use as you like!
