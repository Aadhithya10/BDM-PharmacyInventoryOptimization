"""
Comprehensive Final Analysis Script for Sugam Clinic BDM Project
Generates all new charts and deep quantitative analysis
"""
import pandas as pd
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import matplotlib.patches as mpatches
import os
import json
import warnings
from scipy import stats

warnings.filterwarnings('ignore')

plt.rcParams.update({
    'font.family': 'DejaVu Sans',
    'figure.dpi': 150,
    'axes.spines.top': False,
    'axes.spines.right': False,
    'axes.grid': True,
    'grid.alpha': 0.3,
    'axes.labelsize': 11,
    'axes.titlesize': 13,
    'axes.titleweight': 'bold',
})

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
IMG_DIR  = os.path.join(BASE_DIR, "visualizations")
os.makedirs(IMG_DIR, exist_ok=True)

# =========================================================
# 1. LOAD AND CLEAN DATA
# =========================================================
stock   = pd.read_excel(os.path.join(DATA_DIR, "stock.xlsx"))
report  = pd.read_excel(os.path.join(DATA_DIR, "report.xlsx"))
expiry  = pd.read_excel(os.path.join(DATA_DIR, "expiry.xlsx"))
wanted  = pd.read_excel(os.path.join(DATA_DIR, "wanted.xlsx"))
products= pd.read_excel(os.path.join(DATA_DIR, "products.xlsx"))

# Clean stock
stock['STK_VALUE'] = stock['STOCK'] * stock['PUR_RATE']

# Clean report  
report['TOTAL_SALES'] = report[['LS-3','LS-2','LS-1']].sum(axis=1)
report['AVG_MONTHLY_SALES'] = report['TOTAL_SALES'] / 3

# Clean expiry
expiry['EXPIRY_DT'] = pd.to_datetime(expiry['EXPIRY'], errors='coerce')
today = pd.Timestamp('2025-06-01')  # reference date consistent with data
expiry['DAYS_TO_EXP'] = (expiry['EXPIRY_DT'] - today).dt.days

expired     = expiry[expiry['DAYS_TO_EXP'] < 0].copy()
near_90     = expiry[(expiry['DAYS_TO_EXP'] >= 0) & (expiry['DAYS_TO_EXP'] <= 90)].copy()
near_180    = expiry[(expiry['DAYS_TO_EXP'] >= 0) & (expiry['DAYS_TO_EXP'] <= 180)].copy()

# Clean wanted
wanted['SHORTFALL'] = (wanted['WANTED'] - wanted['STOCK']).clip(lower=0)

# =========================================================
# 2. KEY METRICS
# =========================================================
total_items   = len(stock)
total_inv_val = stock['STK_VALUE'].sum()
exp_loss_val  = (expired['STOCK'] * expired['MRP']).sum()
near_90_val   = (near_90['STOCK'] * near_90['MRP']).sum()
near_180_val  = (near_180['STOCK'] * near_180['MRP']).sum()

total_3m_sales_units = report['TOTAL_SALES'].sum()
total_revenue_proxy  = report['VALUE'].sum()   # cumulative revenue per item

# Wanted/Stock-out
total_shortfall_units = wanted['SHORTFALL'].sum()
# Estimate average MRP from wanted table using SALES/STOCK if available
# Use report VALUE / TOTAL_SALES for avg unit price
avg_unit_price = report['VALUE'].sum() / report['TOTAL_SALES'].sum()
est_lost_revenue = total_shortfall_units * avg_unit_price

print(f"Total inventory items: {total_items}")
print(f"Items with non-zero stock value: {(stock['STK_VALUE']>0).sum()}")
print(f"Total inventory value: Rs {total_inv_val:,.2f}")
print(f"Expired stock loss value: Rs {exp_loss_val:,.2f}")
print(f"Near-expiry risk (90 days): Rs {near_90_val:,.2f}")
print(f"Near-expiry risk (180 days): Rs {near_180_val:,.2f}")
print(f"Total units sold (3 months): {total_3m_sales_units}")
print(f"Total revenue (3 months proxy): Rs {total_revenue_proxy:,.2f}")
print(f"Average unit price: Rs {avg_unit_price:.2f}")
print(f"Total shortfall units: {total_shortfall_units}")
print(f"Estimated lost revenue: Rs {est_lost_revenue:,.2f}")

# =========================================================
# 3. ABC ANALYSIS (on REPORT for revenue-based classification)
# =========================================================
# Use VALUE (revenue contribution) for ABC - more meaningful than stock value
rep_sorted = report[report['VALUE']>0].sort_values('VALUE', ascending=False).reset_index(drop=True)
rep_sorted['CUM_VAL'] = rep_sorted['VALUE'].cumsum()
rep_sorted['CUM_PCT'] = rep_sorted['CUM_VAL'] / rep_sorted['VALUE'].sum()

def get_abc(pct):
    if pct <= 0.7: return 'A'
    elif pct <= 0.9: return 'B'
    else: return 'C'

rep_sorted['ABC'] = rep_sorted['CUM_PCT'].apply(get_abc)
abc_counts = rep_sorted['ABC'].value_counts()
print("\nABC (Revenue-based):")
for cls in ['A','B','C']:
    sub = rep_sorted[rep_sorted['ABC']==cls]
    val = sub['VALUE'].sum()
    pct = val / rep_sorted['VALUE'].sum() * 100
    print(f"  Class {cls}: {len(sub)} items, Revenue = Rs {val:,.2f} ({pct:.1f}%)")

