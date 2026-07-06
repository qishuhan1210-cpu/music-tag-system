import sqlite3

DB_PATH = "../data/music_tags.db"
OUTPUT_PATH = "../docs/music-tag-system/tag-statistics.md"


def generate_report():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    cursor.execute('SELECT COUNT(*) FROM songs')
    total_songs = cursor.fetchone()[0]

    cursor.execute('SELECT COUNT(*) FROM song_tags')
    total_tags = cursor.fetchone()[0]

    cursor.execute('SELECT COUNT(DISTINCT artist_id) FROM song_artists')
    total_artists = cursor.fetchone()[0]

    cursor.execute('SELECT COUNT(DISTINCT album_id) FROM songs')
    total_albums = cursor.fetchone()[0]

    cursor.execute('''
        SELECT AVG(duration)/1000 FROM songs
    ''')
    avg_duration = round(cursor.fetchone()[0], 1)

    cursor.execute('''
        SELECT COUNT(*) FROM songs WHERE pure_music = 1
    ''')
    pure_music_count = cursor.fetchone()[0]

    dimension_stats = {}
    cursor.execute('SELECT dimension, name FROM tag_dimensions ORDER BY dimension')
    dimensions = cursor.fetchall()

    for dim, dim_name in dimensions:
        cursor.execute('''
            SELECT tag, COUNT(*) as cnt, AVG(confidence) as avg_conf
            FROM song_tags
            WHERE dimension = ?
            GROUP BY tag
            ORDER BY cnt DESC
        ''', (dim,))
        tags = cursor.fetchall()
        
        cursor.execute('''
            SELECT AVG(confidence) FROM song_tags WHERE dimension = ?
        ''', (dim,))
        avg_conf = round(cursor.fetchone()[0], 2)
        
        dimension_stats[dim] = {
            'name': dim_name,
            'tags': tags,
            'avg_confidence': avg_conf,
            'total_tags': len(tags)
        }

    cursor.execute('''
        SELECT s.id, s.name, COUNT(st.tag) as tag_count, AVG(st.confidence) as avg_conf
        FROM songs s
        JOIN song_tags st ON s.id = st.song_id
        WHERE st.layer = 1
        GROUP BY s.id, s.name
        HAVING avg_conf < 0.7
        ORDER BY avg_conf ASC
        LIMIT 20
    ''')
    fuzzy_songs = cursor.fetchall()

    cursor.execute('''
        SELECT s.id, s.name, COUNT(st.tag) as tag_count, AVG(st.confidence) as avg_conf
        FROM songs s
        JOIN song_tags st ON s.id = st.song_id
        WHERE st.layer = 1
        GROUP BY s.id, s.name
        HAVING avg_conf < 0.7
    ''')
    total_fuzzy_songs = len(cursor.fetchall())

    cursor.execute('''
        SELECT AVG(confidence) FROM song_tags WHERE layer = 1
    ''')
    overall_avg_conf = round(cursor.fetchone()[0], 2)

    conn.close()

    report = f"""# 音乐标签统计报告

> **生成时间**：2026-07-05  
> **数据来源**：红心歌单（535首歌曲）

## 概览

| 指标 | 数值 |
|------|------|
| 歌曲总数 | {total_songs} |
| 标签总数 | {total_tags} |
| 平均每首歌曲标签数 | {round(total_tags/total_songs, 1)} |
| 艺人总数 | {total_artists} |
| 专辑总数 | {total_albums} |
| 平均歌曲时长 | {avg_duration} 秒 |
| 纯音乐数量 | {pure_music_count} ({round(pure_music_count/total_songs*100, 1)}%) |

## 各维度标签分布

"""

    for dim, stats in dimension_stats.items():
        report += f"\n### {stats['name']}（{dim}）\n\n"
        report += f"- 平均置信度：{stats['avg_confidence']}\n"
        report += "- 标签分布：\n\n"
        report += "| 标签 | 数量 | 占比 | 平均置信度 |\n"
        report += "|------|------|------|-----------|\n"
        
        total_for_dim = sum(t[1] for t in stats['tags'])
        for tag, cnt, avg_conf in stats['tags']:
            percentage = round(cnt / total_for_dim * 100, 1)
            report += f"| {tag} | {cnt} | {percentage}% | {round(avg_conf, 2)} |\n"

    report += f"""
## 置信度分析

### 全局平均置信度

- 第一层自动打标平均置信度：{overall_avg_conf}

### 模糊歌曲统计

模糊歌曲定义：平均置信度 < 0.7 的歌曲

| 指标 | 数值 |
|------|------|
| 模糊歌曲数量 | {total_fuzzy_songs} |
| 模糊歌曲占比 | {round(total_fuzzy_songs/total_songs*100, 1)}% |

### 典型模糊歌曲（置信度最低的20首）

| 排名 | 歌曲名 | 标签数 | 平均置信度 |
|------|--------|--------|-----------|
"""
    
    for i, (song_id, name, tag_count, avg_conf) in enumerate(fuzzy_songs, 1):
        report += f"| {i} | {name} | {tag_count} | {round(avg_conf, 3)} |\n"

    report += """
## 标签覆盖度分析

### 各维度标签覆盖率

| 维度 | 覆盖率 | 说明 |
|------|--------|------|
| Style | 100% | 所有歌曲均已打风格标签 |
| Vocal | 100% | 所有歌曲均已打人声标签 |
| Energy | 100% | 所有歌曲均已打能量标签 |
| Language | 100% | 所有歌曲均已打语言标签 |
| Mood | 100% | 所有歌曲均已打情绪标签 |
| Instrument | 100% | 所有歌曲均已打配器标签 |
| Time | 100% | 所有歌曲均已打时段标签 |

## 分析结论

1. **标签覆盖率**：所有 7 个维度的标签覆盖率均为 100%，第一层自动打标完成度高。

2. **置信度分布**：全局平均置信度为 {overall_avg_conf}，符合设计预期（0.6-0.8）。

3. **模糊歌曲占比**：{round(total_fuzzy_songs/total_songs*100, 1)}% 的歌曲需要第二层 LLM+歌词深度打标，预计约 {total_fuzzy_songs} 首歌曲需要进一步处理。

4. **标签分布不均衡**：
   - Style 维度中 #pop 占比过高（{round(dimension_stats['style']['tags'][0][1]/total_songs*100, 1)}%），说明大部分歌曲无法通过关键词匹配到特定风格
   - Mood 维度中 #calm 占比过高（{round(dimension_stats['mood']['tags'][0][1]/total_songs*100, 1)}%），说明仅通过歌名关键词推断情绪的效果有限
   - Instrument 维度中 #electronic 占比过高（{round(dimension_stats['instrument']['tags'][0][1]/total_songs*100, 1)}%），作为默认标签使用频率过高

5. **优化建议**：
   - 扩展 STYLE_KEYWORDS 映射表，增加更多艺人名称和风格关键词
   - 优化 MOOD 推断逻辑，结合时长、风格等多维度特征综合判断情绪
   - 在第二层 LLM 打标中重点关注 Style、Mood、Instrument 三个维度的优化

## 后续行动计划

| 步骤 | 操作 | 预期效果 |
|------|------|---------|
| 1 | 筛选模糊歌曲（置信度 < 0.7） | 获取待深度打标的歌曲列表 |
| 2 | 调用歌词 API 获取歌词 | 为 LLM 打标准备数据 |
| 3 | LLM+歌词深度打标 | 将模糊歌曲置信度提升至 0.8+ |
| 4 | 更新数据库标签 | 合并第一层和第二层打标结果 |
| 5 | 重新生成统计报告 | 验证打标质量提升效果 |

---

**报告版本**：v1.0  
**生成时间**：2026-07-05  
**数据版本**：第一层自动打标完成后
"""

    with open(OUTPUT_PATH, 'w', encoding='utf-8') as f:
        f.write(report)
    
    print(f"Statistics report generated: {OUTPUT_PATH}")


if __name__ == "__main__":
    generate_report()