# The NIST AI Risk Management Framework (AI RMF 1.0)

!!! abstract "Definition"
    The **NIST AI RMF** is a **voluntary framework for finding, measuring and managing the risks of AI systems**, published by the US standards institute NIST in January 2023.

    - **Four functions:** **Govern** (who's responsible) · **Map** (what could go wrong) · **Measure** (how bad and how likely) · **Manage** (what we do about it).
    - **Risk** = how likely × how harmful.
    - It's guidance: not a law, and not a certificate.

??? quote "Official wording"
    **Risk.** "In the context of the AI RMF, risk refers to the composite measure of an event's probability of
    occurring and the magnitude or degree of the consequences of the corresponding event."
    ([NIST AI 100-1, §1.1](https://nvlpubs.nist.gov/nistpubs/ai/NIST.AI.100-1.pdf))

??? quote "Official wording"
    **AI system.** "an engineered or machine-based system that can, for a given set of objectives, generate
    outputs such as predictions, recommendations, or decisions influencing real or virtual environments." (same, Part 1)

Published by the U.S. National Institute of Standards and Technology in January 2023. "The Framework is intended to be voluntary,
rights-preserving, non-sector-specific, and use-case agnostic." If you deploy AI into real operations, you will
be asked *how do you know it's safe, who is accountable, and what happens when it's wrong?* This framework gives you a shared
vocabulary for those answers.

!!! tip "In plain words"
    Normal software does what you wrote. An AI system does what its data taught it, and is sometimes confidently wrong. The framework is a way to ask in advance: what could go wrong, how would we notice, and who acts?

**Risk = how likely × how bad.** That's why the same error rate can be fine in one place and unacceptable in another:

<figure class="chart" markdown="0">
<svg viewBox="0 0 720 350" role="img" aria-label="Four example systems placed by likelihood and severity of harm">
<rect x="40" y="10" width="660" height="310" class="box"/>
<rect x="370.0" y="10" width="330.0" height="155.0" class="hot"/>
<line x1="370.0" x2="370.0" y1="10" y2="320" class="grid"/>
<line x1="40" x2="700" y1="165.0" y2="165.0" class="grid"/>
<text x="52" y="32" text-anchor="start" class="h">Prepare for it</text>
<text x="382.0" y="32" text-anchor="start" class="h">Strong controls first</text>
<text x="52" y="187.0" text-anchor="start" class="h">Accept and monitor</text>
<text x="382.0" y="187.0" text-anchor="start" class="h">Reduce</text>
<circle cx="568" cy="283" r="6" class="a"/>
<text x="580" y="288" text-anchor="start">Film suggestions</text>
<circle cx="449" cy="242" r="6" class="a"/>
<text x="461" y="248" text-anchor="start">Email autocomplete</text>
<circle cx="436" cy="97" r="6" class="a"/>
<text x="448" y="102" text-anchor="start">Loan decisions</text>
<circle cx="238" cy="72" r="6" class="a"/>
<text x="250" y="77" text-anchor="start">Medical dosing</text>
<text x="40" y="340" text-anchor="start" class="s">unlikely</text>
<text x="700" y="340" text-anchor="end" class="s">likely</text>
<text transform="translate(28 320) rotate(-90)" class="s">minor harm</text>
<text transform="translate(28 10) rotate(-90)" text-anchor="end" class="s">severe harm</text>
</svg>
<figcaption>The same technology carries different risks in different places.</figcaption>
</figure>

The positions are illustrative. The useful part is the discussion about where *your* system belongs.

## What "trustworthy" means
> "Characteristics of trustworthy AI systems include: valid and reliable, safe, secure and resilient, accountable and
> transparent, explainable and interpretable, privacy-enhanced, and fair with harmful bias managed." (§3)

"Valid and reliable" is the base for the others. NIST borrows ISO 9000's definition of validation: "confirmation, through the
provision of objective evidence, that the requirements for a specific intended use or application have been fulfilled."

**The seven characteristics, one by one:**

| Characteristic | In plain words | A question to ask |
|----------------|----------------|-------------------|
| **Valid and reliable** | it does its job correctly, again and again | how was it tested, and on what data? |
| **Safe** | it doesn't endanger people, health, property or the environment | what's the worst it could do? |
| **Secure and resilient** | it withstands attacks and recovers | what if someone tries to trick it? |
| **Accountable and transparent** | people know it's AI, and who answers for it | who do I complain to? |
| **Explainable and interpretable** | *how* it decided, and what the result *means* | why was this email blocked? |
| **Privacy-enhanced** | it protects personal data | what do we collect, and must we? |
| **Fair, with harmful bias managed** | it doesn't treat groups unjustly | are results equal across groups? |

**Three kinds of harm to look for:**

| Harm to… | Examples |
|----------|----------|
| **People** | unfair refusal, injury, loss of privacy |
| **Organisations** | lost money, reputation, security |
| **Ecosystems** | supply chains, the financial system, the environment |

These goals **pull against each other**, and choosing between them is a real decision:

| More of this | Can cost you | Example |
|--------------|--------------|---------|
| Privacy: collect less | Fairness checks | you can't measure results per group without knowing the groups |
| Explainability: simple model | Accuracy | a short rule list is clear but misses cases |
| Safety: refuse when unsure | Usefulness | a filter that blocks everything is "safe" |

## The Core: four functions
> "The AI RMF Core provides outcomes and actions that enable dialogue, understanding, and activities to manage AI risks
> and responsibly develop trustworthy AI systems." (§5)

```
              ┌──────────── GOVERN (cross-cutting) ────────────┐
              │   MAP  ──►  MEASURE  ──►  MANAGE  ──► (repeat)  │
              └─────────────────────────────────────────────────┘
```

| Function | NIST definition | Questions it answers |
|----------|-----------------|----------------------|
| **GOVERN** | "cultivates and implements a culture of risk management"; "designed to be a cross-cutting function to inform and be infused throughout the other three functions" | Who owns AI risk? Which policies, roles, approvals and escalation paths apply? |
| **MAP** | "establishes the context to frame risks related to an AI system" | What exactly are we building, for whom, under what conditions? What could go wrong, and for whom? Go or no-go? |
| **MEASURE** | "employs quantitative, qualitative, or mixed-method tools, techniques, and methodologies to analyze, assess, benchmark, and monitor AI risk and related impacts" | How do we *know* the risk is real or under control? Which metrics, which test data? |
| **MANAGE** | "entails allocating risk resources to mapped and measured risks on a regular basis and as defined by the GOVERN function" | What do we do about each risk (mitigate, transfer, accept, avoid), and how do we respond to incidents? |

"After completing the MAP function, Framework users should have sufficient contextual knowledge about AI system impacts to inform an
initial go/no-go decision." Risk management "should be continuous, timely, and performed throughout the AI system lifecycle."

```mermaid
flowchart LR
  G["GOVERN<br/>owners, rules, culture"]
  M1["MAP<br/>context: what could<br/>go wrong, for whom?"]
  M2["MEASURE<br/>evidence: how often,<br/>how badly?"]
  M3["MANAGE<br/>act: fix, limit,<br/>accept or stop"]
  G --> M1
  G --> M2
  G --> M3
  M1 --> M2 --> M3
  M3 -- "incidents, changes" --> M1
```

| Response to a risk | Meaning | Example |
|--------------------|---------|---------|
| **Mitigate** | make it less likely or less harmful | quarantine instead of deleting |
| **Transfer** | let someone else carry part of it | insurance, a contract |
| **Avoid** | don't do it | leave out the risky feature |
| **Accept** | live with it, and write down why | the harm is small and rare |

## Worked example: a phishing-email filter
A company scores incoming email and quarantines messages that look like phishing.

**GOVERN**: name an accountable owner, define who may change the threshold, and set up an incident process and a review cadence.

**MAP**: the users are employees and the security team. Failure modes include new attack styles, unusual languages and legitimate
bulk mail. Decide whether the system only warns or blocks messages outright.

**MEASURE**: test on recent, real mail, and report results per department and language, not only one overall score.

|  | Model says *phishing* | Model says *OK* |
|---|---|---|
| **Really phishing** | true positive | **false negative**: an attack reaches the inbox |
| **Legitimate** | **false positive**: a real message is lost or delayed | true negative |

- **Precision** = TP / (TP + FP): of the messages flagged, how many were phishing?
- **Recall** = TP / (TP + FN): of the phishing messages, how many were caught?
- The right balance depends on the action: warning favours recall; silent deletion needs high precision. Record the threshold and why you chose it.

> "Risk tolerance refers to the organization's or AI actor's … readiness to bear the risk in order to achieve its objectives." (§1.2.2)

**MANAGE**: let users report mistakes, review quarantined mail, monitor drift, and keep a rollback plan. Feed incidents back into MAP.

### The numbers, worked through

Out of 10,000 emails, 100 are really phishing. The filter flags 120, and 90 of those are right:

|  | Flagged | Not flagged | Total |
|---|---:|---:|---:|
| **Phishing** | 90 | 10 | 100 |
| **Legitimate** | 30 | 9,870 | 9,900 |

- Precision = 90 / 120 = **75%**: one flagged message in four is a false alarm.
- Recall = 90 / 100 = **90%**: ten attacks got through.
- Accuracy = (90 + 9,870) / 10,000 = **99.6%**, which sounds superb and tells you very little. A filter that flags *nothing* would score 99.0%.

**When what you're looking for is rare, ignore accuracy.** Look at precision and recall.

Moving the threshold trades one for the other:

```mermaid
flowchart LR
  L["Low threshold<br/>flags a lot<br/>catches nearly all attacks,<br/>many false alarms"] <--> H["High threshold<br/>flags little<br/>few false alarms,<br/>more attacks get through"]
```

So the *action* should decide the threshold. Showing a warning banner is cheap, so set it low. Deleting without telling anyone is costly when it's wrong, so set it high. You can also use both: delete above 0.99, quarantine above 0.8, warn above 0.5.

## A risk register

This is the document that turns the framework into daily work: one row per risk, each with a name next to it:

| Risk | Likely | Harm | How we measure it | What we do | Owner | Stop if |
|------|:------:|:----:|-------------------|------------|-------|---------|
| New attack style missed | High | High | weekly test with recent attacks | retrain monthly; user report button | Security lead | recall below 80% |
| Real customer mail blocked | Medium | High | false alarms per department | quarantine, never delete | IT support lead | more than 5 complaints a day |
| Worse for one language | Medium | Medium | recall per language | add training data; warn only | ML engineer | gap above 10 points |
| Attacker learns to evade it | Medium | High | red-team test each quarter | don't reveal the score | Security lead | successful test attack |

The last column is the one people leave out. **Decide what would make you switch it off before you launch**, while nobody is under pressure to keep it running.

## Risks specific to language models

| Risk | What it looks like | What helps |
|------|--------------------|------------|
| Confabulation | a confident answer with an invented source | ground answers in documents; show sources; let it say "I don't know" |
| Prompt injection | text in a document gives the model new orders | treat content as data; limit its tools; confirm risky actions |
| Data leakage | private data in prompts, logs or answers | remove it first; check access rights *before* retrieval |
| Too much trust | people stop checking after ten good answers | show uncertainty; keep a person responsible |
| Silent change | the provider updates the model | pin the version; rerun your tests |

```mermaid
flowchart TD
  A{Could a mistake cause<br/>serious or lasting harm?} -- yes --> B["A person decides.<br/>AI only suggests"]
  A -- no --> C{Can it be<br/>undone easily?}
  C -- no --> D["A person approves<br/>each action"]
  C -- yes --> E["Automatic, with sampling<br/>checks and an off switch"]
```

## A one-page checklist

- [ ] We can say in one sentence what it's for, and what it must **not** be used for
- [ ] A named person is responsible
- [ ] We know who is affected, including people who aren't users
- [ ] It was tested on realistic data, with results **per group**
- [ ] We compared it with the current way of doing it, not with perfection
- [ ] Users can tell it's AI, and can report or appeal a mistake
- [ ] We monitor it live, and know what number would make us stop
- [ ] We've practised switching it off

## Related standards and resources
- **NIST AI 600-1** (2024): the *Generative AI Profile*, which applies the AI RMF to LLM-specific risks such as confabulation, data privacy and prompt injection.
- **ISO/IEC 42001** (2023): a certifiable AI *management system* standard. Organisations use it together with the AI RMF.
- **NIST AI RMF Playbook**: suggested actions for each subcategory. "NIST plans to update the AI RMF Playbook frequently."

## Check yourself

??? question "Your model is 98% accurate at spotting fraud, which occurs in 1% of payments. Is that good?"
    You can't tell. Saying "no fraud" every time would give 99%. Ask for precision and recall.

??? question "In which function does 'we decided to accept this risk' belong?"
    MANAGE, because it's a decision about how to respond. GOVERN sets who is allowed to make it and how much risk is tolerable.

## Related
[LLM structured output](../design/llm-structured-output.md) · [Data validation](../fastapi/data-validation.md) · [Authentication vs authorization](../design/authentication-authorization.md) · [IAM (least privilege)](../cloud/iam.md#rbac-and-least-privilege) · [Cloud shared responsibility](../cloud/cloud-computing.md#the-shared-responsibility-model)

## Sources
- NIST, [AI 100-1: Artificial Intelligence Risk Management Framework (AI RMF 1.0)](https://nvlpubs.nist.gov/nistpubs/ai/NIST.AI.100-1.pdf), January 2023 · [NIST AI RMF home](https://www.nist.gov/itl/ai-risk-management-framework)
- NIST, [AI 600-1: Generative AI Profile](https://nvlpubs.nist.gov/nistpubs/ai/NIST.AI.600-1.pdf)
- [ISO/IEC 42001: AI management systems](https://www.iso.org/standard/42001)
