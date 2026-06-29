# 📦 Inventory Optimization and Demand Forecasting for Sugam Clinic Pharmacy

**Author:** Aadhithya Bharathi A  
**Roll Number:** 23F3004267  
**Program:** IIT Madras Online BS Degree — Business Data Management (BDM) Capstone Project  
**Location:** Chidambaram, Tamil Nadu, India  

---

## 📋 Project Overview
This repository contains the complete analytical workflow and deliverables for the **Sugam Clinic Pharmacy Inventory Optimization** project. 

Prior to this study, Sugam Clinic managed its pharmacy inventory manually based on intuition. This project applies quantitative inventory control techniques and time-series forecasting models to resolve three core operational problems:
1. **Capital Misallocation:** Working capital locked in slow-moving, low-demand products.
2. **Expiry Waste:** Direct financial losses from expired batches due to bulk purchasing.
3. **Stock-Outs:** Revenue loss and patient dissatisfaction from stock-outs of essential, high-demand medicines.

---

## 📂 Repository Directory Structure
The repository is organized as follows:
```
Sugam-IIT/ (Repo Root)
├── .gitignore                  # Git exclude configurations
├── README.md                   # Project documentation
├── requirements.txt            # Python dependencies
├── BDM.ipynb                   # Jupyter notebook for interactive visualization
├── final_analysis.py           # Core Python script generating final data visualizations
├── generate_revised_report.py  # Python script to compile the final docx report
├── data/                       # Primary clinic datasets (Excel formats)
│   ├── stock.xlsx              # Raw inventory balances
│   ├── products.xlsx           # Product lists
│   ├── report.xlsx             # 3-month sales history and values
│   ├── expiry.xlsx             # Batch-level expiration details
│   └── wanted.xlsx             # Unfulfilled demand logs (stock-outs)
├── documents/                  # Course deliverables & reports
│   ├── proposal.docx           # Initial proposal
│   ├── midterm.docx            # Midterm progress report
│   ├── FinalReport_June.docx   # Original final report
│   ├── FinalReport_June.pdf    # Original final report PDF
│   ├── FinalReport_June_Revised.docx # Revised final report addressing reviewer comments
│   ├── BDM_PPT.pptx            # Project presentation slide deck
│   └── Checklist for BDM Project.pdf # Course compliance checklist
└── visualizations/             # High-resolution matplotlib visualization charts
    ├── fig1_pareto_abc.png          # Pareto distribution & ABC classification
    ├── fig2_xyz_analysis.png        # Demand CV distribution & XYZ counts
    ├── fig3_abcxyz_matrix.png       # 9-cell control matrix distribution
    ├── fig4_expiry_financial.png    # Expiry cost & financial risk levels
    ├── fig5_stockout.png            # Unfulfilled demand vs stock gap
    ├── fig6_forecast_comparison.png  # Multi-model demand forecast comparison
    ├── fig7_top10_revenue.png       # Top 10 revenue-generating medicines
    ├── fig8_monthly_trend.png       # Overall pharmacy monthly sales trend
    ├── fig9_stock_coverage.png      # Stock coverage ratios (days of supply)
    ├── fig10_expired_loss.png       # Distribution of expired batch losses
    └── fig11_distributions.png      # Key metrics descriptive distributions
```

---

## 🛠️ Analysis Methodology
1. **Data Cleaning:** Trailing junk rows from billing system exports were removed, product names standardized, and dates parsed into standardized datetime objects.
2. **ABC Analysis (Value-Based):** Classified medicines based on cumulative revenue contribution (A: Top 70%, B: Next 20%, C: Bottom 10%).
3. **XYZ Analysis (Demand Variability):** Segmented medicines using the Coefficient of Variation ($CV = \sigma / \mu$) calculated from monthly sales.
   - **X-class ($CV \le 0.30$):** Stable, highly predictable demand.
   - **Y-class ($0.30 < CV \le 0.60$):** Moderate, seasonal demand.
   - **Z-class ($CV > 0.60$):** Erratic, highly unpredictable, or zero demand.
4. **ABC-XYZ Combined Matrix:** Combined value and predictability into a 9-cell decision matrix to assign tailored procurement and stocking rules.
5. **Expiry Risk & Stock-Out Quantification:** Calculated direct financial write-offs from expired stock and estimated lost revenue from unfulfilled customer demand.
6. **Demand Forecasting:** Evaluated four statistical forecasting algorithms on Class-A products using historical data:
   - Simple Moving Average (SMA, 2-month window)
   - Single Exponential Smoothing (SES, $\alpha = 0.3$)
   - Weighted Moving Average (WMA, weights 0.3 / 0.7)
   - Holt's Double Exponential Smoothing (for trend tracking)

---

## 📈 Key Findings
* **Pareto Concentration:** 23 medicines (22.1% of items) generate **69.7% of total revenue** (Class A). Conversely, 55 medicines (52.9%) generate only 10.2% of revenue (Class C).
* **Erratic Demand Profile:** Over **53.8% of the catalog** falls under Z-class, meaning demand is erratic or zero. This makes bulk ordering extremely hazardous.
* **Loss Quantification:** Expiry analysis confirmed a direct loss of **₹52,838** across 50 expired batches.
* **Stock-out Losses:** The clinic suffered 348 units of unfulfilled demand, representing **₹2,695** in lost revenue. The high-value medicine *ZYMOGESIC* drove the majority of this shortfall.
* **Best Forecasting Model:** The 2-month **Simple Moving Average (SMA)** achieved the highest predictive accuracy for the pharmacy's top seller *RAZO 20MG TAB* (MAE = 14 units, MAPE = 2.2%).

---

## 💡 Recommendations & Control Framework
1. **Differentiated Procurement Strategy:**
   - **A-X / B-X (Stable / High Value):** Automated Reorder Points using Economic Order Quantity (EOQ).
   - **A-Y / B-Y (Variable / High Value):** Standard reordering with safety buffer stock.
   - **A-Z (Erratic / High Value):** Just-In-Time (JIT) ordering, procuring only on patient appointments or small weekly batches.
   - **C-Z (Erratic / Low Value):** Demand-triggered ordering. Eliminate bulk orders.
2. **First-In, First-Out (FIFO) Shelf Management:** Align shelf sorting physically so batches closest to expiration are dispensed first.
3. **Monthly Expiry Audits:** Establish a proactive 90-day warning window for batches to run clearances or return to vendors.
4. **Rolling 3-Month SMA Forecasting:** Adopt the SMA forecast model for Class-A medicines to predict ordering quantities, smoothing out manual purchase errors.

---

## 🚀 How to Run the Code

### Prerequisites
Make sure Python 3.8+ is installed on your system. Install project dependencies by running:
```bash
pip install -r requirements.txt
```

### Running the Analysis
To clean the datasets, execute the full statistical analysis, and generate all final visualization plots inside the `visualizations/` directory:
```bash
python final_analysis.py
```

### Generating the Report
To programmatically compile and generate the revised Word report (`FinalReport_June_Revised.docx`):
```bash
python generate_revised_report.py
```
