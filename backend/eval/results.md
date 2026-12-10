# Evaluation results

Made by `python eval/run_eval.py`. No AI requests are used.

- **Evidence found**: average share of the needed phrases that are in the returned passages
- **Complete**: questions where every needed phrase was returned

## AquaPure X200 manual (dev)

**Linked questions (6)**

| System | Evidence found | Complete | Words sent |
|---|---|---|---|
| Plain RAG | 86% | 4 / 6 | 312 |
| Plain RAG, same word budget as hybrid | 86% | 4 / 6 | 335 |
| OKF only | 100% | 6 / 6 | 324 |
| **LinkRAG hybrid** | 94% | 5 / 6 | 312 |

**Direct questions (6)**

| System | Evidence found | Complete | Words sent |
|---|---|---|---|
| Plain RAG | 100% | 6 / 6 | 310 |
| Plain RAG, same word budget as hybrid | 100% | 6 / 6 | 343 |
| OKF only | 83% | 5 / 6 | 313 |
| **LinkRAG hybrid** | 100% | 6 / 6 | 310 |

## NIST SP 800-63B (dev)

**Linked questions (8)**

| System | Evidence found | Complete | Words sent |
|---|---|---|---|
| Plain RAG | 44% | 1 / 8 | 532 |
| Plain RAG, same word budget as hybrid | 56% | 2 / 8 | 667 |
| OKF only | 69% | 4 / 8 | 590 |
| **LinkRAG hybrid** | 69% | 4 / 8 | 610 |

**Direct questions (8)**

| System | Evidence found | Complete | Words sent |
|---|---|---|---|
| Plain RAG | 75% | 6 / 8 | 555 |
| Plain RAG, same word budget as hybrid | 75% | 6 / 8 | 726 |
| OKF only | 88% | 7 / 8 | 659 |
| **LinkRAG hybrid** | 88% | 7 / 8 | 681 |

## NIST SP 800-207 (test)

**Linked questions (10)**

| System | Evidence found | Complete | Words sent |
|---|---|---|---|
| Plain RAG | 45% | 2 / 10 | 540 |
| Plain RAG, same word budget as hybrid | 50% | 2 / 10 | 849 |
| OKF only | 60% | 4 / 10 | 813 |
| **LinkRAG hybrid** | 55% | 3 / 10 | 803 |

**Direct questions (8)**

| System | Evidence found | Complete | Words sent |
|---|---|---|---|
| Plain RAG | 62% | 5 / 8 | 528 |
| Plain RAG, same word budget as hybrid | 62% | 5 / 8 | 801 |
| OKF only | 75% | 6 / 8 | 802 |
| **LinkRAG hybrid** | 75% | 6 / 8 | 757 |

## Every question

