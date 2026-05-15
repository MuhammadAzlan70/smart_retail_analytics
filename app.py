# app.py - Complete Flask Application (Fixed)
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from flask import Flask, render_template, request, jsonify
from flask_cors import CORS
import io
import base64
from sklearn.preprocessing import StandardScaler
from sklearn.decomposition import PCA
from sklearn.cluster import KMeans, DBSCAN
from sklearn.model_selection import train_test_split
from sklearn.naive_bayes import GaussianNB, BernoulliNB
from sklearn.svm import SVC
from sklearn.metrics import accuracy_score, precision_score, recall_score
from mlxtend.frequent_patterns import apriori, association_rules
import warnings
import os
import json

warnings.filterwarnings("ignore")

app = Flask(__name__)
CORS(app)

# Global variables
data_cleaned = None
rfm = None
rules = None
gnb = None
bnb = None
svm_model = None
scaler = None
pca = None

def load_and_process_data():
    """Load and process the retail data"""
    global data_cleaned, rfm, rules, gnb, bnb, svm_model, scaler, pca
    
    print("Loading data...")
    
    # Try to find the Excel file in current directory
    file_path = "Online Retail.xlsx"
    if not os.path.exists(file_path):
        # Try to find any xlsx file
        xlsx_files = [f for f in os.listdir('.') if f.endswith('.xlsx')]
        if xlsx_files:
            file_path = xlsx_files[0]
            print(f"Found file: {file_path}")
        else:
            return False, "No Excel file found. Please place 'Online Retail.xlsx' in the same directory."
    
    try:
        data = pd.read_excel(file_path, engine="openpyxl")
    except Exception as e:
        return False, f"Error reading file: {str(e)}"
    
    print("Cleaning data...")
    # Clean data
    data_cleaned = data.dropna(subset=['CustomerID'])
    data_cleaned = data_cleaned[~data_cleaned['InvoiceNo'].astype(str).str.startswith('C')]
    data_cleaned['InvoiceDate'] = pd.to_datetime(data_cleaned['InvoiceDate'])
    data_cleaned['TotalAmount'] = data_cleaned['Quantity'] * data_cleaned['UnitPrice']
    
    print("Calculating RFM...")
    # RFM Analysis
    latest_date = data_cleaned['InvoiceDate'].max() + pd.Timedelta(days=1)
    recency = data_cleaned.groupby('CustomerID')['InvoiceDate'].max().reset_index()
    recency['Recency'] = (latest_date - recency['InvoiceDate']).dt.days
    recency = recency[['CustomerID','Recency']]
    
    frequency = data_cleaned.groupby('CustomerID')['InvoiceNo'].nunique().reset_index()
    frequency.columns = ['CustomerID','Frequency']
    
    monetary = data_cleaned.groupby('CustomerID')['TotalAmount'].sum().reset_index()
    monetary.columns = ['CustomerID','Monetary']
    
    rfm = recency.merge(frequency, on='CustomerID').merge(monetary, on='CustomerID')
    
    print("Performing clustering...")
    # Scale RFM
    scaler = StandardScaler()
    rfm_scaled = scaler.fit_transform(rfm[['Recency','Frequency','Monetary']])
    
    # K-Means
    kmeans = KMeans(n_clusters=4, random_state=42)
    rfm['KMeans_Cluster'] = kmeans.fit_predict(rfm_scaled)
    
    # PCA
    pca = PCA(n_components=2)
    rfm_pca = pca.fit_transform(rfm_scaled)
    rfm['PCA1'] = rfm_pca[:, 0]
    rfm['PCA2'] = rfm_pca[:, 1]
    
    print("Mining association rules...")
    # Association Rules - FIXED: replaced applymap with map
    basket = data_cleaned.groupby(['InvoiceNo','Description'])['Quantity'].sum().unstack().fillna(0)
    # Use apply with lambda instead of deprecated applymap
    basket = basket.apply(lambda x: x.map(lambda v: 1 if v > 0 else 0))
    
    freq_items = apriori(basket, min_support=0.02, use_colnames=True)
    rules = association_rules(freq_items, metric="lift", min_threshold=1.2)
    rules = rules[rules['confidence'] >= 0.6].sort_values('lift', ascending=False).head(20)
    
    print("Training models...")
    # Classification Models
    limit = rfm['Monetary'].quantile(0.75)
    rfm['HighValue'] = (rfm['Monetary'] > limit).astype(int)
    
    X = rfm[['Recency','Frequency','Monetary']]
    y = rfm['HighValue']
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.25, random_state=42)
    
    gnb = GaussianNB()
    gnb.fit(X_train, y_train)
    
    X_bin = (X > X.mean()).astype(int)
    Xb_train, Xb_test, yb_train, yb_test = train_test_split(X_bin, y, test_size=0.25, random_state=42)
    bnb = BernoulliNB()
    bnb.fit(Xb_train, yb_train)
    
    svm_model = SVC(kernel='rbf', probability=True, random_state=42)
    svm_model.fit(X_train, y_train)
    
    print("Data processing complete!")
    return True, "Data loaded successfully!"

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/dashboard-data')
def dashboard_data():
    global data_cleaned, rfm
    if data_cleaned is None:
        return jsonify({'error': 'Data not loaded'}), 500
    
    return jsonify({
        'total_customers': int(rfm['CustomerID'].nunique()),
        'total_orders': int(data_cleaned['InvoiceNo'].nunique()),
        'total_revenue': float(data_cleaned['TotalAmount'].sum()),
        'avg_order_value': float(data_cleaned.groupby('InvoiceNo')['TotalAmount'].sum().mean()),
        'top_product': data_cleaned.groupby('Description')['Quantity'].sum().sort_values(ascending=False).index[0] if len(data_cleaned) > 0 else "N/A",
        'top_country': data_cleaned.groupby('Country')['TotalAmount'].sum().sort_values(ascending=False).index[0] if len(data_cleaned) > 0 else "N/A"
    })

