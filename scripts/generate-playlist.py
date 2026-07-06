import sqlite3
import subprocess
import json
import sys
import math

DB_PATH = "../data/music_tags.db"

MOOD_COORDINATES = {
    "#happy": {"valence": 0.85, "arousal": 0.7},
    "#calm": {"valence": 0.7, "arousal": 0.3},
    "#emo": {"valence": 0.3, "arousal": 0.7},
    "#healing": {"valence": 0.85, "arousal": 0.5},
    "#energetic": {"valence": 0.7, "arousal": 0.9},
    "#focused": {"valence": 0.55, "arousal": 0.5},
    "#lonely": {"valence": 0.3, "arousal": 0.5}
}

DIMENSION_WEIGHTS = {
    "mood": 2.0,
    "energy": 1.5,
    "vocal": 1.0,
    "style": 1.5,
    "language": 0.5,
    "time": 1.0,
    "instrument": 1.0
}

PRESETS = {
    "focus": {
        "name": "专注工作",
        "weights": {
            "mood": {"#focused": 9, "#calm": 7},
            "energy": {"#low-energy": 9, "#medium-energy": 5},
            "vocal": {"#no-vocal": 9, "#minimal-vocal": 7},
            "style": {"#classical": 8, "#light-music": 7, "#white-noise": 6},
            "language": {"#instrumental": 8},
            "time": {"#all-day": 7},
            "instrument": {"#piano": 7, "#strings": 6}
        }
    },
    "relax": {
        "name": "放松心情",
        "weights": {
            "mood": {"#calm": 9, "#healing": 8, "#happy": 6},
            "energy": {"#medium-energy": 7, "#low-energy": 6},
            "vocal": {"#minimal-vocal": 7, "#with-vocal": 5},
            "style": {"#jazz": 8, "#light-music": 8, "#folk": 7, "#classical": 6},
            "language": {"#chinese": 6, "#english": 5},
            "time": {"#all-day": 7, "#late-night": 6},
            "instrument": {"#piano": 7, "#guitar": 6}
        }
    },
    "energize": {
        "name": "提神醒脑",
        "weights": {
            "mood": {"#energetic": 9, "#happy": 8},
            "energy": {"#high-energy": 9, "#medium-energy": 7},
            "vocal": {"#with-vocal": 8},
            "style": {"#pop": 8, "#rap": 7, "#rock": 7, "#electronic": 6},
            "language": {"#chinese": 7, "#english": 6},
            "time": {"#morning": 8, "#afternoon": 7},
            "instrument": {"#drum": 7, "#bass": 6, "#electronic": 6}
        }
    },
    "sleep": {
        "name": "助眠入梦",
        "weights": {
            "mood": {"#calm": 9, "#healing": 8},
            "energy": {"#silent": 9, "#low-energy": 8},
            "vocal": {"#no-vocal": 9, "#minimal-vocal": 7},
            "style": {"#white-noise": 9, "#light-music": 8, "#classical": 7},
            "language": {"#instrumental": 8},
            "time": {"#late-night": 9},
            "instrument": {"#piano": 7, "#strings": 6}
        }
    }
}


def parse_natural_language(query):
    q = query.lower()
    w = {k: {} for k in DIMENSION_WEIGHTS}
    
    mood_keywords = {
        "#happy": ["快乐", "开心", "幸福", "喜悦", "高兴", "happy", "joy"],
        "#calm": ["平静", "安静", "安宁", "平和", "放松", "calm", "peaceful"],
        "#emo": ["悲伤", "难过", "忧郁", "伤感", "emo", "sad"],
        "#energetic": ["活力", "激情", "兴奋", "嗨", "energetic"],
        "#healing": ["治愈", "温暖", "抚慰", "healing"],
        "#focused": ["专注", "集中", "focus"],
        "#lonely": ["孤独", "寂寞", "lonely"]
    }
    
    energy_keywords = {
        "#high-energy": ["high", "快", "动感", "激情", "嗨"],
        "#low-energy": ["low", "慢", "舒缓", "relax"]
    }
    
    style_keywords = {
        "#pop": ["流行", "pop"],
        "#rap": ["说唱", "rap"],
        "#folk": ["民谣"],
        "#rock": ["摇滚"],
        "#light-music": ["轻音乐"],
        "#electronic": ["电子"]
    }
    
    for tag, keywords in mood_keywords.items():
        if any(kw.lower() in q for kw in keywords):
            w["mood"][tag] = 8
    
    for tag, keywords in energy_keywords.items():
        if any(kw.lower() in q for kw in keywords):
            w["energy"][tag] = 8
    
    for tag, keywords in style_keywords.items():
        if any(kw.lower() in q for kw in keywords):
            w["style"][tag] = 8
    
    if not w["mood"]:
        w["mood"]["#calm"] = 5
    if not w["energy"]:
        w["energy"]["#medium-energy"] = 5
    if not w["style"]:
        w["style"]["#pop"] = 5
    
    return w


def get_song_tags(conn, song_id):
    c = conn.cursor()
    c.execute("""
        SELECT dimension, tag, confidence, valence, arousal
        FROM song_tags
        WHERE song_id = ?
        ORDER BY layer DESC, confidence DESC
    """, (song_id,))
    
    tags = {}
    seen = set()
    for row in c.fetchall():
        dim, tag, conf, val, aro = row
        if dim not in seen:
            seen.add(dim)
            tags.setdefault(dim, []).append({
                "tag": tag,
                "confidence": conf,
                "valence": val,
                "arousal": aro
            })
    return tags


