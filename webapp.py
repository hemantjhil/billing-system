import streamlit as st
import pandas as pd
import sqlite3
from datetime import datetime

# Page Configuration
st.set_page_config(page_title="Billing System", layout="wide")

# Database Connection (Local for testing, Cloud for hosting)
def get_connection():
    return sqlite3.connect('billing_data.db', check_same_thread=False)

def init_db():
    conn = get_connection()
    conn.execute('''CREATE TABLE IF NOT EXISTS bills 
                    (bill_no TEXT, date TEXT, supplier TEXT, buyer TEXT, amount REAL)''')
    conn.commit()

init_db()

# Sidebar Navigation
menu = st.sidebar.selectbox("Menu", ["New Bill", "View History"])

if menu == "New Bill":
    st.header("✨ Create New Bill")
    
    with st.form("bill_form"):
        col1, col2 = st.columns(2)
        bill_no = col1.text_input("Bill Number")
        date = col2.date_input("Bill Date", datetime.now())
        supplier = col1.text_input("Supplier Name")
        buyer = col2.text_input("Buyer Name")
        amount = st.number_input("Amount", min_value=0.0)
        
        if st.form_submit_button("Save Bill"):
            conn = get_connection()
            conn.execute("INSERT INTO bills VALUES (?,?,?,?,?)", 
                         (bill_no, str(date), supplier, buyer, amount))
            conn.commit()
            st.success(f"Bill {bill_no} saved successfully!")

elif menu == "View History":
    st.header("📊 Bill History")
    conn = get_connection()
    df = pd.read_sql("SELECT * FROM bills", conn)
    st.dataframe(df, use_container_width=True)