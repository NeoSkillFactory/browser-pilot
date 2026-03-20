# CSS & XPath Selector Reference

Quick reference for building selectors to target page elements in browser-pilot actions.

## CSS Selectors

### Basic

| Pattern | Matches |
|---------|---------|
| `div` | All `<div>` elements |
| `.classname` | Elements with class `classname` |
| `#myid` | Element with id `myid` |
| `[name="email"]` | Elements with attribute `name="email"` |
| `[type="submit"]` | Elements with attribute `type="submit"` |

### Combinators

| Pattern | Matches |
|---------|---------|
| `div p` | `<p>` inside any `<div>` (descendant) |
| `div > p` | `<p>` directly inside `<div>` (child) |
| `h2 + p` | First `<p>` after `<h2>` (adjacent sibling) |
| `h2 ~ p` | All `<p>` after `<h2>` (general sibling) |

### Pseudo-selectors

| Pattern | Matches |
|---------|---------|
| `:first-child` | First child element |
| `:last-child` | Last child element |
| `:nth-child(2)` | Second child |
| `:nth-child(odd)` | Odd-numbered children |
| `:not(.hidden)` | Elements without class `hidden` |

### Attribute Selectors

| Pattern | Matches |
|---------|---------|
| `[href]` | Has `href` attribute |
| `[href^="https"]` | `href` starts with "https" |
| `[href$=".pdf"]` | `href` ends with ".pdf" |
| `[href*="example"]` | `href` contains "example" |
| `[data-testid="login-btn"]` | Data attribute match |

## Common Page Patterns

### Form Fields

```css
/* By name attribute */
input[name="email"]
input[name="password"]
textarea[name="message"]
select[name="country"]

/* By type */
input[type="text"]
input[type="email"]
input[type="checkbox"]
input[type="file"]

/* By label (using for attribute) */
label[for="email"] + input
```

### Buttons

```css
button[type="submit"]
button.btn-primary
input[type="submit"]
a.button
[role="button"]
```

### Tables

```css
table.data-table
table tbody tr
table tbody tr td:nth-child(2)  /* Second column */
table thead th
```

### Navigation

```css
nav a
.navbar a
[role="navigation"] a
.breadcrumb a
```

## Playwright-Specific Selectors

Playwright extends CSS with powerful pseudo-selectors:

| Pattern | Matches |
|---------|---------|
| `text=Submit` | Element containing exact text "Submit" |
| `text=/submit/i` | Case-insensitive text match |
| `has-text=Welcome` | Element containing text "Welcome" |
| `role=button` | Elements with ARIA role "button" |
| `role=textbox` | Input elements |
| `placeholder=Enter email` | Input with placeholder text |
| `label=Email` | Input associated with label "Email" |

### Chaining Playwright Selectors

```
# Button with specific text
role=button >> text=Submit

# Input inside a specific form
form#login >> input[name="email"]

# Link inside navigation
nav >> text=Dashboard
```

## XPath (When CSS Falls Short)

Use XPath for text-based matching or ancestor traversal:

| Pattern | Use Case |
|---------|----------|
| `//button[text()="Submit"]` | Button with exact text |
| `//input[@placeholder="Email"]` | Input by placeholder |
| `//td[contains(text(),"Total")]` | Cell containing "Total" |
| `//div[@class="error"]//text()` | Text inside error div |
| `//input[@name="email"]/ancestor::form` | Form containing email input |

## Debugging Tips

1. **Test in DevTools**: Open browser DevTools (F12), use Console: `document.querySelector('your-selector')`
2. **Multiple matches**: Use `document.querySelectorAll('selector').length` to check how many elements match
3. **Specificity**: If a selector matches too many elements, add parent context: `.login-form input[name="email"]`
4. **Dynamic content**: Elements loaded via JavaScript may need a `wait` action before interaction
