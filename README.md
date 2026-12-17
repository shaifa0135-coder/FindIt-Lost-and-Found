# 🔎 FindIt — Lost and Found Management System

### A Web-Based Platform for Reporting, Discovering, and Recovering Lost Belongings

<p align="center">
  **FindIt | Lost and Found Management System**
</p>

## 1. Project Overview

FindIt is a web-based Lost and Found Management System developed to provide a centralized platform where users can report lost belongings, publish information about found items, search existing reports, and communicate through a structured claim process.

In many places, recovering lost belongings can be difficult because information about lost and found items is scattered across different people and communication channels. FindIt addresses this problem by organizing item reports, claims, user activities, and notifications in one system.

The application provides two main roles:

- **Regular Users:** Can report items, browse listings, submit claims, and manage their activities.
- **Administrators:** Can monitor users, item reports, claims, and system activity through a dedicated admin panel.

The system is developed using Python, Flask, SQLite, HTML, CSS, and JavaScript.

---

## 2. Project Objectives

The main objectives of FindIt are:

1. To create a centralized platform for lost and found item management.
2. To allow users to publish detailed lost and found reports.
3. To make item discovery easier through search and filtering.
4. To provide a structured claim submission and approval process.
5. To notify users about important claim-related updates.
6. To provide administrators with tools for monitoring and managing the platform.
7. To maintain organized records of users, reports, claims, and activities.

---

## 3. System Roles and Functionalities

### 3.1 Regular User

Every registered user receives access to a personal dashboard.

**Account Management**
- Register a new account.
- Log in and log out securely.
- Access a personalized dashboard.

**Item Reporting**
- Submit a Lost Item report.
- Submit a Found Item report.
- Enter item title, category, description, location, and date.
- Upload an item photograph.

**Item Discovery**
- Browse available item reports.
- Search using item title, category, or location.
- Filter reports by Lost or Found type.
- Filter reports by Open or Resolved status.

**Claim Management**
- Submit claims for Found items reported by other users.
- Provide a message explaining the claim.
- View submitted claims through My Claims.
- Review claims received for their own reports.
- Approve or reject received claims.

**Notifications and Activity**
- Receive notifications about claim submissions and decisions.
- View notification history.
- Track recent activities through the dashboard.

### 3.2 Administrator

The administrator has access to a separate protected dashboard.

**Admin Dashboard**
- View total registered users.
- View total item reports.
- View total claims.
- View pending claims.
- Access management sections.

**User Management**
- View registered users.
- Search users by name or email.
- Filter users by role.
- View the dynamically updated result count.

**Report Management**
- View submitted Lost and Found reports.
- Search by item title, reporter, or location.
- Filter by Lost/Found type.
- Filter by Open/Resolved status.
- Delete inappropriate or unnecessary reports.

**Claim Monitoring**
- View claims submitted across the platform.
- Search by item, claimant, reporter, or message.
- Filter by Pending, Approved, or Rejected status.
- Filter by Lost/Found item type.

**Activity Logs**
- Monitor recorded system activities.
- Search activities by username or action.
- Filter activity categories, including registration, login, logout, reports, claims, and administrative actions.

---

## 4. Detailed System Workflow

### 4.1 User Registration and Authentication

1. A visitor opens the FindIt website.
2. The visitor creates an account using the registration form.
3. Account information is stored in the SQLite database.
4. The user logs in using their registered credentials.
5. The system creates a login session.
6. The user is redirected to their dashboard.

Passwords are stored using password hashing rather than being stored as plain text.

### 4.2 Lost and Found Item Reporting

Users can submit two types of reports:

| Report Type | Description |
|---|---|
| Lost | Used when someone has lost a personal belonging. |
| Found | Used when someone has discovered an item belonging to another person. |

Each report contains:
- Item title
- Category
- Description
- Location
- Date
- Item type
- Optional image

Submitted reports are stored in the `items` database table and displayed in the browsing section.

### 4.3 Browsing, Searching, and Filtering

The Browse Items section allows users to explore reports submitted by other users.

Users can:
- Search by title.
- Search by category.
- Search by location.
- Filter by Lost or Found.
- Filter by report status.

The interface displays matching reports and provides an appropriate empty state when no results are found.

### 4.4 Claim Submission and Approval

The claim management system is one of the core functionalities of FindIt.

The process works as follows:

1. A user discovers a Found item that may belong to them.
2. The user submits a claim with a supporting message.
3. The claim is stored in the `claims` table with a Pending status.
4. The original item reporter receives a notification.
5. The reporter opens the Received Claims section.
6. The reporter reviews the claim and chooses to approve or reject it.

**Claim approval logic:**

When a claim is approved:
- The selected claim status becomes Approved.
- The associated item status changes to Resolved.
- Other pending claims for the same item are automatically rejected.
- The relevant claimants receive notifications.

When a claim is rejected:
- Its status becomes Rejected.
- The claimant receives a notification.

This process helps prevent multiple claims from being approved for the same item.

### 4.5 Notification Management

FindIt includes a dedicated Notification Center.

Notifications are generated for important events, including:
- A user submitting a claim.
- A reporter approving a claim.
- A reporter rejecting a claim.
- Other pending claims being automatically rejected after approval.

Users can open their notifications, and the system records whether a notification has been read.

### 4.6 Administrator Workflow

The administrator accesses the protected admin dashboard.

From there, the administrator can navigate to:

1. User Management
2. Report Management
3. Claim Monitoring
4. Activity Logs

Administrative actions are protected by role-based authorization. The application checks the user's actual role in the database before allowing access to administrator routes.

When an administrator deletes a report, associated claims are deleted first to maintain database consistency. The deletion is also recorded in the activity logs.

---

## 5. Database Design

FindIt uses SQLite as its relational database management system.

The application contains five main database tables.

### 5.1 Users Table

Stores registered account information.

| Field | Description |
|---|---|
| id | Unique user identifier |
| name | User's name |
| email | User's email address |
| password | Hashed password |
| role | User role: user or admin |
| created_at | Account creation timestamp |

### 5.2 Items Table

Stores all Lost and Found reports.

| Field | Description |
|---|---|
| id | Unique item identifier |
| user_id | ID of the user who submitted the report |
| title | Item name |
| category | Item category |
| description | Item details |
| location | Lost or found location |
| item_date | Date associated with the item |
| item_type | Lost or Found |
| image | Uploaded image path |
| status | Open or Resolved |
| created_at | Report creation timestamp |

### 5.3 Claims Table

Stores claims submitted by users.

| Field | Description |
|---|---|
| id | Unique claim identifier |
| item_id | Related item identifier |
| user_id | Claimant's user identifier |
| message | Claim explanation |
| status | Pending, Approved, or Rejected |
| created_at | Claim submission timestamp |

### 5.4 Activity Logs Table

Maintains a record of important system activities.

| Field | Description |
|---|---|
| id | Unique log identifier |
| user_id | User associated with the activity |
| action | Description of the activity |
| created_at | Activity timestamp |

### 5.5 Notifications Table

Stores user-specific notifications.

| Field | Description |
|---|---|
| id | Unique notification identifier |
| user_id | Notification recipient |
| message | Notification content |
| link | Related application destination |
| is_read | Read/unread status |
| created_at | Notification timestamp |

### Database Relationships

- One user can submit multiple item reports.
- One user can submit multiple claims.
- One item can have multiple associated claims.
- One user can receive multiple notifications.
- One user can have multiple activity log entries.

The database uses identifiers to connect related records.

---

## 6. System Architecture

FindIt follows a Flask-based web application architecture.

**Presentation Layer**
- HTML templates display application pages.
- CSS provides the interface design and responsive layouts.
- JavaScript handles client-side interactions.

**Application Layer**
- Flask handles HTTP requests and responses.
- Routes manage registration, login, reports, browsing, claims, notifications, and administration.
- Session management identifies authenticated users.
- Authorization controls access to protected routes.

**Data Layer**
- SQLite stores users, items, claims, activity logs, and notifications.
- Database functions manage connections and initialize database tables.

### Request Processing Flow

```text
User / Administrator
         |
         v
   Web Browser
         |
         v
 HTML + CSS + JavaScript
         |
         v
     Flask App
         |
         v
   Application Routes
         |
         v
   Database Models
         |
         v
     SQLite DB
         |
         v
 Response to Browser
```

---

## 7. Technologies and Tools

| Technology | Application in FindIt |
|---|---|
| Python | Backend programming and application logic |
| Flask | Routing, request handling, and session management |
| SQLite | Relational database storage |
| HTML5 | Structure of web pages |
| CSS3 | Layout, styling, and responsive design |
| JavaScript | Client-side search, filtering, and interface interactions |
| Jinja2 | Dynamic rendering of Flask templates |
| Werkzeug | Password hashing and authentication utilities |
| Visual Studio Code | Development environment |
| Git and GitHub | Version control and source code hosting |

