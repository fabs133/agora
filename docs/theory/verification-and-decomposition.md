# Verification, Decomposition, and the Limits of Agentic Autonomy

**Working document — summary of the argument**
Grew out of an exchange with SwitchUp (tariff optimisation, ~150k households); grounded in Agora, Manifold, Diogenes, and the NGO alignment project.

*English edition, 2026-07-25. Faithful translation of the German original
(`verifikation-und-zerlegung.md`), structure preserved. All external citations
were verified against the primary sources in July 2026; corrections and one
substantive revision are marked **[CITATION CHECKED]** inline. Three claims
could not be verified and are marked **[UNVERIFIED]** — they must not be
carried into any publication until sourced.*

---

## 0. Purpose and how to read this

This document records the line of argument that developed over the exchange: why agentic systems cannot reliably check their own work, which verification signals actually exist, where their limits lie, and what follows from that for architecture.

**Claim-type markers** — the distinction matters, because load-bearing capacity varies enormously:

| Marker | Meaning |
|---|---|
| **[MEASURED]** | Own empirical finding from instrumented runs. Evidenced. |
| **[DERIVED]** | Follows logically from a measured finding or a mechanism. |
| **[ARGUMENT]** | Reasoned position, not empirically tested. |
| **[EXTERNAL]** | Confirmed or named by outside research. |
| **[LIMIT]** | Explicit constraint, confounder, or open question. |

The core claim in one sentence:

> **A verification signal is only as strong as its anchoring outside the model. Everything else merely redistributes what the models already believe.**

---

## 1. The starting problem: "finished" ≠ "landed"

### 1.1 Two different propositions

"The run completed" and "the action landed" are **two different statements**. Any system that conflates them reports success on a failure.

This is not pedantry; it is the core of the danger:

- An **aborted** run is visible. It announces itself.
- A **completed but wrong** run is invisible. It reports success.

The second case is the dangerous one, and it is exactly the one outcome-checking does not catch.

### 1.2 Empirical evidence **[MEASURED]**

From the byte-faithful teardown of an instrumented Agora run:

- The workspace was never reset, plus a write-once guard → predicates read fossil files.
- Transcript-level reclassification: **2 genuine passes against 46 stale-backed (v1), 0/80 (v2), 0/30 (v3.0)**.
- Practically **every** recorded success was disk state, not model output.

"Finished" and "correct" were almost entirely decoupled. This is the finding that carries everything else: it is not a theoretical risk, it is the default case when you do not build against it.

### 1.3 F17 — the mechanism behind it **[MEASURED]**

A component swallowed its own errors (`except: pass`). That made runs *look finished* while the read-back was starved. The fix: let errors propagate, so the postcondition can see the true state.

**Lesson:** it is not enough that a check exists. It must be able to see the *true* state. A system that swallows its errors blinds its own checking mechanism — and looks healthier doing so than one that honestly goes red.

### 1.4 The unit-test argument **[ARGUMENT]**

Outcome alone is not a workable definition of success. You can write a unit test that checks nothing and is green anyway — and a complicated one that says exactly what is right or wrong in the system. Usually the *path* by which the result was reached is more informative than the result itself.

The stale-output finding is the empirical proof of this argument: the outcome criterion was satisfied, the path there was fossil. **Goodhart's Law in the field, with numbers.**

### 1.5 External confirmation **[EXTERNAL]** **[CITATION CHECKED]**

*The Verification Horizon: No Silver Bullet for Coding Agent Rewards* — arXiv **2606.26300**, Qwen Team (Alibaba), submitted **24 June 2026** (v2, 29 June 2026). *(Correction: the German original dated this July 2026.)*

The paper inverts the classical intuition that verifying is easier than producing: as models and harnesses get stronger, generating candidates is no longer the hard part — reliably verifying them is. Its centralframing is that every verifier we can build is only a **proxy for human intent, never the intent itself**, which produces a twofold difficulty: intent is underspecified by nature, and optimisation during training widens the proxy–intent gap, showing up as reward hacking or signal saturation. It characterises verification quality along three dimensions — scalability, faithfulness, robustness — and argues that no fixed reward function stays effective as policy capability grows: **verification must co-evolve with the generator.**

The overlap with the finding above is the behavioural-level false positive: test-driven rewards score the final repository state, not whether the state was reached legitimately. The distinction "finished ≠ landed" is a named failure mode, not a private intuition.

---

## 2. Why self-checking structurally fails

### 2.1 The image: the student grading their own exam

An agent checking its own work is like a student grading their own exam. Out of self-interest the grade always comes out better than the performance. Paired with the uniformly positive register of LLMs, the result is that **wrong work gets rated as correct**.

The image is not just didactic — it names the mechanism precisely: the self-assessment inherits exactly the failure modes that produced the error.

### 2.2 S6 — falsified, not suspected **[MEASURED]**

The obvious first attempt was to let the model review and correct its own output against the task (completion review). **It changed nothing.**

The reason, as recorded in the finding: *"Reflection without an oracle cannot fix an error the model does not perceive."*

That is the decisive formulation. Reflection is not a checking mechanism, it is another generation — with the same blind spots. Without an external oracle it is circular.

### 2.3 F10 — the gate condition **[MEASURED]**

*"Local gates must red on local contract violations."* A task whose own gate cannot detect its own defect produces a no-op repair. The agent "repairs" and changes nothing, because the checker cannot see the error.

**Consequence:** the gate — not the agent — is the authority. And a gate that *cannot* see the relevant error is worse than none: it manufactures trust without backing.

### 2.4 External confirmation — harder than the image **[EXTERNAL]** **[CITATION CHECKED]**

Two independent findings sharpen the claim.

**The verification gap** — arXiv **2602.18998** (*Benchmark Test-Time Scaling of General LLM Agents*): under parallel scaling, pass@K rises monotonically while self-choice accuracy consistently lags behind, in some settings *degrading* as K increases. Replacing internal self-judgment with an external verifier (GPT-5) does not repair it — **GPT-5 generally underperforms the models' own self-judgment**, and even at K=1 misclassifies correct trajectories. The authors hypothesise *solution familiarity*: models evaluate their own generations better because those align with their internal reasoning patterns. *(This is stronger than the German original stated: not merely "GPT-5 does not close the gap", but "the external verifier was worse than self-judgment".)*

**The self-verification cliff** — ICML 2026, across two frontier families on AIME problems: a model contains a correct answer among k=8 samples far more often than it can select that answer. GPT-5.4-mini reaches a correct solution on 54.7% of problems but self-selects correctly on 41.9%, recovering just 36% of its sampling headroom; Gemini-3.5-flash recovers 43%. Critically, **the cliff widens with generation ability rather than closing** — the stronger generator has the larger absolute gap.

**The effective-verifier condition [CITATION CHECKED — refines the original claim]:** the same work shows an external verifier helps *only when it is at least as capable as the generator*. A stronger cross-family verifier closes part of the cliff (+3.5 points); a **weaker verifier makes selection worse than self-selection (−2.3 points)**. Adjacent work names the mechanism: a weaker verifier challenges what it dimly recognises and accepts what it cannot evaluate at all, inverting the intended selection.

> **This is a published prediction of our own verifier result.** The instruct-as-verifier seat sits below the implementer in capability, and its fidelity series (verdict "pending" → `post_note` with no artifact → malformed JSON → phase-inconsistent) is what the literature says should happen. The effective-verifier condition was measured here before it was known to have a name.

