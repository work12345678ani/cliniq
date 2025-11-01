# Cliniq - A simple management system for Doctors and Patients

## Prerequisites:

Create a virtual environment and install the following necessary packages:

```bash
python3 -m venv .venv

# If you're using Windows, run the following command:
.venv\Scripts\activate

# If you're using macOS/Linux, run the following command:
source .venv/bin/activate

pip install fastapi uvicorn streamlit requests dotenv
```



## Running the program:

Before running the program, make sure to open the `.env` file and set the username and the password for the doctor account. 

Once you're done, run the following commands to start the backend server:

```bash
# If you're using Windows, run the following command:
.venv\Scripts\activate

# If you're using macOS/Linux, run the following command:
source .venv/bin/activate

uvicorn main:app --reload --port 8001
```

And run the following commands to start the frontend server:

```bash
# If you're using Windows, run the following command:
.venv\Scripts\activate

# If you're using macOS/Linux, run the following command:
source .venv/bin/activate

streamlit run frontend.py
```

To access the appointment page, navigate to `http://localhost:8501/` and to access the doctor's page, navigate to `http://localhost:8501/?page=doctor`