---

## 8. Project Directory Structure

```text
FindIt-Lost-and-Found/
│
├── app/
│   │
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
│   │   ├── admin_dashboard.html
│   │   ├── admin_users.html
│   │   ├── admin_reports.html
│   │   ├── admin_claims.html
│   │   └── admin_activity_logs.html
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
│
├── run.py
├── requirements.txt
├── README.md
└── .gitignore
```

**Important files:**

- `run.py` — Application entry point.
- `app/__init__.py` — Flask application initialization.
- `app/routes.py` — Application routes and business logic.
- `app/models.py` — SQLite database connection and initialization.
- `app/templates/` — HTML pages.
- `app/static/css/` — Stylesheets.
- `app/static/uploads/` — Uploaded item images.
- `requirements.txt` — Python dependencies.

---

## 9. Security and Validation

The project includes several measures to protect application functionality:

- Password hashing for account credentials.
- Login-required protection for authenticated pages.
- Administrator-only route protection.
- Database role verification for administrator access.
- Parameterized SQL queries.
- Ownership checks when accessing user-specific notifications.
- Validation of uploaded image formats.
- A 5 MB maximum image upload size.
- Server-generated unique filenames for uploaded images.
- POST requests for sensitive actions such as report deletion and claim decisions.

---

## 10. Installation and Execution

### Prerequisites

Install:
- Python 3
- Git
- Visual Studio Code (recommended)

### Step 1: Clone the Repository

```bash
git clone https://github.com/shaifa0135-coder/FindIt-Lost-and-Found.git
```

### Step 2: Navigate to the Project

```bash
cd FindIt-Lost-and-Found
```

### Step 3: Create a Virtual Environment

```bash
python -m venv .venv
```

### Step 4: Activate the Environment

**Windows CMD:**

```cmd
.venv\Scripts\activate
```

**Windows PowerShell:**

```powershell
.\.venv\Scripts\Activate.ps1
```

### Step 5: Install Dependencies

```bash
pip install -r requirements.txt
```

### Step 6: Start the Application

```bash
python run.py
```

### Step 7: Open FindIt

Open your browser and visit:

```text
http://127.0.0.1:5000/
```

Register a new account to begin using the application.

**Database note:** The local SQLite database is excluded from this GitHub repository. The Flask application must initialize its database tables when setting up a fresh installation.

---

## 11. Testing and Demonstration

The following workflows can be demonstrated during project evaluation:

| Test Scenario | Expected Result |
|---|---|
| Register a new user | Account is created |
| Log in | User dashboard opens |
| Submit a Lost report | Report appears in the system |
| Submit a Found report | Found listing is available |
| Search for an item | Matching reports are displayed |
| Submit a claim | Claim is recorded as Pending |
| Approve a claim | Claim becomes Approved and item becomes Resolved |
| Reject a claim | Claim becomes Rejected |
| Receive a notification | Notification appears in the Notification Center |
| Open admin dashboard as a user | Access is denied |
| Open admin dashboard as an admin | Admin dashboard is accessible |
| Delete a report as admin | Report and associated claims are removed |

---

## 12. Limitations

- The application is an academic project and has not been deployed as a production service.
- Users must provide accurate item descriptions and locations.
- Item matching is based on browsing and searching; automatic AI-based matching is not implemented.
- Notifications are managed within the application rather than through an external email service.
- The application currently uses a local SQLite database.

---

## 13. Future Enhancements

Possible future improvements include:

- Email-based notifications.
- Advanced item matching.
- More detailed analytics and reporting.
- Additional item verification mechanisms.
- Deployment to a public hosting platform.
- Improved mobile accessibility.

---

## 14. Project Team

**Project Title:** FindIt — Lost and Found Management System

**Project Category:** Web-Based Software Application

**Developed by:**
- Ali Anisa Shaifa

**Development Tools:** Visual Studio Code, Python, Flask, SQLite, HTML, CSS, JavaScript, Git, and GitHub.

---

## 15. Repository

**GitHub Repository:**  
https://github.com/shaifa0135-coder/FindIt-Lost-and-Found

---

<p align="center">

**FindIt — Helping Lost Belongings Find Their Way Home.**

</p>