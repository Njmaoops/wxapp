const fs = require('fs');
const path = require('path');
const sharp = require('sharp');

const outputDir = path.resolve(__dirname, '../images/tabbar');
const states = {
  default: {
    stroke: '#4b5563',
    accent: '#a9c9f8'
  },
  selected: {
    stroke: '#2d5aa6',
    accent: '#76a9f4'
  }
};

const icons = {
  home: ({ stroke, accent }) => `
    <svg width="64" height="64" viewBox="0 0 64 64" xmlns="http://www.w3.org/2000/svg">
      <path d="M9 29.5 29.2 10a4 4 0 0 1 5.6 0L55 29.5" fill="none" stroke="${stroke}" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/>
      <path d="M14 27.5V53h36V27.5" fill="none" stroke="${stroke}" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/>
      <path d="M26 53V38a6 6 0 0 1 12 0v15" fill="${accent}" stroke="${stroke}" stroke-width="5" stroke-linejoin="round"/>
    </svg>
  `,
  orders: ({ stroke, accent }) => `
    <svg width="64" height="64" viewBox="0 0 64 64" xmlns="http://www.w3.org/2000/svg">
      <path d="M17 13h30a5 5 0 0 1 5 5v36l-5-3-5 3-5-3-5 3-5-3-5 3-5-3-5 3V18a5 5 0 0 1 5-5Z" fill="none" stroke="${stroke}" stroke-width="5" stroke-linejoin="round"/>
      <path d="M25 9h14a4 4 0 0 1 4 4v4H21v-4a4 4 0 0 1 4-4Z" fill="${accent}" stroke="${stroke}" stroke-width="5" stroke-linejoin="round"/>
      <circle cx="24" cy="29" r="2.8" fill="${accent}"/>
      <circle cx="24" cy="39" r="2.8" fill="${accent}"/>
      <path d="M32 29h11M32 39h9" fill="none" stroke="${stroke}" stroke-width="4" stroke-linecap="round"/>
    </svg>
  `,
  board: ({ stroke, accent }) => `
    <svg width="64" height="64" viewBox="0 0 64 64" xmlns="http://www.w3.org/2000/svg">
      <rect x="12" y="10" width="40" height="48" rx="6" fill="none" stroke="${stroke}" stroke-width="5" stroke-linejoin="round"/>
      <path d="M22 8h20a4 4 0 0 1 4 4v6H18v-6a4 4 0 0 1 4-4Z" fill="${accent}" stroke="${stroke}" stroke-width="5" stroke-linejoin="round"/>
      <path d="M22 31h20M22 42h14" fill="none" stroke="${stroke}" stroke-width="4" stroke-linecap="round"/>
      <circle cx="22" cy="52" r="3.2" fill="${accent}"/>
      <path d="M31 52h11" fill="none" stroke="${stroke}" stroke-width="4" stroke-linecap="round"/>
    </svg>
  `,
  profile: ({ stroke, accent }) => `
    <svg width="64" height="64" viewBox="0 0 64 64" xmlns="http://www.w3.org/2000/svg">
      <circle cx="32" cy="21" r="12" fill="${accent}" stroke="${stroke}" stroke-width="5"/>
      <path d="M10 54c1.8-12 9.2-18 22-18s20.2 6 22 18a3 3 0 0 1-3 3H13a3 3 0 0 1-3-3Z" fill="none" stroke="${stroke}" stroke-width="5" stroke-linejoin="round"/>
    </svg>
  `,
  cart: ({ stroke, accent }) => `
    <svg width="64" height="64" viewBox="0 0 64 64" xmlns="http://www.w3.org/2000/svg">
      <path d="M8 10h8a4 4 0 0 1 4 3.2L26 43h24a4 4 0 0 0 3.8-2.8l5-17A4 4 0 0 0 55 15H21" fill="none" stroke="${stroke}" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/>
      <path d="M31 26h17l-2.6 9H33Z" fill="${accent}"/>
      <path d="M27 49h25" fill="none" stroke="${stroke}" stroke-width="5" stroke-linecap="round"/>
      <circle cx="30" cy="55" r="5" fill="${accent}" stroke="${stroke}" stroke-width="4"/>
      <circle cx="50" cy="55" r="5" fill="${accent}" stroke="${stroke}" stroke-width="4"/>
      <path d="M8 10h8" fill="none" stroke="${accent}" stroke-width="3" stroke-linecap="round"/>
    </svg>
  `
};

async function generate() {
  fs.mkdirSync(outputDir, { recursive: true });

  for (const [name, renderIcon] of Object.entries(icons)) {
    for (const [state, palette] of Object.entries(states)) {
      const suffix = state === 'selected' ? '-selected' : '';
      const outputPath = path.join(outputDir, `${name}${suffix}.png`);

      await sharp(Buffer.from(renderIcon(palette)))
        .trim({ background: { r: 0, g: 0, b: 0, alpha: 0 } })
        .resize(60, 60, {
          fit: 'contain',
          background: { r: 0, g: 0, b: 0, alpha: 0 }
        })
        .extend({
          top: 2,
          bottom: 2,
          left: 2,
          right: 2,
          background: { r: 0, g: 0, b: 0, alpha: 0 }
        })
        .png()
        .toFile(outputPath);
    }
  }
}

generate().catch(error => {
  console.error(error);
  process.exitCode = 1;
});
