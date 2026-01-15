# Billing Management System

A Windows desktop application for managing billing records with an easy-to-use interface.

## Features

- **Bill Entry Form**: Enter bill details including:
  - Bill Date
  - Bill Number
  - Supplier Name
  - Buyer Name
  - Payment Term (in days)
  - Payment Date
  - Bill Amount
  - Commission Percent
  - Automatic calculation of Commission Amount and Overdue Days

- **View & Search Bills**: 
  - View all saved bills in a table format
  - Search bills by Bill No, Supplier Name, or Buyer Name
  - Delete bills
  - Refresh the list

- **Data Storage**: All bills are stored in a local SQLite database (`billing_data.db`)

## Installation

### Option 1: Using Pre-built Executable

1. Download the `BillingSystem.exe` from the `dist` folder
2. Double-click to run (no installation required)
3. The database file will be created automatically in the same folder as the executable

### Option 2: Building from Source

#### Prerequisites
- Python 3.7 or higher
- pip (Python package manager)

#### Steps

1. **Install Python** (if not already installed)
   - Download from https://www.python.org/downloads/
   - Make sure to check "Add Python to PATH" during installation

2. **Install Dependencies**
   ```bash
   pip install -r requirements.txt
   ```

3. **Build Executable**
   - On Windows: Double-click `build_exe.bat`
   - Or run manually:
     ```bash
     pyinstaller --onefile --windowed --name "BillingSystem" billing_app.py
     ```

4. **Run the Application**
   - The executable will be in the `dist` folder
   - Double-click `BillingSystem.exe` to run

### Option 3: Run Directly with Python

1. Install Python 3.7+
2. Run the application:
   ```bash
   python billing_app.py
   ```

## Usage

### Entering a New Bill

1. Open the application
2. Go to the "New Bill Entry" tab
3. Fill in the required fields:
   - **Bill Date**: Enter in DD/MM/YYYY format (e.g., 01/01/2025)
   - **Bill No**: Enter the bill number
   - **Supplier Name**: Enter supplier name
   - **Buyer Name**: Enter buyer name
   - **Payment Term**: Enter number of days (e.g., 90)
   - **Payment Date**: Enter in DD/MM/YYYY format (optional)
   - **Bill Amount**: Enter the bill amount
   - **Commission Percent**: Enter commission percentage (e.g., 1 for 1%)

4. Click "Calculate Commission" to see the calculated commission amount and overdue days
5. Click "Save Bill" to save the record
6. Click "Clear Form" to reset all fields

### Viewing Bills

1. Go to the "View Bills" tab
2. All saved bills are displayed in a table
3. Use the search box to filter bills by Bill No, Supplier Name, or Buyer Name
4. Select a bill and click "Delete Selected" to remove it
5. Click "Refresh" to reload all bills

## Data Format

- **Date Format**: DD/MM/YYYY (e.g., 01/01/2025)
- **Bill Amount**: Numeric value (e.g., 22000)
- **Commission Percent**: Numeric value (e.g., 1 for 1%)
- **Payment Term**: Number of days (e.g., 90)

## Database

The application uses SQLite database (`billing_data.db`) which is automatically created in the same directory as the executable. The database contains all your billing records and persists between sessions.

## Troubleshooting

- **"Python is not recognized"**: Make sure Python is installed and added to PATH
- **Date format errors**: Use DD/MM/YYYY format (e.g., 01/01/2025)
- **Database errors**: Make sure the application has write permissions in its directory
- **Executable not working**: Try running with Python directly: `python billing_app.py`

## Technical Details

- **Language**: Python 3
- **GUI Framework**: Tkinter
- **Database**: SQLite
- **Build Tool**: PyInstaller

## License

This project is provided as-is for personal or commercial use.