# A-class items detail
print("\nA-class items:")
print(rep_sorted[rep_sorted['ABC']=='A'][['PRODUCT NAME','VALUE','TOTAL_SALES']].to_string())

# =========================================================
# 4. XYZ ANALYSIS
# =========================================================
report['MEAN_S'] = report[['LS-3','LS-2','LS-1']].mean(axis=1)
report['STD_S']  = report[['LS-3','LS-2','LS-1']].std(axis=1)
report['CV']     = (report['STD_S'] / report['MEAN_S']).fillna(999)

def get_xyz(cv):
    if cv <= 0.3:  return 'X'
    elif cv <= 0.6: return 'Y'
    else:           return 'Z'

report['XYZ'] = report['CV'].apply(get_xyz)
xyz_counts = report['XYZ'].value_counts()
print("\nXYZ Analysis:")
print(xyz_counts)
print("\nX-class (stable) items:")
print(report[report['XYZ']=='X'][['PRODUCT NAME','LS-3','LS-2','LS-1','CV','TOTAL_SALES']].to_string())

# Merge ABC+XYZ
rep_sorted_xyz = pd.merge(rep_sorted, report[['PRODUCT NAME','XYZ','CV','MEAN_S','STD_S']], on='PRODUCT NAME', how='left')
rep_sorted_xyz['CLASS'] = rep_sorted_xyz['ABC'] + '-' + rep_sorted_xyz['XYZ'].fillna('Z')
matrix_counts = rep_sorted_xyz['CLASS'].value_counts()
print("\nABC-XYZ Matrix:")
print(matrix_counts)

# =========================================================
# 5. FORECASTING – Multiple models on top items
# =========================================================
# Select top 5 items by total sales for forecasting comparison
top5 = report.nlargest(5, 'TOTAL_SALES')[['PRODUCT NAME','LS-3','LS-2','LS-1','TOTAL_SALES']].reset_index(drop=True)
print("\nTop 5 products for forecasting:")
print(top5.to_string())

def sma_forecast(series):
    return np.mean(series)

def ses_forecast(series, alpha=0.3):
    f = series[0]
    for v in series[1:]:
        f = alpha * v + (1-alpha) * f
    return f

def holts_forecast(series):
    """Holt's double exponential smoothing for trend"""
    alpha, beta = 0.4, 0.2
    L = series[0]
    T = series[1] - series[0]
    for i in range(1, len(series)):
        L_new = alpha * series[i] + (1-alpha) * (L + T)
        T_new = beta * (L_new - L) + (1-beta) * T
        L, T = L_new, T_new
    return L + T

def naive_forecast(series):
    """Seasonal naive – last value"""
    return series[-1]

def weighted_ma_forecast(series, weights=None):
    """Weighted Moving Average"""
    if weights is None:
        n = len(series)
        weights = np.arange(1, n+1) / sum(range(1, n+1))
    return np.dot(weights, series)

# For training: use LS-3, LS-2; test: LS-1
forecast_results = []
for _, row in top5.iterrows():
    series = np.array([row['LS-3'], row['LS-2'], row['LS-1']])
    train  = series[:2]
    actual = series[2]
    
    sma   = sma_forecast(train)
    ses   = ses_forecast(train, alpha=0.3)
    wma   = weighted_ma_forecast(train, weights=[0.3, 0.7])
    holts = holts_forecast(train)
    naive = naive_forecast(train)
    
    forecast_results.append({
        'Product': row['PRODUCT NAME'],
        'Sales_M1': series[0], 'Sales_M2': series[1], 'Sales_M3(Actual)': actual,
        'SMA_Forecast': round(sma,1), 'SES_Forecast': round(ses,1),
        'WMA_Forecast': round(wma,1), 'Holts_Forecast': round(holts,1),
        'Naive_Forecast': round(naive,1),
        'MAE_SMA':   round(abs(actual-sma),2),
        'MAE_SES':   round(abs(actual-ses),2),
        'MAE_WMA':   round(abs(actual-wma),2),
        'MAE_Holts': round(abs(actual-holts),2),
        'MAE_Naive': round(abs(actual-naive),2),
    })

fc_df = pd.DataFrame(forecast_results)
print("\nForecasting Results:")
print(fc_df[['Product','Sales_M1','Sales_M2','Sales_M3(Actual)','SMA_Forecast','SES_Forecast',
             'WMA_Forecast','Holts_Forecast','MAE_SMA','MAE_SES','MAE_WMA','MAE_Holts']].to_string())

# Overall MAE comparison
model_cols = ['MAE_SMA','MAE_SES','MAE_WMA','MAE_Holts','MAE_Naive']
avg_mae = fc_df[model_cols].mean()
print("\nAverage MAE across top-5 products:")
print(avg_mae)
best_model = avg_mae.idxmin()
print(f"Best model: {best_model} with avg MAE = {avg_mae[best_model]:.2f}")

# =========================================================
# 6. FINANCIAL IMPACT DEEP ANALYSIS
# =========================================================
print("\n=== FINANCIAL IMPACT SUMMARY ===")
healthy_stock_val = total_inv_val - exp_loss_val  # simplified
print(f"Healthy Stock Value: Rs {max(0, healthy_stock_val):,.2f}")
print(f"Expired Loss: Rs {exp_loss_val:,.2f}")
print(f"Near-expiry risk (90d): Rs {near_90_val:,.2f}")
print(f"Lost Revenue (stockouts): Rs {est_lost_revenue:,.2f}")
total_financial_risk = exp_loss_val + near_90_val + est_lost_revenue
print(f"Total Financial Risk: Rs {total_financial_risk:,.2f}")

