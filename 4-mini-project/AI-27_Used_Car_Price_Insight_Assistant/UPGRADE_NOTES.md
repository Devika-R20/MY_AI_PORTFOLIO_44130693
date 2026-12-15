# Corrected project notes

- `app.py` now imports and uses the shared functions in `car_utils.py`.
- Dataset validation, comparable-car filtering, median calculation and prompt
  construction are maintained in one place.
- The supplied CSV dataset and the original project feature set are retained.
- Groq remains optional; price analysis works without a key.
- Windows instructions use `.venv\Scripts\python.exe -m streamlit run app.py`
  so the project does not need to launch `streamlit.exe` directly.
- A Windows Application Control block on PyArrow is an operating-system policy
  issue and must be reviewed by the device administrator.
