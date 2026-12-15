# Reflection — Personal AI Portfolio

## What AI did well
AI assistance helped me plan the Used Car Price Insight Assistant, draft prompt templates, organize the Streamlit project and write input-validation code for the car dataset. It was also useful for suggesting test cases and helping document the project clearly.

## Where AI failed or needed checking
AI-generated code can look complete while still missing edge cases. [Write one real example from your own work here, e.g. a validation rule it missed, a wrong column name, or a Pandas error you had to fix, and say how you changed it.] The language model can also give plausible but incorrect price insights, so its answers must be checked against the actual data.

## What I learned
- Prompts should define the expected output format and constraints clearly.
- AI output must be checked by ordinary code (for example, validating the data and the response before showing it).
- Tests should cover invalid files, missing fields, wrong data types, out-of-range values (year, km driven, price) and API failures.
- A price insight from the model is a helpful signal, not proof of the real market price.
- Personal and confidential information, and API keys, should not be sent to an external model or pushed to GitHub.
- Test results must be reported honestly; offline tests do not prove that live API responses work.

## What I will do differently
I will test more edge cases before calling a feature complete, keep a record of prompt changes, compare before-and-after results using the same inputs, and ask someone with car-market knowledge to review the insights. I will complete the live Groq test cases and fill in measured results rather than estimating them.

## Current status
- Input validation code: [add the number of tests run and passed, only after running them]
- Live Groq test cases: [pending / completed]
- Streamlit Cloud deployment: [pending / completed]
- Expert review: [pending / completed]
- Prompt v1/v2 measured comparison: [pending / completed]