# Monthly revenue trend  
monthly_rev = {
    'Month 1 (LS-3)': (report['LS-3'] * report['VALUE'] / report['TOTAL_SALES'].replace(0,1)).sum(),
    'Month 2 (LS-2)': (report['LS-2'] * report['VALUE'] / report['TOTAL_SALES'].replace(0,1)).sum(),
    'Month 3 (LS-1)': (report['LS-1'] * report['VALUE'] / report['TOTAL_SALES'].replace(0,1)).sum(),
}
print("\nEstimated Monthly Revenue:")
for k,v in monthly_rev.items():
    print(f"  {k}: Rs {v:,.2f}")

# =========================================================
# 7. GENERATE ALL CHARTS
# =========================================================
COLORS = {
    'A': '#D32F2F', 'B': '#FF8F00', 'C': '#388E3C',
    'X': '#1565C0', 'Y': '#F57F17', 'Z': '#6A1B9A',
    'primary': '#1565C0', 'secondary': '#FF6F00', 'danger': '#C62828',
    'success': '#2E7D32', 'neutral': '#546E7A'
}

# ---- CHART 1: Pareto / ABC Analysis (Revenue-based) ----
fig, ax1 = plt.subplots(figsize=(12, 5))
colors_bar = [COLORS[c] for c in rep_sorted['ABC']]
bars = ax1.bar(range(len(rep_sorted)), rep_sorted['VALUE'], color=colors_bar, alpha=0.85, width=1.0)
ax1.set_xlabel('Products ranked by Revenue Contribution (High → Low)', fontsize=11)
ax1.set_ylabel('Revenue Contribution (₹)', color=COLORS['primary'])
ax1.tick_params(axis='y', labelcolor=COLORS['primary'])
ax1.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x,_: f'₹{x:,.0f}'))

ax2 = ax1.twinx()
ax2.plot(range(len(rep_sorted)), rep_sorted['CUM_PCT']*100, color='#212121', linewidth=2, marker='o', markersize=3)
ax2.axhline(70, color=COLORS['A'], linestyle='--', linewidth=1.5, label='70% (A/B boundary)')
ax2.axhline(90, color=COLORS['B'], linestyle='--', linewidth=1.5, label='90% (B/C boundary)')
ax2.set_ylabel('Cumulative Revenue (%)', color='#212121')
ax2.set_ylim(0, 105)
ax2.tick_params(axis='y', labelcolor='#212121')

# Add ABC labels
a_end  = len(rep_sorted[rep_sorted['ABC']=='A'])
b_end  = a_end + len(rep_sorted[rep_sorted['ABC']=='B'])
c_end  = b_end + len(rep_sorted[rep_sorted['ABC']=='C'])
ax1.axvline(a_end-0.5, color=COLORS['A'], linestyle=':', linewidth=2)
ax1.axvline(b_end-0.5, color=COLORS['B'], linestyle=':', linewidth=2)

legend_patches = [
    mpatches.Patch(color=COLORS['A'], label=f"Class A: {len(rep_sorted[rep_sorted['ABC']=='A'])} items → 70% revenue"),
    mpatches.Patch(color=COLORS['B'], label=f"Class B: {len(rep_sorted[rep_sorted['ABC']=='B'])} items → 20% revenue"),
    mpatches.Patch(color=COLORS['C'], label=f"Class C: {len(rep_sorted[rep_sorted['ABC']=='C'])} items → 10% revenue"),
]
ax1.legend(handles=legend_patches, loc='center right', fontsize=9, framealpha=0.9)
ax2.legend(loc='upper left', fontsize=9)
plt.title('Figure 1: Pareto Analysis – ABC Revenue-Based Inventory Classification', pad=15)
plt.tight_layout()
plt.savefig(os.path.join(IMG_DIR, 'fig1_pareto_abc.png'), bbox_inches='tight')
plt.close()
print("Saved fig1_pareto_abc.png")

# ---- CHART 2: XYZ Distribution with CV values ----
fig, axes = plt.subplots(1, 2, figsize=(12, 5))
# Left: bar chart
xyz_bar = report['XYZ'].value_counts().reindex(['X','Y','Z'])
bar_colors = [COLORS['X'], COLORS['Y'], COLORS['Z']]
bars = axes[0].bar(xyz_bar.index, xyz_bar.values, color=bar_colors, width=0.5, alpha=0.85, edgecolor='white')
axes[0].set_xlabel('XYZ Class')
axes[0].set_ylabel('Number of Products')
axes[0].set_title('XYZ Demand Variability Classification')
for bar, val in zip(bars, xyz_bar.values):
    axes[0].text(bar.get_x()+bar.get_width()/2, bar.get_height()+0.5, f'{val}\n({val/len(report)*100:.0f}%)',
                 ha='center', va='bottom', fontsize=10, fontweight='bold')

axes[0].set_ylim(0, xyz_bar.max()*1.2)

