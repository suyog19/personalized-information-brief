# Personalized Information Brief (PIB)

**IIT Bombay ePGD AI & DS capstone project**

PIB turns a question or an ongoing information need into a brief grounded in
traceable sources. It helps readers clarify what they want to know, see which
evidence supports the findings, and identify what remains uncertain or unanswered.

The capstone focuses on the path from a user's request to a reviewed brief.
PIB is an integrated development application. The
[project status](docs/status/current-project-status.md) records the maturity
and verification of related features, including recurring monitoring,
consent-based personalization, and questions over a user's own documents.

## Review the demo

![Published PIB brief on when to try free-threaded CPython, marked sufficient and showing source citations](docs/implementation/assets/capstone-published-brief.png)

*Captured at 4:16 in the capstone demonstration. The published brief shows the
evidence PIB found sufficient for the stated scope, with citations and remaining
uncertainties visible to the reader.*

### Run locally

Install Git, Python 3.11, and Docker with a running Linux container engine and
Compose v2. Apple Silicon requires amd64 emulation. Use an authorized GitHub
account to clone the private repository. For assessment, check out the commit
specified in the submission before starting the demo.

```sh
git clone https://github.com/suyog19/personalized-information-brief.git
cd personalized-information-brief
```

From a fresh checkout, start Academic Demo Mode with simulated providers.

| Platform | Command |
| --- | --- |
| Windows PowerShell | `py -3.11 dev.py up --demo --providers simulated` |
| macOS or Linux | `python3.11 dev.py up --demo --providers simulated` |

Open [http://127.0.0.1:5174](http://127.0.0.1:5174) and sign in with a
throwaway email address. Every demo email has administrator access and the
application does not verify email ownership. Keep this installation on localhost.
Simulated mode supports sign-in and administration without a provider key and
reports AI features as unavailable.

To run the full research journey, use the same startup command with
`--providers live` and add your own funded OpenAI API key in
**Administration → LLM Providers**. Startup and key storage make no provider
calls. Snapshot research still uses a paid model.

1. Ask for a one-time brief on what Python free-threading changes and what
   compatibility considerations remain. Answer any clarification and save the request.
2. Select **Snapshot Library** as the research source and choose **Research now**.
   A fresh demo includes a frozen collection of 18 source records across Python,
   AI-assisted software engineering, and international cricket.
3. Open **Brief** and **Sources** to see the published findings and citations when
   publication succeeds. Open **Run analysis** to see the recorded outcome,
   including the reason when publication is withheld.

Use `dev.py down` with the same Python command to stop the local stack. The
[setup guide](docs/development/teammate-demo-setup.md) covers the managed
launcher, alternate ports, and troubleshooting.

## Architecture

| Responsibility | How PIB implements it |
| --- | --- |
| Clarify and save the request | The Intent Formation Agent interprets the user's request and asks for clarification where needed. Application services commit an accepted, versioned intent. |
| Gather evidence | The Research Agent chooses its next actions within the run's limits. It inspects original sources or a frozen snapshot and retains provenance for cited findings. |
| Review and publish | An independent Research Evaluator checks the research. Eligible findings go to the Brief Composer. An independent Fidelity Review and application publication checks control what reaches the reader. |
| Run and inspect the workflow | A React and TypeScript interface uses the Python Product API. Dapr runs durable workflows, and PostgreSQL stores product and execution records. |

See the [architecture diagram](docs/architecture/current-working-system.md#system-at-a-glance),
[core invariants](docs/architecture/core-invariants.md), and
[research sufficiency contract](docs/contracts/research-sufficiency-v0.1.md).

## Evaluation and limits

- **Engineering verification.** The Academic Demo verification report records
  browser and end-to-end tests with isolated PostgreSQL and Dapr. Scripted
  providers exercise the path from intent formation through publication, as
  well as consent and owner isolation. These results establish control-path
  behavior. [Verification report](docs/implementation/academic-demo-mode-verification.md)
- **Reproducible source evidence.** The complete T0 snapshot preserves 18 source
  records with versioned metadata, provenance, and licence notices. Its
  packaged contents can be verified offline.
  [Snapshot release and verification](evals/capstone-demo/t0/README-v2.md)
- **Model evaluation.** The compact Research prompt reduced fixed text per
  decision from **9,417 to 2,310 tokens**. In a small Gemini snapshot comparison,
  **2 of 3** runs published with v0.16 and **4 of 4** with v0.19. The comparison
  gives preliminary evidence on publication outcomes. The separate Intent
  Formation comparison had mixed results and provider rate limits.
  [Methods, results, and limitations](docs/implementation/prompt-tidy-deterministic-2026-11-28.md#results)

Publication depends on source access, evidence quality, and independent review.
A run can publish a qualified brief, withhold a brief, or fail. The
[capstone integration report](docs/quality/reports/capstone-integration-20261026.md)
records the earlier integration baseline and its acceptance limits.

## Developer verification

From the repository root, use an activated Python 3.11 virtual environment
and Node.js 24 with npm. These checks require no model provider credentials.

```sh
python -m pip install -e '.[dev,openai,runtime,iam,evaluation]'
npm ci --prefix pib-app
python scripts/verify.py fast
```

The [verification guide](docs/development/ci-execution-policy.md#local-interface)
covers platform prerequisites and disposable PostgreSQL and Dapr integration
tests.

## Repository guide

| Path | Contents |
| --- | --- |
| [`pib-app/`](pib-app/) | User and administration interface |
| [`src/pib/`](src/pib/) | Product API, application services, agents, runtime, and adapters |
| [`migrations/`](migrations/) | PostgreSQL schema and migrations |
| [`tests/`](tests/) | Unit, integration, and durable runtime tests |
| [`evals/`](evals/) | Versioned evaluation assets and capstone snapshot data |
| [`docs/`](docs/) | Architecture, contracts, setup, and engineering evidence |

See [CONTRIBUTING.md](CONTRIBUTING.md) for the development and review workflow.