@app.route('/api/sales-trend')
def sales_trend():
    global data_cleaned
    if data_cleaned is None:
        return jsonify({'error': 'Data not loaded'}), 500
    
    data_cleaned['Month'] = data_cleaned['InvoiceDate'].dt.to_period('M')
    monthly_sales = data_cleaned.groupby('Month')['TotalAmount'].sum()
    
    return jsonify({
        'months': [str(m) for m in monthly_sales.index],
        'sales': monthly_sales.values.tolist()
    })

@app.route('/api/top-products')
def top_products():
    global data_cleaned
    if data_cleaned is None:
        return jsonify({'error': 'Data not loaded'}), 500
    
    top = data_cleaned.groupby('Description')['Quantity'].sum().sort_values(ascending=False).head(10)
    return jsonify({
        'products': top.index.tolist(),
        'quantities': top.values.tolist()
    })

@app.route('/api/top-countries')
def top_countries():
    global data_cleaned
    if data_cleaned is None:
        return jsonify({'error': 'Data not loaded'}), 500
    
    top = data_cleaned.groupby('Country')['TotalAmount'].sum().sort_values(ascending=False).head(10)
    return jsonify({
        'countries': top.index.tolist(),
        'revenues': top.values.tolist()
    })

@app.route('/api/rfm-data')
def rfm_data():
    global rfm
    if rfm is None:
        return jsonify({'error': 'Data not loaded'}), 500
    
    return jsonify({
        'recency': rfm['Recency'].tolist(),
        'frequency': rfm['Frequency'].tolist(),
        'monetary': rfm['Monetary'].tolist()
    })

@app.route('/api/clusters')
def clusters():
    global rfm
    if rfm is None:
        return jsonify({'error': 'Data not loaded'}), 500
    
    kmeans_summary = rfm.groupby('KMeans_Cluster').agg({
        'Recency': 'mean',
        'Frequency': 'mean',
        'Monetary': 'mean',
        'CustomerID': 'count'
    }).round(2).reset_index()
    kmeans_summary.columns = ['Cluster', 'Avg_Recency', 'Avg_Frequency', 'Avg_Monetary', 'Customer_Count']
    
    return jsonify({
        'kmeans': kmeans_summary.to_dict('records'),
        'pca_data': rfm[['PCA1', 'PCA2', 'KMeans_Cluster']].to_dict('records')
    })

