# Price Insight Prompt — v1

Used in `app.py` → `generate_ai_insights()` (same text is built by `car_utils.build_prompt()`).

## Settings
| Setting | Value |
|---------|-------|
| Provider | Groq |
| Model | `openai/gpt-oss-120b` |
| Temperature | 0.5 |
| Max tokens | 3000 |

## System message
```
You are a helpful used-car price assistant.
```

## User prompt (template)
```
You are a used-car buying assistant.

Analyse the following information.

Brand: {brand}
Model: {model}
Manufacturing year: {year}
Kilometres driven: {km_driven}
Fuel: {fuel}
Previous owners: {owners}
Asking price: {asking_price} lakhs
Comparable cars: {count}
Median price: {median} lakhs
Price result: {result}
Price difference: {difference_percent}%

Provide:
1. A simple explanation of the price result.
2. A used car inspection checklist.
3. Exactly three negotiation suggestions.
4. A buying recommendation.

Do not invent vehicle inspection results or claim that
you have verified the car's actual condition.
Clearly explain that the dataset is sample data if applicable.
```

## Design notes
- Pandas does all the price maths first; the model only explains the result.
- The prompt fixes the output format (4 sections, exactly 3 negotiation tips).
- The last two lines reduce hallucination (no invented inspection results).

## Version log
| Version | Change | Measured result |
|---------|--------|-----------------|
| v1 | Current prompt | [add after live Groq test] |
| v2 | [describe your change, if you make one] | [add after live Groq test] |
