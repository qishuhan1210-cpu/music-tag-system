import sqlite3
import math
import json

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
        "description": "适合工作学习时聆听，无扰专注",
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
        "description": "适合放松解压，舒缓情绪",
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
        "description": "适合运动健身或需要能量时聆听",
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
        "description": "适合睡前放松，帮助入睡",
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


def init_presets():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    cursor.execute("DELETE FROM presets")
    cursor.execute("DELETE FROM preset_weights")
    
    for preset_id, preset_data in PRESETS.items():
        cursor.execute("""
            INSERT INTO presets (id, name, description)
            VALUES (?, ?, ?)
        """, (preset_id, preset_data["name"], preset_data["description"]))
        
        for dimension, dim_weights in preset_data["weights"].items():
            for tag, weight in dim_weights.items():
                cursor.execute("""
                    INSERT INTO preset_weights (preset_id, dimension, tag, weight)
                    VALUES (?, ?, ?, ?)
                """, (preset_id, dimension, tag, weight))
    
    conn.commit()
    conn.close()
    print("Presets initialized successfully")


def parse_natural_language(query):
    query_lower = query.lower()
    
    weights = {
        "mood": {},
        "energy": {},
        "vocal": {},
        "style": {},
        "language": {},
        "time": {},
        "instrument": {}
    }
    
    mood_keywords = {
        "#happy": ["快乐", "开心", "幸福", "喜悦", "高兴", "happy", "joy", "cheerful"],
        "#calm": ["平静", "安静", "安宁", "平和", "calm", "peaceful", "quiet"],
        "#emo": ["悲伤", "难过", "忧郁", "伤感", "emo", "sad", "sorrow"],
        "#energetic": ["活力", "激情", "兴奋", "动感", "energetic", "excited"],
        "#healing": ["治愈", "温暖", "抚慰", "healing", "warm", "comfort"],
        "#focused": ["专注", "集中", "认真", "focused", "focus", "work", "study"],
        "#lonely": ["孤独", "寂寞", "lonely"]
    }
    
    energy_keywords = {
        "#high-energy": ["high", "高", "快", "动感", "激情", "energetic"],
        "#medium-energy": ["medium", "中"],
        "#low-energy": ["low", "低", "慢", "舒缓", "relax"],
        "#silent": ["silent", "安静", "静谧"]
    }
    
    vocal_keywords = {
        "#no-vocal": ["纯音乐", "无人声", "instrumental"],
        "#minimal-vocal": ["轻音乐", "氛围", "ambient"]
    }
    
    style_keywords = {
        "#pop": ["流行", "pop"],
        "#rap": ["说唱", "rap", "嘻哈"],
        "#folk": ["民谣", "folk"],
        "#rock": ["摇滚", "rock"],
        "#light-music": ["轻音乐"],
        "#electronic": ["电子", "electronic"],
        "#jazz": ["爵士", "jazz"],
        "#classical": ["古典", "classical"],
        "#white-noise": ["白噪音"],
        "#chinese-style": ["中国风", "古风"],
        "#anime": ["动漫", "动画"]
    }
    
    language_keywords = {
        "#chinese": ["中文", "华语", "国语"],
        "#english": ["英文", "英语", "english"],
        "#japanese": ["日文", "日语", "japanese"],
        "#korean": ["韩文", "韩语", "korean"]
    }
    
    time_keywords = {
        "#morning": ["早上", "早晨", "上午", "morning"],
        "#afternoon": ["下午", "afternoon"],
        "#late-night": ["晚上", "深夜", "夜晚", "night"],
        "#all-day": ["全天", "all day"]
    }
    
    instrument_keywords = {
        "#piano": ["钢琴", "piano"],
        "#guitar": ["吉他", "guitar"],
        "#strings": ["弦乐", "小提琴"],
        "#electronic": ["电子", "合成器"]
    }
    
    keyword_maps = {
        "mood": mood_keywords,
        "energy": energy_keywords,
        "vocal": vocal_keywords,
        "style": style_keywords,
        "language": language_keywords,
        "time": time_keywords,
        "instrument": instrument_keywords
    }
    
    for dimension, keyword_map in keyword_maps.items():
        for tag, keywords in keyword_map.items():
            if any(kw.lower() in query_lower for kw in keywords):
                weights[dimension][tag] = 8
    
    if not weights["mood"]:
        weights["mood"]["#calm"] = 5
    
    if not weights["energy"]:
        weights["energy"]["#medium-energy"] = 5
    
    if not weights["style"]:
        weights["style"]["#pop"] = 5
    
    return weights


def get_song_tags(conn, song_id):
    cursor = conn.cursor()
    cursor.execute("""
        SELECT dimension, tag, confidence, valence, arousal
        FROM song_tags
        WHERE song_id = ?
        ORDER BY layer DESC, confidence DESC
    """, (song_id,))
    
    tags = {}
    seen_dims = set()
    
    for row in cursor.fetchall():
        dimension, tag, confidence, valence, arousal = row
        if dimension not in seen_dims:
            seen_dims.add(dimension)
            if dimension not in tags:
                tags[dimension] = []
            tags[dimension].append({
                "tag": tag,
                "confidence": confidence,
                "valence": valence,
                "arousal": arousal
            })
    
    return tags


