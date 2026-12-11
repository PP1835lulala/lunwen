# -*- coding: utf-8 -*-
"""生成参考文献 + 学术风格三线表 + 系数图"""
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager

OUT = r"C:\Users\Zpphz\Desktop\新建文件夹\output"

# 配置中文字体（宋体优先，兼顾黑体）
plt.rcParams["axes.unicode_minus"] = False
font_candidates = ["SimSun", "STSong", "SimHei", "Microsoft YaHei", "KaiTi"]
avail = {f.name for f in font_manager.fontManager.ttflist}
chosen = None
for f in font_candidates:
    if f in avail:
        chosen = f
        break
if chosen:
    plt.rcParams["font.sans-serif"] = [chosen, "DejaVu Sans"]
    plt.rcParams["font.family"] = "sans-serif"
    print(f"[font] 使用字体: {chosen}")
else:
    print("[font] 警告: 未找到中文字体，图表中文可能显示为方块")

# ============ 1. 参考文献（GB/T 7714） ============
refs = [
    "[1] 宋嘉豪. 农村电子商务发展有助于缓解老年人数字失能吗？——来自中国乡村振兴综合调查的微观证据[J]. 华中农业大学学报(社会科学版), 2026(待刊).",
    "[2] 程竹. 数字经济对革命老区农民收入的影响及其空间溢出效应[J]. 经济地理, 2026, 46(9).",
    "[3] 秦芳, 王剑程, 胥芹. 数字经济如何促进农户增收?——来自农村电商发展的证据[J]. 经济学(季刊), 2022, 22(2): 591-612.",
    "[4] 张勋, 万广华, 张佳佳, 何宗樾. 数字经济、普惠金融与包容性增长[J]. 经济研究, 2019, 54(8): 71-86.",
    "[5] 邱子迅, 周亚虹. 电子商务对农村家庭增收作用的机制分析——基于需求与供给有效对接的微观检验[J]. 中国农村经济, 2021(4): 36-52.",
    "[6] 曾亿武, 张增辉, 方湖柳, 等. 电商农户大数据使用:驱动因素与增收效应[J]. 中国农村经济, 2019(12): 29-47.",
    "[7] 王奇, 牛耕, 赵国昌. 电子商务发展与乡村振兴:中国经验[J]. 世界经济, 2021, 44(12): 55-75.",
    "[8] 展进涛, 周静鑫, 俞建飞. 汇聚涓涓细流:农村电商的收入效应与溢出效应研究——基于全国1809个县的证据[J]. 南京农业大学学报(社会科学版), 2024, 24(2): 136-147.",
    "[9] 丛海彬, 黄萍, 邹德玲, 等. 基于创业与就业视角长三角县域农村电商对农民增收的影响[J]. 经济地理, 2024, 44(12): 53-61.",
    "[10] 张勋, 万广华, 吴海涛. 缩小数字鸿沟:中国特色数字金融发展[J]. 中国社会科学, 2021(8): 35-51.",
    "[11] 周亚虹, 邱子迅, 姜帅帅, 等. 数字经济发展与农村共同富裕:电子商务与数字金融协同视角[J]. 经济研究, 2024, 59(7): 54-71.",
    "[12] 郭峰, 王靖一, 王芳, 等. 测度中国数字普惠金融发展:指数编制与空间特征[J]. 经济学(季刊), 2020, 19(4): 1401-1418.",
]
refs_txt = "\n".join(refs)
refs_path = os.path.join(OUT, "参考文献_12篇.txt")
with open(refs_path, "w", encoding="utf-8") as f:
    f.write("参考文献（GB/T 7714 格式，共 12 篇）\n")
    f.write("=" * 60 + "\n\n")
    f.write(refs_txt + "\n")
print(f"[refs] 已生成 {refs_path}")

# ============ 2. 学术风格系数图 ============
# 图1: 农户级基准回归核心系数（X、M 各变量）
fig, axes = plt.subplots(1, 2, figsize=(12, 4.5), dpi=150)

