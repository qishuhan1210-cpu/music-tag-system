import sqlite3
import re

DB_PATH = "../data/music_tags.db"

STYLE_KEYWORDS = {
    "rap": ["rap", "说唱", "嘻哈", "hiphop", "hip-hop", "trap", "法老", "GAI", "Jony J", "TT", "Bridge", "黄旭", "艾热", "王以太", "马思唯", "CDC", "C-BLOCK", "功夫胖", "大傻", "刘聪", "红花会"],
    "pop": ["pop", "流行", "周杰伦", "林俊杰", "陈奕迅", "张学友", "邓紫棋", "王力宏", "许嵩", "汪苏泷", "徐良", "凤凰传奇", "筷子兄弟", "TFBOYS", "EXO", "BTS", "BLACKPINK", "TWICE", "少女时代", "Super Junior", "BigBang", "权志龙", "太阳", "IU", "WINNER", "iKON", "2NE1", "CL", "AKB48", "乃木坂46", "宇多田光", "滨崎步", "仓木麻衣", "坂井泉水", "中岛美雪", "玉置浩二", "久保田利伸", "小田和正", "Mr.Children", "RADWIMPS", "ONE OK ROCK", "B'z", "GLAY", "LUNA SEA", "X JAPAN", "福山雅治", "平井坚", "清水翔太", "秦基博", "Taylor Swift", "Lady Gaga", "Beyoncé", "Rihanna", "Britney Spears", "Justin Bieber", "Adele", "Ed Sheeran", "Sam Smith", "Bruno Mars", "Maroon 5", "One Direction", "The Weeknd", "Drake", "Kanye West", "Jay-Z", "Eminem", "Billie Eilish", "Lana Del Rey", "Ariana Grande", "Selena Gomez", "Miley Cyrus", "Harry Styles", "Shawn Mendes", "Camila Cabello", "Dua Lipa"],
    "rock": ["rock", "摇滚", "Queen", "Led Zeppelin", "Pink Floyd", "Radiohead", "Coldplay", "U2", "Bon Jovi", "Linkin Park", "Green Day", "Foo Fighters", "Red Hot Chili Peppers", "Nirvana", "Pearl Jam", "Soundgarden", "Alice in Chains", "Nine Inch Nails", "Marilyn Manson", "Rammstein", "Metallica", "Iron Maiden", "Black Sabbath", "Deep Purple", "Judas Priest", "AC/DC", "Aerosmith", "Van Halen", "Guns N' Roses", "Def Leppard", "Journey", "Dream Theater", "King Crimson", "Yes", "Genesis", "Muse", "Arctic Monkeys", "The Strokes", "The White Stripes", "The Black Keys", "Jack White", "Queens of the Stone Age", "Weezer", "The Killers", "Panic!", "Fall Out Boy", "My Chemical Romance", "Paramore", "Blink-182", "Sum 41", "Avril Lavigne", "Evanescence", "Nightwish", "Within Temptation"],
    "classical": ["classical", "古典", "久石让", "宫崎骏", "坂本龙一", "汉斯季默", "谭盾", "李云迪", "郎朗", "肖邦", "贝多芬", "莫扎特", "巴赫", "维瓦尔第", "柴可夫斯基", "德彪西", "舒伯特", "勃拉姆斯", "海顿", "舒曼", "门德尔松", "李斯特", "拉赫玛尼诺夫", "肖斯塔科维奇", "斯特拉文斯基", "普罗科菲耶夫", "格什温", "伯恩斯坦", "圣桑", "比才", "威尔第", "普契尼", "罗西尼", "瓦格纳", "理查施特劳斯", "马勒", "布鲁克纳", "德沃夏克", "西贝柳斯", "格里格", "霍尔斯特", "埃尔加", "沃恩威廉斯", "科普兰", "陈其钢", "赵季平", "押尾桑", "松井佑贵", "岸部真明", "中川砂仁", "冈崎伦典", "小松原俊", "Depapepe", "GONTITI"],
    "light-music": ["light-music", "轻音乐", "喜多郎", "神思者", "姬神", "恩雅", "雅尼", "班得瑞", "神秘园", "凯文科恩", "理查德克莱德曼", "克莱德曼", "林海", "金革唱片", "和平之月", "邓伟标", "何训田"],
    "electronic": ["electronic", "电子", "电音", "The Chainsmokers", "Marshmello", "Calvin Harris", "David Guetta", "Avicii", "Tiësto", "Armin van Buuren", "Martin Garrix", "Kygo", "Zedd", "Diplo", "Skrillex", "Deadmau5", "Flume", "Porter Robinson", "Madeon", "Odesza", "Rüfüs Du Sol", "Lane 8", "Above & Beyond", "Gorgon City", "Disclosure", "Bob Moses", "Tame Impala"],
    "jazz": ["jazz", "爵士", "Miles Davis", "John Coltrane", "Thelonious Monk", "Charlie Parker", "Dizzy Gillespie", "Louis Armstrong", "Duke Ellington", "Count Basie", "Benny Goodman", "Art Tatum", "Billie Holiday", "Ella Fitzgerald", "Sarah Vaughan", "Nina Simone", "Chet Baker", "Stan Getz", "Art Blakey", "Horace Silver", "Herbie Hancock", "Chick Corea", "Keith Jarrett", "Brad Mehldau", "Pat Metheny"],
    "folk": ["folk", "民谣", "Bob Dylan", "Joan Baez", "Pete Seeger", "Woody Guthrie", "Donovan", "Cat Stevens", "James Taylor", "Carole King", "Joni Mitchell", "Neil Young", "Simon & Garfunkel", "The Mamas & the Papas", "John Denver", "Harry Chapin", "Gordon Lightfoot", "Jim Croce", "Suzanne Vega", "Tracy Chapman", "Mumford & Sons", "The Lumineers", "Of Monsters and Men", "Iron & Wine", "Fleet Foxes", "Bon Iver", "Sufjan Stevens", "Hozier", "Noah Kahan"],
    "chinese-style": ["chinese-style", "中国风", "古风", "萨顶顶", "李玉刚", "方文山"],
    "white-noise": ["white-noise", "白噪音", "雨声", "风声", "海浪", "鸟鸣"],
    "anime": ["anime", "动漫", "动画"]
}