# Right: CV distribution histogram
cv_plot = report['CV'].replace(999, np.nan).dropna()
axes[1].hist(cv_plot, bins=20, color=COLORS['secondary'], alpha=0.7, edgecolor='white')
axes[1].axvline(0.3, color=COLORS['X'], linestyle='--', linewidth=2, label='X/Y threshold (CV=0.3)')
axes[1].axvline(0.6, color=COLORS['Z'], linestyle='--', linewidth=2, label='Y/Z threshold (CV=0.6)')
axes[1].set_xlabel('Coefficient of Variation (CV)')
axes[1].set_ylabel('Number of Products')
axes[1].set_title('Distribution of Demand Variability (CV)')
axes[1].legend(fontsize=9)
axes[1].text(0.15, axes[1].get_ylim()[1]*0.85, 'STABLE\n(X)', ha='center', color=COLORS['X'], fontweight='bold')
axes[1].text(0.45, axes[1].get_ylim()[1]*0.85, 'MOD.\n(Y)', ha='center', color=COLORS['Y'], fontweight='bold')
axes[1].text(0.9,  axes[1].get_ylim()[1]*0.85, 'ERRATIC\n(Z)', ha='center', color=COLORS['Z'], fontweight='bold')

plt.suptitle('Figure 2: XYZ Analysis – Demand Variability Segmentation', fontsize=13, fontweight='bold', y=1.02)
plt.tight_layout()
plt.savefig(os.path.join(IMG_DIR, 'fig2_xyz_analysis.png'), bbox_inches='tight')
plt.close()
print("Saved fig2_xyz_analysis.png")

# ---- CHART 3: ABC-XYZ Matrix Heatmap ----
# Build matrix
matrix_data = pd.DataFrame(0, index=['A','B','C'], columns=['X','Y','Z'])
for _, row in rep_sorted_xyz.iterrows():
    abc = row['ABC']
    xyz = row.get('XYZ')
    if pd.isna(xyz): xyz='Z'
    if abc in matrix_data.index and xyz in matrix_data.columns:
        matrix_data.loc[abc, xyz] += 1

fig, ax = plt.subplots(figsize=(8, 5))
import matplotlib.colors as mcolors
cmap = plt.cm.RdYlGn_r
im = ax.imshow(matrix_data.values, cmap=cmap, aspect='auto', vmin=0)
ax.set_xticks([0,1,2]); ax.set_xticklabels(['X (Stable)', 'Y (Moderate)', 'Z (Erratic)'], fontsize=11)
ax.set_yticks([0,1,2]); ax.set_yticklabels(['A (High Value)', 'B (Mid Value)', 'C (Low Value)'], fontsize=11)
ax.set_xlabel('XYZ (Demand Variability)', fontsize=12)
ax.set_ylabel('ABC (Revenue Contribution)', fontsize=12)

# Annotation text per cell
strategies = {
    'A-X': 'Continuous Review\n(EOQ Model)',
    'A-Y': 'Periodic Review\n(Safety Stock)',
    'A-Z': 'JIT Procurement\n(Critical Monitor)',
    'B-X': 'Standard EOQ\n(Monthly Review)',
    'B-Y': 'Buffer Stock\n(Bi-weekly)',
    'B-Z': 'Demand-Driven\n(No Bulk Buy)',
    'C-X': 'Min Reorder\n(Quarterly)',
    'C-Y': 'Reduce Stock\n(Review Often)',
    'C-Z': 'Eliminate Bulk\n(Expiry Risk)',
}
for i, abc in enumerate(['A','B','C']):
    for j, xyz in enumerate(['X','Y','Z']):
        count = matrix_data.loc[abc, xyz]
        key = f'{abc}-{xyz}'
        ax.text(j, i, f'{key}\nn={count}\n{strategies[key]}',
                ha='center', va='center', fontsize=8.5, fontweight='bold' if abc=='A' else 'normal',
                color='white' if count > 5 else 'black')

plt.colorbar(im, ax=ax, label='Number of Products')
plt.title('Figure 3: ABC-XYZ Inventory Control Matrix\n(Strategy per segment)', fontsize=13, fontweight='bold')
plt.tight_layout()
plt.savefig(os.path.join(IMG_DIR, 'fig3_abcxyz_matrix.png'), bbox_inches='tight')
plt.close()
print("Saved fig3_abcxyz_matrix.png")

# ---- CHART 4: Expiry Risk Analysis ----
fig, axes = plt.subplots(1, 2, figsize=(13, 5))

# Left: Expiry timeline
exp_plot = expiry.dropna(subset=['DAYS_TO_EXP']).copy()
exp_plot['Status'] = exp_plot['DAYS_TO_EXP'].apply(lambda d:
    'Expired' if d<0 else ('0–90 days' if d<=90 else ('91–180 days' if d<=180 else 'Safe (>180d)')))
status_order = ['Expired', '0–90 days', '91–180 days', 'Safe (>180d)']
status_colors = [COLORS['danger'], COLORS['secondary'], '#F9A825', COLORS['success']]
status_counts = exp_plot['Status'].value_counts().reindex(status_order).fillna(0)
bars = axes[0].bar(status_counts.index, status_counts.values, color=status_colors, alpha=0.85, edgecolor='white')
axes[0].set_xlabel('Expiry Status')
axes[0].set_ylabel('Number of Batches')
axes[0].set_title('Expiry Risk Distribution by Batch')
for bar, v in zip(bars, status_counts.values):
    if v > 0:
        axes[0].text(bar.get_x()+bar.get_width()/2, bar.get_height()+0.3, str(int(v)),
                     ha='center', va='bottom', fontweight='bold')