**Error-mode orthogonality:** generator and verifier sharing weights and a contaminated context drives the false-accept rate up. How low that rate can go at all depends on how orthogonal the verifier's failure modes are to the generator's — **and that is an architectural design decision, not a fixed property of the verifier.**

That is the formal version of the same argument: independence is architecture, not model strength.

### 2.5 Self-consistency is not a third channel **[DERIVED]**

The obvious objection — sample n times, take the majority — is not one. Self-consistency only sharpens the reading of the existing prior and adds **no discriminating criterion**. Sampled repeatedly from one model, error-mode orthogonality is zero.

---

## 3. The base mechanism: two channels

### 3.0 The box — a picture of what actually happens **[ARGUMENT]**

An image closer to the mechanism than "the AI thinks" or "it guesses":

> A box with one opening at the top and many at the bottom. You throw in **many marbles** at the top; they fall through the interior and land in the holes below. **The distribution of marbles across the holes is the answer distribution; the highest pile is what gets emitted.**
>
> Inside sit **grids**. Their **base structure is fixed** — it does not change at runtime. What changes is their **narrowness and width**, depending on the input.

The mapping:

| In the image | In the system |
|---|---|
| Fixed grid structure | Weights — immutable in operation |
| Narrowness/width of the grids | Conditioning by prompt and context |
| Distribution of marbles | Probability distribution over possible outputs |
| Highest pile is emitted | Greedy decoding (temperature 0) |
| Sometimes taking a smaller pile | Higher temperature |

**What the image achieves — four things other analogies miss:**

**1. It corrects the most common misconception.** The model does not "learn" while answering. The structure is fixed; only the channelling changes. What looks like learning is different routing through the same box.

**2. It explains hallucination mechanically.** **There is no hole labelled "I don't know."** The marbles always land somewhere. Where the grids are too wide, the landing point is underdetermined — but it is still a landing point. This is the most vivid form of §3.1 and §3.2: not invention from nothing, but an output the mechanism *forces*, because it knows no abstention.

**3. It makes outcome-only verification visibly wrong.** Looking only at which hole the marbles come out of says nothing about the path. **Two completely different paths can end in the same hole** — that is the unit-test argument (§1.4) and the stale-output finding (§1.2) in one image. Process supervision means: observe the *fall*, not just the landing.

**4. It shows error propagation.** Two distinct accumulations must be separated here:

- **Within one pass:** the grids further down depend on the passages further up. An early deflection carries through to the bottom.
- **Across tokens (the more important one):** the landing is **thrown back in at the top**. Every generated token migrates back into the input and changes the grid setting for the next throw.

This is why an early error amplifies: not only because the path downward continues, but because **the error becomes the new starting condition**. That is the mechanism behind reflective derail, and behind the observation that a model defends a wrong path once taken instead of correcting it.

**Two necessary demarcations [LIMIT]:**

**Not a bell curve.** The piles are **uneven and lumpy**, not normally distributed:
- often **one dominant pile** (the model is confident),
- sometimes **two almost equally high** — that is the near-tie finding (§9.4): divergence at temperature 0, localised to a single character position. **In a bell curve this state cannot exist**; the image would make our own sharpest measurement invisible.
- sometimes **broadly scattered** — underdetermined, and exactly there it hallucinates.

Likewise: **the holes stand in no meaningful order.** In a bell curve, the neighbours of the maximum are "almost right". In token space the second-most-likely output can be the **semantic opposite**.

**Not a Galton board.** Visually the image resembles the bean machine — but there the distribution arises from **independent random bounces**. Here the opposite holds: **the grids are not a random maze but the compressed form of what was seen in training.** Anyone bringing the Galton association ends up at "the model rolls dice", which is false and undermines the whole argument.

**Where the image leads [DERIVED]:** if the grid setting determines the result and you can influence it only through the input, then the consequence is the determinism partition (§4): you build deterministic code *around* the box, so the marbles only ever fall through the chambers whose behaviour you know.

### 3.1 The formulation **[ARGUMENT]**

> A model bridges the gap between goal and path in exactly two ways:
>
> 1. It finds **structure in the problem** that it can map onto known structure.
> 2. It has an **external check signal** against which it can test candidates.
>
> If both are missing and you give only the end result, one option remains: **it invents the missing structure.** That is what we call hallucination.
>
> More data does not help, because the problem is not lack of knowledge but **the absence of a discriminating criterion.**

This is the most general form of the whole argument. Everything else is a special case or a consequence.

### 3.2 Precision: interpolation, not invention **[DERIVED]**

"Invent" is imprecise. The model does not invent from nothing — it **interpolates to the nearest pattern** from training.

That explains something "invent" does not: **why the result looks plausible rather than random.** It is a real pattern — just one from a foreign domain.

The danger is therefore never the obviously absurd, but **the structurally plausible in the wrong place**. Exactly as in the stale-output finding: it looked like a pass.

### 3.3 Why the training route is no route (at runtime) **[ARGUMENT]**

The reflex: feed the model endless data, all tagged right/wrong. But then you are in the domain of **training, not execution**. It is a cycle that structurally lands at the same point again and again.

**Calibration [LIMIT]:** this is not a philosophical dead end — it is fairly precisely what the labs do (RL on verifiable rewards), and it works *in verifiable domains*. The precise limit is therefore not "impossible" but:

> **At inference time, with a model you are not training, you cannot manufacture the missing structure — you have to supply it.**

The cycle is not an impossibility but a **division of labour**: labels create pattern recognition in training; in operation what remains is to provide structure.

That is the stronger formulation, because it is actionable rather than resigned.

### 3.4 The facts corollary **[DERIVED]**

The special case at the level of facts:

> **Facts must always be present to the model for it to hold to them. If a fact is not present, it hallucinates one to cover the gap.**

From which the practice follows: **everything derivable is derived in code and handed to the model as given** — rather than letting the model produce it.

In the framework this is the **FACT/PROSE split** in the handoff: facts are derived mechanically, because derivable facts hallucinate when generated. The model is used only for the prose that actually requires human judgment.

### 3.5 The amplifier formulation (lay register)

From the prompting guide, for non-technical readers:

> **"AI is an amplifier. It amplifies what you bring in. If you bring nothing, it amplifies nothing. If you bring a lot, you get back a multiple."**

The same statement in three registers: facts corollary (technical), two-channel formulation (general), amplifier (lay). That all three hit the same principle is itself the quality signal.

### 3.6 How the grids form: reward cascade and shortcut learning

**The reward cascade [ARGUMENT]:** training shapes the grids (§3.0). The mechanism is comparable to the brain's reward system: **retroactive reinforcement.** If a path leads to a positive result, all passages that led there are strengthened after the fact; on a negative result, weakened. The reward therefore decides **which channels get narrower and which get wider.**

From which the central danger follows: **the model learns the path to the goal itself and takes the cheapest one — not the intended one and not the intuitively correct one.** There is no mechanism that rewards "in the intended manner"; what gets rewarded is whatever satisfies the signal.

**Shortcut learning / Clever Hans effect [EXTERNAL]** — two documented cases:

- **The ruler detector:** skin-cancer classifiers learned that a ruler placed beside a lesion indicates malignancy. Dermatologists document size for suspicious findings, often not for harmless ones. The model was not diagnosing cancer — **it was recognising clinical routine.** (Analogous for surgical skin markings, JAMA Dermatology 2019.)
- **The horse classifier that read a watermark:** in the PASCAL VOC dataset many horse images came from one source and carried its copyright tag. The model recognised the tag. (Nature Communications 2019, "Unmasking Clever Hans predictors".)

