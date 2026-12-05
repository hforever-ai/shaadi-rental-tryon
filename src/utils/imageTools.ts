/**
 * Client-side canvas image utilities for fast 4G showroom uploads,
 * Firestore-safe SKU thumbnails (<180KB), and white-label showroom watermarks.
 */

function loadImage(src: string): Promise<HTMLImageElement> {
  return new Promise((resolve, reject) => {
    const img = new Image();
    img.crossOrigin = 'anonymous';
    img.onload = () => resolve(img);
    img.onerror = () => reject(new Error('Could not decode selected image.'));
    img.src = src;
  });
}

export async function compressImageDataUrl(
  dataUrl: string,
  options: { maxDimension?: number; quality?: number; maxChars?: number } = {},
): Promise<string> {
  const maxDim = options.maxDimension ?? 1280;
  let quality = options.quality ?? 0.85;
  const maxChars = options.maxChars ?? 1_200_000;

  try {
    const img = await loadImage(dataUrl);
    const scale = Math.min(1, maxDim / Math.max(img.width, img.height, 1));
    const width = Math.max(1, Math.round(img.width * scale));
    const height = Math.max(1, Math.round(img.height * scale));

    const canvas = document.createElement('canvas');
    canvas.width = width;
    canvas.height = height;
    const ctx = canvas.getContext('2d');
    if (!ctx) return dataUrl;

    ctx.fillStyle = '#ffffff';
    ctx.fillRect(0, 0, width, height);
    ctx.drawImage(img, 0, 0, width, height);

    let output = canvas.toDataURL('image/jpeg', quality);
    // Iteratively step down quality if an aggressive cap (e.g. Firestore SKU thumbnail) is requested
    while (output.length > maxChars && quality > 0.35) {
      quality = Number((quality - 0.12).toFixed(2));
      output = canvas.toDataURL('image/jpeg', quality);
    }
    return output;
  } catch {
    return dataUrl;
  }
}

export async function readAndCompressFile(
  file: File,
  options: { maxDimension?: number; quality?: number; maxChars?: number } = {},
): Promise<string> {
  const raw = await new Promise<string>((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => {
      if (typeof reader.result === 'string') resolve(reader.result);
      else reject(new Error('Failed to read image file.'));
    };
    reader.onerror = () => reject(new Error('Failed to read image file.'));
    reader.readAsDataURL(file);
  });
  return compressImageDataUrl(raw, options);
}

/**
 * Adds a refined editorial showroom footer ribbon onto a downloaded/shared try-on portrait.
 */
export async function applyShowroomWatermark(
  imageUrl: string,
  watermarkText: string,
  outfitTitle: string,
): Promise<string> {
  try {
    const img = await loadImage(imageUrl);
    const ribbonHeight = Math.max(44, Math.round(img.height * 0.065));
    const canvas = document.createElement('canvas');
    canvas.width = img.width;
    canvas.height = img.height + ribbonHeight;

    const ctx = canvas.getContext('2d');
    if (!ctx) return imageUrl;

    ctx.drawImage(img, 0, 0, img.width, img.height);

    // Subtle deep velvet showroom ribbon
    ctx.fillStyle = '#1f1614';
    ctx.fillRect(0, img.height, canvas.width, ribbonHeight);

    // Gold hairline border above ribbon
    ctx.fillStyle = '#c59b47';
    ctx.fillRect(0, img.height, canvas.width, Math.max(2, Math.round(ribbonHeight * 0.05)));

    const padX = Math.max(16, Math.round(canvas.width * 0.03));
    const fontSize = Math.max(13, Math.round(ribbonHeight * 0.34));
    ctx.font = `600 ${fontSize}px Georgia, serif`;
    ctx.fillStyle = '#f8f2e8';
    ctx.textBaseline = 'middle';
    const centerY = img.height + ribbonHeight / 2;

    const cleanStore = (watermarkText || 'ShaadiVastra').slice(0, 48);
    ctx.fillText(cleanStore, padX, centerY);

    const subSize = Math.max(11, Math.round(ribbonHeight * 0.27));
    ctx.font = `500 ${subSize}px sans-serif`;
    ctx.fillStyle = '#e5c687';
    const rightText = outfitTitle.slice(0, 42);
    const rightWidth = ctx.measureText(rightText).width;
    ctx.fillText(rightText, Math.max(padX, canvas.width - padX - rightWidth), centerY);

    return canvas.toDataURL('image/jpeg', 0.92);
  } catch {
    return imageUrl;
  }
}