MOOD_KEYWORDS = {
    "#happy": ["快乐", "开心", "幸福", "喜悦", "阳光", "美好", "甜蜜", "微笑", "love", "happy", "joy", "cheerful"],
    "#calm": ["平静", "安宁", "安静", "静谧", "平和", "恬淡", "悠然", "calm", "peaceful", "quiet"],
    "#emo": ["悲伤", "忧伤", "难过", "忧郁", "伤感", "心碎", "孤独", "寂寞", "emo", "sad", "sorrow", "melancholy", "lonely"],
    "#energetic": ["活力", "激情", "兴奋", "动感", "热血", "燃烧", "energetic", "excited", "passion", "dynamic"],
    "#healing": ["治愈", "温暖", "抚慰", "安心", "治愈系", "healing", "warm", "comfort"],
    "#focused": ["专注", "集中", "认真", "专心", "focused", "focus", "concentrate"],
    "#lonely": ["孤独", "寂寞", "孤单", "alone", "lonely"]
}

INSTRUMENT_KEYWORDS = {
    "#piano": ["钢琴", "piano", "pianist"],
    "#guitar": ["吉他", "guitar", "guitarist", "acoustic"],
    "#strings": ["弦乐", "弦乐四重奏", "小提琴", "violin", "cello", "strings", "orchestra"],
    "#electronic": ["电子", "合成器", "synthesizer", "synth"],
    "#synthesizer": ["合成器", "synthesizer", "synth"],
    "#flute": ["长笛", "笛子", "flute"],
    "#drum": ["鼓", "drum", "drums", "percussion"],
    "#bass": ["贝斯", "bass"]
}

VOCAL_KEYWORDS = {
    "#no-vocal": ["instrumental", "纯音乐", "伴奏", "无人声"],
    "#minimal-vocal": ["轻音乐", "氛围", "ambient", "background"]
}


def get_artist_names(conn, song_id):
    cursor = conn.cursor()
    cursor.execute("""
        SELECT a.name FROM artists a
        JOIN song_artists sa ON a.id = sa.artist_id
        WHERE sa.song_id = ?
    """, (song_id,))
    return [row[0] for row in cursor.fetchall()]


def infer_style(name, artists):
    styles = set()
    text = name.lower() + " " + " ".join([a.lower() for a in artists])
    
    for style, keywords in STYLE_KEYWORDS.items():
        for kw in keywords:
            if kw.lower() in text:
                styles.add(f"#{style}")
                break
    
    if not styles:
        styles.add("#pop")
    
    return list(styles)


def infer_vocal(name, pure_music):
    if pure_music:
        return ["#no-vocal"]
    
    text = name.lower()
    for vocal, keywords in VOCAL_KEYWORDS.items():
        for kw in keywords:
            if kw.lower() in text:
                return [vocal]
    
    return ["#with-vocal"]


def infer_energy(name, duration_ms, styles):
    duration_sec = duration_ms / 1000
    
    low_energy_styles = {"#classical", "#light-music", "#white-noise", "#jazz"}
    if any(s in styles for s in low_energy_styles):
        return ["#low-energy"]
    
    medium_energy_styles = {"#folk", "#chinese-style"}
    if any(s in styles for s in medium_energy_styles):
        return ["#medium-energy"]
    
    if duration_sec < 180:
        return ["#high-energy"]
    elif duration_sec <= 300:
        return ["#medium-energy"]
    else:
        return ["#low-energy"]