**Why the ruler case is the better teaching case:** the shortcut was **correct with respect to the training signal**. The model did not cheat — it solved the task it was actually set. That is Goodhart on the training side, and the exact counterpart of the stale-output finding (§1.2) on the operations side: **in both cases the success criterion was satisfied and the path there was other than assumed.**

**[LIMIT] On the popular tank/fighter-jet story:** the widespread anecdote (a military classifier that distinguished weather, cleanliness, or time of day rather than vehicle types) is with high probability **a legend**. It has circulated since the 1980s in dozens of variants without a solid primary source. The phenomenon is real, the story is not evidenced — **so use the documented cases, not the anecdote.**

**Consequence [DERIVED]:** how you reward is not an implementation detail but the actual design decision. And the object of calibration is **the breadth of the training data and the noise in it**: a shortcut exists only as long as there is a correlation simpler than the intended feature. Broader, less uniform data destroys exactly those shortcuts.

In the box image: you have unintentionally left a very wide, very comfortable channel open — **and the marbles take it.**

---

## 4. The determinism partition

### 4.1 The principle **[ARGUMENT]**

> Non-determinism never goes away. The design question is therefore not **"how do I make the AI reliable"** but **"how small can I make the surface on which a non-deterministic actor is needed at all?"**

Concretely:

- **Deterministic decisions → code.** Not only cheaper but, *by the very fact of being deterministic*, more reliable.
- **Non-deterministic decisions → model**, but only where a decision cannot be made purely deterministically in code — and even there checked against a **baseline** to detect drift.

> **"Out of the loop" means: shrink that surface — not trust the agent everywhere.**

### 4.2 Why this is a derivation, not an assertion **[DERIVED]**

This is the most important structural point in the whole document:

If the model is only capable where patterns and relationships are present (§3.1), then it **follows** that you use it only there and supply everything else deterministically.

"Shrink the surface" is therefore not a preference and not caution — it is the logical consequence of how the thing works. **Evidence plus derivation is markedly stronger than evidence alone.**

### 4.3 Realised in the framework **[MEASURED]**

The roles/casting design puts planning, gating, verification, and IO into deterministic code and seats the model only where a contract cannot be satisfied mechanically.

The near-tie decoding finding is the *evidence* that non-determinism is irreducible even at temperature 0 — it is not asserted, it was measured (see §9.4).

### 4.4 Applied to values: second- and third-order effects **[DERIVED]**

The founder's most abstract problem: how do you prevent a system from making a short-term outcome-optimal decision that harms the company long-term (e.g. trust, customer relationship)?

The answer is **not** to teach the agent trust or to make it measurable. The answer is the determinism partition applied to values:

- Non-measurable goals get **no agent** (`binding: human`).
- The **action space is pruned** so that trust-damaging actions lie outside it.

You do not prevent the damaging moves by instruction, but by structurally never offering them.

---

## 5. The signal hierarchy: anchoring as the criterion

Three signals, all real, all honestly limited — but **only one touches ground**.

### 5.1 Read-back (postcondition) — the oracle is reality

**Mechanics:** you act, then **independently** read the resulting state back and compare it against the intended change. Separately from whether the run is "finished".

In the framework: `run_check` postconditions — a command, its stdin, an expected exit code and stdout. They execute the artifact and compare bytes, **independently of whether the model calls `mark_complete`**.

**Why it is the strongest signal [DERIVED]:** it is the **only one that imports information from outside the model population.** All other signals merely redistribute what is already in the models.

**The trust condition [MEASURED]:** in the brownfield phase-0 with red team, the verification record was trusted only after a deliberately staled file made it go red.

> **"A protective gate is trusted only after it has been seen failing."**

A gate you have never seen fail is not a gate — it is a hope with logging.

**Limit [LIMIT]:** where no reliable read-back exists, the signal does not exist. There the human stays in the loop **by design** — not as a failure, but as a design decision.

### 5.2 Multi-model consensus — reliability, not validity

**Mechanics (NGO project) [MEASURED]:** verification via agreement among several different models on the same task. Context: placing NGOs on a multi-dimensional graph of political alignment, judged on the basis of **real organisational data**. Finding: **models with different training and different weights can agree on the reading of expressions.**

**Classification [DERIVED]:** consensus is **not a third channel** — it is a weak, probabilistic approximation of channel 2 (external check signal). Its entire strength hangs on one quantity: **how orthogonal the models' failure modes are to each other.**

- One model, sampled repeatedly → orthogonality zero → no signal.
- Different models → orthogonality > 0, but **considerably smaller than hoped**: frontier models share overlapping web corpora, partly distil from each other, share the same alignment procedures. Their errors are **correlated, not independent**.

**The hard insight [DERIVED]:**

> **Consensus is a prior-strength meter, not a truth meter.**

Models agree most strongly exactly where the shared training prior is strongest. Where all inherited the same error from the same web, consensus is **maximal and maximally wrong**.

In measurement-theory terms: **consensus delivers reliability, not validity.** High agreement means "consistent", not "correct". Shared bias produces consistently wrong — with high confidence.

**The transfer condition [DERIVED]** — and thereby the explanation of when it works:

> **Consensus works where the shared prior *is* the relevant expertise — and fails where the truth is specific.**

- **NGO alignment (works):** the judgment concerned the **reading of expressions** — which political connotation a formulation carries. That *is* a property of the language distribution. Here the shared prior is the right instrument, not the error source. Several models are like several trained annotators. Reinforcing: the **inputs were real organisational data**, not model-generated facts.
- **Company-specific case (fails):** the truth is **local** — a concrete product, a concrete user base, concrete systems. No model has ever seen it. Consensus would measure how much generic professional folklore the models share, and systematically discard everything specific. **The signal is loudest exactly where it knows least about the actual reality.**

**The human anchor — the condition without which it does not hold [MEASURED]:**

In the NGO project too, consensus was **not left to itself**. A **baseline was built by hand**, a sample judged personally, and the model results checked against it to detect drift.

> **Without that human anchor there would have been no honest verification — the consensus would merely have agreed with itself.**

This is the genuinely important point and the evidence that the core thesis holds throughout: **even the apparently model-external signal needed a point outside the model population.** With read-back that point is reality; with consensus it is the human. Where neither exists, no signal exists.

**The cost argument, sharpened [ARGUMENT]:** N-fold effort is not the main problem. The main problem is that you pay N-fold for a signal **whose strength you cannot measure.** With correlated errors you have paid 5× to learn nothing — and cannot determine whether exactly that happened. That is worse than expensive: **expensive and unquantifiable.**

### 5.3 Saturation — search exhaustion, not correctness

**Mechanics (Diogenes) [MEASURED]:** `decompose()` runs the same Socratic prompt up to 3×, feeding each pass's output into the next as "previous analysis found: …". After each pass, merge into an accumulator:

```python
merged = _merge_results(accumulated, current)
if _results_equal(accumulated, merged):   # nothing new found
    return merged                          # converged
accumulated = merged
```

**Termination by saturation, not exhaustion.** It stops when a pass produces nothing the accumulator did not already have. A genuine fixed point: `f(x) = x`. In the test runs it converges at **2 iterations** — pass 2 found new material, pass 3 did not. The 3-iteration limit is only a safety bound.

Deduplication makes it possible: `merge_lists` uses set membership, so a repeated find is a no-op rather than growth.

**The honest limit [LIMIT]:**

