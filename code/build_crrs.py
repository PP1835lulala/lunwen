"""
CRRS 微观数据处理脚本
============================
数据源: 中国乡村振兴综合调查（CRRS）2020 第一期
框架:  X(数字经济发展) -> M(农村电商) -> Y(农民收入)

产出:
  1. village_level.dta   村级数据集（X/M 变量 + 村级Y）
  2. household_level.dta 农户级数据集（X/M 下放到户 + 农户Y，含收入分解）
"""
import pyreadstat
import pandas as pd
import numpy as np
import os, sys
sys.stdout.reconfigure(encoding='utf-8')

BASE = r"D:\ai\中国乡村振兴综合调查（CRRS)数据"
OUTDIR = r"C:\Users\Zpphz\Desktop\新建文件夹\output"
os.makedirs(OUTDIR, exist_ok=True)
log = []

MISSING_CODES = [9999, 99999, 999999, 9999.0, 99999.0]

def clean_numeric(s, upper=None):
    s = pd.to_numeric(s, errors='coerce')
    s = s.replace(MISSING_CODES, np.nan)
    if upper:
        s = s.where(s <= upper)
    return s

# ============ 1. 村庄数据 ============
vz, vzm = pyreadstat.read_dta(os.path.join(BASE, "村庄", "zongbiao.dta"))
log.append(f"村庄总表: {vz.shape}")

# ---- 村级变量 ----
v = pd.DataFrame()
v['village_id'] = vz['varID'].astype(str)

# Y（村级）
v['v_income'] = clean_numeric(vz['var1_2'])           # 2019人均可支配收入(元)
v['ln_v_income'] = np.log(v['v_income'].where(v['v_income'] > 0))

# M（农村电商）
v['m_estation'] = clean_numeric(vz['var5_16'])        # 是否有电商服务站(1有/2无)
v['m_estation'] = (v['m_estation'] == 1).astype(float)  # 转为0/1
v['m_onlineshop'] = clean_numeric(vz['var5_12'])      # 是否有农户经营网店(1/2)
v['m_onlineshop'] = (v['m_onlineshop'] == 1).astype(float)
v['m_shop_count'] = clean_numeric(vz['var5_13'])      # 经营网店农户数
v['m_eshop_ratio'] = clean_numeric(vz['var5_15'])     # 电商销售占比(%)
v['m_ecom_households'] = clean_numeric(vz['var2_9'])  # 本村电商户数

# X（数字经济基础设施）
v['x_broadband_hh'] = clean_numeric(vz['var6_6'])     # 已连宽带户数
v['x_express_home'] = clean_numeric(vz['var6_7'])     # 快递到户(1到户/2部分/3不能)
v['x_express_point'] = clean_numeric(vz['var6_8'])    # 快递提货点(1有/2无)
v['x_wechat_group'] = clean_numeric(vz['var6_9'])     # 全村微信群(1有/2无)
v['x_wechat_group'] = (v['x_wechat_group'] == 1).astype(float)
v['x_dist_county'] = clean_numeric(vz['var1_5'])      # 距县政府距离(公里)
v['x_dist_town'] = clean_numeric(vz['var1_4'])        # 距乡镇政府距离(公里)

# 控制变量（村级）
v['c_pop_hukou'] = clean_numeric(vz['var2_12'])       # 户籍人口
v['c_pop_resident'] = clean_numeric(vz['var2_13'])    # 常住人口
v['c_poor_village'] = clean_numeric(vz['var1_14'])    # 是否贫困村(1/2)
v['c_poor_village'] = (v['c_poor_village'] == 1).astype(float)
v['c_terrain'] = clean_numeric(vz['var1_1'])          # 地势
v['c_suburb'] = clean_numeric(vz['var1_3'])           # 是否城市郊区

# 宽带普及率 = 宽带户数 / 户籍户数（var2_1总户数）
v['c_total_hh'] = clean_numeric(vz['var2_1'])         # 总户数
v['x_broadband_rate'] = v['x_broadband_hh'] / v['c_total_hh']

log.append(f"村庄有效样本: {len(v)}")

# ============ 2. 农户数据 ============
hz, hzm = pyreadstat.read_dta(os.path.join(BASE, "农户", "zongbiao.dta"))
log.append(f"农户总表: {hz.shape}")

h = pd.DataFrame()
h['village_id'] = hz['varID'].astype(str)      # 问卷编码(村)
h['member_id'] = hz['var1_1']                  # 成员编号
h['is_hh_head'] = (hz['var1_2'] == 1).astype(float) if 'var1_2' in hz.columns else np.nan  # 是否户主

