![Paper-cut picture of a fish, a cooking pot with a thermometer, and a lemon](static/kitchen.svg)

# Food Safety Assistant

Ask a restaurant food-safety question in plain English and get an answer from the official **FDA Food Code 2026**, with the rule and page shown. If the answer isn't in the document, it says "I don't know".

**[Try the live app](https://food-safety-assistant-aboli-wanare.streamlit.app)** (if it's asleep, click the button to wake it up)

## Results

Tested once on 30 questions that were not used while building it:

| Test | Result |
|---|---|
| Questions the Food Code answers | **17 of 20** used the right rule |
| Questions it doesn't cover | **10 of 10** refused |

I also checked the 17 answers against the PDF. 15 were fully right, one left out a condition, and one gave a wrong cleaning time.

## How it works

1. **Split by rule.** The Food Code is a 732-page PDF. The app cuts its rules section into 401 complete rules, such as 3-501.16, instead of fixed-size pieces.
2. **Translate the question.** People say "fridge", but the rules say "time/temperature control for safety food". An AI model rewrites the question in the document's own words.
3. **Search by meaning.** The question and the rewrite are both compared with every rule, using `bge-small-en-v1.5` embeddings.
4. **Answer from whole rules.** The 6 best rules go to Gemini 3.5 Flash-Lite, which must answer only from them and cite each one.
5. **Check the source.** A citation counts only if that rule was really given to the model. With no valid source, the app says "I don't know". Page numbers come from the data, never from the model.

## What improved the search

Measured on 20 development questions, by whether the right page came back:

| Version | Right page first | In top 5 |
|---|---|---|
| Fixed-size pieces | 4 | 10 |
| Split by rule | 11 | 16 |
| Split by rule, with the question rewritten | 14 | 19 |

Two more problems showed up only by reading the answers:

- **Missing numbers.** Long rules were cut into several pieces, so the chicken temperature could be left out of what the model saw. Now the search uses small pieces, but the model gets the whole rule.
- **Giving up too early.** The model said "I don't know" even with the right rule in front of it. Raising its thinking level from minimal to low fixed the cases I tested.

## Limitations

- The test set is small, and each question was run once. Answers can vary between runs.
- It missed questions about dented cans and rinsing vegetables in a hand sink. A third miss, about pests, gave a correct answer from a rule that wasn't in my answer key.
- The Food Code is a model for US rules. Local rules may be different, so this is a demo, not official advice.
- It runs on a free AI plan with a daily limit.

## Run it yourself

1. Get a free key from [Google AI Studio](https://aistudio.google.com/apikey) and put it in a file named `.env`:
   ```
   GEMINI_API_KEY=your_key
   ```
2. Install and start the app:
   ```bash
   pip install -r requirements.txt
   streamlit run app.py
   ```

The search data is already included. To rebuild it from the PDF, run `python prepare.py`.

## Files

- `app.py`: the web page
- `assistant.py`: search, answers and source checking
- `prepare.py`: turns the PDF into searchable rules
- `build.ipynb`: the experiments, step by step
- `results_dev.txt`, `results_final.txt`: test answers

## Author

Aboli Wanare, final-year B.E. Artificial Intelligence & Data Science. [LinkedIn](https://www.linkedin.com/in/aboli-wanare)
