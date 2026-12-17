# 🔎 FindIt — Lost and Found Management System

**A Web-Based Platform for Reporting, Discovering, and Recovering Lost Items**

FindIt is a web-based Lost and Found Management System developed to make it easier for people to report lost belongings, publish found items, search reports, and submit claims to recover their belongings.

The system provides separate user and administrator functionalities, helping organize the entire lost-and-found process through a centralized platform.

---

## 📸 Project Preview

<!-- Add your dashboard screenshot at docs/images/findit-dashboard.png -->

![FindIt Dashboard](docs/images/findit-dashboard.png)

---

## ✨ Key Features

### 👤 User Features
- User registration and secure login.
- Personalized user dashboard with activity statistics.
- Report lost and found items.
- Upload images of reported items.
- Browse all available reports.
- Search by item title, category, and location.
- Filter reports by Lost/Found and status.
- Submit claims for found items.
- View submitted and received claims.
- Approve or reject claims for reported items.
- Receive notifications about claim updates.
- Track recent activity.

### 🛡️ Administrator Features
- Dedicated administrator dashboard.
- View system statistics.
- Manage registered users.
- Monitor and manage item reports.
- Monitor claims and their statuses.
- View system activity logs.
- Delete inappropriate or unnecessary reports.

---

## 🛠️ Technologies Used

| Technology | Purpose |
|---|---|
| Python | Backend programming |
| Flask | Web application framework |
| SQLite | Database management |
| HTML5 | Webpage structure |
| CSS3 | Styling and responsive design |
| JavaScript | Interactive frontend functionality |
| Jinja2 | Dynamic HTML templates |

---

## ⚙️ Installation and Setup

Follow these steps to run FindIt on your local computer.

### 1. Clone the Repository

```bash
git clone https://github.com/shaifa0135-coder/FindIt-Lost-and-Found.git
```

### 2. Open the Project Directory

```bash
cd FindIt-Lost-and-Found
```

### 3. Create a Virtual Environment

```bash
python -m venv .venv
```

### 4. Activate the Virtual Environment

**Windows Command Prompt:**

```bash
.venv\Scripts\activate
```

**Windows PowerShell:**

```powershell
.\.venv\Scripts\Activate.ps1
```

### 5. Install Dependencies

```bash
pip install -r requirements.txt
```

### 6. Run the Application

```bash
python run.py
```

### 7. Open in Your Browser

Visit:

```text
http://127.0.0.1:5000/
```

---

## 📁 Project Structure

```text
FindIt-Lost-and-Found/
│
├── app/
│   ├── templates/
│   │   ├── index.html
│   │   ├── login.html
│   │   ├── register.html
│   │   ├── dashboard.html
│   │   ├── report.html
│   │   ├── browse.html
│   │   ├── my_claims.html
│   │   ├── received_claims.html
│   │   ├── notifications.html
│   │   └── admin_*.html
│   │
│   ├── static/
│   │   ├── css/
│   │   └── uploads/
│   │
│   ├── __init__.py
│   ├── models.py
│   └── routes.py
│
├── database/
├── tests/
├── run.py
├── requirements.txt
├── README