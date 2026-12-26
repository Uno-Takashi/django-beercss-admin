# Research: Beer CSS theme for the Django admin

Facts were read from the released packages on 2026-12-26: Django 5.2.9 and 6.1.4,
beercss 5.0.4.

## R1. Clean Architecture for an admin theme

**Decision**: yes, in a light form. Three layers with an enforced direction, and a Django edge that stays idiomatic.

**Rationale**: an admin theme is mostly templates and CSS, and `ModelAdmin` *is* the framework: hiding it behind
interfaces would add code without a second implementation ever existing. But the parts that go wrong in themes are pure
rules: which navigation item is current, what a user may see, how a colour scale becomes tokens, how actions are
grouped. Those have no reason to know Django, and are quick to test in isolation.

**Alternatives considered**: full ports and adapters around the ORM, forms and templates (rejected: a large surface that
only mirrors Django); no layers (rejected: settings, permissions, URL matching and search would end up in the admin
site, and each rule would need a request to be tested).

## R2. Which versions

**Decision**: Django 5.2, 6.0, 6.1; Python 3.10 to 3.15 and PyPy 3.11; tests on Linux. No upper limits.

**Rationale**: every Python that these releases support themselves: 5.2 from 3.10, the others from 3.12. 5.2 is the only
older release with security support. An upper limit in a library keeps projects from updating, and the resolver would
choose an old version of the package instead of reporting the conflict.

## R3. What changed in the admin between 5.2 and 6.1

| Change | Consequence |
|---|---|
| `{% csp_nonce_attr %}` is built in, `Media.render(attrs=...)` exists | Our own `{% nonce %}` and `{% media_with_nonce %}` tags, the same on every version |
| `InclusionAdminNode` takes a new first argument | We do not subclass it |
| Actions on the change form (`{% change_form_admin_actions %}`) | Rendered when the view supplies `action_form` |
| `admin_filters` (`to_object_display_value`, `truncated_unordered_list`) | Equivalents in our tag library |
| Breadcrumbs became `<ol>`, `coltype` and the title area moved | Our templates own the layout; both breadcrumb forms are styled |
| Pagination and calendars use new markup (`dialog`, `button`) | The CSS targets both forms |

## R4. Styling widgets of admin classes that do not use the theme

**Decision**: leave the widgets alone. Only the template of radio buttons and checkboxes is replaced, while the template
of the form renders.

**Rationale**: our stylesheet styles the elements themselves, so Django's own fields already fit, in any admin class and on
pages of other apps. Beer CSS alone would need a `div.field` with an element after each input. Django puts each choice into a `div` of its own with its label beside it; ours are rows of labels.

## R5. Column display

**Decision**: the `display` decorator returns finished, escaped HTML instead of setting attributes a custom list renderer
reads.

**Rationale**: Django's own `result_list` and read-only fields then work unchanged on every version.

## R6. Delivering CSS

**Decision**: one minified file out of Beer CSS's sources and our own plain CSS, in four cascade layers: the settings and the
reset of Beer CSS, our corrections of the reset, the elements and helpers of Beer CSS, our own rules. A theme from settings
is served as a small versioned stylesheet by the admin site.

**Rationale**: no Node.js for users; no inline `<style>`, so a strict policy works. Beer CSS's reset puts space above every
block, turns a `div` with a field into a line and gives all corners of a box to its children. That fits pages that use
nothing else, but not the HTML of Django and of other apps. Between reset and elements it can be corrected once, without
fighting the elements. The published stylesheet is one piece, so the build takes the sources, in Beer CSS's order. Two parts
stay out: the addresses of fonts on another server, and the pictures of shapes (160 kB).

**Consequence**: `!important` turns the order of layers around: Beer CSS's helpers with `!important` win over ours. The
templates therefore avoid such names where they mean something else: labels are `tag`, mistakes `field-errors`.

**Alternatives considered**: Beer CSS's scoped build, which only works inside `.beer` (rejected: dialogs of Django's scripts
are outside, and every selector gets heavier); inline style with a nonce (rejected: breaks page caching and needs
`style-src` nonces on Django 5.2, which has no built-in support).

## R7. JavaScript

**Decision**: one own file, without the script of Beer CSS; no Alpine.js, no HTMX. Menus use the Popover API, dialogs are
`<dialog>` opened by `commandfor`, tabs follow the pattern of the ARIA Authoring Practices.

**Rationale**: Beer CSS's script positions menus inside their parent, so a scrolling table cuts them off, and has no keys for
menus and tabs. The browser does most of the work: focus, Escape and the top layer. Its colour schemes come from a second
package of 70 kB that runs in the browser; see R11. Alpine's standard build evaluates strings, which needs `unsafe-eval`.
Conditional fields have expressions in the same style, read by a small parser that never evaluates code.

## R8. Icons

**Decision**: the font Material Symbols (outlined) that comes with Beer CSS, served from the package and preloaded. The names
that it knows are read from its ligatures at build time, so a wrong name becomes a circle and a warning of `check`. The few
pictures that only CSS can reach are files from the same family.

**Rationale**: Beer CSS sizes and fills `<i>` elements of this font. It is 460 kB, but it is loaded once, and one file gives
every icon, also the filled ones. Icons are hidden from screen readers and from translation, since their text is their name.

**Alternatives considered**: inline SVG from a data file (rejected: the filled variants double the data, and Beer CSS's
rules for icons would not apply); a subset of the font (rejected: projects choose their own icons).

## R9. The page scrolls, not the main area

**Decision**: header, drawer and content are areas of a grid; the page scrolls, and header and drawer keep their place with
`position: sticky`. On narrow screens the drawer lies over the page.

**Rationale**: when only the `main` element scrolls, a long list prints only its first page, a phone never hides its address
bar, and the browser does not restore the position when going back.

## R10. Fields

**Decision**: outlined fields with the label on the line, always small. No label that moves.

**Rationale**: it is one of the two text fields of Material Design, and saves a line per field. A label that moves into the
field looks like a value, and needs an own element after each input, which Django's widgets do not have. Forms with labels
beside the fields, and fields that are groups, keep ordinary labels.

## R11. Colours

**Decision**: the scheme is computed in Python from one colour: hue and chroma in OKLCH, the lightness as the tone L* of
Material Design, with the tones that Material gives each part. Without a setting, Beer CSS's published colours apply.

**Rationale**: L* depends only on the luminance, so two tones have the same contrast in every hue, and text is readable
whatever the accent is. The result is close to Google's, which uses another colour space (HCT), without 70 kB of
JavaScript, without a flash of the wrong colours, and testable.
