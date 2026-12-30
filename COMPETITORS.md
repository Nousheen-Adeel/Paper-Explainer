# Competitor analysis and what Samajh Nama adds

> Based on public app/store descriptions I found while searching (Dec 2026). Check the live products before you
> present this: apps change often, and I could not test every one of them.

| Competitor type | Examples found | What they do well | What they do NOT do (our gap) |
|---|---|---|---|
| Camera translators | Google Translate camera, many "English to Urdu translator" apps | Fast word-by-word photo translation, free | No summary, no "what should I do", no layout-preserving paper view, no explanation of hard words, no Roman Urdu |
| General AI chat (Gemini, ChatGPT, Claude) | Upload a photo and ask | Very capable, can explain anything | Needs a good prompt each time, answers differ every time, no fixed Urdu/Roman/English output, no safety rules for medical papers, no quota/history, English-first UX |
| Urdu document readers | "Urdu Reader" style apps (turn Urdu text/PDF into speech) | Text to speech for Urdu files | Do not translate English papers; no explanation |
| Pakistani legal / government-guide AI | Haqooq AI, QanoonDaan and similar | Good for law questions | Narrow topic; not for bills, lab reports, school pages |
| Urdu reading sites | Rekhta, Adeeb Online, Urdu Library | Literature | Different problem (reading material, not understanding your own papers) |

## Features we add because nobody above has all of them
1. **Same-layout translation + original numbers** (torch / Urdu / original modes).
2. **Summary + "what you should do"** on every paper.
3. **Key words card**: tap a hard word, get a plain meaning.
4. **Urdu script, Roman Urdu and English** switch for the whole site (including admin).
5. **Medical safety rule**: lab reports show only the lab's own ranges and flags, never "good/bad".
6. **Student mode**: textbook page, simple wording, Roman, listen.
7. **Privacy**: the photo is never stored, only the translated result; admins cannot read paper content.
8. **Large-text mode** for elders; **voice** through the free browser text-to-speech.
9. **Free-tier friendly**: per-user monthly quota, Redis cache of repeated photos, rate limits.

## Honest weak spots (competitors may beat us here)
- Free Gemini tier: limits are low and **Google may use free-tier inputs to improve its products**; use the paid tier before real users upload private papers.
- Browser Urdu voices depend on the phone (many have none). A paid/neural Urdu voice would be better later.
- Handwriting and very blurry photos will fail more often.
- Real translation quality must be checked by a human Urdu reader before launch.