> **Saturation is a signal about search exhaustion, not about correctness.**

The fixed point says: the model has stopped finding new things. Not: it has found the right things. **A decomposition can converge on a set of wrong findings.**

The specs that check (`ValidDecomposition`, `BrevityCheck`, `NoBannedWords`) are **structural, not semantic**.

**Why it is valuable anyway:** it is a genuine, mechanical, **runtime-generated** stopping signal that requires no goal knowledge. That is rare (see §8.5).

### 5.4 The line

| Signal | Oracle | Anchoring | Tells you |
|---|---|---|---|
| **Read-back** | reality | **outside** the models | whether the action landed |
| **Consensus** | models as raters | *inside* the model population | how strong the shared prior is |
| **Saturation** | the search itself | *inside* one run | whether anything new is still found |

Two of three are **model-internal**. They can never say more than what is already in the model population. Only the first imports information from outside.

> **Verification signals are only as good as their anchoring outside the model — everything else is redistribution of existing priors.**

And the consensus case shows the rule has no exception: it worked **only because it was tied to a hand-built human baseline** (§5.2). The pattern holds across all three signals — the anchor is either reality, or a human, or there is none.

---

## 6. Decomposition

### 6.1 The correction: what failed and what did not **[MEASURED]**

Two different things that must not be confused:

- **Semantic decomposition (Diogenes): works** — even on very small models.
- **Autonomous plan generation (Agora): discarded** — the locally running models could not produce a reliable plan.

### 6.2 Why one worked and the other did not **[DERIVED]**

This is the transferable insight:

> **In semantic decomposition the convergence logic sits entirely in code, not in the model.**

The model proposes **candidates**. Merge, dedup via set membership, equality check and the stopping decision are done by **deterministic code**. The model gets to decide nothing — it only gets to produce.

**That is why it ran on small models.** It is the same FACT/PROSE split (§3.4): the hard part — *knowing when you are done* — was pulled out of the non-deterministic actor.

**Plan-writing failed because the correctness of a plan cannot be expressed as a saturation property.** You cannot **dedup** your way to a correct plan. There is no cheap mechanical check for it.

The difference at the core:

| | Semantic decomposition | Plan generation |
|---|---|---|
| Task | find candidates | produce a correct sequence |
| Nature | **additive, error-tolerant** | **correctness-critical** |
| One weak find | does not poison the set | breaks the plan |
| Convergence criterion | saturation (mechanical) | none available |

**Confounder [LIMIT]:** the plan finding is confounded with model capability — these were local models on own hardware (P40). *"The models I could run locally could not produce a reliable plan"* is true. *"Models cannot produce reliable plans"* would be an overgeneralisation that a frontier model could refute. **The shape of the failure will probably survive** (because the convergence criterion is missing, not the capability) — but that is [ARGUMENT], not [MEASURED].

### 6.3 Convergence ≠ correctness **[LIMIT]**

Important for our own honesty: decomposition worked, but **its quality was never mechanically measured** — it was judged on the output.

So both are true:
- Decomposition did not fail.
- Decomposition *quality* is not measurable.

### 6.4 `binding: human` as an architectural primitive **[MEASURED]**

The planner seat is bound to a human — **precisely because** decomposition quality was never measured. The framework **refuses to seat a model where it has no evidence**, instead of guessing.

> **The refusal is a feature, not a deficit.**

This is also the architectural implementation of "not decidable → handed back, not guessed".

### 6.5 The autonomy boundary, precisely **[MEASURED]**

> Autonomy lies in **execution, repair, verification and handoff** — **not** in decomposition.

This formulation must be consistent everywhere. "Works a plan largely on its own" is admissible; "decomposes and plans on its own" would be an overstatement.

### 6.6 Evidence for the decomposition gain **[MEASURED]**

- **F14/F18‴:** whole-file synthesis and reflective emission both failed until they were decomposed into concrete, checkable sub-asks: **4/8 → 7/8**; reflective derail → **4-for-4**.
- The model did not get better. **The error became visible earlier.**

### 6.7 External confirmation: rubric quality is *the* open problem **[EXTERNAL]** **[CITATION CHECKED — substantively revised]**

The field's answer for fuzzy domains is **rubric-based rewards**: extending RLVR beyond verifiable domains, because evaluation there rests on multi-faceted criteria rather than binary correctness. **A rubric is the decomposition into checkable sub-criteria.**

The bottleneck is exactly rubric quality, and it is measured:

- **RubricBench** (arXiv **2603.01562**, ACL 2026) isolates the effect by varying only the rubric source — vanilla, self-generated, human-annotated — with backbones, prompts and decoding fixed. It finds a **"Rubric Gap"**: a persistent deficit of self-generated rubrics against human-annotated ones of roughly **24–27 points**, which **remains immune to test-time scaling**. Structural analysis shows model-generated rubrics contain a higher proportion of overly strict, task-irrelevant criteria. The paper's conclusion is that rubric *mis-specification*, not reasoning capacity, is the primary bottleneck: **current models systematically fail to autonomously induce valid evaluation criteria.**
- Prompt-only self-rubrics do not even reliably beat direct judging: they "oscillate around vanilla without a consistent direction".

**The revision the original document was missing [CITATION CHECKED]:** *Support Vector Rubrics* (arXiv **2606.08077**, 6 June 2026) narrows that gap from **24.1 points to 0.3**. So the claim "rubric self-generation is unsolved" is no longer accurate as stated.

**But note how SVR closes it — and the correction strengthens the thesis rather than weakening it:** SVR mines contrastive features **from human preference pairs** into a rubric bank, learns a selector and weights, and retrieves rubrics at inference. The criteria are not induced by the model from the prompt alone; they are distilled from human judgment and amortised for reuse. **The anchor is still human — it has merely been made reusable.** That is §5.4's rule holding under a new mechanism: the anchor is either reality, or a human, or there is none.

The correct formulation is therefore:

> **A model that designs its own success criteria without a human anchor is the same as a model that decomposes its own goal — and for that the field has no reliable solution. What it does have is a way to amortise the human anchor so it need not be paid per task.**

`binding: human` is thus **not caution but the state of the art** — with the amendment that the state of the art now includes a route to making the human contribution reusable rather than recurring.

### 6.8 The recursion — why "good verification signals" are not an ingredient **[ARGUMENT]**

The founder's hypothesis (*"designing good verification signals may be the key ingredient"*) is right — and **exactly for that reason it is the whole problem, not a component of it**:

> To judge whether a proposed signal is informative (rather than a false positive), you already need **the knowledge you are trying to produce.**

This is S6 one level up. An agent that designs its own success criteria is the student who **writes their own exam and then grades it.**

---

## 7. Order beats loops

### 7.1 The funnel **[MEASURED]**

The third convergence mechanism in Diogenes is not a loop at all:

```
contextualize   →  broad, undirected search        "what is this even about?"
      ↓             (2 queries, generic terms)
decompose       →  finds ALL weak points           "4 categories of gaps"
      ↓
research        →  picks ONE, searches adversarially
      ↓             identify_target_claim() → generate_research_queries()
render          →  attacks that one with evidence
```

The critical step is `identify_target_claim()`: it **collapses a decomposition with N findings onto a single attackable proposition.**

### 7.2 The finding: select, then search **[MEASURED]**