# --- 左图：农户级核心变量系数 ---
vars1 = ["4G使用", "4G/5G手机数", "网络交易", "网店数量"]
coef1 = [0.2360, 0.2196, 0.6055, 0.2158]
se1   = [0.0704, 0.0170, 0.1031, 0.1675]
sig1  = ["***", "***", "***", ""]   # 星号标注

ypos = range(len(vars1))[::-1]
ax = axes[0]
for i, (c, s, sig) in enumerate(zip(coef1, se1, sig1)):
    color = "black" if sig else "gray"
    ax.errorbar(c, ypos[i], xerr=s*1.96, fmt="o", color=color,
                markersize=7, capsize=4, ecolor=color, elinewidth=1.2)
    ax.text(c + s*1.96 + 0.02, ypos[i], f"{c:.3f}{sig}", va="center",
            fontsize=9, color=color)
ax.axvline(0, color="black", lw=0.8)
ax.set_yticks(list(ypos))
ax.set_yticklabels(vars1, fontsize=10)
ax.set_xlabel("回归系数（95% 置信区间）", fontsize=10)
ax.set_title("农户级：数字经济与农村电商的增收效应", fontsize=11)
ax.set_ylim(-0.6, 3.6)
ax.grid(axis="x", linestyle="--", alpha=0.3)

# --- 右图：村级 + 县域核心系数 ---
vars2 = ["村级宽带率", "村级有网店", "县域数字指数", "老区×数字交互"]
coef2 = [0.2959, 0.2096, -0.0116, 0.0550]
se2   = [0.0926, 0.0801, 0.0058, 0.0126]
sig2  = ["***", "***", "**", "***"]

ypos2 = range(len(vars2))[::-1]
ax = axes[1]
for i, (c, s, sig) in enumerate(zip(coef2, se2, sig2)):
    color = "black" if sig else "gray"
    ax.errorbar(c, ypos2[i], xerr=s*1.96, fmt="o", color=color,
                markersize=7, capsize=4, ecolor=color, elinewidth=1.2)
    ax.text(c + s*1.96 + 0.02, ypos2[i], f"{c:.4f}{sig}", va="center",
            fontsize=9, color=color)
ax.axvline(0, color="black", lw=0.8)
ax.set_yticks(list(ypos2))
ax.set_yticklabels(vars2, fontsize=10)
ax.set_xlabel("回归系数（95% 置信区间）", fontsize=10)
ax.set_title("村级与县域：核心变量系数", fontsize=11)
ax.set_ylim(-0.6, 3.6)
ax.grid(axis="x", linestyle="--", alpha=0.3)

plt.tight_layout()
fig1_path = os.path.join(OUT, "系数图_基准回归.png")
fig.savefig(fig1_path, dpi=150, bbox_inches="tight")
plt.close(fig)
print(f"[fig1] 已生成 {fig1_path}")

# ============ 3. 三线表（文本版，可复制进 Word） ============
def three_line(title, header, rows, note):
    col_w = 12
    sep = " " * 2
    lines = []
    lines.append(title)
    lines.append("-" * 80)
    lines.append(sep.join(f"{h:<{col_w}}" for h in header))
    lines.append("-" * 80)
    for r in rows:
        lines.append(sep.join(f"{c:<{col_w}}" for c in r))
    lines.append("-" * 80)
    lines.append(note)
    lines.append("")
    return "\n".join(lines)

tab_hh = three_line(
    "表1  农户级基准回归结果（被解释变量：农户年收入对数）",
    ["变量", "(1) 仅X", "(2) 仅M", "(3) X+M", "(4) 全模型"],
    [
        ["4G使用", "0.2360***", "", "0.2182***", "0.5412***"],
        ["", "(0.0704)", "", "(0.0690)", "(0.0631)"],
        ["4G/5G手机数", "0.2196***", "", "0.2144***", ""],
        ["", "(0.0170)", "", "(0.0167)", ""],
        ["网络交易", "", "0.6055***", "0.4902***", "0.5730***"],
        ["", "", "(0.1031)", "(0.0970)", "(0.0865)"],
        ["网店数量", "", "0.2158", "0.2164", ""],
        ["", "", "(0.1675)", "(0.1757)", ""],
        ["电商服务站", "", "", "", "-0.1488**"],
        ["", "", "", "", "(0.0661)"],
        ["村级宽带率", "", "", "", "0.3526***"],
        ["", "", "", "", "(0.0777)"],
        ["村级有网店", "", "", "", "0.0964"],
        ["", "", "", "", "(0.0675)"],
        ["控制变量", "是", "是", "是", "是"],
        ["样本量 N", "15096", "15183", "15096", "14822"],
        ["R²", "0.135", "0.058", "0.152", "0.105"],
    ],
    "注：括号内为村级聚类稳健标准误；*、**、*** 分别表示在 10%、5%、1% 水平上显著。",
)

