import type { Config } from 'tailwindcss';

/**
 * Every colour resolves to a CSS variable from globals.css, so light/dark and
 * the gradient canvas are defined in exactly one place. Never hardcode a hex
 * in a component — it will be invisible in the other theme.
 */
const config: Config = {
  content: ['./src/**/*.{ts,tsx}'],
  theme: {
    extend: {
      colors: {
        ink: {
          DEFAULT: 'var(--ink)',
          2: 'var(--ink-2)',
          3: 'var(--ink-3)',
        },
        line: {
          DEFAULT: 'var(--line)',
          strong: 'var(--line-strong)',
        },
        glass: {
          DEFAULT: 'var(--glass)',
          soft: 'var(--glass-soft)',
        },
        primary: {
          DEFAULT: 'var(--primary)',
          deep: 'var(--primary-deep)',
          soft: 'var(--primary-soft)',
          hover: 'var(--primary-hover)',
          on: 'var(--on-primary)',
          // shadcn spelling for the same value
          foreground: 'var(--on-primary)',
        },
        ok: { DEFAULT: 'var(--ok)', soft: 'var(--ok-soft)' },
        warn: { DEFAULT: 'var(--warn)', soft: 'var(--warn-soft)' },
        danger: { DEFAULT: 'var(--danger)', soft: 'var(--danger-soft)' },

        // ── shadcn semantic names, mapped onto the tokens above ─────────────
        // Imported shadcn components speak `bg-card` / `text-muted-foreground`.
        // Aliasing rather than redefining keeps one palette: change a token in
        // globals.css and both naming conventions move together.
        background: 'var(--surface)',
        foreground: 'var(--ink)',
        card: {
          DEFAULT: 'var(--surface-card)',
          foreground: 'var(--ink)',
        },
        popover: {
          DEFAULT: 'var(--surface-card)',
          foreground: 'var(--ink)',
        },
        muted: {
          DEFAULT: 'var(--glass-soft)',
          foreground: 'var(--ink-2)',
        },
        accent: {
          DEFAULT: 'var(--primary-soft)',
          foreground: 'var(--primary-deep)',
        },
        secondary: {
          DEFAULT: 'var(--glass-soft)',
          foreground: 'var(--ink)',
        },
        destructive: {
          DEFAULT: 'var(--danger)',
          foreground: 'var(--on-danger)',
        },
        border: 'var(--line-strong)',
        input: 'var(--line-strong)',
        ring: 'var(--primary)',
      },
      borderRadius: {
        card: 'var(--radius)',
        sm: 'var(--radius-sm)',
      },
      animation: {
        rise: 'vd-rise 0.45s cubic-bezier(0.2,0.7,0.3,1) both',
        pop: 'vd-pop 0.4s cubic-bezier(0.2,0.8,0.3,1) both',
        shimmer: 'vd-shimmer 1.8s linear infinite',
      },
      transitionTimingFunction: {
        soft: 'cubic-bezier(0.2,0.7,0.3,1)',
      },
    },
  },
  plugins: [],
};

export default config;
