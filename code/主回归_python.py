# -*- coding: utf-8 -*-
"""
X-M-Y 主回归 Python 脚本
研究框架：X（数字经济发展）→ M（农村电商）→ Y（农民收入）
数据：CRRS 2020 微观（村/户） + C07 县域面板（2000-2024）

依赖：pandas, numpy, statsmodels, linearmodels
安装：pip install pandas numpy statsmodels linearmodels

运行：python 主回归_python.py
输出：output/regression_results/ 下的回归结果文本 + CSV
"""
import os
import numpy as np
import pandas as pd
import statsmodels.api as sm
from statsmodels.formula.api import ols
import warnings
warnings.filterwarnings("ignore")

ROOT = r"C:\Users\Zpphz\Desktop\新建文件夹"
OUT = os.path.join(ROOT, "output")
RES = os.path.join(OUT, "regression_results")
os.makedirs(RES, exist_ok=True)

log_lines = []

def log(msg=""):
    print(msg)
    log_lines.append(str(msg))

def save_tab(name, text):
    with open(os.path.join(RES, name), "w", encoding="utf-8") as f:
        f.write(text)

def fmt_stars(p):
    if p < 0.01: return "***"
    if p < 0.05: return "**"
    if p < 0.10: return "*"
    return ""

#==============================================================================*
#  第一部分：村级截面回归（306 村）
#==============================================================================*
log("=" * 70)
log("第一部分：村级截面回归（306 村）")
log("=" * 70)

vil = pd.read_csv(os.path.join(OUT, "crrs_village_level.csv"))

# 描述性统计
desc_vil = vil[["ln_v_income","m_estation","m_onlineshop","m_eshop_ratio",
                "x_broadband_rate","x_express_home","x_wechat_group","x_dist_county",
                "c_pop_resident","c_poor_village","c_terrain","c_suburb"]].describe().T
desc_vil.to_csv(os.path.join(RES, "tab_village_desc.csv"), encoding="utf-8-sig")
log("村级描述性统计已保存 tab_village_desc.csv")

# 主回归（OLS，稳健标准误）
def ols_robust(df, y, X_vars):
    X = sm.add_constant(df[X_vars])
    yv = df[y]
    model = sm.OLS(yv, X, missing="drop").fit(cov_type="HC1")
    return model

Xv = ["m_estation","m_onlineshop","x_broadband_rate","x_express_home",
      "x_dist_county","c_pop_resident","c_poor_village","c_terrain","c_suburb"]

specs = [
    ("(1) 仅M",      ["m_estation"]),
    ("(2) 仅X",      ["x_broadband_rate","x_dist_county"]),
    ("(3) X+M",      ["m_estation","x_broadband_rate","x_dist_county"]),
    ("(4) 全模型",   Xv),
]

village_result = []
for label, xv in specs:
    m = ols_robust(vil, "ln_v_income", xv)
    village_result.append((label, m))
    log(f"\n{label}: N={int(m.nobs)}, R2={m.rsquared:.3f}")
    for v in xv:
        coef = m.params[v]; se = m.bse[v]; p = m.pvalues[v]
        log(f"  {v:20s} coef={coef:8.4f}  se={se:8.4f}  p={p:.4f} {fmt_stars(p)}")

# 导出村级结果表
rows = []
for label, m in village_result:
    row = {"模型": label, "N": int(m.nobs), "R2": round(m.rsquared,3)}
    for v in Xv:
        if v in m.params:
            row[v] = f"{m.params[v]:.4f}{fmt_stars(m.pvalues[v])}"
            row[v+"_se"] = f"({m.bse[v]:.4f})"
    rows.append(row)
pd.DataFrame(rows).to_csv(os.path.join(RES, "tab_village_main.csv"), encoding="utf-8-sig", index=False)
log("\n村级主回归结果已保存 tab_village_main.csv")

#==============================================================================*
#  第二部分：农户级回归（15922 户，村级聚类标准误）
#==============================================================================*
log("\n" + "=" * 70)
log("第二部分：农户级回归（村级聚类标准误）")
log("=" * 70)

hh = pd.read_csv(os.path.join(OUT, "crrs_household_level.csv"))
vil = pd.read_csv(os.path.join(OUT, "crrs_village_level.csv"))

# 修复1：网店数量、销售额的缺失应视为 0（无网店/无销售额），而非缺失
for _c in ["m_shop_num", "m_sales_amount"]:
    if _c in hh.columns:
        hh[_c] = hh[_c].fillna(0)

# 修复2：农户表 village_id 是 10 位（村8位+户2位），村表是 8 位。
# 提取前 8 位作为村级匹配键，join 村级 X/M 变量
hh["village_id"] = hh["village_id"].astype(str).str.zfill(10)
hh["village_id_8"] = hh["village_id"].str[:8]
vil["village_id"] = vil["village_id"].astype(str).str.zfill(8)

