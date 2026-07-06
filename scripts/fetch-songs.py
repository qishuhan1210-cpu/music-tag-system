import sqlite3
import json
import subprocess
import time

DB_PATH = "../data/music_tags.db"
PLAYLIST_ID = "8ACE8D53BE0FD92D717CD6EF3099AFAA"
LIMIT = 30


def init_db():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS songs (
            id TEXT PRIMARY KEY,
            original_id INTEGER NOT NULL,
            name TEXT NOT NULL,
            album_id TEXT,
            duration INTEGER,
            pure_music BOOLEAN DEFAULT FALSE,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (album_id) REFERENCES albums(id)
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS artists (
            id TEXT PRIMARY KEY,
            original_id INTEGER NOT NULL,
            name TEXT NOT NULL
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS song_artists (
            song_id TEXT,
            artist_id TEXT,
            PRIMARY KEY (song_id, artist_id),
            FOREIGN KEY (song_id) REFERENCES songs(id),
            FOREIGN KEY (artist_id) REFERENCES artists(id)
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS albums (
            id TEXT PRIMARY KEY,
            original_id INTEGER NOT NULL,
            name TEXT NOT NULL
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS tag_dimensions (
            dimension TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            description TEXT,
            candidates TEXT NOT NULL
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS song_tags (
            song_id TEXT,
            dimension TEXT NOT NULL,
            tag TEXT NOT NULL,
            confidence REAL NOT NULL DEFAULT 0.0,
            valence REAL,
            arousal REAL,
            layer INTEGER NOT NULL DEFAULT 1,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            PRIMARY KEY (song_id, dimension, tag),
            FOREIGN KEY (song_id) REFERENCES songs(id),
            FOREIGN KEY (dimension) REFERENCES tag_dimensions(dimension)
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS presets (
            id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            description TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS preset_weights (
            preset_id TEXT,
            dimension TEXT NOT NULL,
            tag TEXT NOT NULL,
            weight INTEGER NOT NULL DEFAULT 0,
            PRIMARY KEY (preset_id, dimension, tag),
            FOREIGN KEY (preset_id) REFERENCES presets(id),
            FOREIGN KEY (dimension) REFERENCES tag_dimensions(dimension)
        )
    """)

    cursor.execute("""
        INSERT OR IGNORE INTO tag_dimensions (dimension, name, description, candidates) VALUES
        ('mood', '情绪', '基于 Russell 环形模型（valence-arousal 二维空间）', '#happy #calm #emo #energetic #healing #focused #lonely'),
        ('energy', '能量', '基于歌曲时长和节奏推断', '#high-energy #medium-energy #low-energy #silent'),
        ('vocal', '人声', '基于网易云 pureMusic 标记和歌名关键词推断', '#no-vocal #minimal-vocal #with-vocal'),
        ('style', '风格', '基于艺人名称和歌名关键词推断', '#pop #rap #folk #rock #light-music #electronic #jazz #classical #white-noise #chinese-style #anime'),
        ('language', '语言', '基于艺人名称语言和歌词内容推断', '#chinese #english #japanese #korean #instrumental'),
        ('time', '时段', '基于能量和情绪维度的综合推断', '#morning #afternoon #late-night #all-day'),
        ('instrument', '配器', '基于歌名关键词和风格推断', '#piano #guitar #strings #electronic #synthesizer #flute #drum #bass')
    """)

    conn.commit()
    conn.close()


def fetch_tracks(offset):
    cmd = [
        "ncm-cli", "playlist", "tracks",
        "--playlistId", PLAYLIST_ID,
        "--limit", str(LIMIT),
        "--offset", str(offset),
        "--output", "json"
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    try:
        data = json.loads(result.stdout)
        if isinstance(data, dict):
            return data.get("data", [])
        return []
    except json.JSONDecodeError:
        print(f"Error parsing JSON at offset {offset}")
        print(f"STDERR: {result.stderr}")
        return []


def insert_data(conn, tracks):
    cursor = conn.cursor()

    for track in tracks:
        song_id = track.get("id", "")
        original_id = track.get("originalId", 0)
        name = track.get("name", "")
        duration = track.get("duration", 0)
        pure_music = track.get("pureMusic", False)

        album = track.get("album", {})
        album_id = album.get("id", "")
        album_original_id = album.get("originalId", 0)
        album_name = album.get("name", "")

        artists = track.get("artists", [])

        cursor.execute("""
            INSERT OR IGNORE INTO albums (id, original_id, name)
            VALUES (?, ?, ?)
        """, (album_id, album_original_id, album_name))

        cursor.execute("""
            INSERT OR REPLACE INTO songs (id, original_id, name, album_id, duration, pure_music)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (song_id, original_id, name, album_id, duration, pure_music))

        for artist in artists:
            artist_id = artist.get("id", "")
            artist_original_id = artist.get("originalId", 0)
            artist_name = artist.get("name", "")

            cursor.execute("""
                INSERT OR IGNORE INTO artists (id, original_id, name)
                VALUES (?, ?, ?)
            """, (artist_id, artist_original_id, artist_name))

            cursor.execute("""
                INSERT OR IGNORE INTO song_artists (song_id, artist_id)
                VALUES (?, ?)
            """, (song_id, artist_id))

    conn.commit()


def main():
    init_db()
    conn = sqlite3.connect(DB_PATH)

    total_songs = 0
    offset = 0

    while True:
        print(f"Fetching tracks at offset {offset}...")
        tracks = fetch_tracks(offset)

        if not tracks:
            break

        insert_data(conn, tracks)
        total_songs += len(tracks)
        print(f"Fetched {len(tracks)} tracks, total: {total_songs}")

        if len(tracks) < LIMIT:
            break

        offset += LIMIT
        time.sleep(0.5)

    conn.close()
    print(f"Done! Total songs fetched: {total_songs}")


if __name__ == "__main__":
    main()