# AI Prompts Used by the Application

The prompts below match the prompt text used in `app.py`.

## 1. Mood Understanding

Read the user's mood and return strict JSON only.

The model receives:

- The user's natural-English mood description.
- An allowed genre list.
- Instructions to return at most five exact genre names.
- Instructions to return `{"genres":[]}` for vague or unrelated moods.

## 2. Structured JSON Extraction

The mood prompt requires this exact shape:

```json
{"genres":["Drama","Mystery"]}
```

Python validates that the result is a JSON object, the `genres` value is a list,
and every genre belongs to the approved genre list.

## 3. Movie Ranking

Groq receives only the pandas-shortlisted movie records. It receives the movie ID,
title, language, genres, year, rating, and plot for no more than 20 candidates.

The ranking prompt requires:

```json
{"recommendations":[
  {"movie_id":"M001","reason":"...","why_you_may_like_it":"..."}
]}
```

## 4. Recommendation Reasons

Each `reason` must be concise and supported by the supplied movie record. Supported
information includes the CSV title, language, genres, year, rating, and plot.

## 5. Why-You-May-Like-It Explanations

Each `why_you_may_like_it` explanation must be personal in tone but factual. It must
not introduce actors, directors, awards, sequels, or plot events not present in the
CSV record.

## Prompt Improvement

The first mood prompt had an allowed genre list and strict JSON shape. It should be
strengthened with an exact-string rule and a five-genre limit. This was the prompt
improvement used for the current implementation: the model is told to use only exact
allowed genre names and to return an empty list for vague moods. This reduces format
and genre hallucinations before Python performs validation.
