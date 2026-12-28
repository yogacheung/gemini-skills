# Study Pack Schema & Audit Reference

## 1. Unified `study_pack.json` Schema

All text fields accept either a plain string or a bilingual object `{"en": "...", "zh": "..."}`.

```json
{
  "schema_version": "1.0",
  "id": "http-rest-study-pack",
  "title": { "en": "HTTP & REST APIs", "zh": "HTTP 與 REST API 精華" },
  "subtitle": { "en": "Mind map, active-recall flashcards, and quick-reference cheat sheet", "zh": "心智圖、主動回憶閃卡與速查表" },
  "mindmap": {
    "id": "root",
    "label": { "en": "HTTP & REST", "zh": "HTTP 與 REST" },
    "icon": "🌐",
    "note": { "en": "Stateless request-response web architecture.", "zh": "無狀態的請求回應網頁架構。" },
    "children": [
      {
        "id": "methods",
        "label": { "en": "HTTP Methods", "zh": "HTTP 方法" },
        "color": "#38bdf8",
        "icon": "⚡",
        "note": { "en": "Verbs defining resource intent.", "zh": "定義資源操作意圖的動詞。" },
        "children": [
          { "id": "m_get", "label": { "en": "GET (Safe, Idempotent)", "zh": "GET（安全、冪等）" }, "note": { "en": "Reads a resource without side effects.", "zh": "讀取資源且不產生副作用。" } }
        ]
      }
    ]
  },
  "flashcards": [
    {
      "id": "fc-01",
      "tag": "HTTP",
      "difficulty": "easy",
      "front": { "en": "What is the difference between 401 Unauthorized and 403 Forbidden?", "zh": "401 與 403 狀態碼有何差別？" },
      "back": { "en": "401 means unauthenticated (missing/invalid credentials); 403 means authenticated but lacking permission.", "zh": "401 代表未驗證身分（缺少或無效憑證）；403 代表已驗證但權限不足。" },
      "hint": { "en": "Authentication vs. Authorization", "zh": "身分驗證 vs. 權限授權" }
    }
  ],
  "cheatsheet": [
    {
      "id": "cs-status",
      "category": { "en": "Status Codes", "zh": "狀態碼速查" },
      "color": "#38bdf8",
      "items": [
        {
          "term": "200 / 201 / 204",
          "detail": { "en": "OK / Created / No Content", "zh": "成功 / 已建立 / 無內容" },
          "code": "HTTP/1.1 201 Created"
        }
      ]
    }
  ]
}
```

---

## 2. Deterministic Audit Gates (`study_forge.py audit`)

1. **Mind Map Integrity (`MINDMAP_TREE`)**: Root node exists with non-empty `label`, at least 2 top-level branches, unique node IDs, and max depth `<= 5` so the SVG stays readable.
2. **Flashcard Completeness (`FLASHCARD_VALID`)**: Non-empty `flashcards` list, unique card `id`s, non-empty `front` and `back`, and valid `difficulty` (`easy`, `medium`, `hard`).
3. **Cheat Sheet Density (`CHEATSHEET_VALID`)**: Non-empty `cheatsheet` sections, each with a `category` and at least 1 item having `term` and `detail`.
4. **Zero-CDN & Accessibility (`HTML_A11Y_CDN`)** (when `--html` is passed): Zero external `http://`/`https://` `<script>` or `<link>` CDN tags; verifies ARIA labels, keyboard navigation, `@media print`, and `prefers-reduced-motion`.
