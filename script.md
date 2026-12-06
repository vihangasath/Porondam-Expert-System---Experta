# Demo video script: Porondam Expert System

Length: about 5–6 minutes. Each scene has **On screen** (what you do) and **Voice-over** (what you say).

## Before recording

1. In a terminal, go to the project folder and start the app with an empty demo store:

   ```bash
   .venv/bin/python web_ui.py --port 8002 --store demo_store.json
   ```

2. Open http://127.0.0.1:8002 in your browser.
3. If you recorded before, stop the app, delete `demo_store.json` and start again. Old rules change the results.
4. Open `architecture.png` in another window.
5. Set the browser zoom to about 125% and close other tabs and notifications.
6. Record the screen first and add the voice-over afterwards. It is easier to redo one scene.

---

## Scene 1: Introduction (0:00 – 0:20)

**On screen:** For the first 5 seconds, display a clean title slide with the project title and author details (`Porondam Expert System`, `Vihanga Sathsara · 235535N · BSc (Hons) in Artificial Intelligence · CM3610 Expert Systems`). For the next 15 seconds, show simple vector graphics illustrating birth details calculating the Moon's position to derive all Porondam components, and revealing manual components when date or time is unknown.

**Voice-over:**
> Welcome to the Porondam Expert System for Sri Lankan matchmaking. Enter birth date, time, and place to compute the sidereal Moon and derive Nakshatra, Rashi, Gana, Nadi, and Rajju automatically. If date or time is unknown, the other Porondam components appear automatically.

## Scene 2: Architecture (0:20 – 0:40)

**On screen:** Show `architecture.png` with quick highlights across each layer.

**Voice-over:**
> Here is the architecture. Users interact through the web or CLI interface. Consultation works backward, calling the astronomical birth chart engine in astrology.py first and falling back to manual components if needed. Experta evaluates forward-chaining rules over working memory, while knowledge acquisition manages expert and induced rules.

## Scene 3: Knowledge base (1:05 – 1:35)

**On screen:** Click **Knowledge base**. Scroll through the built-in IF-THEN rule table. Open **Birth star facts used for deduction**.

**Voice-over:**
> The knowledge base page lists every built-in rule in IF-THEN form along with its salience, or priority. Higher-salience rules fire first. Below are the twenty-seven birth star facts used when falling back from missing birth details. Keeping the knowledge separate from the inference engine lets us add new rules without changing how the engine reasons.

## Scene 4: Consultation — Birth Details & Place-Only Fallback (1:35 – 3:05)

**On screen:** Click **Consultation**. Open **Why are you asking this?** on the first question (`Where was the boy born?`), then answer in this order.

| Question asked | Your action |
|---|---|
| Boy's birth place | Type **Colombo**, press **Answer** |
| Boy's birth date | Enter **1992-04-12**, press **Answer** |
| Boy's birth time | Enter **05:30**, press **Answer** |
| Girl's birth place | Type **Kandy**, press **Answer** |
| Girl's birth date | Press **I don't know** |
| Girl's Gana | Choose **Deva**, set **Fairly sure**, press **Answer** |
| Girl's Nadi | Choose **Madhya**, press **Answer** |
| Girl's Rashi | Choose **Scorpio**, press **Answer** |
| Girl's Rajju | Press **I don't know** |
| Girl's birth star | Press **I don't know** |

Pause briefly after the boy's birth time and after the girl's birth date to show **Reasoning so far**.

**Voice-over (while answering):**
> In Consultation, the system asks one question at a time. When I ask why, it explains that birth place sets the historical timezone needed for the Moon chart. I enter Colombo, 1992-04-12, and 05:30 for the boy. From those three inputs alone, the system derives his Nakshatra, Ashlesha, his Rashi, Cancer, plus his Gana, Nadi, and Rajju—so it never asks any other component questions for the boy.
>
> For the girl, suppose I only know her birth place, Kandy, and press I don't know for her birth date. The system immediately skips birth time and reveals the individual Porondam components instead. I choose Deva with Fairly sure confidence, Madhya Nadi, Scorpio Rashi, and mark Rajju and birth star as unknown.

**On screen:** Scroll slowly through the result: verdict, **Calculated birth chart details**, **How this was decided**, **Facts the system deduced for itself**, **Why not a better result?**, **evidence confidence**, and **What could missing information change?**.

**Expected result:** Average match, 40 / 60, 66.7%, evidence confidence 70%.

**Voice-over (on the result):**
> The result displays the calculated birth chart table for the boy alongside the deduced facts, HOW explanations, why-not breakdown, and seventy percent evidence confidence. Under what-if analysis, it tests all five possible values for the girl's missing Rajju, showing four high outcomes and one average outcome.

## Scene 5: Contradiction and Incomplete Information (3:05 – 3:50)

**On screen:** Click **Consultation** to start again. Skip birth details (`I don't know` on Boy's birth place and Girl's birth place) to demonstrate manual fallback and consistency checking:

