"""
县域面板数据处理脚本 v2
============================
修正: X 变量（移动电话、宽带）在"原始数据"缺失率高达80%+，
      改用"线性插值"sheet（学界最常用插值）补全数字经济核心变量。
数据源: C07 中国县域数据库（2000-2024年）
"""
import openpyxl
import pandas as pd
import numpy as np
import os, sys
sys.stdout.reconfigure(encoding='utf-8')

SRC = r"D:\ai\C07 中国县域数据库（2000-2024年）\中国县域数据库v202603修复版（2000-2024年）.xlsx"
OUTDIR = r"C:\Users\Zpphz\Desktop\新建文件夹\output"
os.makedirs(OUTDIR, exist_ok=True)
log = []

def read_sheet(sheetname):
    wb = openpyxl.load_workbook(SRC, read_only=True, data_only=True)
    ws = wb[sheetname]
    rows = ws.iter_rows(values_only=True)
    header = next(rows)
    cols = [str(h).strip() if h is not None else f"c{i}" for i, h in enumerate(header)]
    data = [r for r in rows if r[0] is not None]
    wb.close()
    return pd.DataFrame(data, columns=cols)

# 原始数据（Y 收入、控制变量用原始，保证真实）
df_raw = read_sheet('原始数据')
log.append(f"原始数据行数: {len(df_raw)}")

# 线性插值（X 数字经济变量用插值版，保证覆盖）
df_int = read_sheet('线性插值')
log.append(f"线性插值行数: {len(df_int)}")

# 关键变量名
RAW_KEY = {
    '区县代码': 'county_code', '年份': 'year',
    '省份': 'province', '城市': 'city', '区县': 'county', '所属地域': 'region',
    '农村居民人均可支配收入(元)': 'rural_income',
    '地区生产总值(万元)': 'gdp',
    '人均地区生产总值(元/人)': 'gdp_percapita',
    '年末总人口(万人)': 'pop_total',
    '地方财政一般预算支出(万元)': 'fiscal_expenditure',
    '地方财政一般预算收入(万元)': 'fiscal_revenue',
    '社会消费品零售总额(万元)': 'retail_total',
    '农林牧渔业总产值(万元)': 'agri_output',
    '粮食总产量(吨)': 'grain_output',
}
INT_KEY = {
    '区县代码': 'county_code', '年份': 'year',
    '移动电话用户数(户)': 'mobile_users',
    '宽带接入用户数(户)': 'broadband_users',
    '固定电话用户(户)': 'landline_users',
    '年末总人口(万人)': 'pop_total_int',
}

def pick(df, keymap):
    out = {}
    for cn in df.columns:
        for k, newname in keymap.items():
            if k == cn:
                out[newname] = df[cn]
    return pd.DataFrame(out)

df_raw_sel = pick(df_raw, RAW_KEY)
df_int_sel = pick(df_int, INT_KEY)

# 合并
df = df_raw_sel.merge(df_int_sel, on=['county_code', 'year'], how='left')
log.append(f"合并后行数: {len(df)}")

# 类型转换
for c in ['rural_income','gdp','gdp_percapita','pop_total','fiscal_expenditure',
          'fiscal_revenue','retail_total','agri_output','grain_output',
          'mobile_users','broadband_users','landline_users','pop_total_int']:
    df[c] = pd.to_numeric(df[c], errors='coerce')
df['year'] = pd.to_numeric(df['year'], errors='coerce')
df['county_code'] = df['county_code'].astype(str).str.zfill(6)

# 核心变量构造
df['ln_rural_income'] = np.log(df['rural_income'].where(df['rural_income'] > 0))
df['ln_gdp_percapita'] = np.log(df['gdp_percapita'].where(df['gdp_percapita'] > 0))

# 人口口径：优先原始 pop_total，缺失用插值版
df['pop_total'] = df['pop_total'].fillna(df['pop_total_int'])
df['mobile_per_10k'] = df['mobile_users'] / df['pop_total']   # 户/万人
df['broadband_per_10k'] = df['broadband_users'] / df['pop_total']

# 数字经济综合指数（X）：移动电话普及率 + 宽带普及率 标准化后平均（简化熵权，供快速用）
for c in ['mobile_per_10k', 'broadband_per_10k']:
    mu, sd = df[c].mean(), df[c].std()
    df[c + '_z'] = (df[c] - mu) / sd
df['digital_index'] = df[['mobile_per_10k_z', 'broadband_per_10k_z']].mean(axis=1)

df['is_old_rev_base'] = 0  # 占位，待 546 县名单精确匹配

final_cols = ['county_code','county','province','city','region','year',
              'rural_income','ln_rural_income',
              'mobile_users','broadband_users','landline_users',
              'mobile_per_10k','broadband_per_10k','digital_index',
              'gdp','gdp_percapita','ln_gdp_percapita',
              'pop_total','fiscal_revenue','fiscal_expenditure',
              'retail_total','agri_output','grain_output','is_old_rev_base']
df_out = df[final_cols].sort_values(['county_code','year'])

out_csv = os.path.join(OUTDIR, 'county_panel_2000_2024.csv')
df_out.to_csv(out_csv, index=False, encoding='utf-8-sig')
try:
    import pyreadstat
    pyreadstat.write_dta(df_out, os.path.join(OUTDIR, 'county_panel_2000_2024.dta'))
except Exception as e:
    log.append(f"DTA跳过: {e}")

# 描述统计
log.append("\n=== 关键变量描述统计（2014-2021）===")
win = df_out[(df_out['year']>=2014) & (df_out['year']<=2021)]
for c in ['rural_income','ln_rural_income','mobile_per_10k','broadband_per_10k','digital_index','gdp_percapita']:
    s = win[c]
    log.append(f"{c:<20} N={s.notna().sum():>6} mean={s.mean():>12.2f} sd={s.std():>10.2f}")

log.append("\n=== 缺失率（2014-2021）===")
for c in ['rural_income','mobile_users','broadband_users','gdp','pop_total']:
    r = win[c].isna().mean()
    log.append(f"{c:<24} 缺失 {r*100:.1f}%")

with open(os.path.join(OUTDIR, 'county_panel_log.txt'), 'w', encoding='utf-8') as fh:
    fh.write("\n".join(log))
print("DONE")
