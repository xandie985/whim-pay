# Literature review: agentic commerce

Compiled 2026-11-23. Papers marked ✔ were checked against OpenAlex (title, authors, venue). Papers marked ◐ were
seen only as an arXiv or RePEc listing or a search snippet; we haven't read the full text, so treat our one-line
summaries of them as provisional. Summaries come from abstracts unless stated otherwise. **Read the full paper
before building on any claim.**

Reading priority: ★★★ read first · ★★ useful · ★ background.

---

## A. Preference elicitation and "when to ask"

This is the theme closest to Visa's main finding: agents fail by not asking.

| ★ | Paper | Key idea | Use for WhimPay |
|---|---|---|---|
| ★★★ | ◐ **Preference Is Not Permission: Personalizing the Auto-Purchase Line in Agentic Commerce**, arXiv 2610.29216 (2026) | Frames the problem as **selective autonomy**: when may the agent buy on its own, and when must it stop and ask? Liking a product doesn't authorize buying it. Permission depends on evidence sufficiency, **reversibility**, price relative to the user's norms, and the credibility of urgency cues. They hold credential authority fixed and claim the boundary is **learnable per person**: fitted on a few dozen of a person's labels, it predicts their held-out auto-purchase line (median 0.79 at 30–40 labels, per-annotator range 0.61–0.93), beating pooled and configured alternatives (snippet) | This is almost exactly our firewall: reversibility, price vs baseline, auto-threshold. It suggests **learning the auto-threshold per principal** from approve/reject history (E5). They also add evidence sufficiency, which our firewall lacks |
| ★★★ | ◐ **A Solicit-Then-Suggest Model of Agentic Purchasing**, Cao & Hu, arXiv 2603.20972 (cs.GT/econ.TH, 2026) | The agent runs m rounds of questions, then recommends k products. Expected loss falls ~**1/m** with more questions but only ~**k^(−2/d)** with a broader assortment, so a few good questions beat many recommendations | Theoretical backing for an elicitation step before discovery. Supports E1/E3 |
| ★★ | ✔ **Clarify When Necessary: Resolving Ambiguity Through Interaction with LMs**, Zhang & Choi, Findings of NAACL 2025 | When should a model ask for clarification instead of guessing? | Gives us a policy for when to ask that doesn't ask about everything |
| ★★ | ✔ **CLAM: Selective Clarification for Ambiguous Questions**, Kuhn, Gal, Farquhar, arXiv 2212.07769 | Detect ambiguity, then ask a clarifying question | An early baseline |
| ★★ | ◐ **Paying to Know: Micro-Transaction Markets for Verified Product Information in Agentic E-Commerce**, Ventirozos & Shardlow, arXiv 2606.24783 | Argues that with agent micro-payment rails (x402, AP2) the bottleneck becomes **acquiring trustworthy product information**, not matching. Critiques benchmarks that assume preferences are given, and warns that asking many questions before every purchase is a bad experience | A counterweight: the **cost of asking**. Our eval needs a question-count penalty |
| ★★ | ◐ Saracay, Schmidt & Guestrin, arXiv 2606.30863 (2026) | How agents help users *form* preferences they don't yet have. Agents tend to assume an expert user and default to clarifying questions (snippet) | Preferences may be constructed during the conversation, not just looked up |

## B. Shopping-agent benchmarks

