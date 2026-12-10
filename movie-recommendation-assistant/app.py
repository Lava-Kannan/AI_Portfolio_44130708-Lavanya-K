import json
from pathlib import Path
from typing import Any

import pandas as pd
import streamlit as st

REQUIRED_COLUMNS = [
    "movie_id",
    "title",
    "language",
    "genres",
    "year",
    "rating",
    "plot",
]
DATA_PATH = Path(__file__).resolve().parent / "data" / "movies.csv"
GROQ_MODEL = "openai/gpt-oss-20b"

st.set_page_config(
    page_title="Movie Recommendation Assistant",
    page_icon="🎬",
    layout="wide",
)


def get_groq_api_key() -> str:
    """Read the key from Streamlit Secrets only. Never use a key written in code."""
    try:
        value = st.secrets.get("GROQ_API_KEY", "")
        return str(value).strip()
    except Exception:
        return ""


def validate_csv(df: pd.DataFrame) -> list[str]:
    """Validate the required shape and basic values of a movie catalogue."""
    if df.empty:
        return ["The CSV is empty. Add at least one movie record."]

    missing = [column for column in REQUIRED_COLUMNS if column not in df.columns]
    if missing:
        return [f"Missing required columns: {', '.join(missing)}"]

    errors = []
    if df["movie_id"].isna().any() or df["movie_id"].astype(str).str.strip().eq("").any():
        errors.append("The movie_id column contains missing values.")
    if df["movie_id"].astype(str).duplicated().any():
        errors.append("Movie IDs must be unique.")
    if df["title"].isna().any():
        errors.append("The title column contains missing values.")
    if df["plot"].isna().any():
        errors.append("The plot column contains missing values.")
    if df["genres"].isna().any():
        errors.append("The genres column contains missing values.")

    for column in ("year", "rating"):
        numeric = pd.to_numeric(df[column], errors="coerce")
        if numeric.isna().any():
            errors.append(f"The {column} column contains invalid numeric values.")

    if "year" in df.columns and not df["year"].isna().all():
        numeric_year = pd.to_numeric(df["year"], errors="coerce")
        if ((numeric_year < 1888) | (numeric_year > 2100)).any():
            errors.append("The year column contains an unrealistic year.")

    if "rating" in df.columns and not df["rating"].isna().all():
        numeric_rating = pd.to_numeric(df["rating"], errors="coerce")
        if ((numeric_rating < 0) | (numeric_rating > 10)).any():
            errors.append("Ratings must be between 0 and 10.")

    return errors


def normalize_catalogue(df: pd.DataFrame) -> pd.DataFrame:
    """Convert catalogue columns to stable types used by the application."""
    clean = df[REQUIRED_COLUMNS].copy()
    clean["movie_id"] = clean["movie_id"].astype(str).str.strip()
    clean["title"] = clean["title"].astype(str).str.strip()
    clean["language"] = clean["language"].astype(str).str.strip()
    clean["genres"] = clean["genres"].astype(str).str.strip()
    clean["plot"] = clean["plot"].astype(str).str.strip()
    clean["year"] = pd.to_numeric(clean["year"], errors="coerce").astype("Int64")
    clean["rating"] = pd.to_numeric(clean["rating"], errors="coerce")
    return clean


def genre_set(value: str) -> set[str]:
    return {item.strip().lower() for item in str(value).split("|") if item.strip()}


def parse_titles(text: str) -> list[str]:
    """Accept comma or line-separated titles and remove empty entries."""
    parts = []
    for line in text.replace(",", "\n").splitlines():
        title = line.strip()
        if title:
            parts.append(title)
    return list(dict.fromkeys(parts))


def find_favourite_movies(df: pd.DataFrame, titles: list[str]) -> tuple[pd.DataFrame, list[str]]:
    found_rows = []
    unknown = []
    for title in titles:
        matches = df[df["title"].str.casefold() == title.casefold()]
        if matches.empty:
            unknown.append(title)
        else:
            found_rows.append(matches.iloc[0])

    if not found_rows:
        return pd.DataFrame(columns=df.columns), unknown
    return pd.DataFrame(found_rows).drop_duplicates("movie_id"), unknown