def calc_mood_score(song_moods, query_weights):
    if not song_moods or not query_weights:
        return 0.0
    
    coords = []
    for tag, weight in query_weights.items():
        if tag in MOOD_COORDINATES:
            coords.append({**MOOD_COORDINATES[tag], "weight": weight})
    
    if not coords:
        return 0.0
    
    avg_val = sum(c["valence"] * c["weight"] for c in coords) / sum(c["weight"] for c in coords)
    avg_aro = sum(c["arousal"] * c["weight"] for c in coords) / sum(c["weight"] for c in coords)
    
    total = 0.0
    conf_total = 0.0
    
    for m in song_moods:
        if m["tag"] in MOOD_COORDINATES:
            mc = MOOD_COORDINATES[m["tag"]]
            dist = math.sqrt((mc["valence"] - avg_val)**2 + (mc["arousal"] - avg_aro)**2)
            total += (1 - min(dist / 2.0, 1.0)) * m["confidence"]
            conf_total += m["confidence"]
    
    return total / conf_total if conf_total > 0 else 0.0


def calc_song_score(song_tags, query_weights):
    total = 0.0
    total_w = 0.0
    
    for dim, dim_w in DIMENSION_WEIGHTS.items():
        if dim == "mood":
            score = calc_mood_score(song_tags.get("mood", []), query_weights.get("mood", {}))
        else:
            st = song_tags.get(dim, [])
            qw = query_weights.get(dim, {})
            if not st or not qw:
                score = 0.0
            else:
                ts = {t["tag"] for t in st}
                tw = sum(qw.values())
                mw = sum(w for t, w in qw.items() if t in ts)
                score = (mw / tw) * (sum(t["confidence"] for t in st) / len(st)) if tw > 0 else 0.0
        
        total += score * dim_w
        total_w += dim_w
    
    return total / total_w if total_w > 0 else 0.0


def search_songs(conn, weights, limit=20):
    c = conn.cursor()
    c.execute("SELECT id, name, original_id FROM songs")
    
    results = []
    for song_id, name, original_id in c.fetchall():
        tags = get_song_tags(conn, song_id)
        score = calc_song_score(tags, weights)
        results.append({
            "song_id": song_id,
            "original_id": original_id,
            "name": name,
            "score": score
        })
    
    return sorted(results, key=lambda x: x["score"], reverse=True)[:limit]


def create_playlist(name):
    cmd = ["ncm-cli", "playlist", "create", "--playlistName", name, "--output", "json"]
    result = subprocess.run(cmd, capture_output=True, text=True)
    
    try:
        data = json.loads(result.stdout)
        if isinstance(data, dict):
            playlist_id = data.get("data", {}).get("id")
            original_id = data.get("data", {}).get("originalId")
            if playlist_id:
                print(f"Created playlist: {name}")
                print(f"  ID: {playlist_id}")
                print(f"  Original ID: {original_id}")
                return playlist_id, original_id
    except json.JSONDecodeError:
        pass
    
    print(f"Failed to create playlist: {name}")
    return None, None


def add_songs_to_playlist(playlist_id, song_ids):
    if not song_ids:
        return 0
    
    added = 0
    batch_size = 30
    
    for i in range(0, len(song_ids), batch_size):
        batch = song_ids[i:i+batch_size]
        song_id_list = json.dumps(batch)
        cmd = ["ncm-cli", "playlist", "add", "--playlistId", playlist_id, "--songIdList", song_id_list, "--output", "json"]
        result = subprocess.run(cmd, capture_output=True, text=True)
        
        try:
            data = json.loads(result.stdout)
            if isinstance(data, dict) and data.get("code") == 200:
                added += len(batch)
                print(f"Added {len(batch)} songs to playlist")
            else:
                print(f"Failed to add songs: {result.stderr}")
        except json.JSONDecodeError:
            print(f"Failed to parse response: {result.stderr}")
    
    return added


def main():
    if len(sys.argv) < 2:
        print("Usage: python3 generate-playlist.py <query> [limit]")
        print("Example: python3 generate-playlist.py '我想放松一下' 20")
        print("Presets: preset:focus, preset:relax, preset:energize, preset:sleep")
        sys.exit(1)
    
    query = sys.argv[1]
    limit = int(sys.argv[2]) if len(sys.argv) > 2 else 20
    
    conn = sqlite3.connect(DB_PATH)
    
    if query.startswith("preset:"):
        preset_id = query.split(":")[1]
        if preset_id in PRESETS:
            weights = PRESETS[preset_id]["weights"]
            playlist_name = f"动态歌单 - {PRESETS[preset_id]['name']}"
        else:
            print(f"Preset {preset_id} not found")
            conn.close()
            sys.exit(1)
    else:
        weights = parse_natural_language(query)
        playlist_name = f"动态歌单 - {query}"
    
    print(f"Searching for: {playlist_name}")
    print(f"Weights: {weights}")
    
    results = search_songs(conn, weights, limit)
    
    if not results:
        print("No songs found")
        conn.close()
        sys.exit(1)
    
    print(f"\nFound {len(results)} songs:")
    for i, r in enumerate(results, 1):
        print(f"{i}. {r['name']} - Score: {r['score']:.4f}")
    
    print("\nCreating playlist...")
    playlist_id, original_id = create_playlist(playlist_name)
    
    if not playlist_id:
        print("Failed to create playlist")
        conn.close()
        sys.exit(1)
    
    song_ids = [r["song_id"] for r in results]
    print(f"\nAdding {len(song_ids)} songs to playlist...")
    added = add_songs_to_playlist(playlist_id, song_ids)
    
    print(f"\nDone! Added {added}/{len(song_ids)} songs")
    
    if original_id:
        print(f"Playlist URL: https://music.163.com/#/playlist?id={original_id}")
    
    conn.close()


if __name__ == "__main__":
    main()