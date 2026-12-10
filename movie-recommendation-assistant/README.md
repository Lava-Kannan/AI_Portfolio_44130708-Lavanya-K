# Movie Recommendation Assistant

A Streamlit mini-project that uses a synthetic CSV catalogue, Pandas filtering,
and Groq AI ranking to recommend movies based on favourite titles and a natural
English mood description.

## Problem Statement

Users need a simple and trustworthy way to find movies that match both their
previous tastes and current mood. This project keeps recommendations based only
on verified catalogue records.

## Project Objective

Build an AI-powered recommendation interface using Pandas for deterministic
candidate filtering and Groq AI only for mood interpretation and final ranking.

## Technology Stack

- Python
- Streamlit
- Pandas
- Groq API
- One CSV dataset
- Git and GitHub
- Streamlit Community Cloud

## Dataset

`data/movies.csv` contains exactly 100 synthetic movie records. IDs range from
`M001` to `M100`. The records cover many languages and genres to allow meaningful
recommendation tests.

| Column | Description |
|---|---|
| `movie_id` | Unique catalogue identifier |
| `title` | Synthetic movie title |
| `language` | Movie language |
| `genres` | Pipe-separated genres |
| `year` | Release year |
| `rating` | Rating from 0 to 10 |
| `plot` | One-line synthetic plot summary |

The original assignment suggested at least 150 rows, but this project preserves
the selected 100-record dataset requirement from the project brief.

## Application Architecture

```text
CSV or upload -> Pandas validation -> mood + favourites -> deterministic shortlist
  -> Groq ranking -> Python ID verification -> Streamlit movie cards
```

The CSV is the only catalogue source. Pandas prepares and validates the data.
Python performs genre, language, score, watched-movie, and ID checks.

## AI Workflow

1. Groq converts the user's mood into approved genre names.
2. Python computes overlap and shortlist scores without using AI.
3. Groq receives only shortlisted records and ranks at most five.
4. Python rejects unknown IDs, duplicate IDs, and invalid explanations.

Groq model: `openai/gpt-oss-20b`, subject to current model availability.

## Pandas Filtering Methodology

The score is transparent:

- Favourite genre overlap: 4 points per matching genre
- Mood genre overlap: 3 points per matching genre
- Favourite language overlap: 1 point
- Rating: 0.05 points per rating unit

Candidates are sorted by score and rating. Watched IDs are removed before scoring.

## Groq API and Secret Setup

Never commit a real API key. For local use, create
`.streamlit/secrets.toml` with:

```toml
GROQ_API_KEY = "your_actual_key_here"
```

For Streamlit Community Cloud, open **App settings > Secrets** and add:

```toml
GROQ_API_KEY = "your_actual_key_here"
```

If the key is missing, the application displays setup instructions instead of
crashing.

## Installation

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

On Windows PowerShell, if script activation is blocked:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

## Running the Application

```powershell
streamlit run app.py
```

Open the local URL printed in the terminal, normally `http://localhost:8501`.

## Testing

The honest test log is in [test-log.md](test-log.md). It includes 12 test cases:
normal inputs, edge cases, vague moods, CSV failures, API failures, and AI JSON
hallucination checks. Live Groq and browser tests require manual execution.

## Responsible AI Checks

- AI receives a shortlist, not the complete CSV.
- AI explanations do not add unsupported facts.
- Every AI `movie_id` is checked against the Pandas shortlist.
- Watched IDs are excluded before AI ranking.
- No outside movie title or source is displayed.
- No real personal or confidential information is required.
- If fewer than three matches exist, the app reports this clearly.

## Deployment Links

- GitHub repository: `[Add your GitHub repository URL here]`
- Live Streamlit app: `[Add your Streamlit Community Cloud URL here]`