| Question asked | Your action |
|---|---|
| Boy's birth place | **I don't know** |
| Boy's Gana | **Rakshasa** |
| Girl's birth place | **I don't know** |
| Girl's Gana | **Rakshasa** |
| Boy's Nadi | **I don't know** |
| Boy's birth star | **Ashwini** |
| Girl's Nadi | **I don't know** |
| Girl's birth star | **I don't know** |
| Boy's Rashi | **Aries** |
| Girl's Rashi | **Leo** |
| Girl's Rajju | **Kantha** |

**Expected result:** A yellow contradiction warning, 60 / 60, **Provisional match**.

**Voice-over:**
> Here I skip birth details and enter inconsistent manual facts: Rakshasa Gana for the boy, but Ashwini as his birth star, which implies Deva. The system catches the contradiction, warns me, and uses my direct answer. Because the girl's Nadi is unknown, Nadi Dosha cannot be ruled out, so the verdict is capped at Provisional match even with full marks.

## Scene 6: Quick Check — Birth Details, Place-Only Reveal & Conflict Resolution (3:50 – 4:40)

**On screen (part A — Birth Details Only):** Click **Quick check**. Notice that only **Birth date**, **Birth time**, and **Birth place** are shown while the manual components remain hidden. Enter:
- Boy: `1992-04-12`, `05:30`, `Colombo`
- Girl: `1998-05-14`, `08:30`, `Kandy`
Press **Check compatibility**.

**Expected result:** Calculated birth chart details (`Ashlesha / Cancer` and `Jyeshtha / Scorpio`), 60 / 80, 75.0%, **Conditional match (Rajju Dosha)**.

**On screen (part B — Place-Only Reveal & Conflict Resolution):** Clear birth details, type `Colombo` in Boy's Birth place (revealing the Porondam components), check the manual toggle for Girl, and enter:

| | Boy | Girl |
|---|---|---|
| Gana | Deva | Deva |
| Nadi | Madhya | Madhya |
| Rashi | Aries | Leo |
| Rajju | Kantha | Pada |

Show the purple override line, **Inference engine trace**, **Actual rule firing order**, and **Working memory after inference**.

**Expected result:** 60 / 80, 75.0%, **Conditional match**.

**Voice-over:**
> Quick check keeps the form clean by showing only birth date, time, and place first. Entering birth details for both partners computes both charts and catches Rajju Dosha automatically. If someone only knows the birth place and leaves date or time blank, the other Porondam components open up immediately for that partner. Here, entering matching Madhya Nadi triggers Nadi Dosha, and the conflict resolution rule overrides a seventy-five percent score to Conditional match. We can also inspect the forward-chaining firing order and working memory.

## Scene 7: Learning New Knowledge (4:40 – 5:35)

**On screen (part A):** In **Quick check**, toggle manual components for both partners, enter these values, leave Rajju as **Not known**, and check:

| | Boy | Girl |
|---|---|---|
| Gana | Rakshasa | Deva |
| Nadi | Adi | Antya |
| Rashi | Aries | Cancer |

**Expected result:** 25 / 60, 41.7%, **Not recommended**.

Under **Expert review**, choose **Highly recommended** and press **Save this case** three times in total.

**On screen (part B):** Click **Learning**. Show **Rules proposed by the system** and approve the first proposal (`boy gana = Rakshasa AND girl gana = Deva`).

**On screen (part C):** Still on **Learning**, add a custom rule:
- Rule name: `Fire and Water caution`
- IF: **Boy's Rashi** equals **Aries**
- AND: **Girl's Rashi** equals **Cancer**
- THEN: **Give advice only**
- Reason: `Ask an astrologer to review this sign pair.`

Re-run the same Quick check case to see `35 / 60`, `58.3%`, **Average match**, and the new advice, then turn off one learned rule on **Learning**.

**Voice-over:**
> The system also acquires knowledge from domain experts. After saving three expert disagreements on a Not recommended case, the Learning page induces candidate rules for human approval. Adding a custom advice rule as well raises the re-evaluated match to Average and surfaces the new guidance, while leaving the expert free to toggle or delete rules at any time.

## Scene 8: Qualities, Limitations and Close (5:35 – 6:00)

**On screen:** Click **ES qualities**. Scroll through the table to **Limitations**.

**Voice-over:**
> Finally, the ES qualities page summarises where every expert system capability appears, alongside its domain limitations: it covers four of the twenty traditional Porondams, its percentages are heuristic scores rather than probabilities, and it supports rather than replaces a human astrologer. Thank you.

---

## Coverage checklist

| Quality | Scene |
|---|---|
| Knowledge base, separate from the engine | 2, 3 |
| Astronomical birth-chart derivation (Date + Time + Place) | 2, 4, 6 |
| Dynamic fallback when date/time unknown (Place-only) | 2, 4, 5, 6 |
| User interface & WHY explanation | 1 to 8 |
| Backward chaining & deduction | 4 |
| Uncertainty handling & what-if analysis | 4 |
| Consistency checking & incomplete information | 5 |
| Conflict resolution, forward chaining & working memory | 6 |
| Learning and knowledge acquisition | 7 |
| Domain limits | 8 |
