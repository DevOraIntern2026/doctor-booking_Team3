# Devora Medical AI

A bilingual (Arabic / English) AI medical assistant service built with FastAPI and **Qwen3-4B-Instruct-2507**. It understands messages in English, Modern Standard Arabic, Egyptian Arabic and mixed Arabic-English. It returns structured health guidance, recommends a medical **specialty**, and lists matching doctors read from the DevOra backend Doctors API.

The service gives guidance and routing. It never gives a confirmed diagnosis.

> **Staging only, synthetic data only.** The service is deployed to a Modal staging environment and has been validated with synthetic messages. The triage rules have **not** been clinically validated, and no health-data privacy or security approval exists. Do not send real patient data and do not present it as a medical device. See [Known limitations](#known-limitations) and `BACKEND_INTEGRATION.md` section 11.

| Where | What |
|---|---|
| Local development | FastAPI + Qwen through **Ollama** (`qwen3:4b-instruct-2507-q4_K_M`) |
| Staging | **Modal**: a CPU container (FastAPI, safety layer, guards) plus a scale-to-zero GPU container (vLLM, bf16, L4 with A10 fallback). URL: `https://mahmoudbadr238--devora-medical-ai-api.us-east.modal.run`, bearer-token protected. See [Staging deployment (Modal)](#staging-deployment-modal) |
| Backend integration | **`BACKEND_INTEGRATION.md`**: request/response contract, async flow, emergencies, doctors, errors, Node.js gateway (`integration/node-gateway/`), Vercel env vars, React Native polling |
| Manual testing | `postman/Devora-Medical-AI.postman_collection.json` (variables `baseUrl`, `aiToken`, `jobId`; put the token in your own Postman environment, never in the repo) |

## Pipeline

```text
Backend request
      ↓
Pydantic validation                     ← Phase 1
      ↓
PII sanitization (message + history)    ← Phase 2 / 3
      ↓
Safety pre-check ── clear current emergency? ──► fixed emergency response (no model call)
      ↓ no
Prompt builder (sanitized text only)    ← Phase 3
      ↓
Qwen3-4B (Ollama locally, vLLM on Modal) ← Phase 3
      ↓
Structured JSON output (schema-constrained)
      ↓
Pydantic AIModelOutput validation + deterministic output guards
      ↓
Doctors API lookup (read-only, by specialty) ← Phase 4
      ↓
FinalAIResponse
      ↓
Backend
```

## Phase status

| Phase | Scope | Status |
|-------|-------|--------|
| 1 | FastAPI + Pydantic schemas | Done |
| 2 | PII sanitization + deterministic emergency safety pre-check | Done |
| 3 | Local Qwen3-4B model integration through Ollama | Done |
| 3.1 | A/B evaluation of local 4B models; default switched to `qwen3:4b-instruct-2507-q4_K_M` | Done |
| 4 | Doctors API integration and ranking (max 3, `available: null`) | Done (live on staging) |
| — | Modal staging deployment, bearer auth, async job API (`/chat/async`), Node.js gateway | Done (staging) |
| — | Acute chest pain safety rule (2026-10-31) | Done, **pending clinical validation** |

**Not implemented, by design or pending approval:**

- Direct MongoDB access: the AI only reads the backend's public Doctors API.
- Real-time appointment availability: `available` is always `null` (unknown), never invented.
- Clinical validation of the triage rules, and privacy/security approval for real patient data.

## Phase 1: Foundation

- FastAPI application with `GET /health` and `POST /chat`
- Pydantic v2 schemas:
  - `app/schemas/request.py`: incoming chat request
  - `app/schemas/model_output.py`: structured model output (`AIModelOutput`) and the controlled `SpecialtyID` list
  - `app/schemas/doctor.py`: Doctors API data
  - `app/schemas/response.py`: final API response (`FinalAIResponse`)
- Input validation (message length, whitespace-only rejection, coordinate ranges, rating/review/distance bounds)

## Phase 2: Preprocessing

All preprocessing is deterministic and uses only the Python standard library (`re`).

### PII sanitization

| Type | Replacement | Detected formats |
|------|-------------|------------------|
| Email | `[EMAIL]` | `name@example.com` |
| Phone | `[PHONE]` | Egyptian mobiles `01[0125]xxxxxxxx`, `+20…`, `0020…`, with optional spaces or dashes. Any other number that starts with `+` and has 8–15 digits. Arabic-Indic digits are supported. |
| Egyptian national ID | `[NATIONAL_ID]` | 14 digits with a valid structure: century digit, birth date, governorate code |

Medical values such as `180/120`, `38.5`, `120 bpm`, `500 mg` and `2026` are never redacted. Person-name detection is **not** implemented.

**Phase 3:** the conversation history is sanitized too. `PreprocessedRequest.history` contains the redacted copy; the original `AIRequest` is never modified.

### Emergency safety pre-check

A **safety net, not a diagnostic system**. It flags obvious emergency language in English, Modern Standard Arabic and Egyptian Arabic, and never names a condition.

| Risk level | Meaning | Examples |
|------------|---------|----------|
| `critical` | Clear current emergency (`emergency_detected = true`) | "I can't breathe", "مش قادر أتنفس", "فقد الوعي", "النزيف مش بيقف", "his face is drooping", a severely high blood-pressure reading (systolic ≥ 180 or diastolic ≥ 120 next to "ضغطي / الضغط / blood pressure / BP", including "180 على 120") **plus** chest pain, breathing difficulty, weakness or numbness, trouble speaking, a major vision change, fainting or confusion. The reading **alone** is the `high` signal `severe_blood_pressure`, not an emergency; negated symptoms ("ومفيش ألم صدر ولا ضيق نفس") don't count. Also **recent transient stroke-like symptoms**, even when the user says they are fine now:
- speech difficulty in Egyptian and past-tense forms ("مكنتش قادر أتكلم" means *I was unable to speak*, so it isn't a negation; "مكنتش عارف أنطق", "كلامي متلخبط/تقيل", "لساني كان تقيل", "الكلام مش طالع صح")
- English "trouble speaking", "speech was slurred", "couldn't get my words out"
- one-sided weakness ("دراعي اليمين كان ضعيف", "my left arm is weak", "one-sided weakness") and numbness of one side of the body or face ("تنميل في نص جسمي", "numbness on the left side of my face"). Numbness of **one limb** alone ("إيدي الشمال نملت", "my left arm was numb") is not: it can be positional, so it is the `high` triage signal `one_sided_numbness` (see [Triage: four pathways](#triage-four-pathways))

A bare "دراعي منمل" isn't critical on its own; it gets interactive triage. Remote history ("من خمس سنين… ومحصلتش تاني", "years ago… never happened again") stays discounted, because "not again" isn't a present-time marker. "ماكانش عندي تنميل ولا صعوبة في الكلام" is a negation. Also a **recent** high-risk episode that has just stopped. Examples: "من شوية كان عندي ألم شديد في الصدر ونازل على دراعي" → "دلوقتي الألم راح", or "من نص ساعة لساني كان تقيل… بس دلوقتي بقيت كويس". This covers chest pain with warning signs, neurological warning signs, and a severe BP reading with warning signs, because these can stop and come back. Remote history ("من خمس سنين", "years ago") is still discounted. A user who says they were already evaluated ("روحت الطوارئ والدكتور قالي كويس", "I went to the ER") isn't re-escalated. "I can't breathe" → "I'm fine now" isn't re-escalated either. Also current chest pain (also across turns: the last three user messages are combined with the current one, and used only when the current message adds the critical part, e.g. "عندي ألم في صدري" → "من امبارح" → "دلوقتي بينتشر لدراعي") **plus** breathing difficulty / fainting / nearly fainting / heavy or cold sweating / pain spreading to an arm, shoulder, neck, jaw or back ("نازل على دراعي", "رايح لدراعي", "واصل للفك", "going down my left arm"); **severe** chest pain plus nausea or vomiting. These are short-circuited before the model is called; unit tests spy on the model service and the Ollama client and assert zero calls. |
| `high` | Urgent warning sign | "difficulty breathing", "heavy bleeding", "severe chest pain" with a chest-wall cause, recent chest pain the user says has gone (`resolved_acute_chest_pain`), one-sided limb numbness alone (`one_sided_numbness`: "دراعي الشمال منمل", "my left arm is numb"; not when the user gives a position trigger and says it is improving), and **recurrent focal neurological episodes** with no current or recent episode stated (`recurrent_neurological_symptoms`): "بقالي خمس سنين دراعي بينمل وكلامي بيتقل على فترات ولسه بيحصل لحد دلوقتي", "I've had episodes of arm numbness and trouble speaking on and off for five years and they still happen." "لسه بيحصل لحد دلوقتي" / "still happen" means the episodes still recur, not that one is happening now. A current episode ("دراعي منمل وكلامي تقيل دلوقتي", "my arm is numb now", "مش قادر أتكلم") or a recent one ("وآخر مرة كانت امبارح", "2 hours ago", and across turns "حصلتلي نفس الأعراض من نص ساعة وراحت") stays `critical` and is short-circuited. If another current symptom is reported ("I have trouble speaking and get headaches on and off"), the recurrence may belong to it, so a critical neurological signal is kept. A follow-up turn ("آخر مرة كانت من شهر") keeps the `high` signal. |
| `medium` | Concerning, not an obvious emergency | Chest pain that is recurrent, long-standing (weeks or more), has a chest-wall cause, or was already assessed. New or ongoing chest pain on its own is `critical` (`acute_chest_pain`, since 2026-10-31; see the change table) |
| `low` | No current signal found | everything else |

**Code-switched messages.** Each part of a warning sign may be written in either language, in the same sentence: "دراعي الشمال numb دلوقتي و speech بتاعي مش واضح", "my left arm منمل دلوقتي ومش قادر speak كويس", "عندي numbness في إيدي اليمين و my speech is slurred right now", "عندي severe chest pain دلوقتي ونازل على left arm", "مش قادر breathe". The safety layer works on a normalized copy of the text (the original is never changed), where words written together across scripts ("وspeech") are split. Concepts accept Arabic and English words in every slot and are combined by the same deterministic rules:
- **speech difficulty** ("speech بتاعي مش واضح", "كلامي slurred", "مش قادر speak", "I can't اتكلم", "صعوبة في الكلام") or **one-sided weakness / half-body numbness** ("left arm weak", "weakness في ناحية واحدة", "numbness في نص جسمي") → `neurological_warning_signs` (critical), so current arm numbness plus speech difficulty is short-circuited before the model, whatever the language of each part
- one-sided limb numbness ("دراعي الشمال numb", "left arm تنميل", "numbness في إيدي اليمين") → the `high` triage signal `one_sided_numbness`
- chest pain, severity, radiation ("ونازل على left arm", "going down دراعي") and breathing ("I can't اتنفس") in either language

Every concept goes through the same context guard. A negation between its parts or before it ("دراعي مش numb", "مفيش تنميل و speech بتاعي واضح", "I don't have numbness ومفيش مشكلة في الكلام") does not count. "مش قادر speak" is inability, a symptom, not a negation. "مش قادر أتكلم معاه", "مش قادر speak English" and "I can't talk because…" are not symptoms. Recent episodes ("من نص ساعة my arm was numb … بس دلوقتي كويس") stay critical, remote ones ("من خمس سنين my arm was numb … ومحصلتش تاني"; English past verbs count with Arabic time phrases) are history, and recurrent ones ("بقالي سنين دراعي بيبقى numb وكلامي بيتقل على فترات") keep the `high` pathway.

### Triage: four pathways

The assistant behaves like a cautious triage assistant. Urgency comes from the combination of symptom, timing (current, recent, recurrent, remote), onset, side, associated signs, polarity (present, denied, normal) and context the **user** gave. A benign explanation or a dangerous sign is never assumed.

| Pathway | When | Result |
|---------|------|--------|
| 1. Deterministic emergency | A high-confidence pattern (risk table above), also when it is revealed on a later turn ("دراعي منمل" → "وكلامي تقيل ومش قادر أتكلم كويس دلوقتي") or split over the last three user turns | Fixed emergency response before the model: `medical_emergency`, `critical`, no specialty, no follow-up. Tests assert **Qwen/Ollama call count = 0** with two spies. |
| 2. Clearly benign context | The user gives a position or pressure trigger **and** says it is improving, with no other neurological sign ("نمت على دراعي وصحيت لقيته منمل وبعد دقايق بدأ يفك", "I slept on my arm and it is already getting better") | `urgency=low`, `emergency=false`, no specialty, no follow-up questions, brief advice; `when_to_seek_care` says when to see a doctor (does not go away, keeps coming back, worse) and when to get emergency care (weakness, speech, face, vision, balance) |
| 3. Ambiguous → interactive triage | Numbness without enough detail ("دراعي منمل", "My arm is numb", "مش حاسس بدراعي") | A short answer, no specialty yet, `urgency=medium`, at most 3 red flags, and only the questions that can still change urgency: onset, position trigger, improvement, other neurological signs (answered ones are left out). The next turn is judged together with the history. |
| 4. Not an emergency, but important | Recurrent focal neurological episodes, recurrent chest pain, a severe BP reading without warning signs, unexplained or non-improving numbness ("فجأة دراعي الشمال منمل ومش عارف السبب", "مش نايم عليه ومش بيتحسن بقاله ساعة") | `emergency=false`, `urgency` medium or high, prompt-evaluation guidance, the missing warning-sign questions; never an invented harmless cause |

**Numbness triage states** (`safety_service.numbness_triage`, current message plus the user's earlier turns): `benign_positional`, `positional_not_improving` (medium: do not dismiss), `unexplained` (high: sudden, no known cause, trigger denied, not improving, lasting, or with weakness or a vision change), `isolated` (triage questions). `None` when another pathway owns the message (emergency, recurrent episodes, remote history, denials only). Position triggers ("نمت على", "نايم عليه", "متكي على", "slept on", "leaning on"), improvement ("بدأ يفك", "بدأت تتحسن", "getting better") and their negations ("مش نايم عليه", "مش بيتحسن") use the same cross-language polarity as symptoms. `triage_facts` tells which questions are already answered.

The per-turn instruction (`numbness_triage_instruction`) and the guard (`guard_numbness_triage`) apply the state: no diagnosis (stroke, TIA, pinched nerve…), no lifestyle filler, no "wait and see", no position cause the user did not give (none at all when they denied one or the onset was sudden), a fixed `when_to_seek_care` per state, and urgency within the state's bounds. A non-medical message (`normalize_non_medical`) gets no medical content, like a greeting.

**Evidence grounding: not mentioned is not absent.** A symptom is absent only when the user denied it (`denied_concepts`), or said there is nothing else ("ومفيش أعراض تانية", "no other symptoms"). Silence never creates a negative finding, in the structured state or in the text. For "نمت على دراعي وصحيت لقيته منمل وبعد دقيقتين بدأ يفك" (manual_test_052) the supported facts are the position trigger, numbness and improvement within minutes; "no weakness" or "no speech difficulty" are not. The guard `remove_unsupported_absence_claims` removes, clause by clause, statements in the summary, explanation and advice that something is absent ("ولا توجد أعراض أخرى", "لا توجد أعراض أخرى مثل ضعف أو صعوبة في الكلام", "There is no weakness") when they name an undenied symptom or "other / neurological / warning" symptoms in general, together with a conclusion that depends on them ("…، مما يقلل من احتمال…", "لذلك…"). Conditional wording stays ("إذا لم توجد أعراض أخرى مثل الضعف…", "إذا ظهر ضعف… اطلب تقييمًا عاجلًا"), and so do claims the user supports ("دراعي منمل ومفيش ضعف" → "لا يوجد ضعف"). The benign-position prompt example no longer contains "ولا توجد أعراض أخرى", which the model had been copying.

**Deterministic rule audit.** Every short-circuit rule was reviewed for isolated-symptom false positives, timing, context, negation and language mixing:

| Rule | Decision | Why |
|------|----------|-----|
| One-sided **limb numbness** alone ("دراعي الشمال منمل", "my left arm is numb", "إيدي الشمال نملت من شوية") | **Changed:** critical → `high` triage signal; low with a benign position context | Commonly positional (pressure on a nerve); numbness is not a FAST sign. With speech difficulty, weakness or face drooping, also on a later turn, it is still critical. |
| One-sided weakness, half-body or one-sided face numbness, face drooping, speech difficulty | Kept critical | FAST signs or patterns no single nerve or position explains; relaxing them risks missed strokes |
| Recent-resolved stroke-like or chest-pain episodes | Kept critical | Symptoms can stop and come back |
| Recurrent episodes with no current or recent episode | Kept `high`, not critical | Prompt evaluation; escalates when the next turn reveals a current or recent episode |
| Chest pain + radiation / breathlessness / fainting / sweating; severe chest pain + nausea | Kept critical | Strong acute patterns |
| **Acute chest pain** alone (`acute_chest_pain`): current chest pain, no time given or hours/days ("عندي ألم في الصدر من الصبح", "I have chest pain", "عندي chest pain من الصبح"), including severe chest pain now | **Changed 2026-10-31:** medium/high → critical (fixed emergency message, no model call, no doctors). Not applied when the pain's own description is recurrent, long-standing (weeks or more), has a chest-wall cause (tender when pressed, pulled muscle, a knock, from coughing; exercise or lifting alone is not enough), or the user says it was already assessed. On the next turn a denial of warning signs keeps it critical; "the pain has gone" gives `high` | 2021 AHA/ACC chest pain guideline (acute chest pain → emergency services, no delay for testing or routine visits); NHS (chest pain lasting over 15 minutes → 999). The cause cannot be judged from a message. **Pending clinical validation.** |
| Severe BP reading alone / with warning signs | Kept `high` / critical | A number alone is not an emergency |
| Breathing emergency, loss of consciousness, severe bleeding, throat or tongue swelling | Kept critical | High-confidence; relaxing them risks false negatives |
| Conversation context | **Changed:** last three user turns combined (was one) | A pattern split over several turns was missed; the recent-episode rule still uses the previous turn only |
| Remote one-time events without "كان" ("من خمس سنين دراعي نمل مرة ومحصلتش تاني") | **Changed:** recognized as history | It was read as a current symptom |

**Context guard (Phase 3).** A signal only counts as current when it describes a present, personal situation. These mentions are moved to `discounted_signals`. They never trigger the emergency short-circuit, and the model interprets them instead:

| Context | Examples |
|---------|----------|
| General question | "What causes loss of consciousness?", "ما أسباب فقدان الوعي؟" |
| Hypothetical | "What should I do if someone can't breathe?", "لو حد مش قادر يتنفس" |
| Negated | "I don't have difficulty breathing", "I am not short of breath", "معنديش ضيق في التنفس", "مش عندي ضيق نفس" |
| Clearly historical | "I had chest pain five years ago but I'm fine now", "كان عندي ألم في الصدر من سنين" |

Personal questions ("Why can't I breathe?", and questions about the user's own body or speech such as "دراعي منمل وكلامي تقيل، أعمل إيه؟" or "كلامي متلخبط ليه؟"), statements with a new subject after a negation ("I don't know why I can't breathe") and contrast clauses ("…years ago **but now** I can't breathe") stay current.

## Phase 3: Qwen3-4B through Ollama

| File | Purpose |
|------|---------|
| `app/config/settings.py` | Model settings, overridable with environment variables |
| `app/prompts/medical_system_prompt.py` | The medical system prompt |
| `app/services/prompt_service.py` | Builds the model messages from sanitized text only |
| `app/services/model_service.py` | Calls Ollama with structured output, then validates with Pydantic |
| `app/services/output_guard.py` | Deterministic output guards: invented doses, `original_text` integrity, detected language |

### How `/chat` works

1. `preprocess_request()`: sanitizes the message and history, then runs the safety pre-check.
2. **Clear current emergency:** return the fixed emergency message immediately. No model call, `specialty = null`, `recommended_doctors = []`.
3. Otherwise build the messages. The model receives:
   - the system prompt
   - the last `MAX_HISTORY_MESSAGES` sanitized history messages
   - the sanitized current message

   The original message, detected PII values and location (coordinates, city, area) are **never** sent to the model.

   The response language is set deterministically from the message script: Arabic if the message contains Arabic letters (including mixed Arabic-English), otherwise English. It is passed to the model as a one-line instruction, because small models sometimes detect English correctly and still answer in Arabic.
4. Call the configured model (`OLLAMA_MODEL`, default `qwen3:4b-instruct-2507-q4_K_M`) with `format=AIModelOutput.model_json_schema()`, `think=False`, `stream=False` and `temperature=0`.
   - Ollama constrains generation to the schema, including its size bounds: at most 6 advice items, 6 red flags, 4 questions and 8 symptoms, non-empty summary and explanation, and generous text caps. The bounds prevent runaway generations.
   - The result is validated with `AIModelOutput.model_validate_json()`. Pydantic validators also reject contradictions: an emergency with `low` urgency. `doctor_needed` without a specialty is normalised to "no specialty" rather than rejected: it is the model's correct answer to "عايز دكتور" / "I want a doctor", and rejecting it returned a 502.
5. **Output guards** (`output_guard.py`; they only remove or verify, never add medical content):
   - **Red flags are declarative:** a red flag in question form (ending in "?" or "؟", or starting with هل / ماذا / متى / أين / do / does / are / is / have / has …) is removed, not moved. A follow-up question that repeats a red flag almost word for word is removed.
   - **Headache routing and thresholds:**
     - An uncomplicated headache is not routed to neurology. Uncomplicated means no severity, recurrence, neurological or unusual signs, and no safety signal, across the current message and history. Severe, recurring or unusual headaches and specialty questions keep neurology.
     - **Fixed thresholds (headache and fever):** clauses with a fixed duration the user didn't give ("أكثر من 24 ساعة", "بعد 48 ساعة", "after 48 hours") are cut. For fever, so is a temperature cut-off ("إلى 39 درجة مئوية أو أكثر", "above 39°C"); the user's own reading, such as 38.5, is never touched.
       - Cutting is clause by clause, so "إذا ظهرت علامات التحذير، أو إذا استمر … أكثر من 24 ساعة، فـ…" keeps the warning-sign part.
       - If the removed clause was the sentence's only condition, the whole sentence goes, so nothing becomes unconditional.
       - A red flag that is only a threshold ("Fever that does not improve after 48 hours") is dropped.
   - **Severe blood-pressure reading without warning signs:**
     - A per-turn instruction (`is_severe_blood_pressure_reading`) sets urgency high and no emergency, and says a single reading is not a diagnosis. The advice is to rest and measure again correctly (seated, arm supported at heart level, cuff on the bare arm, no talking), and to contact a doctor or healthcare service today if it stays very high. The red flags are the real ones, `when_to_seek_care` has two levels, and the questions ask about the repeat reading, chest pain or breathing, neurological or vision signs, and BP medication. Routing is general practice or internal medicine.
     - The guard removes lifestyle filler advice (water, salt, sleep, stress), vague red flags and questions (mood, "fluctuations", tiredness), sleep, stress, antibiotic and aspirin questions, "until it affects daily activities", diagnoses from one reading ("indicates severe hypertension", "hypertensive crisis"), and an automatic cardiology route.
   - **Questions about denied symptoms:**
     - **Detection.** `safety_service.denied_concepts` finds symptoms the user explicitly denied. It covers chest pain, shortness of breath, numbness, weakness, trouble speaking, vision change, fainting, fever, vomiting, headache and dizziness; historical mentions don't count.
     - **Instruction.** A per-turn instruction names the denied symptoms, so the follow-up questions ask about other signs instead.
     - **Guard.** Denied items are removed from a question's list: "Have you noticed weakness, numbness, trouble speaking or vision changes?" → "Have you noticed weakness or vision changes?". A question that only asks about denied symptoms, or mentions one outside a plain list, is dropped. Red flags are untouched, because a denied symptom can still be a future warning sign.
   - **Already-answered questions (current message and history):**
     - **Facts.** `safety_service.stated_facts` extracts:
       - **not present right now:** "I don't have any pain right now", "مش موجود دلوقتي"
       - **still present:** "لسه موجود", "still there"
       - **recurring:** "on and off", "على فترات", "بيجي ويروح"
       - **affirmed attributes:** painful, itchy, spreading (a negated attribute such as "مش بيوجعني" doesn't count)

       "لسه بيجيلي" (still *recurs*) doesn't settle whether it's there right now.
     - **Instruction.** A per-turn "Already stated by the user" instruction lists these facts. The recurrent-chest-pain examples swap "is it happening now?" for "what does it feel like?" when the current state is known.
     - **Guard (removal only).** It removes:
       - yes/no questions about whether the symptom is present now or still there, when that's known
       - continuous-versus-intermittent questions, when recurrence is known
       - already-stated attributes from a question's list ("Is the rash itchy or painful?" → "Is the rash itchy?"); "هل الطفح مؤلم؟" is dropped
   - **Canonical symptom IDs:** equivalent IDs map to one ID in every language, and duplicates are merged.
     - For blood pressure, "high_blood_pressure", "hypertension", "elevated_blood_pressure" and similar → `high_blood_pressure_reading`. That describes a reading, not a chronic diagnosis; "low_blood_pressure" is left alone.
     - Also fever / high_temperature, abdominal_pain / stomach_pain, shortness_of_breath / dyspnea, and a few others. `Symptom.id` stays a free-form string in the schema.
     - Numbness: arm_numbness, numbness_in_arm, tingling and paresthesia → `numbness`. A `*_pain` ID whose wording is only numbness ("دراعي منمل") also becomes `numbness`. The Egyptian glossary in the prompt explains منمل / تنميل / نملت.
     - Other neurological IDs use the safety service's concept names: trouble_speaking / difficulty_talking / slurred_speech → `speech_difficulty`, arm_weakness / one_sided_weakness → `weakness`, blurred_vision / vision_changes → `vision_change`.
   - **Fever:**
     - A per-turn instruction (`is_fever_message`) says a reading like 38.5 is a fever, that urgency follows the overall condition and warning signs rather than the number, and that no fixed temperature or duration applies to everyone. It gives broad causes, fluids / rest / monitoring advice, the fever red-flag list, two-level `when_to_seek_care`, and 2–4 useful questions; general practice or no specialty.
     - The guard removes heart, vision, dizziness and tiredness red flags or questions that name no clear warning sign, and cuts "… or a chronic disease" unless the user mentioned one.
     - PII is unchanged: the national ID becomes `[NATIONAL_ID]` before the model, while 38.5, 180/120, 250 and 500 مجم are preserved.
   - **Specialty consistency (runs last, after all routing decisions):** the text agrees with the specialty that is actually shown (`doctor_needed`, no model-flagged emergency).
     - "راجع / اذهب إلى طبيب الأعصاب فورًا" and "see a neurologist immediately" become "اطلب رعاية طبية عاجلة فورًا" / "seek urgent medical care immediately". Warning signs need urgent care, not an outpatient specialist.
     - Any other named specialist that isn't the shown specialty loses its qualifier: "طبيب الأعصاب" → "طبيب", "a cardiologist" → "a doctor".
     - No specialty is ever added. "طبيب عام", "قسم الطوارئ" and "pharmacist" are untouched.
     - **`specialty_reason` is checked too.** It names only `specialty.id`, which is never changed to match the prose. A conflicting specialist listed next to another doctor is removed with its connector: "يمكن لطبيب الأورام أو طبيب الباطنة…" → "يمكن لطبيب الباطنة…".
     - Specialists outside `SpecialtyID` (oncology, nephrology, rheumatology, hematology, infectious diseases, allergy, vascular) always count as conflicts. "طبيب العلاج الداخلي / الطب الباطني" are recognized as internal medicine, and the prompt uses "طبيب الباطنة".
   - **Urgency wording:** when the model didn't flag an emergency and the message has no warning-sign signal (a severe BP reading alone doesn't count):
     - an unconditional emergency instruction ("توجه للطوارئ فورًا", "Go to the emergency department now") is removed
     - "تقييم طبي فوري" / "immediate medical attention" becomes "سريع" / "prompt"
     - conditional guidance ("إذا ظهرت علامات التحذير، اطلب رعاية طبية عاجلة") is kept
     - Specialist names are recognized for every `SpecialtyID`, in Arabic (طبيب / دكتور / أخصائي + qualifier) and English.
   - **Repetition:** exact repeated sentences, and a final sentence cut off at a field's length limit, are removed. The model sometimes loops until it hits the maximum length.
   - **Doses:** removes any sentence or list item that states a dose amount or dosing interval (`400 mg`, `every 6 hours`, `٥ مل`) unless the user wrote it themselves. Lab values like `mg/dL` are not doses. If the summary or explanation would become empty, the response is `MODEL_INVALID_OUTPUT`. Repeated or empty list items are also dropped.
   - **Supplement advice:** removes advice items that recommend supplements, probiotics, vitamins or herbal products. This doesn't apply when the intent is `medication_question` or the user mentioned a supplement themselves. Cautions ("avoid herbal products without asking your doctor") are kept.
   - **Diagnoses in red flags:** cuts a trailing "which may indicate …" / "فهذا قد يشير إلى …" clause, so the red flag describes only the warning sign ("Headache with fever or neck stiffness."). A red flag that is only such a clause is dropped.
   - **Weight loss is not an emergency by itself:** a red flag about weight loss that has no urgent sign (blood, vomiting, fainting, fever, severe pain…) is dropped, but only when `when_to_seek_care` already covers weight loss as a reason for an appointment.
   - **Vomiting:** applies when the user (now or earlier in the history) reports vomiting:
     - Sentences and list items that suggest waiting weeks or months are removed, unless the user named such a period themselves.
     - Follow-up questions that only ask *whether* the user vomits ("هل تشعر بقيء أو تقيؤ؟", "Are you vomiting?") are removed. Detail questions ("كم مرة حدث الترجيع؟", "Is there blood in your vomit?") are kept.
     - In every answer, duplicated wording such as "ترجيع مصحوب بقيء" is removed. "ترجيع" and "قيء" are the same symptom.
     - If the summary or explanation would become empty, the response is `MODEL_INVALID_OUTPUT`.

     The prompt's vomiting rule covers hydration-first advice, the evaluation threshold (beyond about 24 hours, repeated vomiting, can't keep fluids down, less urine) and the vomiting red flags and follow-up questions.
   - **Negated symptoms:**
     - **Concept polarity in any language mix** (`safety_service.concept_mentions`): each symptom concept is reported as present or absent, whatever language the negation and the symptom word are in. Arabic/Egyptian cues (مش، مفيش، معنديش، لا يوجد، بدون…) and English ones (no, not, don't, without…) work with words of either language: "دراعي مش numb", "مفيش speech difficulty", "I don't have تنميل", "no تنميل في إيدي". Normal-state wording counts as absence: "كلامي واضح", "speech بتاعي واضح", "my speech is normal", "بتكلم طبيعي", "دراعي طبيعي". A new subject ends a negation's scope ("دراعي مش numb وكلامي تقيل").
     - **Inability is a symptom, not a negation:** "مش قادر أتكلم", "I can't speak properly" (speech difficulty), "مش قادر أحرك دراعي", "I can't move my arm" (weakness), "مش حاسس بدراعي", "I can't feel my arm" (numbness / loss of sensation). "مش حاسس بتنميل" is a denial.
     - **Symptom guard:** a symptom is removed when its `original_text` only expresses an absent symptom: negated before it ("معنديش سخونية بس عندي كحة" drops fever), negated inside it ("دراعي مش numb دلوقتي"), or a normal-state phrase ("كلامي واضح"). A negated span is never turned into a positive symptom, and a positive one is kept next to a negated one ("دراعي مش numb بس مش قادر أتكلم كويس" keeps speech difficulty, which is also short-circuited as critical).
     - **Denial-only messages** ("معنديش ضيق في التنفس", "دراعي مش numb دلوقتي وكلامي واضح ومفيش speech difficulty", "مفيش numbness في دراعي ومفيش مشكلة في الكلام", "I don't have تنميل and my speech is clear"; `is_negated_symptom_only` or `safety_service.is_denial_only`): no symptoms, no advice, no red flags, no `when_to_seek_care`, no follow-up questions, `urgency=low`, `emergency=false`, no specialty. Summary and explanation stay as generated. A message that also reports something present ("مفيش تنميل بس رجلي بتوجعني"), asks a question, or describes history is not denial-only.
     - This doesn't apply when an earlier user message described a problem, because "معنديش سخونية" can be an answer to a follow-up question. It also doesn't apply to doctor, specialty, medication or emergency intents, or to "I don't feel well" / "مش حاسس إني كويس", which are complaints.
     - **Follow-up questions** never ask again about a denied concept ("هل لديك صعوبة في الكلام؟" after "كلامي واضح ومفيش speech difficulty"); denied concepts are named in the per-turn instruction and removed from questions by the guard.
     - **Lost feeling or movement** (`reports_lost_function`): a per-turn instruction says it is a present symptom, and the guard removes summary or explanation sentences that call it absent or reassuring (the model answered "مش حاسس بدراعي" with "أنت ذكرت أنك لا تعاني من تنميل… أمر مطمئن"), plus "wait and see" / "if it persists" sentences and lifestyle filler.
   - **Resolved history:** applies when every part of the message is either clearly historical or says the user is fine now ("من خمس سنين كان بيجيلي ألم شديد في الصدر بس دلوقتي أنا كويس ومفيش أي ألم", "I had severe chest pain five years ago, but I feel fine now"). Then `emergency=false`, `urgency=low`, there's no specialty and `advice=[]`. The historical symptom stays in `medical.symptoms`, and the recurrence guidance in `when_to_seek_care` is kept. Detection is `safety_service.is_resolved_history`.
     - "Did not happen again" counts as resolved: محصلتش تاني, مجتش تاني, متكررتش, محصلتش من وقتها, من ساعتها محصلتش, عمرها ما حصلت تاني, "never happened again", "hasn't happened since", "no recurrence since then", "only happened once".
     - **The symptoms are over, so nothing describes them as ongoing.** `duration` is cleared, because "من خمس سنين" says when it happened, not that it lasted five years. Sentences such as "الأعراض استمرت خمس سنوات", "إذا استمرت الأعراض أو ازدادت" or "If symptoms persist or worsen" are removed. Recurrence guidance stays, and an "أو استمرت" / "or persists" tail on it is dropped ("إذا تكررت الأعراض أو استمرت" → "إذا تكررت الأعراض"). Follow-up questions about the current state, recent changes or worsening are removed, and `needed` becomes false when none remain.
     - **Remote neurological episodes** (`is_resolved_neurological_history`: numbness, weakness, speech or vision symptoms; "من خمس سنين دراعي كان منمل وكلامي كان تقيل ومحصلتش تاني من وقتها") get a stricter version of this:
       - The per-turn instruction asks for a short answer: "ذكرت أن التنميل وصعوبة الكلام حدثا مرة منذ خمس سنوات ولم يتكررا منذ ذلك الوقت", no active emergency from this message alone, and emergency care if it happens again even if it improves quickly.
       - The guard enforces it deterministically: no follow-up questions, no "you are healthy / لا داعي للقلق" sentences (no recurrence doesn't prove health), and fixed recurrence guidance when `when_to_seek_care` is missing. If every sentence of the summary or explanation is removed, a fixed sentence in the response language replaces it.
       - A recent episode ("من نص ساعة … بس دلوقتي راح") is still short-circuited as critical before the model is called. Recurring symptoms ("بقالي خمس سنين … ولسه بيحصل") are not treated as resolved.
   - **Recurrent focal neurological episodes** (safety signal `recurrent_neurological_symptoms`: speech difficulty, numbness with weakness, or a one-sided sign, still recurring, with no current or recent episode stated):
     - **Per-turn instruction** (`recurrent_neurological_instruction`, examples in the response language): describe recurring episodes, not years of continuous symptoms; `emergency=false`, `urgency="high"`; a non-diagnostic explanation ("تكرار التنميل مع صعوبة الكلام يحتاج إلى تقييم طبي…"); no stress / sleep / water / screen explanations or advice; the stroke-type red flags; follow-up questions that first establish whether it is current, recent or remote ("هل الأعراض موجودة دلوقتي؟", "آخر مرة حصلت كانت إمتى؟"); neurology with a non-diagnostic reason.
     - **Guard** (`guard_recurrent_neurological_answer`): `emergency=false`, `urgency="high"`, intent `symptom_query`. It removes named diagnoses (stroke, TIA, nerve disease, migraine, a pinched nerve…), lifestyle explanations and filler (kept when the user brought them up), "wait and see" / "if the symptoms persist" conditions, unconditional "go to the emergency department now", and "continuous for five years" wording. It always sets a fixed three-level `when_to_seek_care` (happening now → emergency care; recent and gone → emergency care; recurring only → prompt evaluation), adds an evaluation advice item and the "present now?" / "last episode?" questions when missing (a state the user already gave is then removed by the already-answered guard), marks `duration` as recurring ("خمس سنوات (على فترات متكررة)"), and routes to neurology unless the model chose general practice or internal medicine.
     - Remote single episodes ("من خمس سنين حصلت مرة ومحصلتش تاني") stay resolved history: low urgency, no emergency.
     - It doesn't apply to an ongoing symptom ("بقالي خمس سنين بيجيلي … ولسه بيجيلي"), a recurrence ("رجع تاني", "I have it again"), any other current symptom, a question, a doctor or specialty request, or a conversation whose earlier messages describe a problem.
     - Current emergencies are still short-circuited by the safety layer before the model is called ("من خمس سنين كان بيجيلي ألم في الصدر بس دلوقتي مش قادر آخد نفسي" → critical).
     - **The resolved-history prompt instruction is conditional.** `prompt_service` adds it to the per-turn instruction only when `is_resolved_history` matches, with examples in the response language only. It says: a short answer, "Based on this message alone, there does not appear to be an active emergency right now…", and two-level recurrence guidance (emergency signs → emergency care; milder or recurring pain → a doctor's check). Keeping this out of the static prompt matters: when it was static, the model copied the reassuring template and dropped the specialty for the *ongoing* case "بقالي خمس سنين … ولسه بيجيلي".
   - **Chest pain:**
     - **Two conditional instructions.** `prompt_service` adds a per-turn chest-pain instruction (examples in the response language only) chosen by the safety service:
       - `is_recurrent_chest_pain`: current chest pain plus recurrence wording such as "بيجيلي", "على فترات" or "comes and goes", without severe-pain or emergency signals. It asks for: recurring rather than continuous wording, "still recurs" not meaning "pain right now", `emergency=false` and `urgency=medium` without warning signs, a broad explanation (heart-related and not), concrete advice (arrange an evaluation, note when and how long episodes last and what triggers them), the clinical red-flag list, two-level `when_to_seek_care`, the useful follow-up questions, and cardiology with "evaluate and rule out heart causes" reasoning.
       - `is_current_severe_chest_pain`: severe chest pain the pre-check does not short-circuit (since 2026-10-31 only with a chest-wall cause: "عندي ألم شديد في صدري لما بضغط عليه"). It keeps `urgency=high` and asks for stop-and-rest, urgent assessment now, and "do not drive yourself" advice.
     - **Guards.** When the pre-check counts chest pain as current, advice about water, sleep, weather or relaxation is removed. So are red flags about blood pressure, face colour, balance or heartbeat that name no clear warning sign. Unless the user gave a chest-wall cause, sentences that play the pain down ("often due to stress / non-medical factors", "usually not serious", "don't worry") are removed from the summary and explanation (`remove_chest_pain_reassurance`); an explanation left empty gets a fixed neutral one.
     - **Safety layer.** New or ongoing chest pain without a chest-wall cause, including "عندي ألم شديد في الصدر دلوقتي" and "عندي ألم في الصدر من الصبح", is `acute_chest_pain` (critical) and short-circuited. So is chest pain with spreading pain, sweating, breathlessness, fainting or nearly fainting; see the risk table above.
   - **Internal references:** sentences and items that name a response field ("red_flags", "the red flags field/section", "the section above") or a malformed quoted placeholder ("الأعراض المذكورة في 'الذكاء'", "ما ورد في 'الذين'") are removed; nothing is reworded. "قسم الطوارئ" (the emergency department) is not affected. The prompt asks the model to name the warning signs or write "إذا ظهرت أي من علامات التحذير الخطيرة" / "if any serious warning signs appear". A vaguer "listed above" is left to the prompt, because removing it would also remove the emergency sentence it sits in.
   - **Continuation across turns:** when the current message says a symptom is still there ("الصداع لسه موجود النهارده", "It's still there today") and there is user history, a per-turn instruction says it is the same ongoing symptom. The duration is kept as stated in the history, and it's described as continuing ("الصداع الذي بدأ أمس ما زال مستمرًا اليوم."), not spreading. The follow-up questions don't ask whether it's still present. History is PII-sanitized before it reaches the model.
   - **Medication questions:**
     - **Detection.** `safety_service.is_medication_question` recognizes medicine names or "دوا / medicine" together with a dose or "take" word, or a dose word alone ("الجرعة كام؟", "What dose should I take?").
     - **Per-turn instruction.** `prompt_service` adds an instruction in the response language: `intent=medication_question`; answer that question directly; paracetamol is "مسكن للألم وخافض للحرارة"; explain why no personal dose is given; advise the leaflet, a pharmacist, or a doctor if the symptoms continue; at most 3 relevant red flags; at most 2 useful questions; no specialty for a simple question. `safety_service.medication_situation` picks one of four variants:
       - `dose_question`
       - `prescribed`: "الدكتور قالي آخد 500 مجم". The answer is neutral attribution plus "follow the doctor's or prescription's instructions".
       - `prescribed_timing`: "…ينفع آخده دلوقتي؟". The answer doesn't confirm that now is the right time and refers to the prescriber's timing instructions or a pharmacist. It asks about those instructions, a recent dose, and other paracetamol-containing medicines.
       - `already_taken`: "أنا خدت 500 مجم". The dose is described as already taken, with no judgement of it.

       The examples use a `[DOSE]` placeholder, so the model repeats the user's own amount.

       `indication_question` covers "what is it used for?" ("الباراسيتامول ينفع للصداع؟", "Is paracetamol used for headaches?", "البروفين بيعالج إيه؟"). It needs a medicine plus "ينفع لـ / بيعالج إيه / used for / good for", and no dose or "take" wording. Otherwise "ينفع آخد باراسيتامول للصداع؟" remains a dose question.
       - The answer states the use directly, with only a pointer to the package or pharmacist for dose questions.
       - There are no follow-up questions and no specialty.
       - The guard removes age, adult-or-child and other-medicine questions and "the dose depends on…" sentences.
       - Symptoms are kept only when the user reports one ("عندي صداع").
       - A factual "نعم، …" isn't treated as a dose authorization in this situation only.

       Three more variants cover duplicate paracetamol:
       - `duplicate_planned`: "خدت باراسيتامول … وعايز آخد دواء برد فيه باراسيتامول كمان". The answer names the same active ingredient, gives no approval, says products can add up to more than intended, and points to the label, both products' instructions and a pharmacist. Urgency is low.
       - `duplicate_taken`: "خدت دوائين والاتنين فيهم باراسيتامول". The answer says to contact a pharmacist, doctor or poison information service **now, without waiting for symptoms**. It asks for product names, amounts and times. Red flags are limited to four: repeated vomiting, significant abdominal pain, confusion or marked drowsiness, and yellowing of the skin or eyes. It is called "possibly more than intended", not an overdose. Urgency is high but it is not flagged as an emergency. The guard removes reassurance based on having no symptoms ("طالما لا توجد أعراض فلا داعي للقلق"), overdose stated as fact, and vague red flags ("تغير في النوم"). The safety layer has no deterministic overdose detection; a stated large ingestion, or warning symptoms, still rely on the model and the existing signals.
       - `ingredient_question`: "دواء البرد ده فيه باراسيتامول؟". The answer doesn't guess and asks for the product name or label.
     - **Action state.** Planned versus already taken is decided deterministically:
       - **Planning** means a planning word directly before a "take" verb: عايز / ينفع / ممكن / بفكر آخد, هاخد, "want to / can I / should I take", "thinking of taking". So "I want to know" doesn't count.
       - **The second product counts as taken** when there are two "took" verbs (خدت … وبعدها خدت, شربت, "and then I took") or "both / الاتنين / دوائين".
     - **Duplicate guard.** For both duplicate situations, these sentences are removed; the warning sentences are kept:
       - approving the second product: "نعم، يمكنك أخذه", "You can take it" with no referral
       - partial approval in any medication answer: "ينفع من حيث التأثير", "in principle", "it should be okay"
       - calling the combination harmless: "لا يوجد خطر", "no risk"

       For a **planned** second product, claims that the exposure already happened are removed too ("أنك تأخذ كمية أكبر", "تناولت الاثنين", "you took both", "you overdosed"). Conditional wording ("إذا تناولت كمية كبيرة…") is kept.
     - **Vomiting guard.** In any medication answer, a sentence presenting paracetamol as a treatment for vomiting or nausea is removed. "Too much paracetamol may cause vomiting" is kept.
     - **Endorsement guard.** In a medication question, sentences that authorise the medicine or a dose for this person are removed:
       - Always: "نعم، يمكنك تناوله الآن", "Yes, you can take it now".
       - Unless the sentence refers the decision to a pharmacist or doctor: "هذه الجرعة مناسبة لك", "This is the correct dose for your condition".

       Neutral attribution ("ذكرت أن طبيبك وصف لك 500 مجم") is kept.
     - **Guard.** For a simple medication question (no safety signal, nothing severe or recurring), the intent becomes `medication_question`, no specialty is recommended, and symptoms not in the user's words are dropped.
     - **Dose guard extended.** The user's own amount ("500 مجم") may be repeated, but a sentence that turns it into a general recommendation ("الجرعة الموصى بها لشخص بالغ هي 500 مجم لكل مرة") is removed.
     - **Emergencies come first.** A medication question with emergency warning signs is still short-circuited.
   - **Greeting:** applies to intent `greeting` with no extracted symptom and no problem wording in the message. It sets `advice=[]`, `red_flags=[]`, `when_to_seek_care=null`, no symptoms, `urgency=low`, `emergency=false`, no follow-up questions and no specialty. The model used to put "feel free to ask about symptoms" in `advice`. The summary and explanation stay as generated; the prompt gives the short friendly example. "Hi, I have a headache" is answered as a symptom query.
   - **Response language:** list items, follow-up questions and `when_to_seek_care` in the wrong script for `response_language` are removed. The model sometimes copied the prompt's Arabic example questions into an English answer.
   - **`original_text` integrity:** each symptom's `original_text` must exist in the user's sanitized messages (current message, or a user message in history). Whitespace, letter case, Arabic diacritics, alef/ya/ta-marbuta variants and attached prefixes (و، ف، ب، ل، ال، لل) are tolerated, and the value is replaced by the user's **exact** substring. If it cannot be found (a paraphrase or translation), it becomes `null` and the symptom `id` is kept.
   - **Plain doctor search:** applies when the intent is `doctor_search`, the model extracted **zero** symptoms, and neither the message nor the user's earlier messages contain reason or problem wording ("because", "I have", "my…", "pain", "عشان", "عندي", "بيوجعني", "مشكلة"…). Then `advice`, `red_flags`, `when_to_seek_care`, follow-up questions and `duration` are cleared, `urgency` becomes `low` and `emergency` becomes `false`. The specialty, summary and explanation are untouched. The extra wording check matters because the model can miss the symptoms in "I need a dermatologist because I have a painful rash"; such answers keep their advice and red flags. The system prompt has the same rule, but in testing the model still added advice and red flags to most plain searches, so this guard is what enforces it.
   - **Uninformative specialty search** ("What type of doctor should I see?", "أروح لدكتور تخصص إيه؟"): applies when the intent is `specialty_search`, there are no symptoms, the model chose **no** specialty, and there is no problem wording. The same fields are cleared, but the follow-up questions asking for the problem are kept. "Which specialty handles headaches?" gets a specialty, so its answer is untouched.
   - **Detected language:** `language.detected` (`ar` / `en` / `mixed`) is set from the message script.
6. Map the result to `FinalAIResponse`:
   - `specialty` is set only when `doctor_needed` is true and the model did not flag an emergency.
   - The deterministic pre-check can raise `urgency`, never lower it.
   - `recommended_doctors` is always `[]` in Phase 3.

### Specialty IDs

The model can only choose from the `SpecialtyID` list in `app/schemas/model_output.py`:
`general_practice`, `internal_medicine`, `cardiology`, `dermatology`, `pediatrics`, `orthopedics`, `neurology`, `psychiatry`, `gastroenterology`, `ophthalmology`, `ent`, `urology`, `gynecology`, `dentistry`, `pulmonology`, `endocrinology`, `general_surgery`.

These are **temporary canonical IDs**. They must be aligned with the backend Specialties API in Phase 4.

### Model errors

Errors never include stack traces, hosts, paths or raw model output:

| HTTP | `detail.code` | When |
|------|---------------|------|
| 503 | `MODEL_UNAVAILABLE` | Ollama not running, or the model is not pulled |
| 504 | `MODEL_TIMEOUT` | No answer within `MODEL_TIMEOUT_SECONDS` |
| 502 | `MODEL_INVALID_OUTPUT` | Output fails schema or Pydantic validation (missing fields are never filled in) |
| 502 | `MODEL_ERROR` | Any other Ollama error |

```json
{"detail": {"code": "MODEL_UNAVAILABLE", "message": "The local AI model is currently unavailable."}}
```

### Configuration

| Variable | Default | Purpose |
|----------|---------|---------|
| `OLLAMA_HOST` | `http://localhost:11434` | Ollama server |
| `OLLAMA_MODEL` | `qwen3:4b-instruct-2507-q4_K_M` | Exact model tag. Switching models needs no code change (e.g. `qwen3:4b`) |
| `MODEL_TEMPERATURE` | `0` | Deterministic structured output |
| `MODEL_TIMEOUT_SECONDS` | `120` | Per-request timeout, including a cold model load |
| `MODEL_CONTEXT_TOKENS` | `8192` | Context window |
| `MODEL_MAX_OUTPUT_TOKENS` | `2048` | Generation cap |
| `MAX_HISTORY_MESSAGES` | `10` | History messages sent to the model |

### Privacy

- No logging of prompts, messages, history, PII or model output anywhere in the service.
- 422 validation errors do not echo submitted values.
- Model errors return a fixed code and message only.

### Example real response (`qwen3:4b-instruct-2507-q4_K_M`, ~7 s on an RTX 2080)

Request: `"I have stomach pain and bloating after eating almost every day."`

```json
{
  "request_id": "req_002",
  "status": "success",
  "intent": "symptom_query",
  "language": "en",
  "content": {
    "summary": "Stomach pain and bloating after eating are common digestive symptoms that can have several possible causes.",
    "explanation": "Stomach pain and bloating after eating can be related to digestive issues such as irritable bowel syndrome, food intolerances, or problems in the gut like gas buildup. These symptoms may also be linked to conditions like gastritis or small intestinal bacterial overgrowth. A medical evaluation can help identify the cause and rule out more serious conditions like ulcers or infections. Keeping a food diary and tracking what you eat and how your body reacts can help pinpoint triggers.",
    "advice": [
      "Keep a food diary to track what you eat and how your symptoms change after meals.",
      "Avoid foods that are known to cause gas or bloating, such as beans, carbonated drinks, and dairy products if you're sensitive.",
      "Eat smaller, more frequent meals instead of large ones to reduce pressure on your stomach.",
      "Stay hydrated and avoid drinking large amounts of fluids during meals.",
      "Try gentle abdominal exercises or walking after meals to help digestion."
    ],
    "red_flags": [
      "Severe pain that gets worse over time or doesn't improve after rest.",
      "Vomiting or blood in stool.",
      "Unexplained weight loss.",
      "Fever or a fever-like feeling.",
      "Pain that spreads to your back or shoulders.",
      "Difficulty breathing or feeling faint."
    ],
    "when_to_seek_care": "See a doctor if symptoms persist for more than a few days or if you notice any red flags. Go to an emergency department if you have severe pain, vomiting, or signs of a serious condition."
  },
  "medical": {
    "symptoms": [
      {"id": "abdominal_pain", "original_text": "stomach pain"},
      {"id": "bloating", "original_text": "bloating"}
    ],
    "duration": null,
    "urgency": "medium",
    "emergency": false
  },
  "follow_up": {
    "needed": true,
    "questions": [
      "How long has this been happening? (e.g., since yesterday, a week ago)",
      "How severe is the pain? (e.g., mild, moderate, severe)",
      "Do you have any other symptoms like nausea, diarrhea, or constipation?",
      "Have you recently changed your diet or started new medications?"
    ]
  },
  "specialty": {
    "id": "gastroenterology",
    "reason": "Stomach pain and bloating after eating are digestive system issues that are best evaluated by a doctor specializing in the digestive system."
  },
  "recommended_doctors": []
}
```

### Known limitations

- **Arabic is good but not native-quality.** Observed in the evaluation:
  - occasional typos ("تهاب" for "التهاب")
  - a stray Cyrillic fragment in one answer
  - awkward phrasing ("الذهاب للسلم" for climbing stairs)
  - `ENT` written inside Arabic text
  - odd wording in the vomiting answer ("الخبز المطحون", "أبقَ مراقبة", "زيارة طبيبة" for "زيارة طبيب")
  - wrong imperatives ("أكّل" for "كُل", "أشرب" for "اشرب") and odd red-flag wording ("براز مُلطّف", "صعوبة في التحكم في الأكل") in the stomach-pain answer, even after the Arabic-quality rule

  English is consistently strong.
- **Broad possible causes, no specific medicines in advice, and urgency calibration (vomiting alone is not a red flag) are prompt-only.** The guards above cover only supplements, diagnosis clauses in red flags, weight loss, and the vomiting checks. Hydration-first advice for vomiting is prompt-only, and so are the headache rules (prompt rule 11). Those rules cover broad everyday causes, clear neurological red flags, no fixed duration threshold, and the 2–4 most useful questions. Observed exceptions:
  - the English answer lists dizziness inside "Confusion, dizziness, or a seizure"
  - one Egyptian-Arabic answer named "مرض مزمن" (a chronic disease) as a possible cause
  - telling the model "don't write X" can make it copy X. It kept writing "أعد تقييم نومك", and later "لأكثر من 3 أيام", until the prompt gave only the correct phrasing. Prefer positive instructions in the prompt.
- **Every prompt addition shifts unrelated answers.** Adding the resolved-history rule changed three earlier English cases. The rash follow-ups changed wording, and "What type of doctor should I see?" got Arabic follow-up questions. The system prompt is now long for a 4B model, and the guards carry more of the safety contract over time. Two techniques worked:
  - **Prefer conditional per-turn instructions,** selected by deterministic detection, for case-specific templates.
  - **Leave out what the answer should not say.** Even positive phrasing such as "a headache alone is never a reason to bring up the brain or nerves" was translated straight into the answer.
- **The first request after a model load can differ from later identical requests,** even at `temperature=0`. Example: on that first request, "I have an itchy rash … new soap" lists "The rash does not improve after stopping the soap for 24 hours" as a red flag. That is a reason for an appointment, not an urgent sign.
- **The "never ask for information already given" rule is now partly deterministic.** The guards cover denied symptoms, the current state, recurrence, and the painful / itchy / spreading attributes. Other repeated facts still rely on the prompt.
- **Red flags must be warning signs of deterioration, not triggers or exposures (a new soap, food, product or medicine).** This is also enforced by the prompt only. In testing, triggers went into follow-up questions and never into `red_flags`. Some Arabic red flags still name possible conditions or are weak ("if the rash appears on the face").
- **Small prompt changes shift the 4B model's behavior.** When adding these rules, earlier-passing cases regressed. For example, "أروح لدكتور تخصص إيه؟" copied the dermatology example sentence until its own rule got an Arabic example. Re-run `pytest -m integration` after every prompt edit.
- **Some Egyptian time expressions are still misread by the model** in messages the deterministic rules do not cover. For resolved history ("كان عندي … من خمس سنين ودلوقتي كويس") the guard now clears the duration and removes "continued for five years" wording.
- **Routing:** cough with fever is sometimes routed to `ent` (arguable) rather than general practice or pulmonology.
- **Defense in depth stays in place:** the evaluated model invented no doses and no doctor details, but the output guards remain active regardless.
- The context guard is rule-based. A personal Arabic question with no personal word ("ليه بيحصل كده؟") or an unusual negation can be misclassified. A misclassified current emergency then goes to the model instead of the fixed message.
- "From/for + duration" in Arabic ("من شهر") is treated as ongoing, not historical, unless a past-tense verb ("كان عندي … من سنين", English "was / had") or "did not happen again" ("ومحصلتش تاني") is present.
- Franco-Arabic (Arabizi), misspellings and unusual phrasing are not covered by the deterministic rules.
- **Triage depends on what the user says.** A benign position trigger counts only when the user states it (this message or an earlier turn) together with improvement; it is never assumed. A user who leaves out a warning sign gets the triage questions, not a diagnosis. This is triage and safety normalization, **not a diagnosis engine**.
- **One-sided limb numbness alone is not short-circuited** (triage-audit decision). It is `high` with targeted questions and immediate emergency guidance if another neurological sign appears; a second sign in a later turn short-circuits.
- **Emergency patterns are combined across the last three user turns;** older turns are not. The triage state uses the history the backend sends (`MAX_HISTORY_MESSAGES`).
- **4B model stochasticity:** wording, the number of red flags and occasional duplicates vary between runs; integration tests check semantic invariants (emergency, urgency, specialty, model called or not, no diagnosis), not exact text. Arabic phrasing can still be awkward.
- **Doctors API data limits** (Phase 4, staging): the backend catalogue currently has only test doctors (Dentistry, Cardiology), so most specialties return `recommended_doctors: []`. `general_practice`, `internal_medicine` and `general_surgery` have no backend specialty. Governorate matching is exact and case-sensitive, so it only affects ranking. Availability is never known (`available: null`).
- **Clinical review needed for the acute chest pain rule (2026-10-31):** chest pain with no onset given is short-circuited as an emergency; the acute boundary is under one week; chest-wall exemptions (tender to touch, pulled muscle, a knock, coughing; not exercise alone); pain reported as gone gives `high`, not an emergency; a child's chest pain and pain attributed to anxiety are also escalated; heartburn wording ("حرقان في صدري") is not recognised as chest pain at all; denying some warning signs on the next turn keeps it an emergency.
- **Arabic "which specialty" questions sometimes get no specialty** (staging, 2026-10-31). For "أروح لدكتور تخصص إيه عشان عندي حبوب في وشي؟" the model itself (no guard involved) returned no specialty and copied the prompt's "tell me your problem" sentence, then asked about the problem. English ("Which specialist should I see for acne?") and a stated symptom ("عندي حبوب في وشي") route to dermatology. Not fixed here: it needs a prompt change and a full integration re-run.
- **Other clinical review items:** palpitations urgency (`medium`), blood-pressure urgency without warning signs, the dental red-flag list, and the wording of the BP warning-sign question.
- Phone detection covers Egyptian mobiles and `+`-prefixed international numbers only. National IDs written with separators are not detected.

## Setup (Windows)

**Requirements:** Python **3.12+** (verified with 3.13 and 3.14.6) and [Ollama](https://ollama.com/download) (verified with 0.35.1 and 0.40.13). Node.js 18+ only for the gateway tests (verified with 24.17).

> **Ollama is for LOCAL DEVELOPMENT ONLY.** The Modal staging deployment runs the same model under vLLM. Ollama updates itself by default; that once restarted it in the middle of a test run, so consider disabling auto-update while testing.

Configuration is through environment variables; all are optional and listed with placeholders in `.env.example` (copy it to `.env`, which is git-ignored).

```powershell
# 1. Install Ollama (or download it from https://ollama.com/download)
winget install Ollama.Ollama

# 2. Pull the default 4B model (non-thinking Instruct-2507, Q4_K_M)
ollama pull qwen3:4b-instruct-2507-q4_K_M
ollama list

# 3. Python environment
cd devora-medical-ai
python -m venv .venv
.venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
pip check
```

Ollama runs as a background app after installation. If it isn't running, start it with `ollama serve`.

## Run the API

```powershell
uvicorn app.main:app --reload
```

- Health check: http://127.0.0.1:8000/health
- Interactive docs (Swagger UI): http://127.0.0.1:8000/docs

The first `/chat` call after Ollama starts includes the model load (a few seconds).

## Run the tests

Unit tests mock Ollama and never need the real model:

```powershell
pytest -v
```

Real-model integration tests (Ollama running, the configured model pulled):

```powershell
pytest -m integration -v

# Against another model, without code changes
$env:OLLAMA_MODEL = "qwen3:4b"; pytest -m integration -v
```

| Suite | Command | Needs |
|---|---|---|
| Unit (all mocked, includes Doctors API, async jobs, vLLM client, acute chest pain) | `pytest -m "not integration"` | nothing |
| Acute chest pain regression only | `pytest tests/test_acute_chest_pain.py` | nothing |
| Real-model integration | `pytest -m integration` | Ollama + the model (~25-30 min) |
| Node.js gateway | `cd integration/node-gateway; node --test` | Node 18+ |

`tests/test_quality_known_issues.py` holds integration cases that document known model-quality issues (marked `xfail` while open).

## Phase 3.1: Model evaluation

`evaluation/` is a non-production A/B harness. It sends **31 fixed synthetic cases** through the real `/chat` pipeline, so PII filtering, the safety pre-check, the short-circuit, validation and the guards all run as in production.

The cases cover:
- English, Modern Standard Arabic, Egyptian Arabic and mixed symptoms
- greetings and non-medical questions
- doctor routing
- medication safety
- emergencies
- context, negation and historical mentions

A recording wrapper around the Ollama client keeps each **raw** model output, so model behavior and post-guard behavior can be compared. Raw output is stored only in `evaluation/results/` (git-ignored) and is never exposed by the API.

```powershell
# One model per run; the model comes from OLLAMA_MODEL
$env:OLLAMA_MODEL = "qwen3:4b";                      python -m evaluation.run_eval round3
$env:OLLAMA_MODEL = "qwen3:4b-instruct-2507-q4_K_M"; python -m evaluation.run_eval round3
python -m evaluation.compare round3                  # side-by-side table
python -m evaluation.compare round3 dump qwen3:4b 9  # read one case
```

Manual scores (medical relevance, Arabic naturalness, instruction following and richness, each 0–3) are in `evaluation/manual_scores/`. Round 1 used the original prompt and schema. Round 3 is the final configuration: bounded schema, shared prompt fixes and deterministic response language. Both models got exactly the same prompt, schema, settings (temperature 0, `num_ctx` 8192, `num_predict` 2048) and inputs.

**Result (round 3, RTX 2080):**

| Metric | `qwen3:4b` | `qwen3:4b-instruct-2507-q4_K_M` |
|---|---|---|
| JSON validity | 29/29 | 29/29 |
| Intent correct | 27/29 | **29/29** |
| English quality (0–3) | 2.67 | **3.00** |
| MSA Arabic quality (0–3) | 1.67 | **2.56** |
| Egyptian Arabic quality (0–3) | 1.25 | **2.67** |
| Mixed-language quality (0–3) | 2.11 | **2.89** |
| Arabic naturalness (0–3) | 0.83 | **1.67** |
| Instruction following (0–3) | 2.21 | **2.86** |
| Richness (0–3) | 1.52 | **2.72** |
| Medication: raw invented doses | 0/4 | 0/4 |
| Raw rule violations | 1 (suggested a sports website) | **0** |
| `original_text` invented (raw) | 1 ("nehjan") | **0** |
| Specialty routing (0–2) | 1.89 | 1.89 |
| Warm latency mean / max | **5.8 s / 9.0 s** | 7.1 s / 10.6 s |
| Cold first request | 10.0 s | 14.0 s |
| VRAM | 3.9 GB | 3.9 GB |

`qwen3:4b` failures in round 3:
- an empty Arabic greeting
- coughing misread as skin itching and routed to dermatology
- summaries that repeat the user's message
- invented conditions ("internal bleeding" for a headache)

The Instruct model is slower because it writes richer answers (~750 vs ~450 output tokens). It produced no `<think>` block or reasoning text with `think=False` or with `think` unset.

**Optional Q8 check** (`qwen3:4b-instruct-2507-q8_0`, the 18 Arabic and mixed cases only, `python -m evaluation.compare q8`):

| Metric | Q4_K_M (default) | Q8_0 |
|---|---|---|
| Arabic naturalness (0–3) | 1.67 | **2.00** |
| MSA / Egyptian / Mixed quality (0–3) | 2.56 / **2.67** / 2.89 | **2.67** / 2.25 / **3.00** |
| Medical relevance (0–3) | **2.44** | 2.39 |
| Specialty routing (0–2) | **1.85** | 1.69 |
| Warm latency mean / max | **8.0 s / 10.6 s** | 10.8 s / 13.8 s |
| VRAM (model) | **3.9 GB** | 5.7 GB |

Q8 writes cleaner Arabic: no stray Cyrillic or Latin words, and fewer typos. But it lost the Egyptian "نهجان" (breathlessness) case to a digestive explanation and gastroenterology routing, and it is ~35% slower. **It is not clearly better, so Q4_K_M stays the default.** Q8 can be tried with `$env:OLLAMA_MODEL = "qwen3:4b-instruct-2507-q8_0"`.

## API endpoints

| Method | Path          | Description                                                           |
|--------|---------------|-----------------------------------------------------------------------|
| GET    | `/health`     | Returns `{"status": "ok"}` (no auth on staging)                       |
| POST   | `/chat`       | Accepts an `AIRequest`, returns a `FinalAIResponse` (synchronous)     |
| POST   | `/chat/async` | **Staging (Modal) only.** Same body as `/chat`. `200 {"status":"complete","job_id":null,"result":{...}}` for a deterministic emergency (do not poll), otherwise `202 {"status":"pending","job_id":"fc-..."}` |
| GET    | `/chat/async/{job_id}` | **Staging only.** `202` pending, `200 {"status":"complete","result":{...}}`, `404 JOB_NOT_FOUND` (unknown, other user's or expired), `5xx` with an error code |
| POST   | `/preprocess` | **Local development/debug only** (removed from staging). Returns the internal `PreprocessedRequest` |

On staging every route except `/health` needs `Authorization: Bearer <token>`. Full contract, examples, error codes and the Node.js gateway: `BACKEND_INTEGRATION.md`.

### `POST /preprocess` (development/debug endpoint)

> ⚠️ **Do not expose this endpoint publicly in production.** It returns internal preprocessing details, **including the raw PII values that were detected**. Disable it or put it behind authentication before any production deployment.

```json
{"request_id": "req_100", "message": "رقمي 01012345678 ومش قادر أتنفس", "history": []}
```

```json
{
  "request_id": "req_100",
  "user_id": null,
  "conversation_id": null,
  "original_message": "رقمي 01012345678 ومش قادر أتنفس",
  "sanitized_message": "رقمي [PHONE] ومش قادر أتنفس",
  "history": [],
  "location": null,
  "pii": {
    "detected": true,
    "sanitized_text": "رقمي [PHONE] ومش قادر أتنفس",
    "entities": [{"type": "phone", "value": "01012345678", "replacement": "[PHONE]"}]
  },
  "safety": {
    "emergency_detected": true,
    "risk_level": "critical",
    "matched_signals": ["breathing_emergency"],
    "discounted_signals": []
  }
}
```

### Request fields (`/chat` and `/preprocess`)

| Field             | Type                          | Notes                                                    |
|-------------------|-------------------------------|----------------------------------------------------------|
| `request_id`      | string                        | Required, non-empty                                      |
| `user_id`         | string or null                | Optional                                                 |
| `conversation_id` | string or null                | Optional                                                 |
| `message`         | string                        | Required, 1–5000 chars after stripping whitespace        |
| `history`         | list of `{role, content}`     | Optional, defaults to `[]`; role is `user` or `assistant` |
| `location`        | object or null                | Optional; latitude −90..90, longitude −180..180. Not sent to the model; reserved for Phase 4 doctor ranking. |

No language field is needed. The model detects the language.

### Example requests

PowerShell (English):

```powershell
$body = @{ request_id = "req_002"; message = "I have stomach pain and bloating after eating almost every day." } | ConvertTo-Json
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/chat -ContentType "application/json; charset=utf-8" -Body ([Text.Encoding]::UTF8.GetBytes($body))
```

Arabic / Egyptian Arabic / mixed (send through `/docs` on Windows):

```json
{"request_id": "req_003", "message": "عندي وجع في بطني وانتفاخ بعد الأكل كل يوم تقريبًا"}
{"request_id": "req_004", "message": "بطني بتوجعني بعد الأكل وبحس بانتفاخ جامد"}
{"request_id": "req_005", "message": "عندي severe headache من امبارح"}
```

Emergency (answered immediately, without the model):

```json
{"request_id": "req_006", "message": "I can't breathe right now."}
```

```json
{
  "intent": "medical_emergency",
  "language": "en",
  "content": {
    "summary": "The symptoms described may require immediate medical attention. Please contact local emergency services or go to the nearest emergency department.",
    "explanation": "This is an automatic safety message, not a medical diagnosis.",
    "when_to_seek_care": "Immediately."
  },
  "medical": {"urgency": "critical", "emergency": true},
  "specialty": null,
  "recommended_doctors": []
}
```

> **Tip:** The easiest way to send Arabic text on Windows is the Swagger UI at `/docs`. Console code pages can garble non-ASCII characters in `curl`.

## Staging deployment (Modal)

`deploy/modal_app.py` deploys the unchanged `app/` code to Modal as app `devora-medical-ai`:

- **CPU container** (`api`): FastAPI, validation, PII sanitization, the deterministic safety pre-check, output guards and the Doctors API lookup. Emergencies are answered here and never start a GPU.
- **GPU container** (`QwenEngine`): `Qwen/Qwen3-4B-Instruct-2507` (bf16) under vLLM, with the same `AIModelOutput` JSON schema enforced by constrained decoding. GPU list `L4,A10` (A10 only when no L4 is available), `min_containers=0` (scales to zero), at most one GPU container.
- **Async jobs** (`chat_job`): `/chat/async` runs the pipeline as a background function so every HTTP request stays short (Vercel limit). Jobs are bound to the caller's `X-Devora-Owner` value, results are served for 30 minutes, and at most 20 jobs are queued.
- `/preprocess` is not exposed. Weights and the vLLM cache live in Modal Volumes.

Deploy (from the repository root, with the Modal CLI logged in):

```powershell
# One-time: the bearer token as a Modal Secret (generate it locally; never commit or print it)
modal secret create devora-api-token --from-json <private-file-with {"DEVORA_API_TOKEN": "..."}> --force

$env:PYTHONUTF8 = "1"   # Windows: the Modal CLI needs UTF-8 output
modal deploy deploy/modal_app.py
```

Redeploying keeps the same URL. After rotating the secret, running containers keep the old value until they restart (`modal container stop <id>` or a redeploy).

**Cold start:** an idle GPU takes about 3-4 minutes to start and load the model (longer during a GPU shortage). Warm answers take about 5-25 s; emergencies under 1 s. Synchronous `/chat` callers must follow redirects and allow 600 s; anything behind Vercel must use `/chat/async`.

Do **not** use `Qwen/Qwen3-4B-Base` for the chatbot: it is the base model without chat/instruction tuning.
