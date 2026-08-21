# Plan (12 weeks, MVP-first)

Phase 1: Core Letterboxd-for-books (Wk 1–5)

- Wk1: Data model + auth. Postgres schema: users, books, editions, reviews, ratings, shelves (want/read/reading), tags. Book metadata source: Open Library API + Google Books API as fallback (never both live per request — cache aggressively). Auth via email/OAuth.
- Wk2: Book search/detail pages. Ingest pipeline to pull + normalize metadata (title/author/ISBN/genre/description) into your own DB — don't hit external API on every page load.
- Wk3: Logging flow — mark read, rate (1-5 or 0.5 increments), write review, diary/log with date. Shelves CRUD.
- Wk4: Social layer — follow users, activity feed, likes/comments on reviews. Lists (custom, like Letterboxd lists).
- Wk5: Profile stats page (genres read, ratings distribution, yearly wrap). Polish + deploy MVP.

Phase 2: Recommendation engine (Wk 6–12) — this is the actual differentiator, don't rush it.

- Wk6: Instrument the data you'll need. Every rating, shelve action, time-to-finish, re-reads, DNFs (drop) — all signal. Decide now what "taste" features you're capturing (genre, pacing, prose style, tone/themes if you can source them) because retrofitting is expensive.
- Wk7: Baseline — collaborative filtering (matrix factorization / implicit ALS) on user-book ratings. This alone won't be "spot on" with cold-start/sparse data, but gives you a benchmark.
- Wk8: Content-based layer — embed book descriptions/reviews (sentence-transformers) to capture thematic/style similarity, not just genre tags. This is what actually differentiates from "people who liked X also liked Y."
- Wk9: Hybrid ranking — combine CF + content embeddings + metadata filters (author, award, pace) into one scoring function. Weight by user's own rating variance (someone who rates everything 4★ needs different handling than someone who's picky).
- Wk10: Explicit taste signals — let users tag why they liked something (pacing, prose, plot-driven vs character-driven) instead of inferring everything implicitly. Feed this into the ranker as explicit features.
- Wk11: Feedback loop — "not interested" / "already read" dismissals feed back into the model. Track recommendation acceptance rate as your core metric, not just accuracy.
- Wk12: Cold-start handling (new user onboarding quiz: rate 10-15 books) + evaluation (precision@k on held-out ratings) + ship.

Pushback: "Spot on" recommendations from day one is unrealistic — CF needs density of ratings you won't have until you have users, and content-based alone plateaus at "similar genre," not "similar taste." Your onboarding quiz (Wk12) should probably move earlier, maybe Wk6, since it's your only lever against cold-start and you'll want to be collecting that signal as soon as users exist, not bolted on at the end.
---
# Notes

Note on ilike: works fine now, but doesn't scale well past a few thousand rows — real full-text search (tsvector/pg_trgm, as planned) is a later optimization once you have real data volume. Don't do it now, premature.