# 先删除农户表里原本的（空的）村级变量列，避免列名冲突
vil_cols_to_join = ["m_estation","m_onlineshop","m_shop_count",
                    "m_eshop_ratio","m_ecom_households","x_broadband_hh","x_express_home",
                    "x_express_point","x_wechat_group","x_dist_county","x_dist_town",
                    "c_pop_hukou","c_pop_resident","c_poor_village","c_terrain","c_suburb",
                    "c_total_hh","x_broadband_rate","ln_v_income"]
vil_cols_to_join = [c for c in vil_cols_to_join if c in vil.columns]
for _c in vil_cols_to_join:
    if _c in hh.columns:
        hh = hh.drop(columns=[_c])

# join（用 8 位村ID匹配）
hh = hh.merge(vil[["village_id"] + vil_cols_to_join],
              left_on="village_id_8", right_on="village_id",
              how="left", suffixes=("", "_v"))

# 合并后，用 8 位村ID作为聚类键
hh["village_id"] = hh["village_id_8"]
if "village_id_v" in hh.columns:
    hh = hh.drop(columns=["village_id_v"])

log(f"农户表 join 村表后: 村级变量 m_estation 非缺失 = {hh['m_estation'].notna().sum()}/{len(hh)}")

# 描述性统计
desc_hh = hh[["ln_inc_total","inc_total","wage_ratio","operating_ratio",
              "x_use_4g","x_4g_phones","m_online_trade","m_shop_num",
              "c_age","c_gender","c_edu"]].describe().T
desc_hh.to_csv(os.path.join(RES, "tab_hh_desc.csv"), encoding="utf-8-sig")
log("农户级描述性统计已保存 tab_hh_desc.csv")

def ols_cluster(df, y, X_vars, cluster_col="village_id"):
    # 先手动对齐缺失值，确保 cluster 分组与回归样本一一对应
    cols = [y] + X_vars + [cluster_col]
    sub = df[cols].dropna()
    X = sm.add_constant(sub[X_vars])
    yv = sub[y]
    groups = sub[cluster_col].astype(str).values
    model = sm.OLS(yv, X).fit(cov_type="cluster", cov_kwds={"groups": groups})
    return model

hh_specs = [
    ("(1) 仅X(农户数字)", ["x_use_4g","x_4g_phones","c_age","c_gender","c_edu"]),
    ("(2) 仅M(网络交易)", ["m_online_trade","m_shop_num","c_age","c_gender","c_edu"]),
    ("(3) X+M",            ["x_use_4g","x_4g_phones","m_online_trade","m_shop_num","c_age","c_gender","c_edu"]),
    ("(4) 全模型",          ["x_use_4g","m_online_trade","m_estation","x_broadband_rate","m_onlineshop","x_dist_county","c_age","c_gender","c_edu","c_pop_resident","c_poor_village"]),
]

hh_result = []
all_hh_vars = ["x_use_4g","x_4g_phones","m_online_trade","m_shop_num","m_estation",
               "x_broadband_rate","m_onlineshop","x_dist_county","c_age","c_gender","c_edu",
               "c_pop_resident","c_poor_village"]

for label, xv in hh_specs:
    m = ols_cluster(hh, "ln_inc_total", xv)
    hh_result.append((label, m))
    log(f"\n{label}: N={int(m.nobs)}, R2={m.rsquared:.3f}")
    for v in xv:
        coef = m.params[v]; se = m.bse[v]; p = m.pvalues[v]
        log(f"  {v:20s} coef={coef:8.4f}  se={se:8.4f}  p={p:.4f} {fmt_stars(p)}")

rows = []
for label, m in hh_result:
    row = {"模型": label, "N": int(m.nobs), "R2": round(m.rsquared,3)}
    for v in all_hh_vars:
        if v in m.params:
            row[v] = f"{m.params[v]:.4f}{fmt_stars(m.pvalues[v])}"
            row[v+"_se"] = f"({m.bse[v]:.4f})"
    rows.append(row)
pd.DataFrame(rows).to_csv(os.path.join(RES, "tab_hh_main.csv"), encoding="utf-8-sig", index=False)
log("\n农户级主回归结果已保存 tab_hh_main.csv")

#==============================================================================*
#  中介效应检验：X → M → Y
#==============================================================================*
log("\n" + "=" * 70)
log("中介效应检验：X(数字应用) → M(网络交易) → Y(收入)")
log("=" * 70)

# a 路径：X → M
m_a = ols_cluster(hh, "m_online_trade", ["x_use_4g","x_4g_phones","c_age","c_gender","c_edu"])
log(f"\na路径 (X→M): x_use_4g coef={m_a.params['x_use_4g']:.4f} p={m_a.pvalues['x_use_4g']:.4f}")

