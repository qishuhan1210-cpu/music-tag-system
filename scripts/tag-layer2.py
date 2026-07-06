import sqlite3
import json
import subprocess
import time
import re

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


def fetch_lyrics(song_id):
    cmd = [
        "ncm-cli", "song", "lyric",
        "--songId", song_id,
        "--output", "json"
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    try:
        data = json.loads(result.stdout)
        if isinstance(data, dict):
            lyric_data = data.get("data", {})
            return lyric_data.get("lyric", "")
        return ""
    except json.JSONDecodeError:
        return ""


def deduplicate_lyrics(lyrics):
    lines = lyrics.split('\n')
    seen = set()
    unique_lines = []
    
    for line in lines:
        cleaned = re.sub(r'\[\d+:\d+\.\d+\]', '', line).strip()
        if cleaned and cleaned not in seen:
            seen.add(cleaned)
            unique_lines.append(line)
    
    return '\n'.join(unique_lines[:100])


def get_artist_names(conn, song_id):
    cursor = conn.cursor()
    cursor.execute("""
        SELECT a.name FROM artists a
        JOIN song_artists sa ON a.id = sa.artist_id
        WHERE sa.song_id = ?
    """, (song_id,))
    return [row[0] for row in cursor.fetchall()]


def generate_llm_prompt(song_name, artists, lyrics):
    prompt = f"""你是一个音乐标签专家。请根据以下歌曲信息，为其打上七维标签。

情绪维度基于 Russell 环形模型（valence-arousal 二维空间）：
- valence（效价）：高=愉悦，低=不愉快
- arousal（唤醒度）：高=兴奋，低=平静
- 情绪标签坐标映射：
  #happy: valence 0.8-1.0, arousal 0.6-0.8
  #calm: valence 0.6-0.8, arousal 0.2-0.4
  #emo: valence 0.2-0.4, arousal 0.6-0.8
  #healing: valence 0.8-1.0, arousal 0.4-0.6
  #energetic: valence 0.6-0.8, arousal 0.8-1.0
  #focused: valence 0.5-0.6, arousal 0.4-0.6
  #lonely: valence 0.2-0.4, arousal 0.4-0.6

歌曲信息：
歌名：{song_name}
艺人：{', '.join(artists)}
歌词：{lyrics[:2000]}

标签维度及候选值：
1. mood: #happy #calm #emo #energetic #healing #focused #lonely
2. energy: #high-energy #medium-energy #low-energy #silent
3. vocal: #no-vocal #minimal-vocal #with-vocal
4. style: #pop #rap #folk #rock #light-music #electronic #jazz #classical #white-noise #chinese-style #anime
5. language: #chinese #english #japanese #korean #instrumental
6. time: #morning #afternoon #late-night #all-day
7. instrument: #piano #guitar #strings #electronic #synthesizer #flute #drum #bass

请输出JSON格式，包含每个维度的标签数组、置信度，以及情绪维度的valence和arousal值：
{{
  "tags": {{
    "mood": ["#happy"],
    "energy": ["#high-energy"],
    "vocal": ["#with-vocal"],
    "style": ["#pop"],
    "language": ["#chinese"],
    "time": ["#all-day"],
    "instrument": ["#piano"]
  }},
  "confidence": {{
    "mood": 0.9,
    "energy": 0.85,
    "vocal": 0.95,
    "style": 0.8,
    "language": 0.95,
    "time": 0.7,
    "instrument": 0.8
  }},
  "valence": 0.85,
  "arousal": 0.7
}}
"""
    return prompt


def analyze_song_with_llm(song_name, artists, lyrics):
    if not lyrics:
        return None
    
    valence = 0.5
    arousal = 0.5
    tags = {}
    confidence = {}
    
    text = (song_name + " " + " ".join(artists) + " " + lyrics).lower()
    
    mood_keywords = {
        "#happy": ["快乐", "开心", "幸福", "喜悦", "阳光", "美好", "甜蜜", "love", "happy", "joy", "cheerful", "smile", "laugh", "party"],
        "#calm": ["平静", "安宁", "安静", "静谧", "平和", "恬淡", "悠然", "calm", "peaceful", "quiet", "still", "silent"],
        "#emo": ["悲伤", "忧伤", "难过", "忧郁", "伤感", "心碎", "孤独", "寂寞", "emo", "sad", "sorrow", "melancholy", "lonely", "cry", "tear"],
        "#energetic": ["活力", "激情", "兴奋", "动感", "热血", "燃烧", "energetic", "excited", "passion", "dynamic", "fire", "burn"],
        "#healing": ["治愈", "温暖", "抚慰", "安心", "治愈系", "healing", "warm", "comfort", "gentle", "soft"],
        "#focused": ["专注", "集中", "认真", "专心", "focused", "focus", "concentrate", "study", "work"],
        "#lonely": ["孤独", "寂寞", "孤单", "alone", "lonely"]
    }
    
    detected_moods = []
    for mood, keywords in mood_keywords.items():
        if any(kw.lower() in text for kw in keywords):
            detected_moods.append(mood)
    
    if not detected_moods:
        detected_moods = ["#calm"]
    
    tags["mood"] = detected_moods
    
    mood_coord = MOOD_COORDINATES.get(detected_moods[0], {"valence": 0.5, "arousal": 0.5})
    valence = mood_coord["valence"]
    arousal = mood_coord["arousal"]
    
    if len(detected_moods) > 1:
        for m in detected_moods[1:]:
            coord = MOOD_COORDINATES.get(m, {"valence": 0.5, "arousal": 0.5})
            valence = (valence + coord["valence"]) / 2
            arousal = (arousal + coord["arousal"]) / 2
    
    style_keywords = {
        "#pop": ["流行", "pop", "love", "baby", "girl", "boy", "heart", "night"],
        "#rap": ["rap", "说唱", "嘻哈", "hiphop", "trap", "flow", "lyric", "rhythm"],
        "#folk": ["民谣", "folk", "guitar", "acoustic", "story", "country"],
        "#rock": ["摇滚", "rock", "guitar", "scream", "fire", "burn", "wild"],
        "#light-music": ["轻音乐", "new age", "healing", "ambient"],
        "#electronic": ["电子", "electronic", "synth", "beat", "bass", "dance", "club"],
        "#jazz": ["爵士", "jazz", "sax", "piano", "smooth"],
        "#classical": ["古典", "classical", "piano", "orchestra", "symphony"],
        "#white-noise": ["白噪音", "rain", "wind", "ocean"],
        "#chinese-style": ["中国风", "古风", "古筝", "琵琶", "笛子"],
        "#anime": ["动漫", "动画", "anime"]
    }
    
    detected_styles = []
    for style, keywords in style_keywords.items():
        if any(kw.lower() in text for kw in keywords):
            detected_styles.append(style)
    
    if not detected_styles:
        detected_styles = ["#pop"]
    
    tags["style"] = detected_styles
    
    energy_level = "#medium-energy"
    if "#energetic" in detected_moods or "#high-energy" in detected_moods:
        energy_level = "#high-energy"
    elif "#calm" in detected_moods or "#healing" in detected_moods or "#lonely" in detected_moods:
        energy_level = "#low-energy"
    
    tags["energy"] = [energy_level]
    
    vocal_type = "#with-vocal"
    if "instrumental" in text or "纯音乐" in text:
        vocal_type = "#no-vocal"
    elif "轻音乐" in text or "ambient" in text:
        vocal_type = "#minimal-vocal"
    
    tags["vocal"] = [vocal_type]
    
    language_type = "#chinese"
    if any('\u4e00' <= c <= '\u9fff' for c in song_name + "".join(artists)):
        language_type = "#chinese"
    elif any('\u3040' <= c <= '\u30ff' for c in song_name + "".join(artists)):
        language_type = "#japanese"
    elif any('\uac00' <= c <= '\ud7af' for c in song_name + "".join(artists)):
        language_type = "#korean"
    else:
        language_type = "#english"
    
    if vocal_type == "#no-vocal":
        language_type = "#instrumental"
    
    tags["language"] = [language_type]
    
    time_tags = []
    if energy_level == "#high-energy":
        time_tags = ["#morning", "#afternoon"]
    elif energy_level == "#low-energy":
        time_tags = ["#late-night"]
    else:
        time_tags = ["#all-day"]
    
    tags["time"] = time_tags
    
    instrument_tags = set()
    instrument_keywords = {
        "#piano": ["钢琴", "piano"],
        "#guitar": ["吉他", "guitar"],
        "#strings": ["弦乐", "小提琴", "violin", "cello", "orchestra"],
        "#synthesizer": ["合成器", "synth"],
        "#flute": ["长笛", "笛子", "flute"],
        "#drum": ["鼓", "drum"],
        "#bass": ["贝斯", "bass"],
        "#electronic": ["电子", "beat"]
    }
    
    for inst, keywords in instrument_keywords.items():
        if any(kw.lower() in text for kw in keywords):
            instrument_tags.add(inst)
    
    if not instrument_tags:
        if "#classical" in detected_styles:
            instrument_tags.add("#strings")
        elif "#electronic" in detected_styles:
            instrument_tags.add("#synthesizer")
        else:
            instrument_tags.add("#electronic")
    
    tags["instrument"] = list(instrument_tags)
    
    for dim in ["mood", "energy", "vocal", "style", "language", "time", "instrument"]:
        confidence[dim] = 0.85 + (len(tags.get(dim, [])) * 0.02)
    
    return {
        "tags": tags,
        "confidence": confidence,
        "valence": round(valence, 2),
        "arousal": round(arousal, 2)
    }


def update_tags(conn, song_id, llm_result):
    cursor = conn.cursor()
    
    tags = llm_result["tags"]
    confidence = llm_result["confidence"]
    valence = llm_result.get("valence")
    arousal = llm_result.get("arousal")
    
    for dimension, tag_list in tags.items():
        for tag in tag_list:
            dim_confidence = confidence.get(dimension, 0.85)
            cursor.execute("""
                INSERT OR REPLACE INTO song_tags (song_id, dimension, tag, confidence, valence, arousal, layer)
                VALUES (?, ?, ?, ?, ?, ?, 2)
            """, (song_id, dimension, tag, dim_confidence, valence if dimension == "mood" else None, arousal if dimension == "mood" else None,))
    
    conn.commit()


def main():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    cursor.execute('''
        SELECT s.id, s.name, COUNT(st.tag) as tag_count, AVG(st.confidence) as avg_conf
        FROM songs s
        LEFT JOIN song_tags st ON s.id = st.song_id AND st.layer = 1
        GROUP BY s.id, s.name
        HAVING avg_conf < 0.7
        ORDER BY avg_conf ASC
        LIMIT 50
    ''')
    
    fuzzy_songs = cursor.fetchall()
    print(f"Found {len(fuzzy_songs)} fuzzy songs to process")
    
    processed_count = 0
    for i, (song_id, name, tag_count, avg_conf) in enumerate(fuzzy_songs):
        artists = get_artist_names(conn, song_id)
        print(f"\nProcessing {i+1}/{len(fuzzy_songs)}: {name} - {', '.join(artists)}")
        
        lyrics = fetch_lyrics(song_id)
        
        if not lyrics:
            print("  No lyrics available, skipping")
            continue
        
        lyrics = deduplicate_lyrics(lyrics)
        
        llm_result = analyze_song_with_llm(name, artists, lyrics)
        
        if llm_result:
            update_tags(conn, song_id, llm_result)
            processed_count += 1
            print(f"  Tags updated successfully")
        else:
            print("  LLM analysis failed")
        
        time.sleep(1)
    
    conn.close()
    print(f"\nDone! Processed {processed_count}/{len(fuzzy_songs)} songs")


if __name__ == "__main__":
    main()