@app.route('/api/association-rules')
def association_rules_data():
    global rules
    if rules is None:
        return jsonify({'error': 'Data not loaded'}), 500
    
    rules_data = []
    for _, row in rules.head(10).iterrows():
        rules_data.append({
            'antecedents': str(list(row['antecedents'])[:2]) if row['antecedents'] else "[]",
            'consequents': str(list(row['consequents'])[:2]) if row['consequents'] else "[]",
            'support': round(row['support'], 3),
            'confidence': round(row['confidence'], 3),
            'lift': round(row['lift'], 3)
        })
    return jsonify(rules_data)

@app.route('/api/model-metrics')
def model_metrics():
    global gnb, bnb, svm_model, rfm
    if gnb is None:
        return jsonify({'error': 'Models not trained'}), 500
    
    X = rfm[['Recency','Frequency','Monetary']]
    y = rfm['HighValue']
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.25, random_state=42)
    
    pred_gnb = gnb.predict(X_test)
    pred_bnb = bnb.predict((X_test > X_test.mean()).astype(int))
    pred_svm = svm_model.predict(X_test)
    
    return jsonify({
        'gaussian_nb': {
            'accuracy': round(accuracy_score(y_test, pred_gnb) * 100, 2),
            'precision': round(precision_score(y_test, pred_gnb) * 100, 2),
            'recall': round(recall_score(y_test, pred_gnb) * 100, 2)
        },
        'bernoulli_nb': {
            'accuracy': round(accuracy_score(y_test, pred_bnb) * 100, 2),
            'precision': round(precision_score(y_test, pred_bnb) * 100, 2),
            'recall': round(recall_score(y_test, pred_bnb) * 100, 2)
        },
        'svm': {
            'accuracy': round(accuracy_score(y_test, pred_svm) * 100, 2),
            'precision': round(precision_score(y_test, pred_svm) * 100, 2),
            'recall': round(recall_score(y_test, pred_svm) * 100, 2)
        }
    })

@app.route('/api/insights')
def insights():
    global rfm, rules
    if rfm is None:
        return jsonify({'error': 'Data not loaded'}), 500
    
    high_value = rfm[rfm['Monetary'] > rfm['Monetary'].quantile(0.75)]
    churn_risk = rfm[rfm['Recency'] > 180]
    loyal = rfm[(rfm['Frequency'] >= 5) & (rfm['Recency'] <= 60)]
    
    insights_data = [
        {'title': 'High-Value Customers', 'description': f'Top 25% of customers contribute to {high_value["Monetary"].sum() / rfm["Monetary"].sum() * 100:.1f}% of total revenue.', 'icon': '💰'},
        {'title': 'Customer Churn Alert', 'description': f'{len(churn_risk)} customers ({len(churn_risk)/len(rfm)*100:.1f}%) haven\'t purchased in over 6 months.', 'icon': '⚠️'},
        {'title': 'Loyal Customers', 'description': f'{len(loyal)} loyal customers ({len(loyal)/len(rfm)*100:.1f}%) make frequent purchases.', 'icon': '⭐'},
        {'title': 'Cross-Selling Opportunity', 'description': 'Analyze frequently bought together items to create product bundles.', 'icon': '📦'}
    ]
    
    if rules is not None and len(rules) > 0:
        top_rule = rules.iloc[0]
        insights_data.append({
            'title': 'Product Association',
            'description': f'Products often bought together with lift of {top_rule["lift"]:.1f}x.',
            'icon': '🔗'
        })
    
    return jsonify(insights_data)

if __name__ == '__main__':
    success, message = load_and_process_data()
    if success:
        print("=" * 50)
        print("✅ Server is running!")
        print("📊 Open http://localhost:5000 in your browser")
        print("=" * 50)
        app.run(debug=True, port=5000)
    else:
        print(f"❌ Error: {message}")
        print("\nPlease ensure you have the Online Retail.xlsx file in the same directory.")