def euclidean_distance(p1, p2):
    return math.sqrt((p1["valence"] - p2["valence"])**2 + (p1["arousal"] - p2["arousal"])**2)


def calculate_mood_score(song_moods, query_mood_weights):
    if not song_moods or not query_mood_weights:
        return 0.0
    
    query_coords = []
    for tag, weight in query_mood_weights.items():
        if tag in MOOD_COORDINATES:
            query_coords.append({**MOOD_COORDINATES[tag], "weight": weight})
    
    if not query_coords:
        return 0.0
    
    avg_query_coord = {
        "valence": sum(c["valence"] * c["weight"] for c in query_coords) / sum(c["weight"] for c in query_coords),
        "arousal": sum(c["arousal"] * c["weight"] for c in query_coords) / sum(c["weight"] for c in query_coords)
    }
    
    song_coords = []
    for mood in song_moods:
        tag = mood["tag"]
        if tag in MOOD_COORDINATES:
            coord = MOOD_COORDINATES[tag]
            song_coords.append({**coord, "confidence": mood["confidence"]})
    
    if not song_coords:
        return 0.0
    
    total_score = 0.0
    total_confidence = 0.0
    
    for song_coord in song_coords:
        distance = euclidean_distance(song_coord, avg_query_coord)
        normalized_distance = min(distance / 2.0, 1.0)
        similarity = 1 - normalized_distance
        total_score += similarity * song_coord["confidence"]
        total_confidence += song_coord["confidence"]
    
    return total_score / total_confidence if total_confidence > 0 else 0.0


def calculate_dimension_score(song_tags, query_weights, dimension):
    if dimension == "mood":
        return calculate_mood_score(song_tags.get("mood", []), query_weights.get("mood", {}))
    
    dim_song_tags = song_tags.get(dimension, [])
    dim_query_weights = query_weights.get(dimension, {})
    
    if not dim_song_tags or not dim_query_weights:
        return 0.0
    
    song_tags_set = {tag["tag"] for tag in dim_song_tags}
    song_confidence_sum = sum(tag["confidence"] for tag in dim_song_tags)
    
    total_weight = 0.0
    matched_weight = 0.0
    
    for tag, weight in dim_query_weights.items():
        total_weight += weight
        if tag in song_tags_set:
            matched_weight += weight
    
    if total_weight == 0:
        return 0.0
    
    return (matched_weight / total_weight) * (song_confidence_sum / len(dim_song_tags))


def calculate_song_score(song_tags, query_weights):
    total_score = 0.0
    total_dim_weight = 0.0
    
    for dimension, dim_weight in DIMENSION_WEIGHTS.items():
        dim_score = calculate_dimension_score(song_tags, query_weights, dimension)
        total_score += dim_score * dim_weight
        total_dim_weight += dim_weight
    
    return total_score / total_dim_weight if total_dim_weight > 0 else 0.0


def search_songs(conn, query_weights, limit=20):
    cursor = conn.cursor()
    cursor.execute("SELECT id, name, original_id FROM songs")
    
    results = []
    for song in cursor.fetchall():
        song_id, name, original_id = song
        song_tags = get_song_tags(conn, song_id)
        score = calculate_song_score(song_tags, query_weights)
        
        results.append({
            "song_id": song_id,
            "original_id": original_id,
            "name": name,
            "score": score,
            "tags": song_tags
        })
    
    results.sort(key=lambda x: x["score"], reverse=True)
    return results[:limit]


def format_results(results):
    output = ""
    for i, result in enumerate(results, 1):
        tags_str = ", ".join([f"{k}: {', '.join([t['tag'] for t in v])}" for k, v in result["tags"].items()])
        output += f"{i}. {result['name']} - Score: {result['score']:.4f}\n"
        output += f"   Tags: {tags_str}\n\n"
    return output


def main():
    init_presets()
    
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    print("=" * 60)
    print("音乐标签查询引擎")
    print("=" * 60)
    
    print("\n预设场景：")
    for preset_id, preset_data in PRESETS.items():
        print(f"  {preset_id} - {preset_data['name']}: {preset_data['description']}")
    
    print("\n输入查询 (或输入 preset:relax 使用预设):")
    query = input("> ").strip()
    
    if query.startswith("preset:"):
        preset_id = query.split(":")[1]
        if preset_id in PRESETS:
            query_weights = PRESETS[preset_id]["weights"]
            print(f"\n使用预设: {PRESETS[preset_id]['name']}")
        else:
            print(f"预设 {preset_id} 不存在")
            conn.close()
            return
    else:
        query_weights = parse_natural_language(query)
        print(f"\n解析后的标签权重:")
        for dim, weights in query_weights.items():
            if weights:
                print(f"  {dim}: {weights}")
    
    results = search_songs(conn, query_weights, limit=10)
    
    print(f"\n搜索结果 (共 {len(results)} 首):")
    print(format_results(results))
    
    conn.close()


if __name__ == "__main__":
    main()