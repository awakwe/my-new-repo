<!-- Managed by Reflex Build. Edit this design system in project settings; changes made here are overwritten. -->
<!-- Design system: 5e7f1e00-0000-4000-8000-000000000001 -->

# Reflex design system

The look of this app. Follow it on every page and component: it overrides any default style, and only an explicit request from the user overrides it.

## Brand

- Name: Reflex
- Default color mode: light. Support both; the `.dark` class switches to the dark palette.

## Theme

`assets/design-system.css` holds the whole theme: shadcn tokens for Tailwind v4 in light (`:root`) and dark (`.dark`), registered with `@theme inline`, plus the font import. It is generated from this design system and read-only: never edit or copy it, and never redefine its tokens elsewhere.

- Load it: the app must list `"/design-system.css"` in `rx.App(stylesheets=[...])`. Add it if it is missing.
- Style with the token classes, never raw colours: `bg-background`, `text-foreground`, `bg-primary text-primary-foreground`, `bg-secondary text-secondary-foreground`, `bg-accent`, `bg-card`, `bg-muted text-muted-foreground`, `border-border`, `ring-ring`, `text-destructive`.

Colours, for reference:

- Primary: #1A1A1A (dark #EDEDED)
- Secondary: #F0F0F0 (dark #222428)
- Background: #FCFCFC (dark #0C0D0F)
- Text: #1A1A1A (dark #EDEDED)
- Border: #EBEBEB (dark #26282C)

## Typography

- Font: Inter (sans), for all UI text. The theme file loads it and sets it on the body; use `font-sans`.

## Shape

- Corner radius: 14px (`--radius`). Use `rounded-lg` for cards and inputs, `rounded-md` for buttons and small controls.

## Guidelines

"Reflex" names this design system, not the app: the app keeps the name the user gave it, with no Reflex branding.

Character: calm, dense, product-grade software, like Linear or the Reflex dashboard. Neutral surfaces, near-black ink, hairline borders and very soft shadows. No gradients, no colored page backgrounds, no oversized hero type inside the app, no emoji as icons.

Brand color: one restrained color per product (default navy #1E3A5F) for the logo mark, small highlights and progress bars only. Primary buttons stay ink.

Status colors: green #10B981, amber #F59E0B, red #EF4444, blue #3B82F6, violet #8B5CF6; as small text, dots, icons or tinted badges, never large fills.

Shadows, instead of heavy borders:
- card: `shadow-[0_0_0_1px_#0000001a,0_1px_2px_#00000006,0_4px_12px_-6px_#0000000a]`
- button: `shadow-[0_0_0_1px_#00000014,0_1px_2px_#0000000f]`
- popover: `shadow-[0_0_0_1px_#0000000f,0_12px_32px_-8px_#0000002e]`

Type scale: body 13-14px, regular weight. Page title 22px, `font-medium tracking-[-0.02em]`. Section labels 13px `text-muted-foreground`. Stat numbers 28-32px `font-medium tabular-nums`. Secondary lines 12-13px `text-muted-foreground`. Monospace: JetBrains Mono.

Layout (app shell): a 240px left sidebar on `bg-background` with the product mark and name at the top, nav rows (icon, label, right-aligned count in `text-muted-foreground`), and the signed-in user at the bottom. The content area is a `bg-card` panel with 28px padding: page title, a one-line muted description, then content. Max content width about 1100px. Add a sidebar only when the product needs navigation.

Components:
- Buttons: primary `bg-primary text-primary-foreground h-8 px-3 text-[13px]`. Secondary: `bg-card` with the button shadow. Ghost: text only with `hover:bg-accent`.
- Inputs and search: `h-8 bg-muted` with an inset 1px ring, 13px, leading icon.
- Tabs and filters: text tabs with a small count beside the label; the active one in a `bg-card` pill with the button shadow.
- Stat cards: a label row with a small outline icon, the big number, a muted or status-colored subline.
- Lists over tables: full-width rows divided by `border-border` lines, 12px by 28px padding, a leading 32px avatar or logo tile, a two-line title and muted meta, a right-aligned value with a small muted subline. Row hover `bg-accent`. When a real table is needed: 13px, sticky muted header, no zebra stripes, no vertical borders.
- Badges: a small dot or icon and text in the status color, no heavy fills.
- Charts: thin lines and bars, no grid clutter, 12px muted axis labels, series from the status colors in order.
- Empty and loading states: muted text with one action; skeletons in `bg-muted`.

Put a theme toggle in the sidebar footer. Data should look real (names, accounts, amounts, dates), never lorem ipsum.