| Document | Type | Question | RAG | RAG same budget | OKF | Hybrid |
|---|---|---|---|---|---|---|
| AquaPure X200 manual (dev) | direct | How often should I replace the carbon block? | 100% | 100% | 100% | 100% |
| AquaPure X200 manual (dev) | direct | How heavy is the purifier? | 100% | 100% | 0% | 100% |
| AquaPure X200 manual (dev) | direct | What does a yellow light mean? | 100% | 100% | 100% | 100% |
| AquaPure X200 manual (dev) | direct | How much water should I throw away on first use? | 100% | 100% | 100% | 100% |
| AquaPure X200 manual (dev) | direct | How long is the warranty? | 100% | 100% | 100% | 100% |
| AquaPure X200 manual (dev) | direct | What should I do if a leak is detected? | 100% | 100% | 100% | 100% |
| AquaPure X200 manual (dev) | linked | The red light is blinking, what should I do? | 67% | 67% | 100% | 67% |
| AquaPure X200 manual (dev) | linked | The display shows E-07. How do I fix it? | 50% | 50% | 100% | 100% |
| AquaPure X200 manual (dev) | linked | I got error E-09. How hot is the water allowed to be? | 100% | 100% | 100% | 100% |
| AquaPure X200 manual (dev) | linked | The purifier stopped and the light went red. How do I find out what is wrong? | 100% | 100% | 100% | 100% |
| AquaPure X200 manual (dev) | linked | Does hot water void the warranty, and what is the temperature limit? | 100% | 100% | 100% | 100% |
| AquaPure X200 manual (dev) | linked | After installation the light is not white. What do the other colours mean? | 100% | 100% | 100% | 100% |
| NIST SP 800-63B (dev) | direct | What is the minimum length of a password chosen by the user? | 0% | 0% | 100% | 100% |
| NIST SP 800-63B (dev) | direct | How many failed login attempts are allowed on one account? | 100% | 100% | 100% | 100% |
| NIST SP 800-63B (dev) | direct | What false match rate must a biometric system achieve? | 100% | 100% | 100% | 100% |
| NIST SP 800-63B (dev) | direct | How long is a confirmation code sent by post valid? | 100% | 100% | 100% | 100% |
| NIST SP 800-63B (dev) | direct | What should happen when someone logs in with an expired authenticator? | 100% | 100% | 100% | 100% |
| NIST SP 800-63B (dev) | direct | Where in the browser should session secrets not be stored? | 100% | 100% | 0% | 0% |
| NIST SP 800-63B (dev) | direct | How much entropy must a look-up secret have? | 100% | 100% | 100% | 100% |
| NIST SP 800-63B (dev) | direct | What shows that the user really meant to authenticate? | 0% | 0% | 100% | 100% |
| NIST SP 800-63B (dev) | linked | Does AAL2 need replay resistance, and which authenticators provide it? | 50% | 100% | 100% | 100% |
| NIST SP 800-63B (dev) | linked | How does AAL3 protect against fake login websites, and how does that protection work? | 0% | 0% | 50% | 50% |
| NIST SP 800-63B (dev) | linked | When do look-up secrets need rate limiting, and how many attempts are allowed? | 50% | 50% | 100% | 100% |
| NIST SP 800-63B (dev) | linked | Can users bring their own authenticator, and what must they do before it is added? | 0% | 50% | 50% | 50% |
| NIST SP 800-63B (dev) | linked | Can a fingerprint be used at AAL2, and how accurate must it be? | 50% | 50% | 0% | 0% |
| NIST SP 800-63B (dev) | linked | How should look-up secrets with little entropy be hashed, and with how many iterations? | 100% | 100% | 100% | 100% |
| NIST SP 800-63B (dev) | linked | Are SMS codes sent over the phone network allowed, and what must the provider offer users? | 50% | 50% | 100% | 100% |
| NIST SP 800-63B (dev) | linked | How long can an AAL2 session last, and what does the user present to continue it? | 50% | 50% | 50% | 50% |
| NIST SP 800-207 (test) | direct | What are sandboxed applications protected from? | 100% | 100% | 100% | 100% |
| NIST SP 800-207 (test) | direct | What is the danger of letting an AI agent manage security? | 100% | 100% | 100% | 100% |
| NIST SP 800-207 (test) | direct | What happens if a company is locked into one security vendor? | 100% | 100% | 100% | 100% |
| NIST SP 800-207 (test) | direct | What is the downside of putting one gateway in front of a group of resources? | 100% | 100% | 100% | 100% |
| NIST SP 800-207 (test) | direct | What could an attacker do to the policy administrator to disrupt the business? | 0% | 0% | 0% | 0% |
| NIST SP 800-207 (test) | direct | Should being on the company network make a device trusted? | 100% | 100% | 100% | 100% |
| NIST SP 800-207 (test) | direct | Why should stored network logs be protected? | 0% | 0% | 100% | 100% |
| NIST SP 800-207 (test) | direct | Does zero trust apply to a public web page? | 0% | 0% | 0% | 0% |
| NIST SP 800-207 (test) | linked | Which deployment avoids installing software on every device, and which approach works well with it? | 0% | 50% | 50% | 50% |
| NIST SP 800-207 (test) | linked | What decides whether access is granted, and what information does it look at? | 0% | 0% | 0% | 0% |
| NIST SP 800-207 (test) | linked | Which kind of trust algorithm helps catch stolen credentials, and how does it work? | 0% | 0% | 0% | 0% |
| NIST SP 800-207 (test) | linked | How can workers in a branch office reach resources, and what does the installed agent do? | 50% | 50% | 50% | 50% |
| NIST SP 800-207 (test) | linked | All traffic should be logged, but what if it is encrypted? | 100% | 100% | 100% | 100% |
| NIST SP 800-207 (test) | linked | How do the zero trust components talk to each other, and what is the data plane for? | 50% | 50% | 100% | 100% |
| NIST SP 800-207 (test) | linked | How can visitors get internet access without reaching internal resources, and how does the portal model work? | 50% | 50% | 100% | 50% |
| NIST SP 800-207 (test) | linked | How can two organizations share a database, and how is that similar to a company with remote offices? | 50% | 50% | 50% | 50% |
| NIST SP 800-207 (test) | linked | Can micro-segmentation run as software on the device, and how does that agent connect to a resource? | 50% | 50% | 50% | 50% |
| NIST SP 800-207 (test) | linked | What must the trust algorithm receive as input, and how is a score-based decision made? | 100% | 100% | 100% | 100% |
