/**
 * Generate PWA icons from SVG source
 * Run with: node scripts/generate-icons.mjs
 */

import sharp from 'sharp';
import { mkdir } from 'fs/promises';
import { fileURLToPath } from 'url';
import { dirname, join } from 'path';

const __filename = fileURLToPath(import.meta.url);
const __dirname = dirname(__filename);
const rootDir = join(__dirname, '..');

const sizes = [72, 96, 128, 144, 152, 192, 384, 512];
const iconDir = join(rootDir, 'public', 'icons');

// SVG content for the icon
const svgContent = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512">
  <rect width="512" height="512" rx="96" fill="#0b0e11"/>
  <rect x="96" y="96" width="320" height="320" rx="48" fill="#1e2329"/>
  <text x="256" y="320" font-family="system-ui, -apple-system, sans-serif" font-size="220" font-weight="bold" fill="#f0b90b" text-anchor="middle">P</text>
</svg>`;

async function generateIcons() {
  console.log('Generating PWA icons...');

  // Ensure directory exists
  await mkdir(iconDir, { recursive: true });

  // Generate each size
  for (const size of sizes) {
    const outputPath = join(iconDir, `icon-${size}x${size}.png`);

    await sharp(Buffer.from(svgContent))
      .resize(size, size)
      .png()
      .toFile(outputPath);

    console.log(`  ✓ Generated ${size}x${size}`);
  }

  // Generate favicon.ico (32x32)
  const faviconPath = join(rootDir, 'public', 'favicon.ico');
  await sharp(Buffer.from(svgContent))
    .resize(32, 32)
    .png()
    .toFile(faviconPath.replace('.ico', '.png'));
  console.log('  ✓ Generated favicon');

  // Generate apple-touch-icon (180x180)
  const appleTouchPath = join(iconDir, 'apple-touch-icon.png');
  await sharp(Buffer.from(svgContent))
    .resize(180, 180)
    .png()
    .toFile(appleTouchPath);
  console.log('  ✓ Generated apple-touch-icon');

  console.log('\\nDone! Icons generated in public/icons/');
}

generateIcons().catch(console.error);