tab_vil = three_line(
    "表2  村级截面回归结果（被解释变量：村级人均收入对数）",
    ["变量", "(1) 仅M", "(2) 仅X", "(3) X+M", "(4) 全模型"],
    [
        ["电商服务站", "0.0106", "", "-0.0046", "-0.0429"],
        ["", "(0.0833)", "", "(0.0810)", "(0.0766)"],
        ["宽带率", "", "0.3799***", "0.3806***", "0.2959***"],
        ["", "", "(0.0913)", "(0.0883)", "(0.0926)"],
        ["有网店", "", "", "", "0.2096***"],
        ["", "", "", "", "(0.0801)"],
        ["距县城距离", "", "-0.0091*", "-0.0091*", "-0.0058"],
        ["", "", "(0.0049)", "(0.0049)", "(0.0052)"],
        ["样本量 N", "303", "296", "296", "296"],
        ["R²", "0.000", "0.088", "0.088", "0.134"],
    ],
    "注：括号内为稳健标准误；*、**、*** 分别表示在 10%、5%、1% 水平上显著。",
)

tab_county = three_line(
    "表3  县域面板双向固定效应回归结果（被解释变量：农村居民人均收入对数）",
    ["变量", "(1) 仅数字经济", "(2) +财政", "(3) 老区异质性"],
    [
        ["数字指数", "-0.0089*", "0.0018", "-0.0116**"],
        ["", "(0.0051)", "(0.0048)", "(0.0058)"],
        ["老区×数字", "", "", "0.0550***"],
        ["", "", "", "(0.0126)"],
        ["人均GDP对数", "0.0711***", "0.0623***", "0.0722***"],
        ["", "(0.0134)", "(0.0133)", "(0.0127)"],
        ["财政收入", "", "-0.0000***", ""],
        ["县固定效应", "是", "是", "是"],
        ["年份固定效应", "是", "是", "是"],
        ["样本量 N", "5984", "5983", "5984"],
        ["R²_within", "0.135", "0.105", "0.151"],
    ],
    "注：标准误聚类到县级；老区身份为不随时间变量，仅通过交互项识别。",
)

tab_mech = three_line(
    "表4  中介效应与收入结构机制检验",
    ["路径/变量", "系数", "标准误", "p值", "结论"],
    [
        ["a路径 X→M（4G→网络交易）", "0.0323", "", "0.0002", "显著"],
        ["b路径 M→Y（网络交易→收入）", "0.5743", "", "0.0000", "显著"],
        ["c'路径 X→Y（控制M）", "0.2177", "", "0.0016", "显著"],
        ["间接效应 a×b", "0.0185", "", "", "中介占比7.9%"],
        ["网络交易→工资性收入占比", "-0.2986", "", "0.0000", "显著负"],
        ["宽带率→经营性收入占比", "-0.2460", "", "0.0289", "显著负"],
    ],
    "注：中介效应检验为逐步回归法（Baron & Kenny），可进一步用 Sobel/Bootstrap 稳健化。",
)

all_tabs = "\n\n".join([tab_hh, tab_vil, tab_county, tab_mech])
tab_path = os.path.join(OUT, "学术三线表_结果汇总.txt")
with open(tab_path, "w", encoding="utf-8") as f:
    f.write(all_tabs + "\n")
print(f"[tabs] 已生成 {tab_path}")

print("\n[完成] 参考文献 + 三线表 + 系数图 全部生成完毕")