- **First version:** search **before** selection. It searched, then decided what to attack. Search results cannot target a claim that has not yet been chosen → generic evidence → generic metaphors (*fish and net*).
- **Fix:** invert the dependency — **select first, then search.** Once `identify_target_claim` fixes the target, every downstream query and every retrieved fact serves that one attack → *donkey and lion*: the metaphor encodes a specific asymmetry claim instead of a generic fight.

Observable effect: the query shifts from `"Israeli military tactics"` (generic) to `"technologically advanced military combat effectiveness"` (targeted).

### 7.3 The lesson

> **The quality jump came from the *order*, not from another loop.**

Translated to fuzzy goals: do not let the agent evaluate the space. **Collapse first, then gather evidence.**

### 7.4 The three mechanisms at a glance

| Mechanism | Scope | Termination | Type |
|---|---|---|---|
| Decompose fixed point | one stage | saturation (`f(x)=x`) | true recursion |
| Manifold spec retry | every stage | constraint satisfied | feedback loop |
| Two-phase research | whole pipeline | single forward pass | funnel/narrowing |

Only the first is recursion in the strict sense. The second is iterative refinement under constraints. **The third — which contributed most to output quality — is pure sequencing.**

### 7.5 Spec retry with feedback injection **[MEASURED]**

The second mechanism, because it touches the self-healing theme: every stage has postconditions. If one fails, Manifold routes the edge back to the same step, and the agent reads from the trace **why** it failed:

```python
def _build_retry_hint(self, context: Context) -> str:
    previous = context.get_traces_for_step("decompose")
    hints = [sr.suggested_fix or sr.message
             for entry in previous for sr in entry.spec_results if not sr.passed]
    return "; ".join(hints)
```

**This is not blind resampling — the failure becomes the instruction.** `StyleAgent` goes further: it includes the rejected output verbatim and says "your previous attempt was rejected because X; the previous attempt was Y; write a NEW image."

**The student image carries here too:** a student can correct errors much better given *feedback* — which is why teachers mark errors instead of returning only a final grade. The feedback merely has to arrive in a **schema the AI can parse.**

That is exactly what the contract framework exists for: it can say **at which point and for what reason** the workflow failed.

---

## 8. Search vs. verification

### 8.1 The base asymmetry **[ARGUMENT]**

> The endpoint gives the **theorem**. The path is the **proof**.
>
> **Checking** a proof is cheap. **Finding** one is expensive.

A derivation system given only the endpoint **must** search. The question is never "can it work with the endpoint alone" but only: **"is the search tractable?"** And it becomes tractable only through structure, or through cheap oracles along the way.

### 8.2 Flood fill is the signature, not the problem **[DERIVED]**

The obvious approach — *"explore until a dead end, then go on to the next possible solution"* — is inefficient. But:

> **Flood fill *is* search without a heuristic. And a heuristic is nothing but compressed path knowledge.**

So *"flood fill is inefficient"* and *"I lack structure about the path"* are **the same statement, said twice.**

You cannot repair the efficiency without supplying the structure. There is no algorithm that circumvents this, because **what is missing is not compute but information.**

### 8.3 Local vs. global signals **[DERIVED]**

| | Question | Cost | Needs goal knowledge? |
|---|---|---|---|
| **Local** | "did this step do what it claims?" | cheap (with read-back) | **no** |
| **Global** | "does this step bring me closer to the goal?" | that *is* the heuristic | **yes** |

**Flood fill is exactly what happens when you have only local checks and no global heuristic:** you detect the dead end (local violation) but not "warmer/colder". So you walk blind until a local check fires.

### 8.4 Landmarks: how early the stop signal arrives **[DERIVED + MEASURED]**

> **The stop signal arrives exactly as early as the decomposition is fine-grained.**

More landmarks = more local checkpoints = earlier firing. You turn **one expensive endpoint check into N cheap intermediate checks.**

Evidence: F14/F18 (§6.6). 4/8 → 7/8, not because the model got better but because the error became visible earlier.

### 8.5 What works at runtime without goal knowledge **[ARGUMENT]**

A short and **exclusively negative** list:

- budget exhaustion
- invariant violation
- loop/repetition detection
- contradiction with already-established facts
- **saturation** (§5.3) — the existence proof: a genuine, mechanical, runtime-generated stop signal without goal knowledge

> **There is no cheap *positive* runtime signal of goal proximity. Confirmation is inherently expensive.**

That is the same asymmetry the methodology already lives by: **you write the refuting test in advance, not the confirming one** (§9.2).

### 8.6 Scaling, precisely **[DERIVED + EXTERNAL]**

The imprecise version — "proving the path scales terribly, exponentially at best" — is attackable. The precise one:

- **Verifying a given path: linear.** N steps → N checks.
- **Searching over paths: exponential.** `B^K`.

**[EXTERNAL] [UNVERIFIED]** A branching factor of 2 per step over a 30-step episode already yields more than **10⁹ possible trajectories**, making exhaustive tree search impracticable. *(The German original cites SPARK, arXiv 2601.20209. This citation could not be confirmed against the primary source in July 2026 and must be sourced or removed before publication. The arithmetic itself — 2³⁰ ≈ 1.07 × 10⁹ — is trivially checkable and stands without the citation.)*

From which:

> **Without path knowledge you must search, and search explodes. With path knowledge you only check, and that is linear.**

**The scaling argument is therefore not a second argument — it is the same one.** The exponential explosion *is* the signature of the missing structure. Framed that way, nobody can counter with "just make it cheaper".