# Right: Financial loss pie chart
labels = ['Expired Stock\n(₹{:,.0f})'.format(exp_loss_val),
          'Near-Expiry Risk\n90d (₹{:,.0f})'.format(near_90_val),
          'Near-Expiry Risk\n180d (₹{:,.0f})'.format(near_180_val - near_90_val),
          'Lost Revenue\n(₹{:,.0f})'.format(est_lost_revenue)]
vals = [exp_loss_val, near_90_val, near_180_val - near_90_val, est_lost_revenue]
cols = [COLORS['danger'], COLORS['secondary'], '#F9A825', COLORS['primary']]
# Filter non-zero
mask = [v > 0 for v in vals]
axes[1].pie([v for v,m in zip(vals,mask) if m],
            labels=[l for l,m in zip(labels,mask) if m],
            colors=[c for c,m in zip(cols,mask) if m],
            autopct='%1.1f%%', startangle=140, pctdistance=0.75)
axes[1].set_title(f'Financial Risk Breakdown\n(Total: ₹{sum(v for v,m in zip(vals,mask) if m):,.0f})')

plt.suptitle('Figure 4: Expiry Risk & Financial Impact Analysis', fontsize=13, fontweight='bold')
plt.tight_layout()
plt.savefig(os.path.join(IMG_DIR, 'fig4_expiry_financial.png'), bbox_inches='tight')
plt.close()
print("Saved fig4_expiry_financial.png")

# ---- CHART 5: Stock-out / Wanted Analysis ----
fig, axes = plt.subplots(1, 2, figsize=(13, 5))

# Left: Top stockout items by shortfall
wanted_plot = wanted[wanted['SHORTFALL']>0].sort_values('SHORTFALL', ascending=True)
y_pos = range(len(wanted_plot))
axes[0].barh(y_pos, wanted_plot['SHORTFALL'], color=COLORS['danger'], alpha=0.8)
axes[0].set_yticks(y_pos)
axes[0].set_yticklabels([n[:20] for n in wanted_plot['PROD_NAME']], fontsize=8)
axes[0].set_xlabel('Shortfall Units')
axes[0].set_title(f'Products with Stock Shortfalls\n(Total: {int(total_shortfall_units)} units missing)')
for i, (bar, val) in enumerate(zip(axes[0].patches, wanted_plot['SHORTFALL'])):
    axes[0].text(bar.get_width()+1, bar.get_y()+bar.get_height()/2, str(int(val)),
                 va='center', fontsize=8)

# Right: Sales trend (LS-3 → LS-2 → LS-1) for top stockout items
wanted_top = wanted.nlargest(5, 'SHORTFALL')
months = ['3 Months Ago\n(LS-3)', '2 Months Ago\n(LS-2)', 'Last Month\n(LS-1)']
x = np.arange(3)
width = 0.15
for i, (_, row) in enumerate(wanted_top.iterrows()):
    offset = (i - 2) * width
    vals_plt = [row['LSAL1'], row['LSAL2'], row['LSAL3']]
    axes[1].bar(x + offset, vals_plt, width, label=row['PROD_NAME'][:15], alpha=0.8)
axes[1].set_xticks(x)
axes[1].set_xticklabels(months, fontsize=9)
axes[1].set_ylabel('Units Sold')
axes[1].set_title('Sales Trend for Top 5 Stockout Products')
axes[1].legend(fontsize=7, loc='upper right')

plt.suptitle('Figure 5: Stock-Out Analysis – Demand vs Supply Gap', fontsize=13, fontweight='bold')
plt.tight_layout()
plt.savefig(os.path.join(IMG_DIR, 'fig5_stockout.png'), bbox_inches='tight')
plt.close()
print("Saved fig5_stockout.png")

# ---- CHART 6: Multi-model Forecast Comparison (top product) ----
top1 = report.nlargest(1,'TOTAL_SALES').iloc[0]
s1, s2, s3 = top1['LS-3'], top1['LS-2'], top1['LS-1']
prod_name = top1['PRODUCT NAME']
# Forecast next month using all 3 points
train_full = np.array([s1, s2, s3])
train_for  = np.array([s1, s2])   # train on 2, test on s3

sma_f   = sma_forecast(train_for)
ses_f   = ses_forecast(train_for, 0.3)
wma_f   = weighted_ma_forecast(train_for, [0.3, 0.7])
holts_f = holts_forecast(train_for)
naive_f = naive_forecast(train_for)

# For "next month" forecast, use all 3 data points
sma_next   = sma_forecast(train_full)
ses_next   = ses_forecast(train_full, 0.3)
wma_next   = weighted_ma_forecast(train_full, [0.2, 0.3, 0.5])
holts_next = holts_forecast(train_full)

fig, axes = plt.subplots(1, 2, figsize=(13, 5))

# Left: model error comparison (backtesting on s3)
model_names = ['SMA', 'SES\n(α=0.3)', 'WMA\n(0.3,0.7)', "Holt's\nDouble ES", 'Naive']
forecasts   = [sma_f, ses_f, wma_f, holts_f, naive_f]
maes        = [abs(s3 - f) for f in forecasts]
mapes       = [abs(s3 - f)/s3*100 if s3!=0 else 0 for f in forecasts]

