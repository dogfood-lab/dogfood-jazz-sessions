#!/usr/bin/env node
/**
 * Stages audio masters, spectrograms, and piano rolls from ../sessions/ into
 * gitignored site/public/media/<slug>/ so Astro builds a self-contained static
 * Listening Room on GitHub Pages without duplicating binary media in git.
 */
import { cpSync, existsSync, mkdirSync, readdirSync, rmSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const __dirname = dirname(fileURLToPath(import.meta.url));
const siteDir = resolve(__dirname, '..');
const repoRoot = resolve(siteDir, '..');
const sessionsRoot = join(repoRoot, 'sessions');
const mediaOut = join(siteDir, 'public', 'media');

const SESSION_PATTERN = /^00[1-9]-/;
const MEDIA_FILES = [
  'master_studio.mp3',
  'master_instrumental.mp3',
  'master_unplugged_trio.mp3',
  'spectrogram.png',
  'piano_roll.svg',
];

rmSync(mediaOut, { recursive: true, force: true });
mkdirSync(mediaOut, { recursive: true });

const sessionDirs = readdirSync(sessionsRoot, { withFileTypes: true })
  .filter((d) => d.isDirectory() && SESSION_PATTERN.test(d.name) && existsSync(join(sessionsRoot, d.name, 'master_studio.mp3')))
  .map((d) => d.name)
  .sort();

let copiedCount = 0;
for (const slug of sessionDirs) {
  const srcDir = join(sessionsRoot, slug);
  const dstDir = join(mediaOut, slug);
  mkdirSync(dstDir, { recursive: true });
  for (const fname of MEDIA_FILES) {
    const src = join(srcDir, fname);
    if (existsSync(src)) {
      cpSync(src, join(dstDir, fname));
      copiedCount += 1;
    }
  }
}

console.log(`stage-media: staged ${copiedCount} files across ${sessionDirs.length} sessions into site/public/media/`);
