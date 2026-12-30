// Extra languages a paper can be shown and read aloud in. Codes mirror backend services/ai_gemini.LANGUAGES.
// Urdu / Roman Urdu / English are not here: every result already carries them (the top language switch).
export type XLang = { code: string; label: string; voice: string; rtl?: boolean };

export const XLANGS: XLang[] = [
  { code: "ar", label: "العربية (Arabic)", voice: "ar-SA", rtl: true },
  { code: "zh", label: "中文 (Chinese)", voice: "zh-CN" },
  { code: "hi", label: "हिन्दी (Hindi)", voice: "hi-IN" },
  { code: "es", label: "Español (Spanish)", voice: "es-ES" },
  { code: "fr", label: "Français (French)", voice: "fr-FR" },
  { code: "bn", label: "বাংলা (Bengali)", voice: "bn-BD" },
  { code: "pt", label: "Português (Portuguese)", voice: "pt-BR" },
  { code: "ru", label: "Русский (Russian)", voice: "ru-RU" },
  { code: "ja", label: "日本語 (Japanese)", voice: "ja-JP" },
  { code: "de", label: "Deutsch (German)", voice: "de-DE" },
  { code: "tr", label: "Türkçe (Turkish)", voice: "tr-TR" },
  { code: "ko", label: "한국어 (Korean)", voice: "ko-KR" },
  { code: "it", label: "Italiano (Italian)", voice: "it-IT" },
  { code: "id", label: "Bahasa Indonesia", voice: "id-ID" },
  { code: "ms", label: "Bahasa Melayu (Malay)", voice: "ms-MY" },
  { code: "fa", label: "فارسی (Persian)", voice: "fa-IR", rtl: true },
  { code: "ps", label: "پښتو (Pashto)", voice: "ps-AF", rtl: true },
  { code: "pa", label: "پنجابی (Punjabi)", voice: "pa-PK", rtl: true },
  { code: "sd", label: "سنڌي (Sindhi)", voice: "sd-PK", rtl: true },
  { code: "sw", label: "Kiswahili (Swahili)", voice: "sw-KE" },
  { code: "vi", label: "Tiếng Việt (Vietnamese)", voice: "vi-VN" },
  { code: "th", label: "ไทย (Thai)", voice: "th-TH" },
  { code: "nl", label: "Nederlands (Dutch)", voice: "nl-NL" },
];
