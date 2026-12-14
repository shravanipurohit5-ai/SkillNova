# YouTube Tutorial Finder — How It Works (No API Key)

**No YouTube Data API key and no paid service are required.**

SkillNova AI does not call the YouTube Data API and does not scrape
YouTube. The Python backend (`backend/app/services/youtube_service.py`)
builds a standard **YouTube Search URL** from the student's topic,
language (English/Marathi/Hindi), and difficulty level:

```
https://www.youtube.com/results?search_query=<url-encoded query>
```

The student clicks **“Open results on YouTube”**, which opens that URL
in a new browser tab. **Results are provided by YouTube Search** —
SkillNova AI does not host, embed, mirror, or fetch any videos.

## Try it

```powershell
cd D:\SkillNova\backend
.venv\Scripts\python -m uvicorn app.main:app --host 127.0.0.1 --port 8002
```

```powershell
# English, beginner Python
curl.exe "http://127.0.0.1:8002/tutorials/search?topic=python&difficulty=Beginner"

# Marathi search terms, advanced level
curl.exe "http://127.0.0.1:8002/tutorials/search?topic=chatbot&language=mr&difficulty=Advanced"
```

Example response:

```json
{
  "provider": "YouTube Search",
  "mode": "youtube_search_link",
  "message": "Results are provided by YouTube Search for '...'.",
  "query": "python beginner tutorial",
  "youtube_url": "https://www.youtube.com/results?search_query=python+beginner+tutorial"
}
```

## Design rules

- Official, public YouTube Search URLs only — generated, never scraped.
- No credentials, quotas, or billing are involved.
- The previous YouTube Data API integration (and its `YOUTUBE_API_KEY`
  setting) has been removed; no key needs to be configured or rotated.