def call_groq(prompt: str, api_key: str, temperature: float = 0.2) -> str:
    """Call Groq and return text. API failures are handled by the caller."""
    try:
        from groq import Groq
    except ImportError:
        raise RuntimeError("The Groq package is not installed. Run pip install -r requirements.txt.")

    client = Groq(api_key=api_key)
    response = client.chat.completions.create(
        model=GROQ_MODEL,
        messages=[{"role": "user", "content": prompt}],
        temperature=temperature,
        response_format={"type": "json_object"},
    )
    return response.choices[0].message.content


def extract_mood_genres(mood: str, api_key: str) -> list[str]:
    """Ask Groq to convert a natural-language mood into known genre names."""
    prompt = f"""
Read the user's mood and return strict JSON only.
Mood: {mood}

Choose only relevant genres from this list:
Action, Adventure, Animation, Comedy, Crime, Drama, Family, Fantasy,
Historical, Horror, Legal, Music, Musical, Mystery, Romance, Science Fiction,
Sport, Thriller.

Return exactly this shape:
{{"genres":["Drama","Mystery"]}}

Rules:
- Return at most 5 genres.
- Use exact names from the allowed list.
- If the mood is vague or unrelated, return an empty genres array.
- Do not return explanations or markdown.
"""
    raw = call_groq(prompt, api_key)
    data = strict_json(raw)
    if not isinstance(data, dict) or not isinstance(data.get("genres"), list):
        raise ValueError("Groq returned invalid mood JSON.")

    allowed = {
        "Action", "Adventure", "Animation", "Comedy", "Crime", "Drama", "Family",
        "Fantasy", "Historical", "Legal", "Music", "Musical", "Mystery",
        "Romance", "Science Fiction", "Sport", "Thriller",
    }
    genres = []
    for genre in data["genres"]:
        if isinstance(genre, str) and genre in allowed and genre not in genres:
            genres.append(genre)
    return genres


def strict_json(text: str) -> Any:
    """Parse strict JSON, accepting an outer code fence only when necessary."""
    cleaned = text.strip()
    if cleaned.startswith("```"):
        lines = cleaned.splitlines()
        lines = [line for line in lines if not line.strip().startswith("```")]
        cleaned = "\n".join(lines).strip()
    return json.loads(cleaned)


def parse_watched_titles(text: str) -> list[str]:
    return parse_titles(text)


def shortlist_movies(
    df: pd.DataFrame,
    favourite_movies: pd.DataFrame,
    watched_ids: set[str],
    mood_genres: list[str],
) -> tuple[pd.DataFrame, dict[str, float]]:
    """Filter and rank using only Pandas and Python before the AI call."""
    available = df[~df["movie_id"].isin(watched_ids)].copy()
    if available.empty:
        return available, {}

    favourite_genres = set()
    favourite_languages = set()
    if not favourite_movies.empty:
        for genres in favourite_movies["genres"]:
            favourite_genres.update(genre_set(genres))
        favourite_languages.update(
            favourite_movies["language"].astype(str).str.strip().str.casefold()
        )

    mood_genres_folded = {genre.casefold() for genre in mood_genres}
    scores: dict[str, float] = {}
    candidate_rows = []

    for _, row in available.iterrows():
        genres = genre_set(row["genres"])
        favourite_overlap = len(genres & favourite_genres)
        mood_overlap = len(genres & mood_genres_folded)
        language_overlap = 1 if str(row["language"]).strip().casefold() in favourite_languages else 0

        score = (
            favourite_overlap * 4
            + mood_overlap * 3
            + language_overlap * 1
            + float(row["rating"]) * 0.05
        )

        if favourite_overlap > 0 or mood_overlap > 0:
            scores[row["movie_id"]] = round(score, 3)
            candidate_rows.append(row)

    candidates = pd.DataFrame(candidate_rows, columns=df.columns)
    if not candidates.empty:
        candidates = candidates.assign(
            _score=candidates["movie_id"].map(scores)
        ).sort_values(["_score", "rating"], ascending=[False, False]).drop(columns="_score")
        scores = {movie_id: scores[movie_id] for movie_id in candidates["movie_id"]}
    return candidates, scores


