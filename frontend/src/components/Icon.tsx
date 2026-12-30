// One inline SVG icon set (stroke icons), referenced by name. No icon-font, no extra requests.
const P: Record<string, string> = {
  camera: "M4 8h3l1.5-2h7L17 8h3v11H4zM12 9.5a3.5 3.5 0 100 7 3.5 3.5 0 000-7z",
  home: "M4 11l8-7 8 7v9h-5v-6H9v6H4z",
  book: "M4 5c3-1 6-1 8 1 2-2 5-2 8-1v13c-3-1-6-1-8 1-2-2-5-2-8-1zM12 6v13",
  tag: "M3 12V4h8l10 10-8 8zM7.5 7.2a1.3 1.3 0 100 2.6 1.3 1.3 0 000-2.6z",
  sun: "M12 8a4 4 0 100 8 4 4 0 000-8zM12 2v2M12 20v2M2 12h2M20 12h2M5 5l1.5 1.5M17.5 17.5L19 19M5 19l1.5-1.5M17.5 6.5L19 5",
  moon: "M20 14.5A8 8 0 019.5 4 8.5 8.5 0 1020 14.5z",
  play: "M7 4l13 8-13 8z", pause: "M7 5h4v14H7zM13 5h4v14h-4z",
  bolt: "M13 3L5 14h6l-1 7 8-11h-6z",
  flask: "M9 3h6M10 3v6l-5 9a2 2 0 002 3h10a2 2 0 002-3l-5-9V3",
  bank: "M3 9l9-5 9 5M5 10v8M9.5 10v8M14.5 10v8M19 10v8M3 20h18",
  letter: "M5 5h14a2 2 0 012 2v10a2 2 0 01-2 2H5a2 2 0 01-2-2V7a2 2 0 012-2zM3 7l9 6 9-6",
  pill: "M5 15l10-10a3.5 3.5 0 015 5L10 20a3.5 3.5 0 01-5-5zM9.5 8.5l6 6",
  school: "M2 9l10-5 10 5-10 5zM6 11v5c3 2 9 2 12 0v-5",
  pct: "M6 18L18 6M7.5 5.5a2 2 0 100 4 2 2 0 000-4zM16.5 14.5a2 2 0 100 4 2 2 0 000-4z",
  back: "M9 5l7 7-7 7", check: "M5 12l5 5 9-10", lens: "M10.5 4.5a6 6 0 100 12 6 6 0 000-12zM15 15l6 6",
  up: "M12 16V5M7 10l5-5 5 5M5 19h14", abc: "M4 17l4-10 4 10M5.5 13.5h5M15 17V7h3a2.5 2.5 0 010 5h-3M15 12h3.5a2.5 2.5 0 010 5H15",
  user: "M12 4a4 4 0 100 8 4 4 0 000-8zM4 20c1-4 4-6 8-6s7 2 8 6", shield: "M12 3l8 3v6c0 5-3.5 8-8 9-4.5-1-8-4-8-9V6z",
  trash: "M4 7h16M9 7V4h6v3M6 7l1 13h10l1-13", x: "M6 6l12 12M18 6L6 18",
};
export default function Icon({ n, fill }: { n: string; fill?: boolean }) {
  return (
    <svg className={"i" + (fill ? " f" : "")} viewBox="0 0 24 24" aria-hidden="true">
      <path d={P[n] || ""} />
    </svg>
  );
}
