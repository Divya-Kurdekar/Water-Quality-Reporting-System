# Water Quality Reporting System in Village/Ward

## 1. Project Overview

The **Water Quality Reporting System in Village/Ward** is a web-based application developed to help citizens report water contamination problems in their villages or wards and track the status of their complaints.

The system provides a common platform for citizens, administrators, and officers to communicate and manage water quality complaints efficiently.

## 2. Objectives

- Provide an online platform for reporting water contamination issues.
- Allow citizens to track complaint status.
- Help administrators manage complaints and assign officers.
- Enable officers to update complaint progress.
- Maintain water quality testing records.
- Provide information in English and Kannada.
- Improve communication and awareness about local water quality issues.

## 3. Technologies Used

| Technology | Purpose |
|---|---|
| Python | Backend programming |
| Flask | Web application framework |
| SQLite | Database management |
| HTML | Webpage structure |
| CSS | Website styling |
| JavaScript | Frontend functionality |
| Jinja2 | Dynamic HTML templates |
| Git and GitHub | Version control and project hosting |

## 4. Main Features

- Citizen registration and login.
- Admin and officer login.
- Online water contamination complaint submission.
- Complaint status tracking.
- Admin complaint management.
- Officer assignment.
- Complaint progress updates and remarks.
- Water quality testing result records.
- Notification system.
- English and Kannada language support.
- Karnataka district and village location data.

## 5. User Roles

### Citizen
- Register and log in.
- Submit water quality complaints.
- View submitted complaints.
- Track complaint progress.
- Receive notifications.

### Administrator
- Manage complaints.
- Assign complaints to officers.
- Monitor complaint progress.
- Manage water sources and records.

### Officer
- View assigned complaints.
- Update complaint status.
- Add remarks.
- Enter water quality testing results.

## 6. Project Structure

```text
Water-Quality-Reporting-System/
│
├── app.py
├── database.py
├── language.py
├── translations.py
├── requirements.txt
├── .gitignore
├── karnataka_villages.csv
│
├── location_data/
│   ├── district.csv
│   ├── state.csv
│   ├── sub-district.csv
│   └── karnataka_villages.csv
│
├── templates/
│   ├── index.html
│   ├── login.html
│   ├── register.html
│   ├── citizen_dashboard.html
│   ├── admin_dashboard.html
│   ├── officer_dashboard.html
│   └── ...
│
└── static/
    └── css/
        ├── style.css
        └── registration.css
```

## 7. Installation and Execution

### Prerequisites
- Python installed on your computer.
- Visual Studio Code.
- Git (optional).

### Step 1: Clone the repository

```bash
git clone https://github.com/Divya-Kurdekar/mini-project.git
```

### Step 2: Open the project folder

```bash
cd mini-project
```

### Step 3: Create a virtual environment

```bash
python -m venv venv
```

### Step 4: Activate the virtual environment (Windows PowerShell)

```powershell
.\venv\Scripts\Activate.ps1
```

### Step 5: Install dependencies

```bash
pip install -r requirements.txt
```

### Step 6: Run the application

```bash