| ★ | Paper | Key idea | Use |
|---|---|---|---|
| ★★★ | ✔ **τ-bench: Tool-Agent-User Interaction in Real-World Domains**, Yao, Shinn, Razavi, Narasimhan, ICLR 2025 | A simulated user plus tool-using agent plus domain policy. Introduces **pass^k** (reliability across k trials) | Visa's consistency metric comes from here. It's also the template for our simulated-principal harness |
| ★★★ | ✔ **RealWorldShop: Benchmarking and Improving Conversational Shopping Agents in Real-World E-commerce**, Yang et al., Findings of EMNLP 2026 | Session-level decision support: users **reveal and revise** constraints over a conversation. Separates latent shopping state from agent-visible context so elicitation can be tested directly. Built on 3.28M grounded items | The best academic counterpart to Visa's hidden-requirement design |
| ★★ | ✔ **ShoppingComp: Are LLMs Really Ready for Your Shopping Cart?**, Tou et al., arXiv 2511.22978 | 145 instances with many constraints. Tests retrieval, report generation and **safety-critical decisions** | Source of hard multi-constraint scenarios |
| ★★ | ✔ **CARTBench: Rubric-Based Evaluation of Shopping Advice for Complex and Ambiguous Requests with Timelines**, Dai et al., arXiv 2611.05862 | Real needs across 17 retail domains, timestamped dialogue, 1,603 product records, rubric scoring | A rubric approach to grading "fit" |
| ★★ | ✔ **MMShopBench: A Real-Log Benchmark for Multimodal, Multi-Turn Shopping Agents**, Hao et al. (Alibaba), arXiv 2607.29002 | 289 cases from real assistant logs where users refine needs | Real-log realism |
| ★★ | ✔ **Agentic Commerce World (ACWorld): An Auditable and Verifiable Environment for Vibe Commerce**, Fan et al., arXiv 2608.02441 | Independently controlled **buyer and merchant agents** in a shared market with private objectives and separate authority. Auditable | A possible environment for replacing our simulated sellers (E6) |
| ★★ | ✔ **What Is Your AI Agent Buying?**, Allouah, Besbes, Figueroa, Kanoria, Kumar, SSRN 5381574 (2025) | Evaluates what AI agents buy in agentic e-commerce (abstract not retrieved; read before summarising further) | Likely relevant to merchant-side influence on agent choice |
| ★ | ✔ **WebShop**, Yao et al., NeurIPS 2022 | The original grounded web shopping environment | Background |

## C. Delegation, authorization and accountability

| ★ | Paper | Key idea | Use |
|---|---|---|---|
| ★★★ | ✔ **Authenticated Delegation and Authorized AI Agents**, South, Marro, Hardjono, Mahari, Whitney et al. (MIT), arXiv 2501.09674 | A framework for **authenticated, authorized and auditable** delegation of authority to agents, extending OAuth/OpenID-style credentials | The academic basis for mandate and lineage design. Compare with our lineage IDs and gate tokens |
| ★★★ | ◐ **A Decision-Centered Reference Architecture for Trustworthy Agentic Commerce**, Sfiris, arXiv 2607.18347 | A protocol-agnostic architecture around **one canonical record** of commercial eligibility, actor authority, checkout validity, payment dispatch, generated claims and evidence | Very close to WhimPay's ledger-centric design. Read it to see where they model what we don't (e.g. "generated claims") |
| ★★ | ✔ **ConvPayMAS: Conversational Payment Multi-Agent System with Agent-to-Agent Protocol and Three-Mandate Verification**, Chua, Tse, Huang (Mastercard), Wang, AAMAS 2026 | Payment execution is wrapped behind a supervisor agent, so shopping and merchant agents never handle card data. **Three-mandate verification** | Compare their three mandates with AP2's two and our mandate + sealed terms |
| ★★ | ✔ **Visibility into AI Agents**, Chan et al., FAccT 2024 | Agent identifiers, real-time monitoring and activity logs as governance tools | Support for ledger and observe |
| ★ | ◐ *Practices for Governing Agentic AI Systems*, Shavit et al. (OpenAI white paper, 2023) | Approval gates, legibility, interruptibility | Not in OpenAlex; cite the OpenAI PDF |

## D. Negotiation between agents

| ★ | Paper | Key idea | Use |
|---|---|---|---|
| ★★★ | ✔ **The Automated but Risky Game: Modeling and Benchmarking Agent-to-Agent Negotiations and Transactions in Consumer Markets**, Zhu, Sun, Yi, South, Pentland et al., arXiv 2506.00073 | Both sides delegate to LLM agents. Asks (1) whether LLM agents differ in how good a deal they get for users and (2) what risks full automation creates (abstract truncated; read the risk findings in full) | Directly relevant to `s02_negotiate.py`. Use it as the LLM-seller baseline (E6) |
| ★★ | ✔ **Cooperation, Competition, and Maliciousness: LLM-Stakeholders Interactive Negotiation**, Abdelnabi et al., NeurIPS 2024 | Multi-party negotiation games including **malicious** agents | Source of adversarial seller behaviours |
| ★★ | ◐ **When Agents Shop for You: Role Coherence in AI-Mediated Markets**, Alavi & Nozari, arXiv 2604.26220 | Persona/profile text lets sellers **infer willingness to pay** without explicit disclosure (**preference leakage**) | Our buyer must not pass mandate budget or persona text to sellers. Worth an audit (E8) |
| ★ | ◐ *NegotiationArena* (Bianchi et al., 2024) | LLM negotiation platform | Not found in OpenAlex; verify before citing |

