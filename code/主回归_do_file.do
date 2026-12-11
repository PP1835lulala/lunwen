*==============================================================================*
*  X-M-Y 主回归 do-file
*  研究框架：X（数字经济发展）→ M（农村电商）→ Y（农民收入）
*  数据：CRRS 2020 微观（村/户） + C07 县域面板（2000-2024）
*  论文依据：程竹(2026) + 宋嘉豪(2026)
*  生成日期：2026-12-11
*==============================================================================*

clear all
set more off
set matsize 11000

*---- 工作目录（请按需修改）----
global root "C:/Users/Zpphz/Desktop/新建文件夹/output"
cd "$root"

*==============================================================================*
*  第一部分：村级截面回归（306 村）——主回归
*==============================================================================*

import delimited "$root/crrs_village_level.csv", clear varnames(1)

*---- 描述性统计 ----
estpost summarize ln_v_income m_estation m_onlineshop m_eshop_ratio ///
    x_broadband_rate x_express_home x_wechat_group x_dist_county ///
    c_pop_resident c_poor_village c_terrain c_suburb, detail
esttab using "$root/tab_village_desc.rtf", replace ///
    cells("count mean(fmt(3)) sd(fmt(3)) min(fmt(3)) max(fmt(3))") ///
    title("村级变量描述性统计") label nonumber

*---- 主回归：X、M 对 Y 的影响（村级）----
* (1) 仅 M
reg ln_v_income m_estation, robust
est store m1
* (2) 仅 X
reg ln_v_income x_broadband_rate x_dist_county, robust
est store m2
* (3) X + M 同时纳入
reg ln_v_income m_estation x_broadband_rate x_dist_county, robust
est store m3
* (4) 加控制变量
reg ln_v_income m_estation m_onlineshop x_broadband_rate x_express_home ///
    x_dist_county c_pop_resident c_poor_village c_terrain c_suburb, robust
est store m4

esttab m1 m2 m3 m4 using "$root/tab_village_main.rtf", replace ///
    b(3) se(3) star(* 0.10 ** 0.05 *** 0.01) ///
    stats(N r2, labels("N" "R^2")) ///
    title("村级主回归：数字经济与农村电商对农民收入的影响") ///
    mtitles("M" "X" "X+M" "全模型") label nogaps

*==============================================================================*
*  第二部分：农户级回归（15922 户，村级聚类标准误）——核心
*==============================================================================*

import delimited "$root/crrs_household_level.csv", clear varnames(1)

*---- 描述性统计 ----
estpost summarize ln_inc_total inc_total wage_ratio operating_ratio ///
    x_use_4g x_4g_phones m_online_trade m_shop_num ///
    c_age c_gender c_edu, detail
esttab using "$root/tab_hh_desc.rtf", replace ///
    cells("count mean(fmt(3)) sd(fmt(3)) min(fmt(3)) max(fmt(3))") ///
    title("农户级变量描述性统计") label nonumber

*---- 农户级主回归：X、M 对农户收入（对数）的影响，村级聚类 ----
* (1) 仅 X（农户数字应用）
reg ln_inc_total x_use_4g x_4g_phones c_age c_gender c_edu, vce(cluster village_id)
est store h1
* (2) 仅 M（农户网络交易）
reg ln_inc_total m_online_trade m_shop_num c_age c_gender c_edu, vce(cluster village_id)
est store h2
* (3) X + M
reg ln_inc_total x_use_4g x_4g_phones m_online_trade m_shop_num ///
    c_age c_gender c_edu, vce(cluster village_id)
est store h3
* (4) 加入村级 X/M（电商服务站、宽带率）
reg ln_inc_total x_use_4g m_online_trade m_estation x_broadband_rate ///
    m_onlineshop x_dist_county c_age c_gender c_edu ///
    c_pop_resident c_poor_village, vce(cluster village_id)
est store h4

esttab h1 h2 h3 h4 using "$root/tab_hh_main.rtf", replace ///
    b(3) se(3) star(* 0.10 ** 0.05 *** 0.01) ///
    stats(N r2, labels("N" "R^2")) ///
    title("农户级主回归：数字经济与农村电商对农户收入的影响") ///
    mtitles("X" "M" "X+M" "全模型") label nogaps

*---- 中介效应检验：X → M → Y（Bootstrap）----
* 路径：x_use_4g(X) → m_online_trade(M) → ln_inc_total(Y)
* 先检查 M 是否受 X 影响（a 路径）
reg m_online_trade x_use_4g x_4g_phones c_age c_gender c_edu, vce(cluster village_id)
est store med_a

* 用 Bootstrap 检验间接效应（Stata 16+ 可用 medeff 或手工）
* 方法一：Sobel（简单）
* 方法二：手工 Bootstrap（推荐，稳健）
capture which boottest
* 使用 sgmediation 或 medeff（需先 ssc install）
* 这里用 Bootstrap + 分步回归的简化版：
bootstrap _b[x_use_4g] _b[m_online_trade], reps(500) cluster(village_id) seed(1234): ///
    reg ln_inc_total x_use_4g m_online_trade x_4g_phones c_age c_gender c_edu
est store med_b

*---- 机制检验：收入结构（工资性/经营性占比）----
reg wage_ratio x_use_4g m_online_trade m_estation x_broadband_rate ///
    c_age c_gender c_edu, vce(cluster village_id)
est store mech1
reg operating_ratio x_use_4g m_online_trade m_estation x_broadband_rate ///
    c_age c_gender c_edu, vce(cluster village_id)
est store mech2

esttab mech1 mech2 using "$root/tab_hh_mech.rtf", replace ///
    b(3) se(3) star(* 0.10 ** 0.05 *** 0.01) ///
    stats(N r2, labels("N" "R^2")) ///
    title("机制检验：X/M 对收入结构的影响") ///
    mtitles("工资性收入占比" "经营性收入占比") label nogaps

*==============================================================================*
*  第三部分：县域面板回归（2000-2024）——稳健性 + 老区异质性
*==============================================================================*

import delimited "$root/county_panel_2000_2024_含老区标记.csv", clear varnames(1)

*---- 设定面板 ----
encode county_code, gen(county_id)
xtset county_id year

*---- 描述性统计 ----
estpost summarize ln_rural_income ln_gdp_percapita digital_index is_old_rev_base, detail
esttab using "$root/tab_county_desc.rtf", replace ///
    cells("count mean(fmt(3)) sd(fmt(3)) min(fmt(3)) max(fmt(3))") ///
    title("县域面板描述性统计") label nonumber

*---- 双向固定效应：数字经济对农村居民收入 ----
* 注意：mobile/broadband 县级数据稀疏，digital_index 是合成代理
xtreg ln_rural_income digital_index ln_gdp_percapita, fe robust
est store p1
xtreg ln_rural_income digital_index ln_gdp_percapita ///
    ln_gdp_percapita fiscal_revenue, fe robust
est store p2

*---- 革命老区异质性：老区 vs 非老区 ----
* 交互项：老区 × 数字经济
gen old_digital = is_old_rev_base * digital_index
xtreg ln_rural_income digital_index old_digital is_old_rev_base ///
    ln_gdp_percapita, fe robust
est store p3

esttab p1 p2 p3 using "$root/tab_county_main.rtf", replace ///
    b(3) se(3) star(* 0.10 ** 0.05 *** 0.01) ///
    stats(N r2_w, labels("N" "R^2_within")) ///
    title("县域面板：数字经济对农村收入的影响及老区异质性") ///
    mtitles("FE" "FE+控制" "老区异质性") label nogaps

*==============================================================================*
*  结束
*==============================================================================*
di "=== 全部回归完成 ==="
