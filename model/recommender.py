import pandas as pd
import requests
import time
from sklearn.preprocessing import MinMaxScaler
from sklearn.metrics.pairwise import cosine_similarity

# ================= LOAD DATA =================
df = pd.read_csv("data/spotify_tracks.csv")
df = df.drop_duplicates(subset=["track_name", "artists"])

# Clean data
df["track_name"] = df["track_name"].fillna("").astype(str)
df["artists"] = df["artists"].fillna("").astype(str)
df["album_name"] = df["album_name"].fillna("").astype(str)

# Features
features = [
    "danceability", "energy", "loudness", "speechiness",
    "acousticness", "instrumentalness", "liveness",
    "valence", "tempo"
]

scaler = MinMaxScaler()
scaled_features = scaler.fit_transform(df[features])


# ================= YOUTUBE =================
def get_youtube_data(song_name, artist):
    try:
        artist = artist.split(";")[0]
        query = f"{song_name} {artist}"

        url = "https://www.youtube.com/results"
        params = {"search_query": query}

        response = requests.get(url, params=params)
        html = response.text

        start = html.find("watch?v=")

        if start != -1:
            video_id = html[start+8:start+19]

            video_url = f"https://www.youtube.com/watch?v={video_id}"
            thumbnail = f"https://img.youtube.com/vi/{video_id}/0.jpg"

            return video_url, thumbnail

        return None, None

    except Exception as e:
        print("YouTube Error:", e)
        return None, None


# ================= ENRICH =================
def enrich_with_youtube(recommendations, base_row=None, mood=None, genre=None):

    final_results = []

    for _, row in recommendations.iterrows():

        video_url, thumbnail = get_youtube_data(
            row["track_name"],
            row["artists"]
        )

        reasons = []
        if base_row is not None:
            reasons = get_reason(base_row, row, mood, genre)

        final_results.append([
            row["track_name"],
            row["artists"],
            row["album_name"],
            row["popularity"],
            video_url,
            thumbnail,
            reasons
        ])

        time.sleep(0.2)

    return final_results


# ================= MOOD SCORE =================
def get_mood_score(row, mood):

    if mood == "happy":
        return (row["energy"] + row["valence"]) / 2
    elif mood == "sad":
        return 1 - row["valence"]
    elif mood == "chill":
        return 1 - row["energy"]

    return 0.5


# ================= RECOMMEND (NO MOOD) =================
def recommend_songs(song_name, genre=None, min_pop=0, tempo_range=None, n=5):

    if song_name not in df["track_name"].values:
        return enrich_with_youtube(df.sample(n))

    idx = df[df["track_name"] == song_name].index[0]

    similarity_scores = cosine_similarity(
        [scaled_features[idx]],
        scaled_features
    )[0]

    df_copy = df.copy()
    df_copy["similarity"] = similarity_scores

    # 🎯 FILTERS
    if min_pop:
        df_copy = df_copy[df_copy["popularity"] >= min_pop]

    if tempo_range:
        low, high = tempo_range
        df_copy = df_copy[
            (df_copy["tempo"] >= low) &
            (df_copy["tempo"] <= high)
        ]

    # 🎧 GENRE SCORE
    if genre:
        df_copy["genre_score"] = df_copy["track_genre"].apply(
            lambda g: 1 if g == genre else 0
        )
    else:
        df_copy["genre_score"] = 0.5

    # 🚀 HYBRID SCORE
    df_copy["final_score"] = (
        0.7 * df_copy["similarity"] +
        0.1 * df_copy["genre_score"] +
        0.2 * (df_copy["popularity"] / 100)
    )

    recommendations = df_copy.sort_values(
        by="final_score",
        ascending=False
    )

    recommendations = recommendations[recommendations.index != idx]
    base_row = df.iloc[idx]

    return enrich_with_youtube(
        recommendations.head(n),
        base_row=base_row,
        genre=genre
    )


# ================= RECOMMEND (MOOD) =================
def recommend_song_by_mood(song_name, mood, genre=None, min_pop=0, tempo_range=None, n=5):

    if song_name not in df["track_name"].values:
        return enrich_with_youtube(df.sample(n))

    idx = df[df["track_name"] == song_name].index[0]

    similarity_scores = cosine_similarity(
        [scaled_features[idx]],
        scaled_features
    )[0]

    df_copy = df.copy()
    df_copy["similarity"] = similarity_scores

    df_copy["mood_score"] = df_copy.apply(
        lambda row: get_mood_score(row, mood), axis=1
    )

    # 🎯 FILTERS
    if min_pop:
        df_copy = df_copy[df_copy["popularity"] >= min_pop]

    if tempo_range:
        low, high = tempo_range
        df_copy = df_copy[
            (df_copy["tempo"] >= low) &
            (df_copy["tempo"] <= high)
        ]

    # 🎧 GENRE SCORE
    if genre:
        df_copy["genre_score"] = df_copy["track_genre"].apply(
            lambda g: 1 if g == genre else 0
        )
    else:
        df_copy["genre_score"] = 0.5

    # 🚀 HYBRID SCORE (UPDATED)
    df_copy["final_score"] = (
        0.5 * df_copy["similarity"] +
        0.15 * df_copy["mood_score"] +
        0.15 * df_copy["genre_score"] +
        0.2 * (df_copy["popularity"] / 100)
    )

    recommendations = df_copy.sort_values(
        by="final_score",
        ascending=False
    )

    recommendations = recommendations[recommendations.index != idx]
    base_row = df.iloc[idx]

    return enrich_with_youtube(
        recommendations.head(n),
        base_row=base_row,
        mood=mood,
        genre=genre
    )


# ================= TRENDING =================
def get_trending_songs(n=10, sort_by="popularity"):

    df_copy = df.copy()

    # ✅ Convert release_date (IMPORTANT)
    if "release_date" in df_copy.columns:
        df_copy["release_date"] = pd.to_datetime(df_copy["release_date"], errors="coerce")

    if sort_by == "recent":
        if "release_date" in df_copy.columns:
            df_copy = df_copy.sort_values(by="release_date", ascending=False)
        else:
            df_copy = df_copy.sort_values(by="popularity", ascending=False)

    elif sort_by == "az":
        df_copy = df_copy.sort_values(by="track_name", ascending=True)

    elif sort_by == "za":
        df_copy = df_copy.sort_values(by="track_name", ascending=False)

    else:  # popularity
        df_copy = df_copy.sort_values(by="popularity", ascending=False)

    trending = df_copy.head(n)

    return enrich_with_youtube(trending)

# ================= REASON =================
def get_reason(base_row, rec_row, mood, genre):

    reasons = []

    if abs(base_row["energy"] - rec_row["energy"]) < 0.15:
        reasons.append("✔ Similar energy")

    if abs(base_row["valence"] - rec_row["valence"]) < 0.15:
        reasons.append("✔ Similar vibe")

    if genre and rec_row["track_genre"] == genre:
        reasons.append(f"✔ Same genre ({genre})")

    if mood == "chill" and rec_row["energy"] < 0.4:
        reasons.append("✔ Matches your chill mood")

    elif mood == "happy" and rec_row["valence"] > 0.6:
        reasons.append("✔ Matches your happy mood")

    elif mood == "sad" and rec_row["valence"] < 0.4:
        reasons.append("✔ Matches your sad mood")

    return reasons