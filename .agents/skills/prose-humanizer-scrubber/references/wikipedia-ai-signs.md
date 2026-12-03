# Wikipedia Signs of AI Writing & Humanizer Reference

Adapted checklist of high-signal AI writing tells to strip during Pass 1 and Pass 2.

## 1. Rhetorical & Structural Tells

| Pattern | Example Tell | Human Fix |
| :--- | :--- | :--- |
| **"Not X, but Y" antithesis** | "This isn't just a tool—it's a paradigm shift." | State what it actually does in plain words. |
| **Staged run-ups** | "Here's the truth:", "The catch?", "Let's unpack why." | Delete the teaser; state the point directly. |
| **One-line dramatic closers** | "And that changes everything." / "The future is already here." | End on the concrete fact or next step. |
| **Pseudo-deep sayings** | "Simplicity is the ultimate sophistication in modern teams." | Replace with a specific trade-off or observation. |
| **Rule-of-three padding** | "clarity, speed, and alignment" | Name the 1–2 specific outcomes that actually happen. |
| **Puffed-up significance** | "stands as a testament to...", "plays a pivotal role in..." | State the measurable effect or delete. |
| **Generic wrap-up paragraph** | "In conclusion, by embracing these principles..." | Remove entirely if the body already landed the point. |

## 2. Overused Cliché Lexicon

Watch for clusters of these words and swap for plain, concrete alternatives:
- Verbs: `delve`, `underscore`, `showcase`, `foster`, `navigate`, `harness`, `elevate`, `reimagine`, `spearhead`, `bolster`
- Nouns: `tapestry`, `landscape`, `beacon`, `testament`, `interplay`, `linchpin`, `cornerstone`, `synergy`, `catalyst`
- Adjectives/Adverbs: `pivotal`, `vibrant`, `nuanced`, `intricate`, `meticulous`, `transformative`, `seamless`, `effortlessly`, `undeniably`

## 3. Punctuation & Formatting Footprints

- **Invisible characters**: Zero-width space (`U+200B`), zero-width non-joiner (`U+200C`), zero-width joiner (`U+200D`), stray BOM (`U+FEFF`), and non-breaking spaces (`U+00A0`) outside code.
- **Em-dash saturation**: Multiple `—` interruptions per paragraph; replace most with periods, commas, or parentheses.
- **Mechanical bold-lead lists**: Every bullet formatted as `- **Abstract Noun**: restatement.` Flatten into prose or concise plain bullets.

## 4. Pass 2 Self-Audit Prompt

Before delivering the final text, check:
1. Read the first and last sentences of every paragraph—do any sound like an essay template?
2. Count remaining em-dashes and "not just X, but Y" constructions—keep at most one if genuinely earned.
3. Verify every URL, number, code span, and math expression matches the original verbatim.
