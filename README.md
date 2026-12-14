
# MedConnect – AI Alert Assistant

## 1. Project Overview

MedConnect is an AI-powered CRM alert assistant designed to help pharmaceutical Medical Representatives (MRs) understand why CRM alerts are generated and identify appropriate follow-up actions.

The application displays CRM alerts and uses an AI workflow to analyze available CRM records, summarize supporting evidence, suggest next actions, and explain the confidence level.

The assistant is designed to support decision-making. It does not replace professional medical judgment or provide diagnosis or treatment advice.

## 2. Business Problem

Medical Representatives receive CRM alerts such as:

- Prescription Decline
- Barriers
- Predicted MCE

These alerts indicate potential issues but do not always explain the underlying context or suggest what the representative should do next.

MedConnect addresses this problem by retrieving relevant CRM information and presenting an AI-generated explanation with supporting evidence.

## 3. Key Features

- Home dashboard displaying CRM alerts.
- Alert details including doctor, hospital/account, brand, date, and alert type.
- Supporting CRM interaction history.
- AI-generated explanation using GPT-4o-mini through OpenRouter.
- Evidence-based summary and suggested next actions.
- Confidence assessment with an explanation.
- Follow-up question and answer functionality.
- Separate follow-up conversations for individual alerts during the application session.
- HCP 360 doctor profile navigation.
- Mark alerts as completed.
- SQLite database for CRM information.

## 4. Technology Stack

- Python
- Streamlit
- SQLite
- SQLAlchemy
- LangGraph
- LangChain OpenAI integration
- OpenRouter
- GPT-4o-mini
- Pydantic
- Python-dotenv
- Pytest

## 5. Project Architecture

```text
MedConnect_AI_Alert_Assistant/
│
├── app.py
│
├── frontend/
│   ├── dashboard.py
│   ├── alert_panel.py
│   ├── hcp_profile.py
│   └── chat_helpers.py
│
├── database/
│   ├── connection.py
│   ├── models.py
│   └── seed_data.py
│
├── ai/
│   ├── llm_client.py
│   ├── prompts.py
│   ├── schemas.py
│   ├── confidence.py
│   └── workflow.py
│
├── tests/
│   ├── test_medconnect.py
│   └── test_database.py
│
├── screenshots/
├── docs/
│
├── .env.example
├── .gitignore
├── requirements.txt
└── README.md
```

## 6. AI Workflow

The application uses a four-node LangGraph workflow:

1. **Retrieve Alert Context** – Retrieves the selected CRM alert and related interactions.
2. **Build Prompt** – Prepares the alert information and supporting evidence for the language model.
3. **Generate AI Response** – Calls GPT-4o-mini through OpenRouter.
4. **Validate Response** – Validates the response using the Pydantic schema and applies the confidence assessment.

## 7. Database

The application uses SQLite and SQLAlchemy.

The database contains the following entities:

- Doctors / Healthcare Professionals
- Hospitals / Accounts
- Pharmaceutical Brands
- CRM Alerts
- Doctor Interactions

The project includes fictional seed data for demonstration and testing.

No real patient or doctor data should be used.

## 8. Installation and Setup

### Prerequisites

- Python 3.10 or later
- Git
- An OpenRouter API key

### Clone the repository

```bash
git clone https://github.com/nithyadevendiran15-droid/MedConnect-AI-Alert-Assistant.gitcd MedConnect_AI_Alert_Assistant
```

### Create a virtual environment

```bash
python -m venv .venv
```

### Activate the environment

Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

### Install dependencies

```bash
pip install -r requirements.txt
```

### Configure environment variables

Create a `.env` file in the project root:

```text
OPENROUTER_API_KEY=your_openrouter_api_key
MODEL_NAME=openai/gpt-4o-mini
```

Never commit your actual API key to GitHub.

### Initialize the database

```bash
python -m database.seed_data
```

### Run the application

```bash
streamlit run app.py
```

## 9. Running Tests

Run the automated test suite:

```bash
python -m pytest -v
```

The tests cover confidence assessment, response validation, malformed JSON handling, API timeout propagation, follow-up conversation key isolation, and database completion persistence.

## 10. Limitations

- Follow-up conversation history is maintained in Streamlit session state and is not persisted across application restarts.
- Confidence assessment uses recent CRM interaction counts and basic contradiction checks. It does not yet provide comprehensive semantic relevance verification.
- AI-generated explanations depend on the quality and completeness of available CRM records.
- The application uses fictional demonstration data.

## 11. Future Enhancements

- Improve semantic relevance assessment for supporting evidence.
- Persist follow-up conversations in the database.
- Improve error recovery and retry handling.
- Enhance dashboard navigation and user interface.
- Expand automated integration and UI testing.

## 12. Conclusion

MedConnect demonstrates how Generative AI, CRM data retrieval, structured output validation, and workflow orchestration can help Medical Representatives understand CRM alerts and organize evidence-based follow-up activities.
