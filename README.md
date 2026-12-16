# Review Radar

An automation that reads customer reviews for an online jewelry store as they come in, sorts them, flags the ones someone should look at today and drafts a reply. Once a week it writes a short note for the team about what customers complained about.

I built it to practise the kind of work an AI automation role does: take a loose business problem, turn it into a workflow, test what the AI gives back and fix it when it breaks.

![main workflow](docs/workflow_main.png)

## The problem

A store with many products gets reviews every day. Most are happy, but some need action fast: a ring that turned someone's finger green, a clasp that broke after two days, a customer asking for their money back. When all reviews land in one list, these get noticed late, and the product team never sees the patterns (for example that one chain keeps breaking).

## What it does

1. A new review is sent to a **webhook** in n8n (any source can do this: the shop, a review platform, a form).
2. The review is checked and cleaned.
3. **Gemini** sorts it into one of 9 categories (size, defect, tarnish, skin reaction, not as described, shipping, price, praise, other), sets the sentiment, decides if it is urgent and drafts a short reply. The answer has to follow a fixed JSON schema, so it can't make up new categories.
   If Gemini is down, the keyword rules take over for that review.
4. The result is saved in **Postgres**. Urgent reviews also get a row in an `alerts` table.
5. Every Monday a second workflow counts the week's reviews and asks Gemini to write a 5 point note for the team. It is told to use only the numbers it gets.
6. A small **MCP server** lets Claude (or any MCP client) ask questions about the reviews, for example "what were the most common problems this week?" or "which products get the most complaints?". It connects with a read only database user.

Without an API key everything still works with simple keyword rules (`LLM_MODE=rules`). I also use these rules as a baseline to see if the AI is actually better.

![weekly note workflow](docs/workflow_digest.png)

## Data

The store is not real. I used public Amazon reviews from the UCSD dataset (Clothing, Shoes and Jewelry, 5-core, 278,677 reviews) and kept the ones about jewelry: 22,447 reviews. `prepare_data.py` takes a sample of 300 with more low ratings than in real life, so there are enough complaints to test on. Reviewer ids and names are not kept.

R. He, J. McAuley. Ups and downs: Modeling the visual evolution of fashion trends with one-class collaborative filtering. WWW, 2016.

## How I checked the results

- **Sentiment vs stars:** a 1 or 2 star review should be negative, 4 or 5 positive. This needs no labels.
- **Category vs my own labels:** I labelled a sample by hand with `scripts/label.py` and compared the model and the keyword rules against it.

`scripts/evaluate.py` prints both and lists the most common mistakes.

## Results

I sent 100 reviews through the workflow with Gemini (`gemini-3.5-flash-lite`, free tier).

| Check | Gemini | Keyword rules |
|---|---|---|
| Category matches my hand labels (29 reviews) | **69%** | 41% |
| Sentiment matches the star rating (100 reviews) | 91 to 93% | (copies the stars) |

20 of the 100 reviews were flagged as urgent, mostly broken clasps and earrings in the first days and "this is not real gold" complaints.

The model is useful where the rules fail. A 4 star review that says the rubber bracelets were worse than expected was "praise" for the rules and "not as described, neutral" for Gemini. A 5 star review that praises the price but complains about slow delivery was "price" for the rules and "shipping" for Gemini.

### Changing the prompt did not move the number

Most mistakes in the first prompt were "quality_defect" vs "not_as_described", so I wrote a second prompt that explains the difference (something broke later vs it was wrong from the moment it arrived). The score stayed at 69%, only the mistakes moved. I had also added a rule that items which are not jewelry (a storage box, a cleaning cloth) should be "other", but in my own labels I had marked them as "praise", so that rule created new mistakes. The third prompt removed it and the score was again 69%.

What I take from this: the remaining mistakes are mostly reviews that fit two categories (a chain that arrived broken and looks cheap), so a better prompt alone will not fix them. The next steps would be agreeing on the category rules with the team first, having a second person label the same reviews to see how often people agree, and adding a few example reviews to the prompt. I stopped here on purpose, because tuning the prompt again and again on the same 29 reviews would make the number look better than it is. All three prompts are in `docs/` and `n8n/prompt.txt`.

### Limits

- 29 labels is a small sample, one review changes the score by about 3 points.
- The jewelry filter is based on words, so a few accessories (a storage tray, a cleaning cloth, ring guards) got in. I found this while labelling.
- The reviews are from 2013 and 2014 and from Amazon, not from a real jewelry shop.

## What went wrong on the way

- **The review text is called `body`, and so is the webhook request body.** My first version read the wrong field. The cleaning step now checks which one is the object.
- **n8n blocks environment variables in nodes by default**, so the API key and the mode were empty. Fixed with `N8N_BLOCK_ENV_ACCESS_IN_NODE=false` in the compose file.
- **The model can answer with a category that is not in the list.** The response schema limits it, and if it still happens the review is saved as `other` instead of breaking the run. I tested this with a fake answer.
- **Sending the same review twice made duplicates**, so saving is an upsert on `review_id`.
- **Gemini sometimes answered "503 Service unavailable"** when the free model was busy, and even 3 retries were not enough, so those reviews were lost. Now the node retries 5 times, and if it still fails the review goes to the keyword rules instead. It is saved as `keyword rules (gemini failed)`, so nothing is lost and I can see how often it happens.
- **The free Gemini tier allows only a few requests per minute**, so the replay script waits between reviews and saves any failed ones to `data/failed.jsonl` to send again.

## Run it

You need Docker Desktop and Python 3.

```bash
cp .env.example .env            # set the two passwords, letters and numbers only
docker compose up -d
```

Open http://localhost:5678 and create the local n8n account. The workflows are already imported and published.

Send reviews to the webhook like a live shop would:

```bash
pip install -r requirements.txt
python scripts/prepare_data.py path/to/reviews_Clothing_Shoes_and_Jewelry_5.json.gz
python scripts/replay.py --limit 50
python scripts/evaluate.py
```

To use Gemini, create a free API key in Google AI Studio, put it in `.env`, set `LLM_MODE=gemini` and run `docker compose up -d` again. The key stays in `.env`, which is not committed. Note that on the free tier Google may use the requests to improve its products, so only send public or test data.

To use the MCP server with Claude Desktop, add this to its config:

```json
{
  "mcpServers": {
    "review-radar": {
      "command": "python",
      "args": ["C:/path/to/review-radar/mcp_server/server.py"]
    }
  }
}
```

## Files

```
db/init.sql                 tables, a stats view and the read only user
n8n/review_radar.json       main workflow (webhook -> classify -> save -> alert)
n8n/weekly_note.json        weekly note workflow
n8n/prompt.txt              the prompt used for sorting reviews
n8n/import.sh               imports the workflows when the stack starts
mcp_server/server.py        MCP tools over the database
scripts/                    data prep, replay, labelling, evaluation, keyword rules
tests/                      pytest
```

## Stack

n8n, Gemini API, PostgreSQL, Docker Compose, Python, MCP