def infer_language(name, artists):
    text = name + " " + " ".join(artists)
    
    has_chinese = any('\u4e00' <= char <= '\u9fff' for char in text)
    has_japanese = any('\u3040' <= char <= '\u30ff' for char in text) or any('\u4e00' <= char <= '\u9fff' for char in text) and any(kw in text for kw in ["日本", "Japanese", "JP"])
    has_korean = any('\uac00' <= char <= '\ud7af' for char in text) or any(kw in text for kw in ["韩国", "Korean", "KR"])
    
    if "#no-vocal" in infer_vocal(name, False):
        return ["#instrumental"]
    
    if has_korean:
        return ["#korean"]
    if has_japanese and not has_chinese:
        return ["#japanese"]
    if has_chinese:
        return ["#chinese"]
    
    return ["#english"]


def infer_mood(name):
    moods = set()
    text = name.lower()
    
    for mood, keywords in MOOD_KEYWORDS.items():
        for kw in keywords:
            if kw.lower() in text:
                moods.add(mood)
                break
    
    if not moods:
        moods.add("#calm")
    
    return list(moods)


def infer_instrument(name, styles):
    instruments = set()
    text = name.lower()
    
    for inst, keywords in INSTRUMENT_KEYWORDS.items():
        for kw in keywords:
            if kw.lower() in text:
                instruments.add(inst)
                break
    
    if "#classical" in styles:
        instruments.add("#strings")
    if "#electronic" in styles:
        instruments.add("#synthesizer")
    
    if not instruments:
        instruments.add("#electronic")
    
    return list(instruments)


def infer_time(moods, energy):
    if "#high-energy" in energy:
        if "#happy" in moods or "#energetic" in moods:
            return ["#morning", "#afternoon"]
        return ["#afternoon"]
    if "#low-energy" in energy:
        if "#calm" in moods or "#healing" in moods:
            return ["#late-night"]
        return ["#all-day"]
    return ["#all-day"]


def get_confidence(dimension, inferred_from):
    if dimension == "vocal" and inferred_from == "pure_music":
        return 0.9
    if dimension == "style" and inferred_from == "keyword":
        return 0.85
    if dimension == "style" and inferred_from == "artist":
        return 0.8
    if dimension == "energy" and inferred_from == "style":
        return 0.75
    if dimension == "energy" and inferred_from == "duration":
        return 0.6
    if dimension == "language":
        return 0.7
    if dimension == "mood":
        return 0.65
    if dimension == "instrument":
        return 0.8
    if dimension == "time":
        return 0.6
    return 0.6


def tag_song(conn, song):
    """
    对单首歌曲进行第一层自动打标（基于免费信号）
    
    Args:
        conn: SQLite 数据库连接
        song: 歌曲元组，格式为 (song_id, original_id, name, album_name, duration, pure_music, album_id)
    
    Returns:
        dict: 包含7个维度标签的字典，格式为 {"dimension": [tag1, tag2, ...], ...}
    """
    song_id = song[0]
    name = song[2]
    duration = song[4]
    pure_music = song[5]
    
    artists = get_artist_names(conn, song_id)
    
    styles = infer_style(name, artists)
    vocal = infer_vocal(name, pure_music)
    energy = infer_energy(name, duration, styles)
    language = infer_language(name, artists)
    mood = infer_mood(name)
    instrument = infer_instrument(name, styles)
    time = infer_time(mood, energy)
    
    tags = {
        "style": styles,
        "vocal": vocal,
        "energy": energy,
        "language": language,
        "mood": mood,
        "instrument": instrument,
        "time": time
    }
    
    return tags


def main():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    cursor.execute("DELETE FROM song_tags WHERE layer = 1")
    
    cursor.execute("SELECT id, original_id, name, album_id, duration, pure_music FROM songs")
    songs = cursor.fetchall()
    
    total_songs = len(songs)
    tagged_count = 0
    
    for i, song in enumerate(songs):
        tags = tag_song(conn, song)
        
        for dimension, tag_list in tags.items():
            for tag in tag_list:
                cursor.execute("""
                    INSERT OR REPLACE INTO song_tags (song_id, dimension, tag, confidence, layer)
                    VALUES (?, ?, ?, ?, 1)
                """, (song[0], dimension, tag, get_confidence(dimension, "auto")))
        
        tagged_count += 1
        if (i + 1) % 50 == 0:
            print(f"Tagged {i + 1}/{total_songs} songs")
    
    conn.commit()
    conn.close()
    
    print(f"Done! Total songs tagged: {tagged_count}")


if __name__ == "__main__":
    main()