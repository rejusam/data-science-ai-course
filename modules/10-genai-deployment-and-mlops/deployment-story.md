# From train.py to a live API: the penguin deployment story

Module 10, slides 33-49 (and the cloud slides 20-32). Built 2 Dec 2026.
Every command and output below was run on that date.

Code used:

| Where | What |
|---|---|
| `deploy-demo/` | Train, API, tests, drift check, Dockerfile, Streamlit (runs on the laptop) |
| https://github.com/rejusam/penguin-api-demo | The same API in its own repo, with CI that tests it and publishes the image |
| `aws-lambda/` | The same box deployed to AWS Lambda; deploy and tear-down steps |
| `notebooks/call-the-penguin-api.ipynb` | Students call the live API from a notebook |
| `notebooks/deployment.ipynb` | The notebook version: pipeline, save, API, Docker, sharing the image on Docker Hub |

---

## The story in one line

> A ranger in Antarctica measures a penguin. There is no Jupyter on the ice.
> How does our model get from a notebook to her phone?

Order of the session: **use it first, then open it up.** Students call the
live model before they see any code, so every later step answers a question
they already have ("how did that work?").

```
Act 1  Use it          students call the live model on AWS
Act 2  The API         how app.py is written
Act 3  Run it          uvicorn on the laptop, the /docs page, the log
Act 4  Test it         pytest
Act 5  Box it          Dockerfile, image, container, Docker Desktop
Act 6  Automate it     GitHub Actions tests and publishes the image
Act 7  Ship it         the same box on AWS: ECR, Lambda, IAM, Function URL, logs
Act 8  Keys            what the token is and how real teams handle secrets
Act 9  Real life       on demand vs batch, and what surrounds every deployment
```

---

## Act 1. Use it (10 min)

**Say:** "I have put a penguin model on the internet. You are the ranger.
Ask it a question."

Students get two things in Slack: the **web address** and the **class token**.

**Easiest way: the browser.**

1. Open `<web address>/docs`.
2. Click **POST /predict**, then **Try it out**.
3. Type the class token in the `x-token` box.
4. Replace the example body with:
   ```json
   {
     "culmen_length_mm": 46.5,
     "culmen_depth_mm": 14.8,
     "flipper_length_mm": 217,
     "body_mass_g": 5200
   }
   ```
5. Click **Execute**. Expected: `{"species": "Gentoo", "confidence": 0.997}`.

**Then the notebook** `notebooks/call-the-penguin-api.ipynb`: the same calls from
Python, the two failures, and the speed of a cold start.

**Ask the class:**
- Who got an answer in under a second? Who waited much longer? (The first
  caller after a quiet spell waits for a cold start; Act 7 explains it.)
- Clear the token and press Execute again. What came back? (`401`)
- Set the body mass to `-5`. What now? (`422`)

**Say:** "You just used a deployed model. You did not install scikit-learn,
download the data or train anything. That is the point of deployment."

---

## Act 2. How app.py is written (15 min)

Open `deploy-demo/app.py`. An API is a program that waits for requests
and sends answers back. FastAPI lets us write one in a few dozen lines.

### The four building blocks

**1. Create the app.**

```python
from fastapi import FastAPI

app = FastAPI(title="Penguin species API")
```

`app` is the web service. `uvicorn app:app` means "in the file `app.py`,
run the object called `app`".

**2. Load the model once, at the top.**

```python
model = joblib.load("model.joblib")
```

This runs once when the server starts, not on every request. Loading on
every request would make each answer slow.

**3. An endpoint = a function with an address above it.**

```python
@app.get("/health")
def health():
    return {"status": "ok"}
```

| Piece | Meaning |
|---|---|
| `@app.get(...)` | A **decorator**: "when someone sends a GET request..." |
| `"/health"` | "...to this address..." |
| `def health():` | "...run this function..." |
| `return {...}` | "...and send this back as JSON." |

`GET` asks for something. `POST` sends data in. Predictions use `POST`
because we send four numbers.

**4. Describe what the input must look like.**

```python
class Penguin(BaseModel):
    culmen_length_mm: float = Field(gt=0, lt=100)
    culmen_depth_mm: float = Field(gt=0, lt=50)
    flipper_length_mm: float = Field(gt=0, lt=300)
    body_mass_g: float = Field(gt=0, lt=10000)
```

This is a **Pydantic** model. FastAPI checks every request against it
before our code runs. A missing field, a word instead of a number, or
`-5` grams is refused with `422`. `gt` = greater than, `lt` = less than.

### The prediction endpoint, step by step

```python
@app.post("/predict")
def predict(penguin: Penguin, x_token: str = Header(default="")):
```

