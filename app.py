from flask import Flask, render_template, request, jsonify
import pandas as pd
from model.recommender import (
    recommend_song_by_mood,
    recommend_songs,
    get_trending_songs
)
from difflib import get_close_matches

app = Flask(__name__)

# ================= LOAD DATA =================
df = pd.read_csv("data/spotify_tracks.csv")

# Clean data (VERY IMPORTANT)
df["track_name"] = df["track_name"].fillna("").astype(str)
df["artists"] = df["artists"].fillna("").astype(str)
df["album_name"] = df["album_name"].fillna("").astype(str)


# ================= HOME =================
@app.route("/")
def home():
    return render_template("index.html")


# ================= SEARCH API =================
@app.route("/search")
def search():
    query = request.args.get("q", "").strip()

    if query:
        results = df[
            df["track_name"].str.contains(query, case=False, na=False) |
            df["artists"].str.contains(query, case=False, na=False) |
            df["album_name"].str.contains(query, case=False, na=False)
        ].copy()

        # 🔥 PRIORITY (starts with query first)
        results["priority"] = results["track_name"].str.lower().str.startswith(query.lower()).astype(int)
        results = results.sort_values(by="priority", ascending=False)

        suggestions = results[["track_name", "artists", "album_name"]].head(10)

        data = []
        for _, row in suggestions.iterrows():
            data.append({
                "song": row["track_name"],
                "artist": row["artists"],
                "album": row["album_name"]
            })

        return jsonify(data)

    return jsonify([])


# ================= RECOMMEND =================
@app.route("/recommend", methods=["POST"])
def recommend():

    song = request.form["song"]
    mood = request.form.get("mood")
    genre = request.form.get("genre")

    # 🎯 Filters
    min_pop = int(request.form.get("popularity", 0))
    tempo = request.form.get("tempo")

    tempo_range = None
    if tempo == "slow":
        tempo_range = (0, 90)
    elif tempo == "medium":
        tempo_range = (90, 120)
    elif tempo == "fast":
        tempo_range = (120, 300)

    # ================= DID YOU MEAN =================
    if song not in df["track_name"].values:

        valid_songs = df["track_name"].dropna().astype(str).tolist()
        matches = get_close_matches(song, valid_songs, n=1, cutoff=0.6)

        suggestion = matches[0] if matches else None

        return render_template(
            "result.html",
            song=song,
            recommendations=[],
            suggestion=suggestion,
            trending_page=False
        )

    # ================= NORMAL FLOW =================
    if mood:
        recommendations = recommend_song_by_mood(
            song, mood, genre, min_pop, tempo_range
        )
    else:
        recommendations = recommend_songs(
            song, genre, min_pop, tempo_range
        )

    return render_template(
        "result.html",
        song=song,
        recommendations=recommendations,
        suggestion=None,
        trending_page=False
    )


# ================= TRENDING =================
@app.route("/trending")
def trending():

    sort_by = request.args.get("sort", "popularity")

    trending_songs = get_trending_songs(n=10, sort_by=sort_by)

    return render_template(
        "result.html",
        song="🔥 Trending Now",
        recommendations=trending_songs,
        trending_page=True,
        sort_by=sort_by,
        suggestion=None
    )


# ================= FAVORITES =================
@app.route("/favorites")
def favorites():
    return render_template("favorites.html")

@app.route("/recent-recommend")
def recent_recommend():

    song = request.args.get("song")

    if not song:
        return jsonify([])

    recommendations = recommend_songs(song)

    return jsonify([list(r) for r in recommendations])

@app.route("/recent")
def recent():
    return render_template("recent.html")

# ================= RUN =================
if __name__ == "__main__":
    app.run(debug=True)