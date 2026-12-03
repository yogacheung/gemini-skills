# AI Technical Writing Pattern Catalog

Consult this catalog when editing technical drafts to spot and replace common LLM prose artifacts.

## 1. Inflated Openers & Transitions

| AI Tell | Direct Technical Replacement |
| :--- | :--- |
| "In today's rapidly evolving software landscape..." | Delete; open with the concrete problem or system. |
| "Let's delve into..." / "Let's dive deep into..." | State the topic directly ("The scheduler works in three stages:"). |
| "Moreover," / "Furthermore," / "Additionally," (repeated) | Use "Also," "Next," or start a new sentence without a connector. |
| "It is worth noting that..." / "It is important to note..." | Delete the preamble and state the fact. |
| "Not only X, but also Y" (overused) | State X and Y plainly ("X, and Y"). |

## 2. Hollow Buzzwords & Filler Adjectives

| AI Tell | Direct Technical Replacement |
| :--- | :--- |
| `robust`, `resilient`, `battle-tested` | State what it handles (e.g., "retries transient 5xx responses with exponential backoff"). |
| `seamless`, `effortless`, `frictionless` | State the actual UX/API step (e.g., "requires one config flag"). |
| `leverage`, `utilize`, `harness` | `use` |
| `comprehensive`, `holistic`, `end-to-end` | List the exact scope covered. |
| `game-changing`, `revolutionary`, `cutting-edge` | Delete; let numbers or capabilities speak. |
| `foster`, `empower`, `elevate`, `streamline` | Use a concrete action verb (`cuts latency by 30%`, `automates linting`). |

## 3. Structural Tells

- **Formulaic Triplets**: Strings of three abstract nouns/adjectives ("speed, security, and scalability"). Replace with 1–2 concrete mechanisms or metrics.
- **Bold-Lead Bullet Monotony**: Every bullet formatted as `- **Abstract Label**: One-sentence restatement of the label.` Use plain bullets or tables when labels add no new information.
- **Em-Dash Overuse**: Multiple parenthetical `—` clauses per paragraph. Convert to commas, parentheses, or two shorter sentences.
- **Generic Summary Closers**: Final paragraphs starting with "In summary," "In conclusion," or "Overall, this approach empowers teams to..." Delete when the preceding sections already state the outcome.

## 4. Academic & RFC Calibration

- Keep formal hedging where scientifically warranted ("results on this benchmark suggest..."), but remove rhetorical padding ("arguably," "interestingly," "remarkably").
- Preserve LaTeX macros, `\cite{...}` keys, figure/table labels, and equation numbers verbatim.