bar_colors_m = [COLORS['primary'], COLORS['success'], COLORS['secondary'], '#7B1FA2', COLORS['neutral']]
bars = axes[0].bar(model_names, maes, color=bar_colors_m, alpha=0.85, width=0.5)
axes[0].set_xlabel('Forecasting Model')
axes[0].set_ylabel('Mean Absolute Error (Units)')
axes[0].set_title(f'Model Accuracy Comparison\n(Actual Month-3 = {int(s3)} units, {prod_name})')
for bar, mae, mape in zip(bars, maes, mapes):
    axes[0].text(bar.get_x()+bar.get_width()/2, bar.get_height()+0.5,
                 f'MAE={mae:.0f}\n({mape:.1f}%)', ha='center', va='bottom', fontsize=8.5)
axes[0].set_ylim(0, max(maes)*1.4)

# Highlight best
best_idx = np.argmin(maes)
bars[best_idx].set_edgecolor('gold')
bars[best_idx].set_linewidth(2.5)
axes[0].text(bars[best_idx].get_x()+bars[best_idx].get_width()/2,
             -max(maes)*0.12, '★ BEST', ha='center', color='gold', fontweight='bold', fontsize=9)

# Right: Actual vs Forecasted for next month
categories = ['M1 (Actual)', 'M2 (Actual)', 'M3 (Actual)', 'M4 (SMA)', 'M4 (SES)', 'M4 (WMA)', "M4 (Holt's)"]
values      = [s1, s2, s3, sma_next, ses_next, wma_next, holts_next]
bar_colors2 = [COLORS['neutral'], COLORS['neutral'], COLORS['neutral'],
               COLORS['primary'], COLORS['success'], COLORS['secondary'], '#7B1FA2']
alphas      = [0.5, 0.5, 0.5, 0.85, 0.85, 0.85, 0.85]
bars2 = axes[1].bar(categories, values, color=bar_colors2, alpha=0.85, width=0.6)
axes[1].set_xlabel('Time Period')
axes[1].set_ylabel('Units')
axes[1].set_title(f'Historical Sales & Next-Month Forecast\n({prod_name})')
axes[1].axvline(2.5, color='gray', linestyle='--', linewidth=1.5, label='Forecast boundary')
axes[1].legend(fontsize=9)
for bar, val in zip(bars2, values):
    axes[1].text(bar.get_x()+bar.get_width()/2, bar.get_height()+2, f'{val:.0f}',
                 ha='center', va='bottom', fontsize=9, fontweight='bold')

plt.suptitle('Figure 6: Demand Forecasting – Multi-Model Comparison & Next-Month Prediction', fontsize=12, fontweight='bold')
plt.tight_layout()
plt.savefig(os.path.join(IMG_DIR, 'fig6_forecast_comparison.png'), bbox_inches='tight')
plt.close()
print("Saved fig6_forecast_comparison.png")

# ---- CHART 7: Top 10 Products by Revenue ----
top10 = report.nlargest(10, 'VALUE')[['PRODUCT NAME','VALUE','TOTAL_SALES','STOCK']].reset_index(drop=True)
fig, ax = plt.subplots(figsize=(10, 6))
y_pos = range(len(top10))
bars = ax.barh(y_pos, top10['VALUE'], color=COLORS['primary'], alpha=0.85)
ax.set_yticks(y_pos)
ax.set_yticklabels([n[:22] for n in top10['PRODUCT NAME']], fontsize=9)
ax.set_xlabel('Revenue Contribution (₹)')
ax.xaxis.set_major_formatter(mticker.FuncFormatter(lambda x,_: f'₹{x:,.0f}'))
ax.set_title('Figure 7: Top 10 Products by Revenue Contribution (3-Month Period)')
for bar, val in zip(bars, top10['VALUE']):
    ax.text(bar.get_width()+50, bar.get_y()+bar.get_height()/2, f'₹{val:,.0f}',
            va='center', fontsize=9, fontweight='bold')
plt.tight_layout()
plt.savefig(os.path.join(IMG_DIR, 'fig7_top10_revenue.png'), bbox_inches='tight')
plt.close()
print("Saved fig7_top10_revenue.png")

# ---- CHART 8: Monthly Sales Trend (LS-3, LS-2, LS-1) for top items ----
top8 = report.nlargest(8, 'TOTAL_SALES')
months_lbl = ['3 Months Ago', '2 Months Ago', 'Last Month']
x = np.arange(3)
fig, ax = plt.subplots(figsize=(11, 5))
cmap8 = plt.cm.tab10
for i, (_, row) in enumerate(top8.iterrows()):
    ax.plot(months_lbl, [row['LS-3'], row['LS-2'], row['LS-1']],
            marker='o', linewidth=2, color=cmap8(i/8), label=row['PRODUCT NAME'][:18])
ax.set_xlabel('Time Period')
ax.set_ylabel('Units Sold')
ax.set_title('Figure 8: Monthly Sales Trend – Top 8 Products\n(Identifying growth, decline, and seasonal patterns)')
ax.legend(fontsize=8, loc='upper left', bbox_to_anchor=(1, 1))
plt.tight_layout()
plt.savefig(os.path.join(IMG_DIR, 'fig8_monthly_trend.png'), bbox_inches='tight')
plt.close()
print("Saved fig8_monthly_trend.png")