# Y（农户收入，元）
h['inc_plant'] = clean_numeric(hz['var17_1'])       # 种植业纯收入
h['inc_breed'] = clean_numeric(hz['var17_5'])       # 养殖业纯收入
h['inc_forest'] = clean_numeric(hz['var17_8'])      # 林果业纯收入
h['inc_fishery'] = clean_numeric(hz['var17_11'])    # 渔业纯收入
h['inc_nonfarm'] = clean_numeric(hz['var17_12'])    # 非农经营收入
h['inc_wage'] = clean_numeric(hz['var17_15'])       # 工资性收入
h['inc_property'] = clean_numeric(hz['var17_16'])   # 财产性收入
h['inc_transfer'] = clean_numeric(hz['var17_21_2']) # 转移性收入
h['inc_total'] = clean_numeric(hz['var17_32_1'])    # 年收入总额

# 收入结构
h['operating_inc'] = h['inc_plant'].fillna(0)+h['inc_breed'].fillna(0)+h['inc_forest'].fillna(0)+h['inc_fishery'].fillna(0)+h['inc_nonfarm'].fillna(0)
h['wage_ratio'] = h['inc_wage'] / h['inc_total']
h['operating_ratio'] = h['operating_inc'] / h['inc_total']
h['transfer_ratio'] = h['inc_transfer'] / h['inc_total']

# X（农户数字应用）
h['x_device'] = clean_numeric(hz['var8_1'])          # 上网设备
h['x_4g_phones'] = clean_numeric(hz['var8_2'])       # 4G/5G手机数
h['x_use_4g'] = clean_numeric(hz['var8_3'])          # 是否使用4G/5G
h['x_use_4g'] = (h['x_use_4g'] == 1).astype(float)
h['x_net_quality'] = clean_numeric(hz['var8_7'])     # 网络条件
h['x_online_trade'] = clean_numeric(hz['var8_19'])   # 是否网络交易(1/2)

# M（农户电商参与）
h['m_online_trade'] = (h['x_online_trade'] == 1).astype(float)
h['m_first_sale_year'] = clean_numeric(hz['var8_22'])# 首次网销年份
h['m_shop_num'] = clean_numeric(hz['var8_24'])       # 网店数量
h['m_sales_amount'] = clean_numeric(hz['var8_25'])   # 网络销售额(万元)
h['m_etrain'] = clean_numeric(hz['var8_31'])         # 是否接受电商培训
h['m_etrain'] = (h['m_etrain'] == 1).astype(float)

# 户主/个体控制变量（答卷人）
h['c_age'] = clean_numeric(hz['var20_2'])            # 年龄
h['c_gender'] = clean_numeric(hz['var1_4'])          # 性别
h['c_edu'] = clean_numeric(hz['var1_8'])             # 受教育程度

log.append(f"农户有效样本: {len(h)}")

# ============ 3. 合并：村级变量下放到农户 ============
hh = h.merge(v, on='village_id', how='left', suffixes=('', '_v'))
log.append(f"合并后农户样本: {len(hh)}")

# 人均收入（用家庭人口近似，需成员数——这里用收入总额本身做Y，人均化留给后续按户汇总）
hh['ln_inc_total'] = np.log(hh['inc_total'].where(hh['inc_total'] > 0))

# ============ 4. 输出 ============
v.to_csv(os.path.join(OUTDIR, 'crrs_village_level.csv'), index=False, encoding='utf-8-sig')
hh.to_csv(os.path.join(OUTDIR, 'crrs_household_level.csv'), index=False, encoding='utf-8-sig')
try:
    pyreadstat.write_dta(v, os.path.join(OUTDIR, 'crrs_village_level.dta'))
    pyreadstat.write_dta(hh, os.path.join(OUTDIR, 'crrs_household_level.dta'))
    log.append("DTA 已输出")
except Exception as e:
    log.append(f"DTA跳过: {e}")

# ============ 5. 描述统计 ============
log.append("\n=== 村级变量描述统计 ===")
for c in ['v_income','ln_v_income','m_estation','m_onlineshop','m_shop_count','m_ecom_households',
          'x_broadband_hh','x_broadband_rate','x_dist_county']:
    s = v[c]
    log.append(f"{c:<22} N={s.notna().sum():>4} mean={s.mean():>12.2f} sd={s.std():>10.2f}")

log.append("\n=== 农户变量描述统计 ===")
for c in ['inc_total','ln_inc_total','inc_wage','wage_ratio','operating_ratio',
          'x_4g_phones','x_use_4g','m_online_trade','m_shop_num','m_sales_amount']:
    s = hh[c]
    log.append(f"{c:<22} N={s.notna().sum():>6} mean={s.mean():>12.2f} sd={s.std():>10.2f}")

with open(os.path.join(OUTDIR, 'crrs_log.txt'), 'w', encoding='utf-8') as fh:
    fh.write("\n".join(log))
print("DONE")