def rank_with_groq(
    candidates: pd.DataFrame,
    mood: str,
    api_key: str,
    limit: int = 20,
) -> list[dict[str, str]]:
    """Send only shortlisted records to Groq and validate returned IDs."""
    shortlist = candidates.head(limit).copy()
    records = shortlist[
        ["movie_id", "title", "language", "genres", "year", "rating", "plot"]
    ].to_dict(orient="records")

    prompt = f"""
Rank suitable movies for this user mood:
{mood}

You may use ONLY these shortlisted movie records:
{json.dumps(records, ensure_ascii=False)}

Return strict JSON in exactly this shape:
{{"recommendations":[
  {{"movie_id":"M001","reason":"A concise reason grounded in genre, mood, rating, or plot.","why_you_may_like_it":"A personal but factual statement grounded in the supplied record."}}
]}}

Rules:
- Return at most 5 recommendations.
- Every movie_id must exactly match a supplied movie_id.
- Do not invent movies, IDs, facts, directors, actors, or plot events.
- Do not use a plot spoiler beyond the supplied plot summary.
- Each reason and explanation must be specific to the supplied record.
- Do not include markdown or text outside JSON.
"""
    raw = call_groq(prompt, api_key)
    data = strict_json(raw)
    if not isinstance(data, dict) or not isinstance(data.get("recommendations"), list):
        raise ValueError("Groq returned invalid ranking JSON.")

    valid_ids = set(shortlist["movie_id"])
    seen = set()
    accepted = []
    excluded_ids = set()

    for item in data["recommendations"]:
        if not isinstance(item, dict):
            continue
        movie_id = item.get("movie_id")
        reason = item.get("reason")
        why = item.get("why_you_may_like_it")
        if (
            movie_id in valid_ids
            and movie_id not in seen
            and movie_id not in excluded_ids
            and isinstance(reason, str)
            and isinstance(why, str)
            and reason.strip()
            and why.strip()
        ):
            seen.add(movie_id)
            accepted.append({
                "movie_id": str(movie_id),
                "reason": reason.strip(),
                "why_you_may_like_it": why.strip(),
            })
        if len(accepted) == 5:
            break

    return accepted


st.markdown("""
<style>
.stApp {background: #0b1020;}
.block-container {max-width: 1180px; padding-top: 2rem;}
h1, h2, h3 {color: #f8fafc;}
p, label, .stMarkdown {color: #cbd5e1;}
.hero {padding: 1.6rem; border-radius: 20px; background: linear-gradient(135deg, #171c3a, #24152f); border: 1px solid #30375a;}
.movie-card {background: #11172b; border: 1px solid #29324d; border-radius: 16px; padding: 1.15rem; min-height: 330px;}
.poster-top {height: 8px; border-radius: 10px; background: linear-gradient(90deg,#7c3aed,#ec4899); margin-bottom: 1rem;}
.movie-card h3 {font-size: 1.05rem; margin-bottom: 0.25rem;}
.meta {color: #a5b4fc; font-size: 0.87rem;}
.reason {background: #171f38; border-radius: 10px; padding: 0.75rem; margin-top: 0.75rem;}
</style>
""", unsafe_allow_html=True)

st.markdown(
    '<div class="hero"><h1>🎬 Movie Recommendation Assistant</h1>'
    '<p>Find a movie through your favourite genres, current mood, and a verified catalogue.</p></div>',
    unsafe_allow_html=True,
)

st.subheader("1. Upload Movie Catalogue")
use_default = st.toggle("Use the default 100-movie catalogue", value=True)
uploaded = st.file_uploader("Upload a CSV catalogue", type=["csv"])

catalogue = None
if uploaded is not None:
    try:
        candidate_df = pd.read_csv(uploaded)
    except Exception as exc:
        st.error(f"Could not read the uploaded CSV: {exc}")
        candidate_df = None
    if candidate_df is not None:
        errors = validate_csv(candidate_df)
        if errors:
            for error in errors:
                st.error(error)
        else:
            catalogue = normalize_catalogue(candidate_df)
            st.success("Uploaded catalogue is valid.")
elif use_default:
    try:
        candidate_df = pd.read_csv(DATA_PATH)
        errors = validate_csv(candidate_df)
        if errors:
            for error in errors:
                st.error(error)
        else:
            catalogue = normalize_catalogue(candidate_df)
            st.success("Default 100-movie catalogue loaded.")
    except Exception as exc:
        st.error(f"Could not load the default catalogue: {exc}")
else:
    st.info("Upload a CSV or enable the default catalogue.")