# ---- CHART 9: Stock-to-Sales Ratio (Overstocking detection) ----
report_with_stock = report.copy()
report_with_stock['STOCK_SALES_RATIO'] = report_with_stock['STOCK'] / report_with_stock['AVG_MONTHLY_SALES'].replace(0, np.nan)
overstock_thresh = 3.0  # > 3 months of supply = overstocked
report_with_stock['Status'] = report_with_stock['STOCK_SALES_RATIO'].apply(
    lambda r: 'Critical Overstock (>6M)' if pd.notna(r) and r>6
              else 'Overstocked (3-6M)' if pd.notna(r) and r>3
              else 'Adequate (1-3M)' if pd.notna(r) and r>=1
              else 'Under-stocked (<1M)' if pd.notna(r) and r<1
              else 'No Sales Data')

print("\nStock-to-Sales Ratio Status:")
print(report_with_stock['Status'].value_counts())

fig, axes = plt.subplots(1, 2, figsize=(13, 5))
# Left: Status distribution
status_cnt = report_with_stock['Status'].value_counts()
status_order_v2 = ['Critical Overstock (>6M)', 'Overstocked (3-6M)', 'Adequate (1-3M)', 'Under-stocked (<1M)', 'No Sales Data']
status_cols_v2 = [COLORS['danger'], COLORS['secondary'], COLORS['success'], '#1565C0', '#9E9E9E']
cnt_ordered = status_cnt.reindex(status_order_v2).fillna(0)
bars = axes[0].bar(range(len(cnt_ordered)), cnt_ordered.values, color=status_cols_v2, alpha=0.85, width=0.6)
axes[0].set_xticks(range(len(cnt_ordered)))
axes[0].set_xticklabels([s.replace(' (','\n(') for s in cnt_ordered.index], fontsize=8)
axes[0].set_ylabel('Number of Products')
axes[0].set_title('Stock Coverage Status\n(Months of Supply on Hand)')
for bar, val in zip(bars, cnt_ordered.values):
    if val > 0:
        axes[0].text(bar.get_x()+bar.get_width()/2, bar.get_height()+0.3, str(int(val)),
                     ha='center', va='bottom', fontweight='bold')

# Right: Scatter – Stock vs Avg Monthly Sales
plot_data = report_with_stock.dropna(subset=['STOCK_SALES_RATIO'])
colors_scatter = plot_data['Status'].map({
    'Critical Overstock (>6M)': COLORS['danger'],
    'Overstocked (3-6M)': COLORS['secondary'],
    'Adequate (1-3M)': COLORS['success'],
    'Under-stocked (<1M)': COLORS['primary'],
    'No Sales Data': '#9E9E9E'
})
axes[1].scatter(plot_data['AVG_MONTHLY_SALES'], plot_data['STOCK'],
                c=colors_scatter, alpha=0.7, s=60, edgecolors='white', linewidths=0.5)
axes[1].set_xlabel('Average Monthly Sales (Units)')
axes[1].set_ylabel('Current Stock (Units)')
axes[1].set_title('Stock vs. Average Sales\n(Items above diagonal are overstocked)')
x_range = np.linspace(0, plot_data['AVG_MONTHLY_SALES'].max(), 100)
axes[1].plot(x_range, x_range*3, 'r--', linewidth=1.5, label='3-Month Cover')
axes[1].plot(x_range, x_range*1, 'g--', linewidth=1.5, label='1-Month Cover')
axes[1].legend(fontsize=9)

plt.suptitle('Figure 9: Inventory Coverage Analysis – Overstocking vs Under-stocking', fontsize=13, fontweight='bold')
plt.tight_layout()
plt.savefig(os.path.join(IMG_DIR, 'fig9_stock_coverage.png'), bbox_inches='tight')
plt.close()
print("Saved fig9_stock_coverage.png")

# ---- CHART 10: Expired Items – Value by Category ----
exp_top = expired.nlargest(10, 'VALUE') if 'VALUE' in expired.columns else expired.head(10)
exp_top['LOSS_VAL'] = exp_top['STOCK'] * exp_top['MRP']
fig, ax = plt.subplots(figsize=(10, 5))
y_pos = range(len(exp_top))
bars = ax.barh(y_pos, exp_top['LOSS_VAL'], color=COLORS['danger'], alpha=0.85)
ax.set_yticks(y_pos)
ax.set_yticklabels([n[:22] for n in exp_top['PROD_NAME']], fontsize=9)
ax.set_xlabel('Financial Loss (₹ = Stock × MRP)')
ax.xaxis.set_major_formatter(mticker.FuncFormatter(lambda x,_: f'₹{x:,.0f}'))
ax.set_title(f'Figure 10: Top 10 Expired Products by Financial Loss\n(Total expired loss: ₹{exp_loss_val:,.2f})')
for bar, val in zip(bars, exp_top['LOSS_VAL']):
    ax.text(bar.get_width()+50, bar.get_y()+bar.get_height()/2, f'₹{val:,.0f}',
            va='center', fontsize=9, fontweight='bold', color=COLORS['danger'])
plt.tight_layout()
plt.savefig(os.path.join(IMG_DIR, 'fig10_expired_loss.png'), bbox_inches='tight')
plt.close()
print("Saved fig10_expired_loss.png")

# ---- CHART 11: Descriptive Statistics – Stock Distribution ----
fig, axes = plt.subplots(1, 2, figsize=(12, 5))
# Histogram of stock qty (non-zero)
stk_nonzero = stock[stock['STOCK']>0]['STOCK']
axes[0].hist(stk_nonzero, bins=20, color=COLORS['primary'], alpha=0.75, edgecolor='white')
axes[0].axvline(stk_nonzero.mean(), color='red', linestyle='--', linewidth=2, label=f'Mean={stk_nonzero.mean():.0f}')
axes[0].axvline(stk_nonzero.median(), color='orange', linestyle='--', linewidth=2, label=f'Median={stk_nonzero.median():.0f}')
axes[0].set_xlabel('Stock Quantity (Units)')
axes[0].set_ylabel('Number of Products')
axes[0].set_title('Distribution of Stock Quantities\n(Right-skewed: few items heavily overstocked)')
axes[0].legend()

