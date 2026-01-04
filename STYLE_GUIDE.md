# SearchTour Style Guide

This repo uses **CSS Modules** for component/page styles, plus a small global layer for **design tokens** and **reusable primitives**.

## Where things live

- Global entrypoint: `frontend/app/globals.css`
  - Imported once in `frontend/app/layout.tsx`
- Tokens (design system variables): `frontend/styles/tokens.css`
- Base (reset + typography defaults): `frontend/styles/base.css`
- Core (shared primitives/utilities): `frontend/styles/core.css`
- Component/page styles: `*.module.css` next to the component/page

## Rules (important)

### 1) No random colors

**Forbidden:** hardcoded hex (`#...`), `rgb()` / `rgba()` literals in CSS Modules.

**Required:** use tokens:

- `var(--color-brand)` / `var(--color-brand-2)`
- `var(--color-bg)` / `var(--color-surface)` / `var(--color-surface-2)`
- `var(--color-text)` / `var(--color-heading)` / `var(--color-link)`
- `var(--color-border)` / `var(--color-border-strong)`

If you need translucent edges, prefer:

- `color-mix(in oklch, var(--color-heading) 12%, transparent)`

### 2) Prefer fluid sizing over media queries

Use `clamp()` for font sizes, spacing, padding, and gaps.

- Tokens already provide fluid sizing: `--fs-*`, `--space-*`, `--container-pad`
- Try to avoid breakpoints. If truly needed, keep it to **1–2 max** for structural changes.

### 3) Avoid duplication

If you copy/paste the same “card” / “button” styling into multiple modules, that’s a smell.

Instead:

- Use global primitives from `frontend/styles/core.css` where possible:
  - `.container`, `.section`
  - `.surface`, `.card`
  - `.button`, `.buttonPrimary`, `.buttonSecondary`, `.buttonLink`
  - `.gridAutoCards`, `.stack`

If a pattern is used by 3+ places, promote it into `core.css` as a primitive.

### 4) Accessibility defaults

- Global focus ring is token-driven: `--focus-ring`
- Use `:focus-visible` and avoid invisible focus states.

## Adding / changing tokens

1. Add token(s) in `frontend/styles/tokens.css`.
2. Prefer OKLCH tokens (progressive enhancement). Keep fallback hex variables.
3. Use the token in CSS Modules via `var(--token-name)`.
4. Don’t introduce new fixed colors unless they are part of the brand palette.

## Naming conventions

- Tokens: `--color-*`, `--space-*`, `--fs-*`, `--radius-*`, `--shadow-*`
- CSS Modules: semantic names scoped to component (e.g. `.hero`, `.cardTitle`, `.stepPill`)
- Avoid names like `.blueThing` or `.randomBox`.