- `penguin: Penguin`: the request body must match the `Penguin` rules.
- `x_token: str = Header(...)`: read the `x-token` header (FastAPI turns
  the `_` into `-`).

Inside, in order:

| Line(s) | What happens | Status if it fails |
|---|---|---|
| `if API_TOKEN is None:` | Server was started without a token | 500 |
| `if x_token != API_TOKEN:` | Caller sent the wrong token | 401 |
| `pd.DataFrame([penguin.model_dump()])` | Turn the request into a one-row table, same columns as training | |
| `model.predict(one_row)[0]` | The species | |
| `model.predict_proba(one_row)[0].max()` | How sure | |
| `return {...}` | Send JSON back | 200 |

### Status codes students will see

| Code | Meaning | In our API |
|---|---|---|
| 200 | OK | A prediction |
| 401 | Who are you? | Wrong or missing token |
| 404 | No such address | `/` and `/favicon.ico` (we never made them) |
| 422 | That input makes no sense | Missing field, text, negative weight |
| 500 | The server broke | No token was set when it started |

### Exercise: add your own endpoint

Add this under `health`, save, and `--reload` restarts the server by itself:

```python
@app.get("/species")
def species():
    # The three answers the model can give
    return {"species": ["Adelie", "Chinstrap", "Gentoo"]}
```

Refresh `/docs`: the new endpoint is there, with a Try it out button.
FastAPI wrote the documentation page from the code.

---

## Act 3. Run it on the laptop (10 min)

Terminal 1, in `deploy-demo/`, with `dsai` active:

```
python train.py
export API_TOKEN=demo-token-for-class
uvicorn app:app --reload
```

On Windows (Anaconda Prompt) the token line is
`set API_TOKEN=demo-token-for-class`.

The terminal now waits. That is the server. Open
http://127.0.0.1:8000/docs and repeat Act 1 against the laptop.

**Put the terminal next to the browser.** Every click on Execute adds a line:

```
INFO:     127.0.0.1:59582 - "GET /health HTTP/1.1" 200 OK
INFO:     127.0.0.1:59578 - "GET / HTTP/1.1" 404 Not Found
```

That is the server's **log**: who asked, for what, and how it went. No
penguin measurements are written to it. In real systems, monitoring tools
read logs like this.

`Ctrl+C` stops the server. Refresh the page: gone.

### Calling it from a terminal (Terminal 2)

Mac/Linux:

```
curl http://127.0.0.1:8000/health

curl -X POST http://127.0.0.1:8000/predict \
  -H "Content-Type: application/json" \
  -H "x-token: demo-token-for-class" \
  -d '{"culmen_length_mm": 46.5, "culmen_depth_mm": 14.8, "flipper_length_mm": 217, "body_mass_g": 5200}'
```

| Part | Meaning |
|---|---|
| `curl` | A terminal program that sends web requests |
| `-X POST` | Send data in (not just ask) |
| `-H "..."` | A header: extra information on the envelope |
| `-d '...'` | The data: our penguin as JSON |

Windows (Anaconda Prompt) cannot use single quotes or `\`. One line, with
`\"` inside:

```
curl -X POST http://127.0.0.1:8000/predict -H "Content-Type: application/json" -H "x-token: demo-token-for-class" -d "{\"culmen_length_mm\": 46.5, \"culmen_depth_mm\": 14.8, \"flipper_length_mm\": 217, \"body_mass_g\": 5200}"
```

Try: remove the `x-token` line (401), change `5200` to `-5` (422).

---

## Act 4. Test it (5 min)

```
pytest -q
```

`test_model.py` checks: the file loads, accuracy is at least 0.90, the API
says Adelie for a real Adelie, a wrong token gets 401, `-5` grams gets 422.

`TestClient` in those tests is a pretend browser: it calls the API without
starting a server.

**Say:** "These checks are the robot that says do not ship. In Act 6 GitHub
runs them for us on every change."

---

## Act 5. Box it: Docker (15 min)

### The idea

"It works on my machine" is the problem: other computers have other
versions of Python and scikit-learn. A container packs the code, the exact
libraries and the model into one box that runs the same everywhere.

| Word | Analogy | Here |
|---|---|---|
| Dockerfile | The recipe | `Dockerfile` |
| Image | The frozen meal: cooked once, sealed | `penguin-api` |
| Container | One meal heated up and being eaten | What `docker run` starts |
| Registry | The supermarket freezer | `ghcr.io` (GitHub), ECR (AWS) |

### How the Dockerfile is written

Each line is one step, run from top to bottom:

```dockerfile
FROM python:3.11-slim                 # start from a clean Linux with Python 3.11
WORKDIR /app                          # work inside the folder /app
COPY requirements.txt .               # bring in the list of libraries...
RUN pip install --no-cache-dir -r requirements.txt   # ...and install those exact versions
COPY app.py model.joblib ./           # bring in our code and the trained model
RUN useradd --create-home appuser     # make an ordinary user...
USER appuser                          # ...and run as them, not as the all-powerful root
CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8000"]   # what to run when the box starts
```

Why `requirements.txt` is copied **before** the code: Docker remembers
(caches) each step. Change `app.py`, and Docker reuses the slow `pip install`
step from last time. Only the steps after the change run again.

`--host 0.0.0.0`: listen to requests from outside the box, not only from
inside it.

### Build and run

```
docker build -t penguin-api .
docker run --name penguin -p 8000:8000 -e API_TOKEN=demo-token-for-class penguin-api
```

| Flag | Meaning |
|---|---|
| `-t penguin-api` | Name (tag) the image |
| `--name penguin` | Name the container (otherwise Docker invents one, like `condescending_williams`) |
| `-p 8000:8000` | Laptop door 8000 leads to box door 8000. Without it, nobody outside can reach the API |
| `-e API_TOKEN=...` | Hand the box a setting when it starts. The token is not baked into the image |

### Tour of Docker Desktop

**Images** (left menu): `penguin-api` and its size (about 750 MB: Python,
pandas, scikit-learn, FastAPI, our 2 KB model). Click it to see the
**layers**: one per Dockerfile line. The big ones are `pip install` and the
Python base.

**Containers**: every `docker run` makes a new container from the image.

| Column | What it shows |
|---|---|
| Name | The `--name` you gave, or a random one |
| Image | Which image it was made from (click it) |
| Port(s) | `8000:8000`: laptop port to container port |
| Status dot | Green = running, grey = stopped |
| Actions | Start/stop, delete |

Click a running container:
- **Logs**: the same `INFO: ... 200 OK` lines as Act 3.
- **Exec**: a terminal *inside* the box. Try `ls` (only `app.py`,
  `model.joblib` and `requirements.txt`) and `whoami` (`appuser`, not root).
- **Stats**: CPU and memory of this one box.

Stopped containers stay listed until deleted. Use the bin icon, or start
with `docker run --rm ...` to delete it automatically when it stops.

### Can students use my image?

Yes. The CI repo publishes it (Act 6). With Docker Desktop installed:

```
docker pull ghcr.io/rejusam/penguin-api-demo:latest
docker run --rm -p 8080:8080 -e API_TOKEN=their-own-token ghcr.io/rejusam/penguin-api-demo:latest
```

Then http://127.0.0.1:8080/docs on their own laptop. No Python, no
training. The image is built for both Windows/Intel and Apple-chip
computers. Each student picks their own token, because the image has none
inside it.

---

## Act 6. Automate it: CI on GitHub (10 min)

Open https://github.com/rejusam/penguin-api-demo and its
`.github/workflows/ci.yml`. Read it top to bottom; it is a to-do list for a
computer GitHub lends us:

```
job "test":   get the code -> install Python 3.11 -> install libraries -> python train.py -> pytest -q
job "image":  only if "test" passed, only on main:
              train -> build the image for two chip types -> publish to ghcr.io
```

Show the **Actions** tab: one run per push, green tick or red cross.

**Live demo of the safety net:**
1. On GitHub, edit `test_model.py`: change `assert accuracy >= 0.90` to
   `assert accuracy >= 1.01` (impossible). Commit to `main`.
2. Actions: `test` goes red. `image` never starts. Nothing was published.
3. Change it back. Green again, and a new image appears under **Packages**.

**Say:** "A broken change never becomes an image, and only an image can be
deployed."

Notice also: `model.joblib` is not in the repo (`.gitignore`). CI trains it
fresh every time from the code and the data, so the model always matches the
code that made it.

---

## Act 7. Ship it: the same box on AWS (15 min)

Same `app.py`, same model, same Dockerfile plus one line (the Lambda Web
Adapter, which lets a web app run on Lambda).

### The AWS pieces

```
laptop                      AWS (Sydney, ap-southeast-2)
------                      ----------------------------
docker build
     |
     +--- docker push --->  ECR: the image store
                               |
                               v
                            Lambda function "penguin-api"
                               - runs the image only when called
                               - IAM role: may only write its own logs
                               - at most 5 copies at once
                               - API_TOKEN set as a setting, not in the image
                               |
                            Function URL: https://....lambda-url....on.aws
                               ^
browser /docs, curl,           |
notebook, phone app  ----------+
                               |
                            CloudWatch Logs: one line per request
```