# Purchase rate distribution
pur_nonzero = report[report['VALUE']>0]['VALUE']
axes[1].hist(pur_nonzero, bins=20, color=COLORS['secondary'], alpha=0.75, edgecolor='white')
axes[1].axvline(pur_nonzero.mean(), color='red', linestyle='--', linewidth=2, label=f'Mean=₹{pur_nonzero.mean():.0f}')
axes[1].axvline(pur_nonzero.median(), color='orange', linestyle='--', linewidth=2, label=f'Median=₹{pur_nonzero.median():.0f}')
axes[1].set_xlabel('Revenue per Product (₹)')
axes[1].set_ylabel('Number of Products')
axes[1].set_title('Distribution of Revenue Contribution\n(Highly skewed – Pareto principle confirmed)')
axes[1].legend()

plt.suptitle('Figure 11: Descriptive Statistics – Inventory & Revenue Distributions', fontsize=13, fontweight='bold')
plt.tight_layout()
plt.savefig(os.path.join(IMG_DIR, 'fig11_distributions.png'), bbox_inches='tight')
plt.close()
print("Saved fig11_distributions.png")

# =========================================================
# 8. SAVE METRICS FOR REPORT
# =========================================================
metrics_out = {
    'total_items': int(total_items),
    'items_with_value': int((stock['STK_VALUE']>0).sum()),
    'total_inventory_value': float(total_inv_val),
    'expired_count': int(len(expired)),
    'expired_loss_value': float(exp_loss_val),
    'near_expiry_90_count': int(len(near_90)),
    'near_expiry_90_value': float(near_90_val),
    'near_expiry_180_count': int(len(near_180)),
    'near_expiry_180_value': float(near_180_val),
    'total_3m_sales_units': int(total_3m_sales_units),
    'total_3m_revenue': float(total_revenue_proxy),
    'avg_unit_price': float(avg_unit_price),
    'total_shortfall_units': int(total_shortfall_units),
    'estimated_lost_revenue': float(est_lost_revenue),
    'abc_counts_revenue': {'A': int(len(rep_sorted[rep_sorted['ABC']=='A'])),
                           'B': int(len(rep_sorted[rep_sorted['ABC']=='B'])),
                           'C': int(len(rep_sorted[rep_sorted['ABC']=='C']))},
    'abc_values': {
        'A': float(rep_sorted[rep_sorted['ABC']=='A']['VALUE'].sum()),
        'B': float(rep_sorted[rep_sorted['ABC']=='B']['VALUE'].sum()),
        'C': float(rep_sorted[rep_sorted['ABC']=='C']['VALUE'].sum()),
    },
    'xyz_counts': {'X': int(xyz_counts.get('X',0)), 'Y': int(xyz_counts.get('Y',0)), 'Z': int(xyz_counts.get('Z',0))},
    'top_product_name': str(top1['PRODUCT NAME']),
    'top_product_sales': [int(s1), int(s2), int(s3)],
    'forecast_actual_m3': float(s3),
    'forecast_sma': float(sma_f),
    'forecast_ses': float(ses_f),
    'forecast_wma': float(wma_f),
    'forecast_holts': float(holts_f),
    'mae_sma': float(abs(s3-sma_f)),
    'mae_ses': float(abs(s3-ses_f)),
    'mae_wma': float(abs(s3-wma_f)),
    'mae_holts': float(abs(s3-holts_f)),
    'best_model': str(avg_mae.idxmin()),
    'a_class_items': rep_sorted[rep_sorted['ABC']=='A'][['PRODUCT NAME','VALUE','TOTAL_SALES']].to_dict('records'),
    'top10_revenue': top10[['PRODUCT NAME','VALUE','TOTAL_SALES']].to_dict('records'),
    'overstock_critical': int(cnt_ordered.get('Critical Overstock (>6M)', 0)),
    'overstock_moderate': int(cnt_ordered.get('Overstocked (3-6M)', 0)),
    'adequate_stock': int(cnt_ordered.get('Adequate (1-3M)', 0)),
    'understocked': int(cnt_ordered.get('Under-stocked (<1M)', 0)),
    'total_financial_risk': float(exp_loss_val + near_90_val + est_lost_revenue),
}

with open(os.path.join(BASE_DIR, 'metrics_final.json'), 'w') as f:
    json.dump(metrics_out, f, indent=4, default=str)

print("\n=== METRICS SAVED ===")
print(f"Total Financial Risk: Rs {metrics_out['total_financial_risk']:,.2f}")
print(f"Expired Loss: Rs {metrics_out['expired_loss_value']:,.2f}")
print(f"Lost Revenue: Rs {metrics_out['estimated_lost_revenue']:,.2f}")
print(f"Best Forecast Model: {metrics_out['best_model']}")
print(f"A-class items: {metrics_out['abc_counts_revenue']['A']} out of {total_items}")
print(f"Z-class items (erratic): {metrics_out['xyz_counts']['Z']} out of {len(report)}")
print(f"\nAll charts saved to: {IMG_DIR}")