if catalogue is not None:
    st.dataframe(catalogue, use_container_width=True, hide_index=True)

    st.subheader("2. Your Favourite Movies")
    favourites_text = st.text_area(
        "Enter favourite movie titles, separated by commas or new lines",
        placeholder="For example: Neon Circuit, Vellicham's Notebook",
        height=100,
    )

    st.subheader("3. Describe Your Mood")
    mood = st.text_area(
        "How do you feel or what kind of movie do you want?",
        placeholder="I want something thrilling and mysterious.",
        height=120,
    )

    st.subheader("4. Exclude Already-Watched Movies")
    watched_selection = st.multiselect(
        "Select watched movies",
        options=catalogue["title"].tolist(),
    )
    watched_text = st.text_area(
        "Add more watched titles",
        placeholder="One title per line",
        height=80,
    )

    find = st.button("Find Recommendations", type="primary", use_container_width=True)

    if find:
        favourite_titles = parse_titles(favourites_text)
        if not favourite_titles and not mood.strip():
            st.warning("Enter at least one favourite movie or describe your mood.")
        else:
            favourite_movies, unknown_titles = find_favourite_movies(
                catalogue, favourite_titles
            )
            if unknown_titles:
                st.warning(
                    "These favourite titles are not in the catalogue and were ignored: "
                    + ", ".join(unknown_titles)
                    + ". No details were invented for them."
                )

            watched_ids = set(
                catalogue.loc[
                    catalogue["title"].isin(watched_selection),
                    "movie_id",
                ].tolist()
            )
            for title in parse_watched_titles(watched_text):
                matches = catalogue[
                    catalogue["title"].str.casefold() == title.casefold()
                ]
                if not matches.empty:
                    watched_ids.update(matches["movie_id"].tolist())

            api_key = get_groq_api_key()
            if not api_key:
                st.error(
                    "Groq API key is missing. Add GROQ_API_KEY to "
                    ".streamlit/secrets.toml for local use or Streamlit Community Cloud App Secrets."
                )
            else:
                try:
                    with st.spinner("Understanding your mood..."):
                        mood_genres = extract_mood_genres(mood.strip(), api_key)
                    candidates, scores = shortlist_movies(
                        catalogue,
                        favourite_movies,
                        watched_ids,
                        mood_genres,
                    )

                    if candidates.empty:
                        st.warning(
                            "No movies match the supplied preferences after watched movies are excluded. "
                            "Try another mood or add a favourite that exists in the catalogue."
                        )
                    else:
                        if len(candidates) < 3:
                            st.info(
                                f"Fewer than three movies match: {len(candidates)} matching movie(s) were found."
                            )

                        with st.spinner("Ranking verified catalogue records..."):
                            recommendations = rank_with_groq(
                                candidates,
                                mood or "No specific mood supplied",
                                api_key,
                            )

                        if not recommendations:
                            st.error(
                                "Groq did not return any valid, verified recommendations. "
                                "The application rejected invalid or outside catalogue IDs."
                            )
                        else:
                            st.subheader("Your Top Recommendations")
                            columns = st.columns(min(5, len(recommendations)))
                            for column, item in zip(columns, recommendations):
                                record = catalogue[
                                    catalogue["movie_id"] == item["movie_id"]
                                ].iloc[0]
                                with column:
                                    st.markdown(
                                        f"""
                                        <div class="movie-card">
                                          <div class="poster-top"></div>
                                          <h3>{record['title']}</h3>
                                          <div class="meta">{record['year']} | {record['language']} | ⭐ {record['rating']:.1f}</div>
                                          <p><strong>Genres:</strong> {record['genres']}</p>
                                          <div class="reason"><strong>Why recommended</strong><br>{item['reason']}</div>
                                          <div class="reason"><strong>Why you may like it</strong><br>{item['why_you_may_like_it']}</div>
                                        </div>
                                        """,
                                        unsafe_allow_html=True,
                                    )

                except json.JSONDecodeError:
                    st.error(
                        "Groq returned invalid JSON. No unverified movie records were displayed."
                    )
                except Exception as exc:
                    message = str(exc)
                    if "401" in message or "authentication" in message.lower():
                        st.error("Groq authentication failed. Check your API key.")
                    elif "rate" in message.lower() or "429" in message:
                        st.error("Groq rate limit or quota issue. Wait and try again.")
                    else:
                        st.error(f"Groq or application request failed: {message}")

st.subheader("Responsible AI")
st.caption(
    "Recommendations come only from the CSV catalogue. Python validates every AI movie ID, "
    "watched movies are excluded, and explanations are restricted to supplied catalogue fields."
)