| AWS service | Job | Slide |
|---|---|---|
| **ECR** (Elastic Container Registry) | Stores the image, like ghcr.io | 43-44 |
| **Lambda** | Runs the box on demand; costs nothing while idle | 26 (service models) |
| **IAM role** | What the function itself may do: write logs, nothing else | 31 |
| **Function URL** | The public web address | 41 |
| **Reserved concurrency** | At most 5 copies at once: a cost cap | 39 |
| **CloudWatch Logs** | The same `INFO ... 200 OK` lines, kept by AWS | 45 |

### Console tour (open each in turn)

1. **ECR** → Repositories → `penguin-api` → image `v1` and its size.
2. **Lambda** → `penguin-api`:
   - **Image** tab: points at the ECR image.
   - **Configuration → Function URL**: the address students used.
   - **Configuration → Environment variables**: `API_TOKEN` (do not click
     to reveal it on screen).
   - **Configuration → Concurrency**: 5.
   - **Configuration → Permissions**: the role, and its one policy.
   - **Monitor**: invocations and duration graphs from Act 1.
3. **CloudWatch** → Log groups → `/aws/lambda/penguin-api`: every request.

### Cold starts, seen live

Measured on 2 Dec 2026:

```
first call after deploy (cold start):  17.1 s
next call (warm):                       0.16 s
a prediction (warm):                    0.26 s
```

Lambda only runs a copy while it is needed. The first caller waits while AWS
fetches the 750 MB box and starts Python and scikit-learn. That copy then
stays warm for a while; after a quiet spell it is stopped and the next
caller waits again. Latency (slide 39) is a real cost of "pay only when
used".

Full deploy commands, with the two problems found while testing them:
`aws-lambda/README.md`.

---

## Act 8. The token: API keys in general (10 min)

### What our token is

A shared secret. The server knows it (set when it started). The caller sends
it in the `x-token` header. If they match, the server answers.

### The rules real teams follow

| Rule | In our project |
|---|---|
| **Make it long and random** | `python -c "import secrets; print(secrets.token_hex(16))"` gives 32 random characters |
| **Never in the code** | `app.py` reads `os.environ.get("API_TOKEN")` |
| **Never in Git** | `.env` is in `.gitignore`. Bots scan public GitHub repos for leaked keys |
| **Pass it at start-up** | `export` / `set` on the laptop, `-e` for Docker, an environment variable on Lambda, a secret in GitHub Actions |
| **Send it in a header, over HTTPS** | `x-token` header; the Function URL is `https://`. Never put keys in the web address: addresses end up in logs and browser history |
| **Rotate it** | After this class the token is changed; the old one stops working |
| **One key per user, when it matters** | Then you can see who called, and switch off one person without breaking everyone |
| **Least privilege** | A key should open as little as possible. Our Lambda's role can only write logs |

### Same pattern as keys you get from companies

The Module 9 agents notebook (`09a-neural-networks/notebooks/ai-agents.ipynb`) used the Claude API the
same way: the key came from the provider's website, sat in a `.env` file,
was loaded with `load_dotenv`, and the `anthropic` library sent it in a
header on every call. Our token is the same idea; this time **we** are the
provider.

Bigger systems keep keys in a **secrets manager** (AWS Secrets Manager,
GitHub Actions secrets) instead of plain environment variables, and replace
shared tokens with per-user logins (OAuth) or signed AWS requests (IAM).

### Rotation, live (at the end of class)

```
aws lambda update-function-configuration \
    --function-name penguin-api \
    --environment "Variables={API_TOKEN=${NEW_TOKEN}}"
```

Ask a student to call again with the old token: `401`.

---

## Act 9. How a deployed model is used in real life (5 min)

**On demand (real time):** one question, one answer, now.

| Example | Who calls the model |
|---|---|
| Card payment fraud check | The bank's payment system, at every tap |
| Penguins | The ranger's phone app after measuring a bird |
| Student early warning | A "what if" page for one student |

**Batch (scheduled):** many rows, on a timetable.

| Example | When | Result |
|---|---|---|
| Student early warning | Every week of term | A ranked list for each advisor |
| Penguins | After each field survey | A CSV of every bird and its species |
| Shops | Every night | Tomorrow's stock order |

**Around every deployment:**

| Need | In this project |
|---|---|
| Access control | Token; IAM role |
| Input checks | Pydantic: 422 before the model sees bad data |
| Tests before release | `pytest` in CI |
| A way back | Images are tagged (`v1`, commit id); deploy the old tag again |
| Monitoring | `/health`, CloudWatch logs and graphs, `drift_check.py` |
| Retraining | When drift appears: retrain, test, publish a new image, deploy |
| Privacy | No inputs are logged here. With people's data, decide what is stored, where and for how long, before go-live (NZ: Privacy Act 2020; Health Information Privacy Code 2020 for health data) |

**Closing line:** train, save, serve, test, box, ship, watch.
