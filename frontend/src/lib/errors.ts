import { ApiError } from "./api";
import { DICT } from "./dictionary";

/** Turns a backend error code (e.g. "quota_exceeded") into a sentence in the current language. */
export const errText = (t: (k: keyof typeof DICT) => string, e: unknown) => {
  const code = e instanceof ApiError ? e.code : "error";
  const key = ("e_" + code) as keyof typeof DICT;
  return t(key in DICT ? key : "e_error");
};