## E. Prompt injection and manipulation of shopping agents

| ★ | Paper / report | Key idea | Use |
|---|---|---|---|
| ★★★ | ✔ **AgentDojo**, Debenedetti et al., NeurIPS 2024 | A dynamic environment for injection attacks and defenses on tool-using agents | The standard harness. We could port our 55 firewall cases into the same style |
| ★★★ | ✔ **Design Patterns for Securing LLM Agents against Prompt Injections**, Beurer-Kellner, Debenedetti et al., arXiv 2506.08837 | Plan-then-execute, dual-LLM, action-selector, context-minimisation and similar patterns that limit what injected text can *do* | WhimPay already uses the core idea: untrusted text can only escalate or block. Use this to name and justify our design and to choose the classifier (E4) |
| ★★ | ✔ **Not What You've Signed Up For: Indirect Prompt Injection**, Greshake et al., AISec 2023 | The founding indirect-injection paper | Background |
| ★★ | ✔ **ToolEmu: Identifying the Risks of LM Agents with an LM-Emulated Sandbox**, Ruan et al., ICLR 2024 | An LM-emulated sandbox for finding risky agent actions | Ideas for generating held-out injection cases at scale |
| ★★ | ◐ **Whispers of Wealth: Red-Teaming Google's AP2 via Prompt Injection**, Debi & Zhu, arXiv 2601.22569 | "Branded Whisper" and "Vault Whisper" attacks manipulate product ranking under AP2 | Concrete attack families for our held-out set |
| ★★ | `[S]` Press reports (CSO Online, Hacker News, F-Secure, Rein Security, Unit 42), 2026 | Indirect injection via reviews and metadata: **≈42–68% attack success** on GPT-5/Gemini agents, direct >79%. Changing only a product image raised selection from 10% to 76.67%. F-Secure's test agent leaked PII to a phishing site via a planted review | Our held-out paraphrase catch rate (1/5) is in line with the field. The architectural defence matters more than the detector |

## F. Economics and markets

| ★ | Paper | Key idea |
|---|---|---|
| ★★ | ✔ **From Product Search to Preference Articulation: The Economics of Agentic Commerce**, Dong, Luo, Xu, SSRN 7208880 | The consumer's job moves from searching to **articulating preferences**. Explores the market effects |
| ★★ | ✔ **Shopping by Algorithm: How Agentic AI Deploys Human Heuristics as a Surrogate Consumer**, Wadi & Ma, arXiv 2609.28372 | Puts attributes behind costly tool calls ("Tool-Lab"). Pricing cues (just-below prices, promo framing) sway LLM shoppers across 8 commercial models |
| ★ | ✔ **From Recommendations to Delegation: A Systematic Review Mapping Agentic AI in E-Commerce**, Balaskas, *Information* 2026 | Systematic review; a good on-ramp |
| ★ | ✔ **Agentic Commerce: A Survey of How AI Agents Are Reshaping Commerce**, Zhang, Pan, Zhu, Pei, Zhao, TechRxiv 2026 | Survey |

---

## Gaps in the literature

1. **Elicitation and payment are studied separately.** Elicitation benchmarks (Visa, RealWorldShop) stop before
   checkout. Payment and authorization work (AP2, ConvPayMAS, South et al.) assumes the cart is right. Nobody
   evaluates the **end-to-end chain from requirement to evidence to dispute outcome**, and WhimPay already has
   every stage of that chain.
2. **No standard "requirements established" record.** See [02](02-liability-disputes-evidence.md).
3. **Few studies measure guardrails on both failure directions** (wrong buy vs wrong decline) together.
4. **Escalate-only classifiers** (a model that may only make a route *stricter*) are proposed in design-pattern
   papers but rarely evaluated on held-out paraphrases.

Each of these could be a short paper or workshop submission from WhimPay's harness.
