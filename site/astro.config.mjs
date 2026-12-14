// @ts-check
import { defineConfig } from 'astro/config';
import starlight from '@astrojs/starlight';
import tailwindcss from '@tailwindcss/vite';

// https://astro.build/config
export default defineConfig({
  site: 'https://dogfood-lab.github.io',
  base: '/dogfood-jazz-sessions',
  integrations: [
    starlight({
      title: 'dogfood-jazz-sessions',
      description: 'Full-length algorithmic jazz compositions, acoustic rhythm-section DSP, and pocket-locked vocal character prosody.',
      logo: {
        src: './src/assets/logo.png',
        alt: 'dogfood-jazz-sessions',
        href: '/dogfood-jazz-sessions/',
        replacesTitle: false,
      },
      disable404Route: true,
      social: [
        { icon: 'github', label: 'GitHub', href: 'https://github.com/dogfood-lab/dogfood-jazz-sessions' },
      ],
      sidebar: [
        {
          label: 'Handbook',
          items: [{ autogenerate: { directory: 'handbook' } }],
        },
      ],
      customCss: ['./src/styles/starlight-custom.css'],
    }),
  ],
  vite: {
    plugins: [tailwindcss()],
  },
});
