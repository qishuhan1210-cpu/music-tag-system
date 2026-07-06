"""创建包含所有收藏歌曲的歌单"""
import sqlite3
import subprocess
import json
import sys
import os

DB_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "music_tags.db")
PLAYLIST_NAME = "我的全部收藏"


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
    print(f"  stderr: {result.stderr}")
    return None, None


def add_songs_to_playlist(playlist_id, song_ids):
    if not song_ids:
        return 0

    added = 0
    batch_size = 30

    for i in range(0, len(song_ids), batch_size):
        batch = song_ids[i:i + batch_size]
        song_id_list = json.dumps(batch)
        cmd = ["ncm-cli", "playlist", "add", "--playlistId", playlist_id,
               "--songIdList", song_id_list, "--output", "json"]
        result = subprocess.run(cmd, capture_output=True, text=True)

        try:
            data = json.loads(result.stdout)
            if isinstance(data, dict) and data.get("code") == 200:
                added += len(batch)
                print(f"  Added {len(batch)} songs (batch {i // batch_size + 1})")
            else:
                print(f"  Failed to add batch: {result.stderr}")
        except json.JSONDecodeError:
            print(f"  Failed to parse response: {result.stderr}")

    return added


def main():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT id, name, original_id FROM songs ORDER BY name")
    all_songs = c.fetchall()
    conn.close()

    print(f"Total songs in database: {len(all_songs)}")

    song_ids = [row[0] for row in all_songs]

    # Print first few songs for preview
    print(f"\nPreview of songs to add (first 5):")
    for row in all_songs[:5]:
        print(f"  {row[2]} - {row[1]}")
    print(f"  ... and {len(all_songs) - 5} more")

    print(f"\nCreating playlist '{PLAYLIST_NAME}'...")
    playlist_id, original_id = create_playlist(PLAYLIST_NAME)

    if not playlist_id:
        print("Failed to create playlist. Aborting.")
        sys.exit(1)

    print(f"\nAdding {len(song_ids)} songs to playlist in batches of 30...")
    added = add_songs_to_playlist(playlist_id, song_ids)

    print(f"\nDone! Added {added}/{len(song_ids)} songs to '{PLAYLIST_NAME}'")
    if original_id:
        print(f"Playlist URL: https://music.163.com/#/playlist?id={original_id}")


if __name__ == "__main__":
    main()