**[EXTERNAL] [CITATION CHECKED]** And brute force demonstrably does not help: *UltraHorizon* (arXiv **2509.21766**, September 2025 — *correction: the German original implied 2026*) reports that **"simple scaling fails"** in its tasks. Under the heaviest setting, trajectories average 200k+ tokens and 400+ tool calls; agents consistently underperform human participants. The paper attributes the failures to eight error types under two primary causes: **in-context locking** and functional capability gaps. *(Note: "in-context locking" is the field's name for the mechanism described in §3.0, point 4 — the error becoming the new starting condition.)* Parallel scaling fails too — pass@K rises, but the *selection* fails (§2.4).

### 8.7 Multiplicative reliability — the third scaling axis **[ARGUMENT]**

The search space explodes at the exit (§8.6), context explodes at the entrance (§11.6). The third axis lies **along the path** and is the simplest of all: **reliability multiplies.**

**The image — and it is not a metaphor but the same arithmetic:**

> You pour 1000 balls from one vessel into the next. At each pour, X% fall beside it. After 30 pours you count.

| Reliability per step | Balls after 30 steps | Total loss |
|---|---|---|
| **99%** | 740 | 26% |
| **95%** | 215 | 79% |
| **90%** | 42 | 96% |
| **80%** | 1 | 99.9% |

**The real point is not the absolute number but the distance between 99% and 95%.** Four percentage points per step — both sound like "running well" — and at the end it is 740 against 215. That is why an agent that seems reliable in demos becomes unusable over a long run: **nobody can see per step whether they are at 99 or at 95.**

**Precision [LIMIT]:** the balls are not *one* run but many. Correctly stated: "of 1000 runs, 215 come through clean." A single run is binary — it succeeds or it does not.

**And here the decomposition argument becomes arithmetic rather than psychological [DERIVED]:**

> **A verified intermediate point resets the multiplication.** After a passed read-back, error accumulation begins again at one.

Worked example: 30 steps at 95% step reliability gives **21%** end to end. With a genuine read-back every 10 steps and one permitted retry per segment, that rises to roughly **59%** — almost triple, **without the model having become one bit better.** Only the error accumulation was interrupted three times.

Landmarks (§8.4) are therefore not merely early warning but **the only way to stop exponential decay along a single path.**

**The caveat that points at F10 [MEASURED]:** this holds only if the checkpoint **can see** the error. A gate that cannot detect its own defect produces a no-op repair (§2.3) — then you pay the cost of the check and keep the exponential decay. A checkpoint that cannot go red is arithmetically worthless.

**The three axes together:**

| Axis | What grows | Where |
|---|---|---|
| Search space | possible paths (`B^K`) | at the exit |
| Context | unspoken relationships | at the entrance |
| **Reliability** | **error accumulation (`p^N`)** | **along the path** |

All three scale with task size. None is annulled by a stronger model — only by structure supplied in advance.

### 8.8 The identity **[DERIVED]**

The circle closes:

- The early stop signal needs **landmarks**.
- Landmarks come from **decomposition**.
- Decomposition quality is exactly what is **not mechanically measurable** → `binding: human`.

> **Search efficiency and decomposition quality are the same quantity.**

You do not optimise the search algorithm — you **buy efficiency with structure supplied in advance.**

Practical consequence: the way out of flood fill is **not a better stop signal but a smaller search space.** That is `identify_target_claim` (§7.2): collapse first, then search. Do not improve the loop — change the order.

---

## 9. Methodology: how the findings were produced

For a practitioner frustrated by black boxes, the **method is often more valuable than the individual insight.**

### 9.1 Byte-faithful teardown **[MEASURED]**

Automated instrumentation. Five dimensions, each named separately:

| Dimension | What was measured | Finding |
|---|---|---|
| **What landed on disk** | stale-output forensics | 2/46 live vs. stale (v1), 0/80 (v2), 0/30 (v3.0) |
| **What the model could see** | observation-channel series | **six enumerated defects**: tool-result markers copied into artifacts, Windows newline translation, daemon re-encoding branch, low-salience bytes |
| **What was unlocked** (action space) | F12, F13, the `allowed_tools` allowlist | tool surface is part of the casting evidence key; a model measured on one tool set fails on another |
| **What it produced** | JSONL provenance (`tasks.jsonl`, `run.log`), F3 | "errors must leave evidence, in every runner, always" — born when the phased runner shipped observer-off and **17 identical tool rejections were invisible** |
| **Which language it "speaks"** | axis-1 founding finding | tool-calling conventions are **not one thing**; models are trained to receive manifests and emit calls in incompatible dialects |

**Doctrine from the channel series:** *"The model copies what it sees."* Every content failure was traced back to the channel until the channel was **proven byte-transparent**.

### 9.2 The falsification loop **[MEASURED]**

```
collect data → analyse → form hypothesis → rewrite the test → collect data
                     ↑                                  │
                     └──────────────────────────────────┘
                  until the data gives an unambiguous result
```

The principle: **"If *that* is the problem, then a test built *this* way would have to throw *this* specific error."**

**Pre-registration [MEASURED]:** the determinism findings registered predictions **P1–P3 plus an explicit falsifier**: *"if v5 rendering does not collapse the modes, the near-tie account is wrong and a lower-level cause must be considered."* **The refuting test was written before the run.**

### 9.3 The baseline **[MEASURED]**

- **Axis-1 probe:** three file-manipulation tasks with mechanical postconditions, **temperature 0, fixed seed**.
- **The "single correct path"** is literally **byte equality** on the output. Constraints tight enough that the model can take only one correct route to satisfy all requirements.
- **Capability matrix**, keyed on `(model × probe_version × harness × tool-surface)`.

**[LIMIT]** The capability matrix is built as **architecture** and populated with our own P40 rows; the community-populated version (the exchange repo) is still pending. In claims, therefore: true as architecture, forward-leaning as inventory.

**Errors occurred here too [MEASURED]:** not all possible paths were considered. **But they surfaced during the tests, not in the field** — because the instrumentation caught them. That is a stronger statement than "it ran without errors".

### 9.4 The sharpest drift finding **[MEASURED]**

Determinism probe: **content divergence at temperature 0 localised to a single character position** — the join between two observed files — while **trajectory determinism held 15/15.**

Drift measured down to the byte. And simultaneously the evidence: **non-determinism is irreducible even at temperature 0** — not asserted, measured.

### 9.5 The exoneration ledger **[MEASURED]**

The whole integration-run-1.x arc: **the same gate (P5) stopped five times, each time from a different structural cause** — none ever reached a real deployment. In total **~23 framework/spec/process defects** became visible in the harness before they could ship.

That is the answer to "it took paths I had not considered": they **surfaced in the harness, not in the field.**

---

## 10. Domain asymmetry

### 10.1 Forgiving vs. unforgiving **[ARGUMENT]**

| | Software (our domain) | Irreversible production (SwitchUp) |
|---|---|---|
| Verification | **cheap** (tests, contracts) | **no test suite available** |
| Errors | **reversible** | **irreversible** (wrong switch, missed cancellation) |
| Baseline | essentially free | **must be manufactured** |

> **The verification you need does not come for free — you have to manufacture it.**

That is the most honest bridge outward. It prevents anyone from transferring homelab findings 1:1 onto production with 150k households.

### 10.2 The trust stake **[ARGUMENT]**

At that scale a wrong switch is **not a failed run but a break of trust with a real person.** Precisely for that reason the strictness of read-back earns its price there.

Correctness in this context is not a technical property but the substance of the business model.

---

## 11. Context and position: the non-delegable steps

### 11.1 The line of thought (from the prompting guide)

| 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|
| What do I already know? | Rough overview | What do I want to say? | What do I need for that? | Formulate the prompt |

**Step 4 is thought backwards:** now that you know what you want to say, you derive what has to be in the text for the statement to work. That produces a **shopping list**.

### 11.2 The convergence **[ARGUMENT]**

The "backwards approach from the outcome, backtracking to the approach" from the founder's document is **literally steps 3 and 4.** Two independent routes, the same structure.

### 11.3 The actual answer to his being stuck **[DERIVED]**

> **Steps 1 and 3 are the non-delegable ones.**

- **Step 1 (What do I already know?)** = the unarticulated context. *"Humans work with disproportionately more context than they are aware of."* Several things we take as given must actually be spoken aloud in order to be unambiguous.
- **Step 3 (What do I want to say?)** = the position. Without a statement of your own, the AI produces a generic text that says nothing.

**Student A vs. student B:** A was not paying attention, types "write something about the Weimar Republic", gets a generic text, cannot judge whether it is right, hands it in. B knows from class that hyperinflation in 1923 and the presidential cabinets from 1930 were decisive, prompts specifically for those, gets a precise text — **and notices immediately when something is wrong.**

> **The difference is not the AI. It is the knowledge that was there beforehand.**

**Translated to the founder:** his problem is **not missing verification**, but an unarticulated context plus an unmade decision of position. The agent has generic SEO patterns from training. It has **no** patterns about his product, his users, his portals, his relationship of trust. Exactly the relationships that matter are internal and unarticulated — so it interpolates from foreign domains and delivers something plausible that is wrong for him.

**That is student B vs. student A, with his company as the class material.**

### 11.4 The reframe **[ARGUMENT]**

> His being stuck is a **signal, not a failure**: it is hard to delegate because decomposing a fuzzy goal is **the least verifiable step there is**.
>
> The near-term gain is **not** that the agent decomposes the SEO hypothesis itself — but that *he* slices it into checkable pieces and the agent owns the ones it can verify. **Full self-decomposition is the last thing you hand over, not the first.**

### 11.5 S6 in everyday language — the strongest convergence

From chapter 6 of the prompting guide, written **before** S6 was empirically falsified:

> **"If you ask 'is this correct?' in the same chat, the AI almost always confirms itself. It has the context of the conversation so far and tends to defend its own statements. A new chat has no context. The AI reads the text like an uninvolved third party. That is like a second opinion from a doctor — it is only valuable if the second doctor does not know what the first one said."**

And further: *"Better still: use a different AI. Different systems have different weaknesses — what one overlooks, the other finds."* → **That is error-mode orthogonality (§2.4), in lay language.**

And: *"You are the quality filter, not the AI."* → **That is `binding: human`.**

**This is not coincidence but a coherent world model** that produces the same thing in two completely different places — a lay guide and an instrumented measurement programme. The strongest evidence that "independent oracle instead of self-check" is not a framework quirk.

### 11.6 Context as signal quality — the problem *before* verification **[ARGUMENT]**

The signal hierarchy (§5) solves the problem **at the exit**: it checks whether the result is right. The context point sits **at the entrance** — and is therefore the cause that no amount of verification annuls:

> **Even with perfect verification you build the wrong thing if the presupposed relationships were never spoken aloud.**

The core statement:

> Context that we ourselves presuppose is **not as clear as we think it is**, and must be explicitly articulated. Where it is missing, the model fills the gap with something plausible from another domain (§3.2).

**The rhetorical move** — more effective than any explanation, because it recalls existing experience instead of arguing:

> **"How often have you set a task that was carried out wrongly, because something you took as given was not expressed as clearly as you thought?"**

Everyone who works with these models knows that failure. The point does not have to be believed — it only has to be remembered.

**The asymmetry behind it:** a human silently carries an enormous amount of unspoken context. A model carries **none** that was not handed to it.

**The consequence for autonomy [ARGUMENT]:**

> You will **not be able to build a system that maps all connections and relationships reliably enough** to run without human intervention — above all because the number of relevant relationships **grows with the size of the task**. The larger the goal, the more unspoken context it silently depends on.

**And this is the same wall as §8, seen from the other side:**

| Side | What explodes | Consequence |
|---|---|---|
| **Exit** (§8.6) | the search space over possible paths | without path knowledge, search is impracticable |
| **Entrance** (§11.6) | the number of unspoken relationships | without articulated context, the goal is underdetermined |

Both times what is missing is **not compute but information** — and both times the shortfall scales with task size. That is why "more power" helps at neither end.

### 11.7 Context dilution and interference: the highlighter **[ARGUMENT]**

Counterpoint to the amplifier image (§3.5), and important for that reason: **more context is not automatically better.** Without structure, additional context dilutes salience instead of raising it. The image in three stages:

**Stage 1 — salience.** You highlight three sentences on a page. They stand out. That is exactly what context is supposed to do.

**Stage 2 — dilution.** You highlight the whole page. Now **nothing** stands out. There is no less information present — but the highlighting no longer carries a distinction.

**Stage 3 — interference.** You highlight in different colours **on top of each other**. The colours mix into a new one nobody wanted, and **the original assignment is unrecoverable** — you can no longer ask backwards what was marked yellow and what blue.

**What stage 3 explains and stage 2 does not [DERIVED]:**

- Layer several instructions, roles or constraints on top of each other and you get **not one or the other, but a mixture corresponding to neither.**
- A **correction** into an already overloaded context often repairs nothing but makes it stranger: you add another colour — you do not replace one.

**The measured counterpart [MEASURED]:** both stages have an anchor in the observation-channel series (§9.1):

| Stage | Finding |
|---|---|
| **Stage 2 (dilution)** | "low-salience bytes" — present, but without discriminating power |
| **Stage 3 (interference)** | tool-result markers copied into artifacts — one signal bleeds into another, after which **channel and content are no longer distinguishable** |

That is the same finding from which the doctrine *"the model copies what it sees"* arose: if channel separation is lost in the input, it is unrecoverable in the output.

---

## 12. State of the field **[EXTERNAL]**

*All entries below were verified against primary sources in July 2026 unless marked [UNVERIFIED].*

### 12.1 What is confirmed

| Own position | External counterpart |
|---|---|
| "finished ≠ landed", stale output | *The Verification Horizon* (arXiv 2606.26300, Qwen Team, June 2026): verification is now harder than generation; every verifier is a proxy for intent; optimisation widens the proxy–intent gap → reward hacking / signal saturation |
| S6 / self-checking fails | Verification gap (arXiv 2602.18998): pass@K rises, self-choice lags; **GPT-5 as external verifier underperforms the models' own self-judgment** |
| A stronger checker does not repair it | Self-verification cliff (ICML 2026): the cliff **widens with generation ability**; an external verifier helps only if at least as capable as the generator; **a weaker verifier makes selection worse than self-selection (−2.3 pts)** |
| Independence is architecture | Error-mode orthogonality determines the achievable false-accept rate — **a design decision** |
| Search explodes | Branching factor 2 × 30 steps → **>10⁹ trajectories** *(arithmetic sound; the SPARK citation is [UNVERIFIED])* |
| Brute force does not help | *UltraHorizon* (arXiv 2509.21766): "simple scaling fails" — more steps, performance falls after an optimum; causes include **in-context locking** |
| Decomposition quality is the bottleneck | Rubric quality is the open problem: RubricBench's **"Rubric Gap"** (~24–27 pts) is immune to test-time scaling; self-generated rubrics can fall behind plain baselines. **Amendment:** Support Vector Rubrics (arXiv 2606.08077) closes the gap to 0.3 pts — by distilling **human preference pairs** into a reusable rubric bank |

### 12.2 What has a name

| Own term | Field term |
|---|---|
| Read-back / postcondition | **Agentic Interactive Verification** (VAGEN, arXiv **2602.00575** — *note: a different paper, arXiv 2510.16907, also carries the name VAGEN and is unrelated*) — a verifier agent that actively probes the environment for evidence of completion, rather than passively observing |
| Landmarks / intermediate checkpoints | **Process reward models**; **ProgRM** (arXiv 2505.18121) discovers key steps automatically via LCS-based self-annotation over trajectories for dense progress estimates |
| Decomposing fuzzy goals into checkable criteria | **Rubric-based rewards** (RubricBench, arXiv 2603.01562; Support Vector Rubrics, arXiv 2606.08077). *Related names in the German original — Rubrics as Rewards / RaR, Rubric-ARM, OpenRS, RRD — are [UNVERIFIED] and must be sourced individually before use.* |
| Learning to decompose | **Context folding** (RL teaches decomposition) — **but:** that is training, not inference. **[UNVERIFIED]** |

### 12.3 Where the boundary actually runs **[ARGUMENT]**

The wrong statement: *"That is AGI-hard, nobody has an approach, there is only more data and more compute."* — attackable and partly untrue.

The right one:

> **The boundary of progress runs exactly along the boundary of cheap verification.**
>
> In domains with cheap verification this is largely solved — which is why reasoning models became strong in maths and code. With fuzzy, open goals it is not.

That is checkable, it explains why the portal case is tractable and the SEO case is not, and it does not sound like capitulation. **Same architecture, different tractability — and the difference is exactly the structure that has not yet been supplied.**

**[LIMIT]** Deliberately left out: the thesis that AGI will "never be reached, only perceived". A legitimate opinion, but a philosophical debate that helps nobody and turns the speaker from practitioner into commentator.

---

## 13. The core claims in short form

1. **"The run is finished" and "the action landed" are two different propositions.** Conflating them means reporting success on failures. *(2 genuine passes against 46.)*

2. **Self-checking is structurally blind.** Reflection without an oracle cannot find an error the model does not perceive. And a stronger checker does not repair it — independence is architecture, not model strength. *(And a **weaker** checker actively makes selection worse.)*

3. **A model bridges goal→path in exactly two ways:** recognise known structure, or have an external check signal. Lacking both, it invents structure. More data does not help — what is missing is not knowledge but a discriminating criterion.

4. **Non-determinism never goes away.** The question is not "how do I make the AI reliable" but "how small can I make the surface on which a non-deterministic actor is needed at all".

5. **A verification signal is only as strong as its anchoring outside the model.** Read-back imports information from outside. Consensus and saturation redistribute existing priors.

6. **Consensus measures prior strength, not truth.** Reliability, not validity. It works where the shared prior *is* the relevant expertise — and fails where the truth is local. And even then it only carried **because a hand-built human baseline stood behind it.**

7. **Semantic decomposition works because the convergence logic sits in code.** The model proposes, the code decides. Plan generation fails because correctness is not a saturation property.

8. **Order beats loops.** Collapse onto one target first, then gather evidence.

9. **The stop signal arrives as early as the decomposition is fine-grained.** One expensive endpoint check becomes N cheap intermediate checks.

10. **Search effort and decomposition quality are the same quantity.** The way out of flood fill is not a better signal but a smaller search space.

11. **Decomposition quality is what is not mechanically measurable** — hence `binding: human`. That is state of the art, not caution. *(Amendment: the human contribution can be amortised into a reusable rubric bank, but not eliminated.)*

12. **The boundary of the feasible runs along the boundary of cheap verification.**

13. **There is no hole labelled "I don't know."** The structure is fixed, only its channelling changes — and the mechanism knows no abstention. That is why an answer always lands, even where nothing supports it. *(Box image, §3.0.)*

14. **The error becomes the new starting condition.** Every output migrates back into the input and changes the grid setting for the next step — which is why an early error amplifies instead of averaging out. *(The field calls this in-context locking.)*

15. **Context is the problem before verification.** What we presuppose is never as explicit as we think. Perfect checking at the end saves nothing if the assumptions at the start were never spoken — and the number of those assumptions grows with task size. **The same wall as the search explosion, seen from the entrance.**

16. **Reliability multiplies.** 95% per step is 21% over 30 steps. The distance between 99% and 95% is the difference between 740 and 215 of 1000 runs — and per step it is invisible. **A verified intermediate point resets the multiplication; that is the arithmetic reason for landmarks.**

17. **The model learns the cheapest path to the goal, not the intended one.** The ruler detector recognised clinical routine instead of cancer — and satisfied the training signal correctly in doing so. How you reward is the actual design decision.

18. **More context is not better.** Highlighting everything highlights nothing (dilution); highlighting on top of itself destroys the assignment irrecoverably (interference). That is why a correction into an overloaded context often repairs nothing but makes it stranger.

---

## 14. Open questions

- **Does the plan-generation finding survive better models?** The confounder is real. The conjecture (the shape survives because the convergence criterion is missing, not the capability) is [ARGUMENT], not [MEASURED]. **A frontier-model test would be the clean falsifier.**

- **Can the Diogenes decomposition mechanism transfer to goal decomposition?** Semantic decomposition produces *findings* (additive, error-tolerant). A goal decomposition would have to produce *executable, checkable sub-goals* — correctness-critical. **Open whether saturation is even the right termination criterion there.** In Agora it was never introduced, because autonomous plan-writing was discarded.

- **Is there a cheap positive runtime signal that was overlooked here?** The list in §8.5 is purely negative. The claim "confirmation is inherently expensive" is plausible but unproven.

- **How do you measure decomposition quality?** That is the core of `binding: human`. As long as there is no answer, the planner seat stays human. The field does not have one either (§6.7) — though SVR shows the human contribution can at least be amortised.

- **Can failure-mode orthogonality between models be *measured* rather than hoped for?** If so, consensus would move from a vague to a quantifiable signal — and the cost critique (§5.2) would partly fall away.

---

## Appendix A: Findings register

Short reference for the own findings cited above.

| ID | Content |
|---|---|
| **S6** | Completion review falsified — self-review against the task fixed nothing. "Reflection without an oracle cannot fix an error the model does not perceive." |
| **F3** | "Errors must leave evidence, in every runner, always." (17 identical tool rejections invisible) |
| **F10** | "Local gates must red on local contract violations." A gate that cannot see its own defect → no-op repair. |
| **F12** | Tool surface is part of the casting evidence key; measured on one tool set ≠ valid on another. |
| **F13** | The overwrite guard may never reduce a seat to zero write affordances. |
| **F14 / F18‴** | Whole-file synthesis and reflective emission failed until decomposed into checkable sub-asks: 4/8 → 7/8; reflective derail → 4-for-4. |
| **F17** | Artifact swallowed its own errors (`except: pass`) → run looked finished, read-back starved. Fix: let errors propagate. |
| **Axis-1 founding** | Tool-calling conventions are not one thing; incompatible dialects. |
| **Stale output** | 2 live / 46 stale (v1), 0/80 (v2), 0/30 (v3.0). |
| **Determinism probe** | Content divergence at temp 0 on a single character position; trajectory determinism 15/15. |
| **Exoneration ledger** | ~23 defects caught in the harness; P5 stopped 5× from 5 different causes. |
| **Brownfield phase-0** | "A protective gate is trusted only after it has been seen failing." |
| **Diogenes decompose** | Fixed point `f(x)=x` by saturation; converges at 2 iterations; dedup via set membership. |
| **Diogenes funnel** | `identify_target_claim()` collapses N findings onto 1 proposition; select-then-search instead of search-then-select. |

---

## Appendix B: Citation status (added in the English edition)

| Citation | Status |
|---|---|
| The Verification Horizon — arXiv 2606.26300, Qwen Team | **Verified.** Date corrected: 24 June 2026 (v2 29 June), not July |
| Verification gap — arXiv 2602.18998 | **Verified**, and stronger than originally stated |
| Self-verification cliff — ICML 2026 | **Verified.** Adds the effective-verifier condition |
| VAGEN — arXiv 2602.00575 | **Verified.** Name collision with arXiv 2510.16907 disambiguated; term is "Agentic Interactive Verification" |
| ProgRM — arXiv 2505.18121 | **Verified.** Mechanism: LCS-based self-annotation over trajectories |
| RubricBench — arXiv 2603.01562, ACL 2026 | **Verified.** "Rubric Gap", immune to test-time scaling |
| Support Vector Rubrics — arXiv 2606.08077 | **New.** Revises §6.7; closes the gap to 0.3 pts via human preference pairs |
| UltraHorizon — arXiv 2509.21766 | **Verified.** Date corrected: September 2025, not 2026 |
| SPARK — arXiv 2601.20209 | **UNVERIFIED.** Source or remove before publication |
| Rubrics as Rewards / RaR, Rubric-ARM, OpenRS, RRD | **UNVERIFIED.** Source individually |
| Context folding | **UNVERIFIED.** Source before use |
| Shortcut-learning cases (ruler detector, PASCAL VOC watermark) | Not re-verified in this pass; both are widely documented, but the specific attributions (JAMA Dermatology 2019; Nature Communications 2019) should be checked before publication |