# b 路径 + c' 路径：X, M → Y
m_bc = ols_cluster(hh, "ln_inc_total", ["x_use_4g","m_online_trade","x_4g_phones","c_age","c_gender","c_edu"])
log(f"b路径 (M→Y, 控制X): m_online_trade coef={m_bc.params['m_online_trade']:.4f} p={m_bc.pvalues['m_online_trade']:.4f}")
log(f"c'路径 (X→Y, 控制M): x_use_4g coef={m_bc.params['x_use_4g']:.4f} p={m_bc.pvalues['x_use_4g']:.4f}")

# 总效应 c（不控制 M）
m_c = ols_cluster(hh, "ln_inc_total", ["x_use_4g","x_4g_phones","c_age","c_gender","c_edu"])
a = m_a.params["x_use_4g"]; b = m_bc.params["m_online_trade"]; c = m_c.params["x_use_4g"]
indirect = a * b
log(f"\n总效应 c = {c:.4f}")
log(f"直接效应 c' = {m_bc.params['x_use_4g']:.4f}")
log(f"间接效应 a*b = {a:.4f} * {b:.4f} = {indirect:.4f}")
log(f"中介占比 = {indirect/c*100:.1f}%")

# 机制检验：收入结构
log("\n" + "=" * 70)
log("机制检验：收入结构")
log("=" * 70)
for yvar, ylabel in [("wage_ratio","工资性收入占比"), ("operating_ratio","经营性收入占比")]:
    m = ols_cluster(hh, yvar, ["x_use_4g","m_online_trade","m_estation","x_broadband_rate","c_age","c_gender","c_edu"])
    log(f"\n{ylabel}: N={int(m.nobs)}, R2={m.rsquared:.3f}")
    for v in ["x_use_4g","m_online_trade","m_estation","x_broadband_rate"]:
        log(f"  {v:20s} coef={m.params[v]:8.4f}  p={m.pvalues[v]:.4f} {fmt_stars(m.pvalues[v])}")

#==============================================================================*
#  第三部分：县域面板（双向固定效应 + 老区异质性）
#==============================================================================*
log("\n" + "=" * 70)
log("第三部分：县域面板回归（2000-2024，双向固定效应）")
log("=" * 70)

try:
    from linearmodels.panel import PanelOLS
    county = pd.read_csv(os.path.join(OUT, "county_panel_2000_2024_含老区标记.csv"),
                         dtype={"county_code": str})
    county = county.set_index(["county_code","year"])

    # 双向固定效应（实体+时间）
    def fe_reg(df, y, X_vars):
        sub = df[[y] + X_vars].dropna()
        mod = PanelOLS(sub[y], sm.add_constant(sub[X_vars]),
                       entity_effects=True, time_effects=True)
        res = mod.fit(cov_type="clustered", cluster_entity=True)
        return res

    specs = [
        ("(1) 仅数字经济", ["digital_index","ln_gdp_percapita"]),
        ("(2) +财政",      ["digital_index","ln_gdp_percapita","fiscal_revenue"]),
    ]
    for label, xv in specs:
        r = fe_reg(county, "ln_rural_income", xv)
        log(f"\n{label}: N={int(r.nobs)}, R2_within={r.rsquared_within:.3f}")
        for v in xv:
            coef = r.params[v]; se = r.std_errors[v]; p = r.pvalues[v]
            log(f"  {v:20s} coef={coef:8.4f}  se={se:8.4f}  p={p:.4f} {fmt_stars(p)}")

    # 老区异质性：交互项（is_old_rev_base 不随时间变，被 FE 吸收，只留交互项）
    county2 = county.copy()
    county2["old_digital"] = county2["is_old_rev_base"] * county2["digital_index"]
    r3 = fe_reg(county2, "ln_rural_income",
                ["digital_index","old_digital","ln_gdp_percapita"])
    log(f"\n(3) 老区异质性(交互项): N={int(r3.nobs)}, R2_within={r3.rsquared_within:.3f}")
    for v in ["digital_index","old_digital","ln_gdp_percapita"]:
        coef = r3.params[v]; se = r3.std_errors[v]; p = r3.pvalues[v]
        log(f"  {v:20s} coef={coef:8.4f}  se={se:8.4f}  p={p:.4f} {fmt_stars(p)}")

    # 老区 vs 非老区分样本
    log("\n分样本（老区 vs 非老区）:")
    for g, label in [(1,"老区县"), (0,"非老区县")]:
        sub = county[county["is_old_rev_base"]==g]
        if len(sub) > 1000:
            r = fe_reg(sub, "ln_rural_income", ["digital_index","ln_gdp_percapita"])
            log(f"  {label}: N={int(r.nobs)}, digital_index coef={r.params['digital_index']:.4f} p={r.pvalues['digital_index']:.4f}")

except ImportError:
    log("\n[提示] 未安装 linearmodels，跳过县域面板回归。安装：pip install linearmodels")

#==============================================================================*
#  保存日志
#==============================================================================*
save_tab("回归结果_log.txt", "\n".join(log_lines))
log("\n" + "=" * 70)
log("全部回归完成，结果已保存到 output/regression_results/")
