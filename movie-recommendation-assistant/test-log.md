# Test Log

All tests marked **Needs manual browser testing** require a running Streamlit
session and, where Groq is involved, a valid local API key.

| Test Number | Input | Expected Result | Actual Result | Pass/Fail | Notes |
|---|---|---|---|---|---|
| 1 | Favourite: `Neon Circuit`; mood: `I want an exciting science fiction movie` | Favourite found; genre/language-informed shortlist | Automated CSV and filtering test prepared; full browser result pending | Needs manual browser testing | This is a normal input test. |
| 2 | Favourite: `A movie that does not exist`; mood: `Feel-good comedy` | Unknown title reported; known mood used to continue | Automated favourite lookup test prepared | Needs manual browser testing | Python should never invent an unknown title. |
| 3 | Mood: `I feel nebulous and chromatic` | Unusual/vague mood handled; likely zero or broad genres | Automated prompt validation pending; actual Groq result depends on API availability | Needs manual browser testing | OpenAI/gpt-oss-20b availability also depends on Groq account. |
| 4 | Favourite blank; mood blank | Clear warning; no API call or recommendation | Implemented application guard; browser verification pending | Needs manual browser testing | Empty inputs must not crash. |
| 5 | Favourite: a title that has no genre overlap; mood: `Underwater opera on Mars` | Helpful no-match message or an honest zero-match result | Automated filtering test can be run locally; browser result pending | Needs manual browser testing | No external recommendation source is allowed. |
| 6 | Select `Neon Circuit` as watched | `M003` excluded from shortlist | Automated exclusion logic can be run locally | Needs manual browser testing | Verify in browser by selecting the title. |
| 7 | Upload CSV with valid column names but invalid text in `rating` | Clear invalid data error | Implemented validator; browser result pending | Needs manual browser testing | The CSV must not be loaded. |
| 8 | Upload CSV missing `plot` | Clear missing-column message | Implemented validator; browser result pending | Needs manual browser testing | Uploaded catalogue must be rejected. |
| 9 | Blank API key or simulated Groq API failure | Clear setup or API failure message | Missing-key branch implemented; live failure result pending | Needs manual browser testing | No crash is allowed. |
| 10 | Force an invalid AI JSON response | Invalid JSON error; no movies displayed | JSON parsing branch implemented; live AI response pending | Needs manual browser testing | Automated unit-style mocking is recommended. |
| 11 | AI response containing `NOT_IN_CATALOGUE` | Invalid ID rejected; no outside title displayed | Hallucination validation code implemented | Needs manual browser testing | Python controls displayed records. |
| 12 | Vague mood: `something nice` | Safe genre extraction or empty genre list | Prompt improvement included; Groq re-test pending | Needs manual browser/testing | This is the prompt re-test case. |

## Automated Checks Completed

| Check | Actual Result | Status |
|---|---|---|
| Python syntax compilation for `app.py` | Compilation completed successfully | Pass |
| Default CSV shape | 100 rows and exactly all seven required columns | Pass |
| Movie IDs | IDs are unique and range from `M001` through `M100` | Pass |
| Missing CSV values | 0 rows contain empty required values | Pass |
| Pandas validation | 100 rows; required columns; unique IDs; no missing values; valid year and rating ranges | Pass |
| Streamlit startup | Local server started at `http://localhost:8501`; health endpoint returned `ok` | Pass |
| Groq live calls | Not run; Groq is not installed and no real API key was supplied | Needs manual browser testing |

## Prompt Improvement and Re-test

The mood prompt improvement was to require exact names from the genre allow-list,
limit the result to five genres, and return an empty array for vague moods. The
live Groq re-test could not be claimed because no real API key was supplied in the
workspace. Re-run test 12 with a valid key and record the returned JSON and Pass/Fail
result before presentation.
