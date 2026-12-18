# Insurance Workflow Automation System

A web-based insurance management platform built using Flask and Python. The application streamlines insurance policy management, customer onboarding, KYC verification, policy purchases and claim processing through dedicated user, agent and administrator workflows.

##  About the Project

**Developed by:** Mrinal Pandey

This project aims to simplify and automate the insurance lifecycle by providing a centralized platform connecting customers, insurance agents and administrators.

Users can explore and purchase insurance policies, complete KYC verification, manage their purchased policies and submit insurance claims. Agents can manage policies and review claims, while administrators oversee user accounts, verification requests and system activities.

##  Key Features

### 1. User Management
- User registration with email-based OTP verification.
- User login and session management.
- Personalized user dashboard.
- Account activation and suspension management.

### 2. Insurance Policy Management
- Browse available insurance policies.
- Support for 2-wheeler, 4-wheeler and healthcare insurance.
- Compare multiple insurance policies.
- View premium amounts and coverage details.
- Purchase and manage insurance policies.

### 3. KYC Verification
- Aadhaar and PAN information submission.
- KYC document uploads.
- Validation of submitted identification details.
- Admin-based KYC approval and rejection workflow.

### 4. Insurance Claim Management
- Submit claims against purchased policies.
- Upload supporting claim documents.
- Generate unique claim reference IDs.
- Track claim status.
- Agent-based claim approval and rejection.
- Maintain claim review notes.

### 5. Agent Dashboard
- Dedicated agent registration and login.
- Manage insurance policies.
- Add, edit and delete policies.
- View submitted claims.
- Review and process insurance claims.

### 6. Administrator Dashboard
- Monitor registered users.
- Review pending KYC requests.
- Approve or reject KYC submissions.
- Activate or suspend user accounts.
- View system audit logs.

### 7. Email Notifications
- OTP-based registration verification.
- Automated purchase confirmation emails.
- Periodic purchase-related email notifications using background threads.

##  Technology Stack

| Technology | Purpose |
|---|---|
| Python | Backend development |
| Flask | Web application framework |
| Flask-SQLAlchemy | Database ORM |
| SQLite | Database management |
| Flask-WTF | Form handling and validation |
| WTForms | Input validation |
| Flask-Mail | Email notifications |
| HTML5 | Frontend structure |
| CSS3 | Styling |
| Jinja2 | Dynamic HTML rendering |

##  Project Structure

```text
Insurance_workflow_automation_software/
│
├── app.py                  # Main Flask application
├── requirements.txt        # Python dependencies
├── README.md               # Project documentation
│
├── templates/              # HTML templates
│   ├── login.html
│   ├── register.html
│   ├── dashboard.html
│   ├── policies.html
│   ├── submit_claim.html
│   ├── agent_dashboard.html
│   ├── admin_dashboard.html
│   └── ...
│
├── uploads/                # Uploaded documents
│
├── instance/
│   └── insurance.db        # SQLite database
│
├── testing/                # Test files
│
└── .github/                # GitHub configuration
```

##  Installation and Setup

### Prerequisites
- Python 3.10 or above
- pip
- Git

### 1. Clone the Repository

```bash
git clone <YOUR_REPOSITORY_URL>
cd Insurance_workflow_automation_software
```

### 2. Create a Virtual Environment

```bash
python3 -m venv venv
```

Activate it:

**macOS / Linux**
```bash
source venv/bin/activate
```

**Windows**
```bash
venv\Scripts\activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure Environment Variables

Configure the following environment variables for email functionality and application configuration:

```env
FLASK_SECRET_KEY=your_secret_key

MAIL_USERNAME=your_email@gmail.com
MAIL_PASSWORD=your_gmail_app_password

ADMIN_USERNAME=admin
ADMIN_PASSWORD=your_admin_password
```

Gmail SMTP is used for sending OTPs and automated email notifications. Use a Gmail App Password rather than your regular Gmail password.

### 5. Run the Application

```bash
python app.py
```

Open your browser and navigate to:

```text
http://127.0.0.1:5000/
```

The SQLite database and required tables are initialized automatically when the application starts.

##  Application Workflows

The application supports three primary roles:

- **User:** Register, verify email, complete KYC, purchase policies and submit claims.
- **Insurance Agent:** Manage insurance policies and process customer claims.
- **Administrator:** Manage users, review KYC submissions and monitor system activities.

##  Future Improvements

- Integration with a production payment gateway.
- Enhanced authentication and password security.
- Role-based access control improvements.
- Better document storage and management.
- Automated testing and expanded test coverage.
- Deployment to a cloud hosting platform.

##  Author

**Mrinal Pandey**

- GitHub: [@2905-mrin](https://github.com/2905-mrin)

---

*An independent project focused on building a centralized insurance workflow management platform using Flask, Python and SQLite.*