// Phone photos are 3-10 MB. We shrink them in the browser BEFORE upload:
//  - Vercel functions accept at most ~4.5 MB per request,
//  - a smaller upload is faster on mobile data, and Gemini does not need more than ~1600 px to read a paper.
export async function shrinkImage(file: File, maxSide = 1600, quality = 0.85): Promise<File> {
  if (!file.type.startsWith("image/")) return file;
  try {
    const bmp = await createImageBitmap(file, { imageOrientation: "from-image" });   // respects phone rotation
    const k = Math.min(1, maxSide / Math.max(bmp.width, bmp.height));
    const w = Math.round(bmp.width * k), h = Math.round(bmp.height * k);
    const canvas = document.createElement("canvas");
    canvas.width = w; canvas.height = h;
    canvas.getContext("2d")!.drawImage(bmp, 0, 0, w, h);
    const blob: Blob | null = await new Promise((ok) => canvas.toBlob(ok, "image/jpeg", quality));
    if (!blob || blob.size >= file.size) return file;          // already small: keep the original
    return new File([blob], "paper.jpg", { type: "image/jpeg" });
  } catch {
    return file;                                                 // very old browser: upload as is, server still checks
  }
}
