# 🛒 Smart Retail Analytics Dashboard

A comprehensive retail analytics web application that performs customer segmentation, market basket analysis, and predictive classification on transactional retail data.

## 📊 Project Overview

This project was developed as a **Data Mining semester project**. It transforms raw retail transaction data into actionable business insights through various data mining techniques.

## 📦 Dataset

- **Source:** UCI Machine Learning Repository - Online Retail dataset
- **Records:** 541,909 transactions (Dec 2010 - Dec 2011)
- **Features:** InvoiceNo, StockCode, Description, Quantity, InvoiceDate, UnitPrice, CustomerID, Country

## 🔧 Features & Techniques

### 1. Data Preprocessing
- Cleaned missing CustomerID values (135k+ records removed)
- Filtered out canceled orders
- Created TotalAmount = Quantity × UnitPrice

### 2. RFM Analysis
- Customer scoring based on **R**ecency, **F**requency, **M**onetary value
- Scored and segmented 4,339 customers

### 3. Customer Clustering
- **K-Means Clustering:** 4 distinct customer segments
- **DBSCAN:** Core customer groups with noise detection
- **PCA Visualization:** 2D projection of clusters

### 4. Association Rule Mining
- **Apriori algorithm** for market basket analysis
- Metrics: Support (2%), Confidence (60%), Lift (1.2+)
- Identifies products frequently bought together

### 5. Predictive Classification
- Models: GaussianNB, BernoulliNB, SVM (RBF Kernel)
- Target: Identify top 25% high-value customers
- **Best Result:** SVM achieved **99%+ accuracy**

## 🖥️ Web Dashboard Features

| Section | Description |
|---------|-------------|
| Dashboard | Key metrics (customers, orders, revenue), sales trends, top products/countries |
| Customer Clustering | Interactive PCA visualization, cluster summaries |
| Association Rules | Product affinity analysis with lift scores |
| ML Models | Side-by-side model performance comparison |
| Insights | Automated business recommendations |

## 📈 Key Findings

- 🇬🇧 United Kingdom accounts for 90%+ of total revenue
- 🏆 Top product: "WHITE HANGING HEART T-LIGHT HOLDER" (80,000+ units sold)
- 📅 December shows highest sales (holiday season effect)
- 👥 4 distinct customer segments identified with different behaviors

## 🛠️ Tech Stack

| Category | Technologies |
|----------|--------------|
| Backend | Flask (Python) |
| Frontend | HTML, CSS, JavaScript |
| ML & Data | scikit-learn, pandas, numpy, mlxtend |
| Visualization | Chart.js, Plotly, Matplotlib, Seaborn |

## 🚀 Installation & Setup

```bash
# Clone the repository
git clone https://github.com/MuhammadAzlan70/smart_retail_analytics.git

# Navigate to project directory
cd smart_retail_analytics

# Install dependencies
pip install flask flask-cors pandas numpy scikit-learn mlxtend openpyxl matplotlib seaborn plotly

# Run the application
python app.py

# Open browser and go to
http://localhost:5000

