// ===============================
// 🎵 PLAY SONG (DIRECT YOUTUBE)
// ===============================
function playVideo(videoUrl, song="", artist="", image="") {

    if (!videoUrl) return;

    let recent = JSON.parse(localStorage.getItem("recentlyPlayed")) || [];

    // remove duplicate
    recent = recent.filter(r => !(r.song === song && r.artist === artist));

    // add new
    recent.unshift({
        song: song,
        artist: artist,
        image: image,
        video: videoUrl
    });

    // limit
    if (recent.length > 10) {
        recent.pop();
    }

    localStorage.setItem("recentlyPlayed", JSON.stringify(recent));

    // play video
    let finalUrl = videoUrl;

    if (!videoUrl.includes("autoplay")) {
        if (videoUrl.includes("?")) {
            finalUrl = videoUrl + "&autoplay=1";
        } else {
            finalUrl = videoUrl + "?autoplay=1";
        }
    }

    window.open(finalUrl, "_blank");
}

// ===============================
// 🔀 SEARCH SUGGESTION (Better UX)
// ===============================
function searchSuggestion(song){
    document.getElementById("searchBox").value = song;
    document.querySelector("form").submit();
}


// ===============================
// 🔍 SEARCH AUTOCOMPLETE
// ===============================
const searchBox = document.getElementById("searchBox");
const suggestionsBox = document.getElementById("suggestions");

if (searchBox) {
    searchBox.addEventListener("keyup", function () {

        let query = searchBox.value.trim();

        if (query.length < 2) {
            suggestionsBox.innerHTML = "";
            return;
        }

        fetch(`/search?q=${query}`)
            .then(response => response.json())
            .then(data => {

                suggestionsBox.innerHTML = "";

                data.forEach(song => {

                    let div = document.createElement("div");
                    div.classList.add("suggestion-item");

                    div.innerHTML = `
                        <strong>${song.song}</strong><br>
                        <small>${song.artist} • ${song.album}</small>
                    `;

                    div.onclick = function () {
                        searchBox.value = song.song;
                        suggestionsBox.innerHTML = "";
                    };

                    suggestionsBox.appendChild(div);
                });

            })
            .catch(err => {
                console.log("Search error:", err);
            });

    });
}


// ===============================
// ❤️ FAVORITES SYSTEM (OUTSIDE IF)
// ===============================

// Get favorites
function getFavorites() {
    return JSON.parse(localStorage.getItem("favorites")) || [];
}

// Save favorites
function saveFavorites(favs) {
    localStorage.setItem("favorites", JSON.stringify(favs));
}

// Toggle favorite
function toggleFavorite(event, btn, song, artist, image, video) {

    event.stopPropagation();
    event.preventDefault();

    let favs = getFavorites();

    let index = favs.findIndex(f => f.song === song && f.artist === artist);

    if (index === -1) {
        favs.push({ song, artist, image, video });
        btn.classList.add("saved");
        console.log("Added to favorites");
    } else {
        favs.splice(index, 1);
        btn.classList.remove("saved");
        console.log("Removed from favorites");
    }

    saveFavorites(favs);

    // ✅ IMPORTANT: refresh favorites page instantly
    if (window.location.pathname.includes("favorites")) {
        loadFavorites();
    }
}

// Load favorites (with sorting)
function loadFavorites(){

    let favs = JSON.parse(localStorage.getItem("favorites")) || [];

    let sortType = document.getElementById("sortFavs")?.value;

    if(sortType === "az"){
        favs.sort((a, b) => a.song.localeCompare(b.song));
    }

    let container = document.getElementById("favoritesContainer");
    if (!container) return; // only run on favorites.html

    container.innerHTML = "";

    if(favs.length === 0){
        container.innerHTML = "<p>No favorites yet 😢</p>";
        return;
    }

    favs.forEach(f => {

        let card = document.createElement("div");
        card.classList.add("song-card");

        card.innerHTML = `
            <button class="remove-btn" onclick="removeFavorite('${f.song}', '${f.artist}')">
                ❌
            </button>

            <div class="video-wrapper" onclick="playVideo('${f.video || ''}')">
                <img src="${f.image}" class="album-img">
                <div class="play-button">▶</div>
            </div>

            <h3>${f.song}</h3>
            <p class="artist">${f.artist}</p>
        `;

        container.appendChild(card);
    });
}

// Highlight saved favorites on load
window.addEventListener("load", () => {

    let favs = getFavorites();

    document.querySelectorAll(".fav-btn").forEach(btn => {

        let onclickText = btn.getAttribute("onclick");

        favs.forEach(f => {
            if (onclickText.includes(f.song)) {
                btn.classList.add("saved");
            }
        });

    });

});


// ===============================
// 🎚️ Popularity slider value update
// ===============================
const popSlider = document.getElementById("popSlider");
const popValue = document.getElementById("popValue");

if (popSlider) {
    popSlider.addEventListener("input", () => {
        popValue.innerText = popSlider.value;
    });
}
