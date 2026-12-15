# Slide Outline – Used Car Price Insight Assistant

**Prompt used:**
> Create a 7-slide outline to present my mini-project to my trainer. Keep each slide to 3 bullet points.

## Slide 1 – Title
- Used Car Price Insight Assistant (AI-27)
- Your name, batch, date
- Tools: Streamlit, Pandas, Plotly, Groq

## Slide 2 – Problem
- Buyers find it hard to judge a fair used-car price
- Listings vary by year, kilometres and owners
- Need a quick, data-based comparison

## Slide 3 – Solution
- Enter car details and asking price
- Pandas finds similar cars and calculates the median
- Result: FAIR / HIGH / LOW PRICE, or NOT ENOUGH DATA

## Slide 4 – How it works
- Similar car = same brand/model, year ±2, km ±20,000
- Within ±10% of the median = fair price
- Optional Groq AI explains the result

## Slide 5 – Features
- Comparable cars table and Plotly chart
- AI inspection checklist and negotiation tips
- API key kept in secrets, not in code

## Slide 6 – Testing and limits
- Offline unit tests for the core logic
- Dataset is synthetic sample data
- AI text can be wrong; Pandas gives the price result

## Slide 7 – Learnings and next steps
- Prompt design, data validation, deployment
- Next: live Groq tests, prompt v2, real dataset
- Live demo on Streamlit Cloud
